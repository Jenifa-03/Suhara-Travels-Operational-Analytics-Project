"""Read-only store over pre-computed analytics artifacts. No model training happens here."""
from __future__ import annotations
import json, math, re
from functools import lru_cache
from pathlib import Path
import numpy as np
import pandas as pd
from ..config import settings
from . import rules

REC_KEYS = ["Forecast_Date", "Service", "Forecasted_Demand_Seats", "Historical_Avg_Demand", "Demand_Gap_Percent",
            "Estimated_Capacity", "Expected_Active_Seats", "Expected_Occupancy_Percentage", "Historical_Avg_Occupancy",
            "Occupancy_Gap_Points", "Predicted_Cancellation_Rate", "Historical_Avg_Cancellation", "Cancellation_Gap_Points",
            "Predicted_Revenue", "Historical_Avg_Revenue", "Revenue_Gap_Percent", "Business_Diagnosis", "Root_Cause",
            "Actionability_Percent", "Final_Priority", "Recommended_Action", "Scenario_Demand", "Scenario_Active_Seats",
            "Scenario_Occupancy", "Scenario_Cancellation", "Scenario_Revenue", "Final_Confidence_Percent",
            "Final_Confidence_Band", "DO", "DONT", "AI_Recommendation"]

def clean(v):
    if isinstance(v, (np.floating, float)): return None if math.isnan(v) or math.isinf(v) else round(float(v), 2)
    if isinstance(v, (np.integer,)): return int(v)
    if isinstance(v, (np.bool_,)): return bool(v)
    return v

def slug(s: str) -> str: return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def parse_route(service: str) -> tuple[str, str]:
    m = re.match(r"^(.+?)(?:\s+to\s+|_)(.+)$", service.strip(), re.I)
    return (m.group(1).strip().title(), m.group(2).strip().title()) if m else (service, "")

class Store:
    def __init__(self, directory: Path, mode: str):
        self.mode, self.dir = mode, directory
        rd = lambda n: pd.read_csv(directory / n)
        self.recs, self.bench, self.cap = rd("recommendations.csv")[REC_KEYS], rd("benchmarks.csv"), rd("capacity.csv")
        self.cov, self.best, self.mc = rd("coverage.csv"), rd("best_model.csv"), rd("model_comparison.csv")
        self.rev, self.pred, self.hist = rd("revenue_summary.csv"), rd("predictions.csv"), rd("daily_history.csv")
        self.dq = json.loads((directory / "data_quality.json").read_text())
        self.meta = json.loads((directory / "meta.json").read_text())
        self.recs["Forecast_Date"] = pd.to_datetime(self.recs["Forecast_Date"]).dt.strftime("%Y-%m-%d")
        self.hist["Journey Date"] = pd.to_datetime(self.hist["Journey Date"]).dt.strftime("%Y-%m-%d")
        self.pred["Forecast_Date"] = pd.to_datetime(self.pred["Forecast_Date"]).dt.strftime("%Y-%m-%d")
        self.recs["id"] = self.recs["Service"].map(slug) + "_" + self.recs["Forecast_Date"]
        self.recs = self.recs.sort_values(["Forecast_Date", "Service"]).reset_index(drop=True)
        self.services = sorted(self.cov["Service"].unique())
        self.forecasted = sorted(self.recs["Service"].unique())
        self.dates = sorted(self.recs["Forecast_Date"].unique())

    # ---- helpers
    def resolve(self, key: str) -> str | None:
        for s in self.services:
            if key == s or key == slug(s): return s
        return None

    def rec_obj(self, r: pd.Series) -> dict:
        o, d = parse_route(r.Service)
        g = lambda k: clean(r[k])
        gaps = {"demand_pct": g("Demand_Gap_Percent"), "occupancy_pts": g("Occupancy_Gap_Points"),
                "cancellation_pts": g("Cancellation_Gap_Points"), "revenue_pct": g("Revenue_Gap_Percent")}
        return {
            "id": r.id, "service": r.Service, "origin": o, "destination": d, "date": r.Forecast_Date,
            "diagnosis": r.Business_Diagnosis, "root_cause": r.Root_Cause, "action": r.Recommended_Action,
            "priority": r.Final_Priority, "actionability": g("Actionability_Percent"),
            "confidence_percent": g("Final_Confidence_Percent"), "confidence_band": r.Final_Confidence_Band,
            "do": r.DO, "dont": r.DONT, "narrative": r.AI_Recommendation,
            "business_state": rules.business_state(r.Expected_Occupancy_Percentage),
            "metrics": {"forecast_demand": g("Forecasted_Demand_Seats"), "estimated_capacity": g("Estimated_Capacity"),
                        "active_seats": g("Expected_Active_Seats"), "occupancy": g("Expected_Occupancy_Percentage"),
                        "cancellation_rate": g("Predicted_Cancellation_Rate"), "revenue": g("Predicted_Revenue")},
            "benchmark": {"demand": g("Historical_Avg_Demand"), "occupancy": g("Historical_Avg_Occupancy"),
                          "cancellation_rate": g("Historical_Avg_Cancellation"), "revenue": g("Historical_Avg_Revenue")},
            "gaps": gaps,
            "gap_categories": {"demand": rules.demand_gap_category(gaps["demand_pct"]),
                               "occupancy": rules.occupancy_gap_category(gaps["occupancy_pts"]),
                               "cancellation": rules.cancellation_gap_category(gaps["cancellation_pts"]),
                               "revenue": rules.revenue_gap_category(gaps["revenue_pct"])},
            "scenario": {"action": r.Recommended_Action, "demand": g("Scenario_Demand"), "active_seats": g("Scenario_Active_Seats"),
                         "occupancy": g("Scenario_Occupancy"), "cancellation_rate": g("Scenario_Cancellation"),
                         "revenue": g("Scenario_Revenue"), "assumptions": rules.SCENARIOS.get(r.Recommended_Action),
                         "label": "Scenario estimate based on assumptions — not a guaranteed outcome"},
        }

    def rec_by_id(self, rid: str):
        m = self.recs[self.recs.id == rid]
        return None if m.empty else m.iloc[0]

    def recs_list(self, service=None, priority=None, diagnosis=None, limit=500):
        d = self.recs
        if service and (s := self.resolve(service)): d = d[d.Service == s]
        if priority: d = d[d.Final_Priority == priority]
        if diagnosis: d = d[d.Business_Diagnosis == diagnosis]
        d = d.sort_values(["Actionability_Percent"], ascending=False).head(limit)
        return [self.rec_obj(r) for _, r in d.iterrows()]

    def window(self, horizon: int) -> pd.DataFrame:
        return self.recs[self.recs.Forecast_Date.isin(self.dates[:horizon])]

    def evidence_pkg(self, r: pd.Series, scen: dict | None = None) -> dict:
        o = self.rec_obj(r)
        return {"service": o["service"], "date": o["date"], **o["metrics"],
                "historical_avg_demand": o["benchmark"]["demand"], "historical_avg_occupancy": o["benchmark"]["occupancy"],
                "historical_avg_cancellation": o["benchmark"]["cancellation_rate"], "historical_avg_revenue": o["benchmark"]["revenue"],
                "demand_gap_pct": o["gaps"]["demand_pct"], "occupancy_gap_pts": o["gaps"]["occupancy_pts"],
                "cancellation_gap_pts": o["gaps"]["cancellation_pts"], "revenue_gap_pct": o["gaps"]["revenue_pct"],
                "diagnosis": o["diagnosis"], "root_cause": o["root_cause"], "rule_based_action": o["action"],
                "actionability": o["actionability"], "priority": o["priority"], "confidence_percent": o["confidence_percent"],
                "confidence_band": o["confidence_band"], "do": o["do"], "dont": o["dont"],
                "scenario_results": scen or o["scenario"]}

@lru_cache(maxsize=1)
def get_store() -> Store:
    live_ok = (settings.LIVE_DIR / "recommendations.csv").exists()
    if settings.DATA_MODE == "live" and not live_ok: raise RuntimeError("Live outputs missing; run scripts/sync_outputs.py")
    if settings.DATA_MODE != "demo" and live_ok: return Store(settings.LIVE_DIR, "LIVE")
    return Store(settings.DEMO_DIR, "DEMO")
