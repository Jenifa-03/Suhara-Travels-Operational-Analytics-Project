from __future__ import annotations
import json, logging
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query
import pandas as pd
from ..analytics import rules
from ..analytics.store import clean, get_store, parse_route, slug
from ..config import settings
from ..privacy import scrub
from ..recommendations.providers import explain_with_fallback, get_provider
from ..schemas.models import DecisionRequest, ExplainRequest, ScenarioRequest

log = logging.getLogger("suhara.api")
router = APIRouter(prefix="/api")

def S(): return get_store()
def label(): return {"mode": S().mode, "data_label": "LIVE ANALYTICS" if S().mode == "LIVE" else "DEMO MODE — SYNTHETIC DATA"}
def out(payload: dict): return scrub({**label(), **payload})
def recs_of(df): return [S().rec_obj(r) for _, r in df.iterrows()]
def svc(key):
    s = S().resolve(key)
    if not s: raise HTTPException(404, "Unknown route/service")
    return s
def rows(df, cols): return [{k: clean(v) for k, v in zip(cols, r)} for r in df[cols].itertuples(index=False)]

def gap_summary(df):
    if df.empty: return {}
    g = {"demand_pct": df.Demand_Gap_Percent.mean(), "occupancy_pts": df.Occupancy_Gap_Points.mean(),
         "cancellation_pts": df.Cancellation_Gap_Points.mean(), "revenue_pct": df.Revenue_Gap_Percent.mean()}
    g = {k: clean(v) for k, v in g.items()}
    return {**g, "categories": {"demand": rules.demand_gap_category(g["demand_pct"]), "occupancy": rules.occupancy_gap_category(g["occupancy_pts"]),
            "cancellation": rules.cancellation_gap_category(g["cancellation_pts"]), "revenue": rules.revenue_gap_category(g["revenue_pct"])}}

def agg(df):
    if df.empty: return None
    return {"days": int(df.Forecast_Date.nunique()), "forecast_demand": clean(df.Forecasted_Demand_Seats.sum()),
            "active_seats": clean(df.Expected_Active_Seats.sum()), "avg_occupancy": clean(df.Expected_Occupancy_Percentage.mean()),
            "avg_cancellation": clean(df.Predicted_Cancellation_Rate.mean()), "revenue": clean(df.Predicted_Revenue.sum()),
            "gaps": gap_summary(df), "dominant_diagnosis": df.Business_Diagnosis.mode().iloc[0],
            "dominant_action": df.Recommended_Action.mode().iloc[0],
            "high_priority_days": int((df.Final_Priority == "High Priority").sum()),
            "avg_actionability": clean(df.Actionability_Percent.mean()),
            "avg_confidence": clean(df.Final_Confidence_Percent.mean()),
            "diagnosis_counts": {k: int(v) for k, v in df.Business_Diagnosis.value_counts().items()}}

def route_card(s):
    st = S(); o, d = parse_route(s)
    cov = st.cov[st.cov.Service == s].iloc[0]; cap = st.cap[st.cap.Service == s]
    bm = st.bench[st.bench.Service == s]; rv = st.rev[st.rev.Service == s]
    best = st.best[st.best.Service == s]
    return {"service": s, "id": slug(s), "origin": o, "destination": d,
        "forecast_eligible": bool(cov.Forecast_Eligible), "coverage_percent": clean(cov.Coverage_Percent),
        "observed_dates": clean(cov.Observed_Dates), "expected_dates": clean(cov.Expected_Dates),
        "estimated_capacity": clean(cap.Estimated_Capacity.iloc[0]) if len(cap) else None,
        "observed_max_seats": clean(cap.Observed_Max_Seats.iloc[0]) if len(cap) else None,
        "benchmark": {k: clean(v) for k, v in bm.iloc[0].drop("Service").items()} if len(bm) else None,
        "revenue_summary": {k: clean(v) for k, v in rv.iloc[0].drop("Service").items()} if len(rv) else None,
        "selected_model": None if best.empty else {"model": best.Model.iloc[0], "wmape_percent": clean(best.WMAPE_Percent.iloc[0])},
        "forecast": agg(st.recs[st.recs.Service == s])}

@router.get("/health")
def health():
    st = S()
    return out({"status": "ok", "synced_at": st.meta.get("synced_at"), "services": len(st.services),
                "forecasted_services": len(st.forecasted), "forecast_start": st.dates[0], "forecast_end": st.dates[-1],
                "llm": {"provider": get_provider().name, "configured": get_provider().name != "rules",
                        "fallback": "Structured Python rule engine"}})

@router.get("/overview")
def overview(horizon: int = Query(30, ge=1, le=30)):
    st = S(); w = st.window(horizon)
    daily = w.groupby("Forecast_Date").agg(demand=("Forecasted_Demand_Seats", "sum"), active=("Expected_Active_Seats", "sum"),
        revenue=("Predicted_Revenue", "sum"), occupancy=("Expected_Occupancy_Percentage", "mean"),
        cancellation=("Predicted_Cancellation_Rate", "mean"), bench_demand=("Historical_Avg_Demand", "sum"),
        bench_revenue=("Historical_Avg_Revenue", "sum")).reset_index()
    g = gap_summary(w)
    arrow = lambda v, inv=False: "flat" if abs(v) < (2 if inv else 5) else ("up" if v > 0 else "down")
    pulse = [{"metric": "Demand", "gap": g["demand_pct"], "unit": "%", "category": g["categories"]["demand"], "direction": arrow(g["demand_pct"])},
             {"metric": "Occupancy", "gap": g["occupancy_pts"], "unit": "pp", "category": g["categories"]["occupancy"], "direction": arrow(g["occupancy_pts"])},
             {"metric": "Cancellations", "gap": g["cancellation_pts"], "unit": "pp", "category": g["categories"]["cancellation"], "direction": arrow(g["cancellation_pts"], True)},
             {"metric": "Revenue", "gap": g["revenue_pct"], "unit": "%", "category": g["categories"]["revenue"], "direction": arrow(g["revenue_pct"])}]
    hp = w[w.Final_Priority == "High Priority"]
    routes = [route_card(s) for s in st.services]
    for r in routes:
        r["window"] = agg(w[w.Service == r["service"]])
    kpi = {"forecast_demand": clean(w.Forecasted_Demand_Seats.sum()), "active_seats": clean(w.Expected_Active_Seats.sum()),
           "avg_occupancy": clean(w.Expected_Occupancy_Percentage.mean()), "revenue": clean(w.Predicted_Revenue.sum()),
           "avg_cancellation": clean(w.Predicted_Cancellation_Rate.mean()),
           "routes_needing_attention": int(hp.Service.nunique()), "critical_decisions": int(len(hp)),
           "recommended_actions": int((w.Recommended_Action != "Maintain Current Strategy").sum()),
           "services_total": len(st.services), "services_forecasted": len(st.forecasted)}
    top = w.sort_values("Actionability_Percent", ascending=False).head(5)
    return out({"horizon_days": horizon, "period": {"start": st.dates[0], "end": st.dates[horizon - 1]},
        "kpis": kpi, "pulse": pulse, "diagnosis_counts": {k: int(v) for k, v in w.Business_Diagnosis.value_counts().items()},
        "business_state_counts": {k: int(v) for k, v in w.Expected_Occupancy_Percentage.map(rules.business_state).value_counts().items()},
        "daily": rows(daily, list(daily.columns)), "top_decisions": recs_of(top), "routes": routes,
        "coverage_limited_services": [r["service"] for r in routes if not r["forecast_eligible"]],
        "timeline": [{"step": "Forecast generated", "detail": f"Selected time-series models, {st.dates[0]} → {st.dates[-1]}"},
                     {"step": "Signal detected", "detail": "Gaps vs historical benchmark"}, {"step": "Diagnosis", "detail": "Rule-based business diagnosis"},
                     {"step": "Recommendation", "detail": "Actionability + confidence scoring"}, {"step": "Scenario evaluated", "detail": "Assumption-based what-if"},
                     {"step": "Management decision", "detail": "Recorded as analytical decision only"}]})

@router.get("/routes")
def routes():
    return out({"routes": [route_card(s) for s in S().services]})

@router.get("/routes/{route}")
def route_detail(route: str):
    s = svc(route); st = S(); c = route_card(s)
    h = st.hist[st.hist.Service == s].tail(60)
    return out({**c, "recommendations": recs_of(st.recs[st.recs.Service == s].sort_values("Forecast_Date")),
        "history": rows(h, ["Journey Date", "Seats_Booked", "Historical_Active_Seats", "Cancellation_Rate", "Historical_Revenue", "Historical_Occupancy"]),
        "limitation": None if c["forecast_eligible"] else
        f"Forecasting coverage limitation: only {c['coverage_percent']:.1f}% of expected service dates observed (< 95% threshold). "
        "Per the implemented methodology this service is not forecast, so no prediction, diagnosis or recommendation is shown."})

@router.get("/forecast")
def forecast(service: str | None = None):
    st = S(); names = [svc(service)] if service else st.forecasted
    res = []
    for s in names:
        h = st.hist[st.hist.Service == s]; f = st.recs[st.recs.Service == s]
        best = st.best[st.best.Service == s]
        res.append({"service": s, "history": rows(h, ["Journey Date", "Seats_Booked", "Historical_Active_Seats"]),
            "forecast": rows(f, ["Forecast_Date", "Forecasted_Demand_Seats", "Historical_Avg_Demand", "Demand_Gap_Percent"]),
            "benchmark_demand": clean(f.Historical_Avg_Demand.iloc[0]) if len(f) else None,
            "trend": _trend(f.Forecasted_Demand_Seats.values), "gap_category": rules.demand_gap_category(f.Demand_Gap_Percent.mean()) if len(f) else "Unknown",
            "model": None if best.empty else {"name": best.Model.iloc[0], "wmape_percent": clean(best.WMAPE_Percent.iloc[0])}})
    return out({"series": res, "uncertainty": "The selected models output point forecasts only; no prediction interval is available. Validation WMAPE is shown instead.",
                "weekday_pattern": _weekday(st)})

def _trend(v):
    if len(v) < 6: return "Stable"
    a, b = v[: len(v) // 2].mean(), v[len(v) // 2:].mean(); ch = (b - a) / a * 100 if a else 0
    return "Increasing" if ch > 5 else "Declining" if ch < -5 else "Stable"

def _weekday(st):
    h = st.hist.copy(); h["dow"] = pd.to_datetime(h["Journey Date"]).dt.day_name()
    g = h[h.Service.isin(st.forecasted)].groupby(["Service", "dow"]).Seats_Booked.mean().reset_index()
    return [{"service": r.Service, "weekday": r.dow, "avg_seats": clean(r.Seats_Booked)} for r in g.itertuples()]

@router.get("/occupancy")
def occupancy():
    st = S(); r = st.recs
    d = r.assign(state=r.Expected_Occupancy_Percentage.map(rules.business_state))
    per = []
    for s in st.forecasted:
        x = d[d.Service == s]
        per.append({"service": s, "estimated_capacity": clean(x.Estimated_Capacity.iloc[0]), "avg_forecast_demand": clean(x.Forecasted_Demand_Seats.mean()),
            "avg_active_seats": clean(x.Expected_Active_Seats.mean()), "avg_occupancy": clean(x.Expected_Occupancy_Percentage.mean()),
            "historical_avg_occupancy": clean(x.Historical_Avg_Occupancy.iloc[0]),
            "state": rules.business_state(x.Expected_Occupancy_Percentage.mean()),
            "state_counts": {k: int(v) for k, v in x.state.value_counts().items()},
            "daily": rows(x, ["Forecast_Date", "Expected_Occupancy_Percentage", "Expected_Active_Seats", "Forecasted_Demand_Seats"]),
            "days_over_capacity": int((x.Forecasted_Demand_Seats > x.Estimated_Capacity).sum())})
    return out({"thresholds": rules.BUSINESS_STATES, "routes": per,
        "capacity_note": "Capacity is an estimate derived from observed seat counts; forecast occupancy is capped/interpreted per the notebook."})

@router.get("/cancellations")
def cancellations():
    st = S(); h = st.hist.copy(); h["month"] = h["Journey Date"].str[:7]
    m = h.groupby(["Service", "month"]).agg(booked=("Seats_Booked", "sum"), cancelled=("Cancelled_Seats", "sum")).reset_index()
    m["rate"] = m.cancelled / m.booked * 100
    per = []
    for s in st.forecasted:
        x = st.recs[st.recs.Service == s]
        per.append({"service": s, "historical_rate": clean(x.Historical_Avg_Cancellation.iloc[0]), "predicted_rate": clean(x.Predicted_Cancellation_Rate.mean()),
            "gap_pts": clean(x.Cancellation_Gap_Points.mean()), "gap_category": rules.cancellation_gap_category(x.Cancellation_Gap_Points.mean()),
            "predicted_cancelled_seats": clean((x.Forecasted_Demand_Seats * x.Predicted_Cancellation_Rate / 100).sum()),
            "daily": rows(x, ["Forecast_Date", "Predicted_Cancellation_Rate", "Historical_Avg_Cancellation", "Cancellation_Gap_Points"])})
    dist = st.recs.Cancellation_Gap_Points.map(rules.cancellation_gap_category).value_counts()
    return out({"monthly_history": [{"service": r.Service, "month": r.month, "rate": clean(r.rate), "cancelled_seats": clean(r.cancelled)} for r in m.itertuples()],
        "routes": per, "gap_distribution": {k: int(v) for k, v in dist.items()},
        "all_routes_history": [{k: clean(v) for k, v in r.items() if k != "Service"} | {"service": r["Service"]} for r in st.rev.to_dict("records")],
        "caveat": "Values are predicted cancellation risk from a Random Forest model on aggregated data. They indicate association, not causes."})

@router.get("/revenue")
def revenue():
    st = S(); h = st.hist.copy(); h["month"] = h["Journey Date"].str[:7]
    m = h.groupby(["Service", "month"]).Historical_Revenue.sum().reset_index()
    per = []
    for s in st.forecasted:
        x = st.recs[st.recs.Service == s]
        per.append({"service": s, "forecast_revenue": clean(x.Predicted_Revenue.sum()), "benchmark_revenue": clean(x.Historical_Avg_Revenue.iloc[0] * len(x)),
            "gap_pct": clean(x.Revenue_Gap_Percent.mean()), "gap_category": rules.revenue_gap_category(x.Revenue_Gap_Percent.mean()),
            "revenue_per_active_seat": clean(x.Predicted_Revenue.sum() / x.Expected_Active_Seats.sum()),
            "daily": rows(x, ["Forecast_Date", "Predicted_Revenue", "Historical_Avg_Revenue", "Revenue_Gap_Percent"])})
    tot = sum(p["forecast_revenue"] for p in per) or 1
    for p in per: p["contribution_pct"] = clean(p["forecast_revenue"] / tot * 100)
    return out({"monthly_history": [{"service": r.Service, "month": r.month, "revenue": clean(r.Historical_Revenue)} for r in m.itertuples()],
        "routes": per, "service_summary": rows(st.rev, list(st.rev.columns)),
        "note": "Forecast revenue is a Random Forest output; revenue opportunity is shown only as gap vs historical benchmark."})

@router.get("/diagnosis")
def diagnosis(service: str | None = None):
    st = S(); df = st.recs if not service else st.recs[st.recs.Service == svc(service)]
    return out({"rules": rules.DIAGNOSIS_RULES, "counts": {k: int(v) for k, v in df.Business_Diagnosis.value_counts().items()},
        "items": recs_of(df.sort_values(["Forecast_Date", "Service"]))})

@router.get("/recommendations")
def recommendations(service: str | None = None, priority: str | None = None, diagnosis: str | None = None, limit: int = Query(500, ge=1, le=500)):
    st = S(); items = st.recs_list(service, priority, diagnosis, limit)
    for i in items: i["decision"] = _decisions().get(i["id"])
    return out({"count": len(items), "items": items})

@router.get("/recommendations/{rid}")
def recommendation(rid: str):
    r = S().rec_by_id(rid)
    if r is None: raise HTTPException(404, "Recommendation not found")
    o = S().rec_obj(r); o["decision"] = _decisions().get(rid)
    return out({"recommendation": o, "limitations": ["Scenario impacts are assumptions, not learned causal effects.",
        "Forecasts are point estimates without prediction intervals.", "Capacity is estimated from observed seat counts."],
        "what_ai_does_not_know": ["Individual customer intent or identity", "Competitor pricing and external events", "Whether an action was actually executed", "Causes behind the gaps"]})

@router.post("/recommendations/{rid}/explain")
def explain(rid: str, body: ExplainRequest):
    r = S().rec_by_id(rid)
    if r is None: raise HTTPException(404, "Recommendation not found")
    return out({"recommendation_id": rid, **explain_with_fallback(S().evidence_pkg(r), body.question)})

@router.get("/evidence/{rid}")
def evidence(rid: str):
    st = S(); r = st.rec_by_id(rid)
    if r is None: raise HTTPException(404, "Recommendation not found")
    o = st.rec_obj(r); best = st.best[st.best.Service == r.Service]
    return out({"recommendation_id": rid, "recommendation": o,
        "trail": [{"level": "Recommendation", "detail": f"{o['action']} (actionability {o['actionability']}, {o['priority']})"},
                  {"level": "Diagnosis", "detail": f"{o['diagnosis']} — {o['root_cause']}"},
                  {"level": "Metrics", "detail": f"Demand {o['metrics']['forecast_demand']} seats, occupancy {o['metrics']['occupancy']}%, cancellation {o['metrics']['cancellation_rate']}%, revenue {o['metrics']['revenue']}"},
                  {"level": "Historical benchmark", "detail": f"Demand {o['benchmark']['demand']}, occupancy {o['benchmark']['occupancy']}%, cancellation {o['benchmark']['cancellation_rate']}%, revenue {o['benchmark']['revenue']}"},
                  {"level": "Prediction model", "detail": (f"Demand: {best.Model.iloc[0]} (WMAPE {best.WMAPE_Percent.iloc[0]:.1f}%); " if len(best) else "") + "Cancellation & revenue: Random Forest"},
                  {"level": "Source data", "detail": "Aggregated daily seat, cancellation and revenue series (no customer-level records)"}],
        "model_source": {"demand": None if best.empty else best.Model.iloc[0], "cancellation": "Random Forest", "revenue": "Random Forest"},
        "prediction_date": o["date"], "data_timestamp": S().meta.get("synced_at"),
        "scenario_assumptions": rules.SCENARIOS, "gap_rules": rules.DIAGNOSIS_RULES})

@router.get("/scenarios")
def scenarios():
    return out({"assumptions": [{"action": k, **v} for k, v in rules.SCENARIOS.items()],
        "disclaimer": "Scenario assumptions from notebook 08. They are NOT learned causal effects and do not guarantee outcomes. Revenue is a proxy scaled by active-seat change."})

@router.post("/scenario")
def scenario(body: ScenarioRequest):
    st = S(); r = st.rec_by_id(body.recommendation_id)
    if r is None: raise HTTPException(404, "Recommendation not found")
    action = body.action or r.Recommended_Action
    if action not in rules.SCENARIOS: raise HTTPException(422, "Unknown scenario action")
    a = rules.SCENARIOS[action]; custom = body.demand_lift is not None or body.cancellation_reduction is not None
    dl = a["demand_lift"] if body.demand_lift is None else body.demand_lift
    cr = a["cancellation_reduction"] if body.cancellation_reduction is None else body.cancellation_reduction
    s = rules.simulate_action(r.Forecasted_Demand_Seats, r.Estimated_Capacity, r.Predicted_Cancellation_Rate, r.Predicted_Revenue,
                              r.Expected_Active_Seats, r.Expected_Occupancy_Percentage, dl, cr)
    occ = s["occupancy"]
    dg = (s["demand"] - r.Historical_Avg_Demand) / r.Historical_Avg_Demand * 100
    rg = (s["revenue"] - r.Historical_Avg_Revenue) / r.Historical_Avg_Revenue * 100
    og = (occ - r.Historical_Avg_Occupancy) if occ is not None else 0
    cg = s["cancellation_rate"] - r.Historical_Avg_Cancellation
    sdx = rules.diagnose(dg, rg, og, cg, occ or 0)
    base = {"demand": r.Forecasted_Demand_Seats, "active_seats": r.Expected_Active_Seats, "occupancy": r.Expected_Occupancy_Percentage,
            "cancellation_rate": r.Predicted_Cancellation_Rate, "revenue": r.Predicted_Revenue}
    return out({"recommendation_id": r.id, "service": r.Service, "date": r.Forecast_Date, "action": action,
        "assumptions": {"demand_lift": dl, "cancellation_reduction": cr, "custom": custom},
        "base": {**{k: clean(v) for k, v in base.items()}, "business_state": rules.business_state(r.Expected_Occupancy_Percentage), "diagnosis": r.Business_Diagnosis},
        "scenario": {**{k: clean(s[k]) for k in ("demand", "active_seats", "occupancy", "cancellation_rate", "revenue")},
                     "business_state": rules.business_state(occ), "diagnosis": sdx},
        "change": {"occupancy_pts": clean(s["occupancy_change"]), "revenue": clean(s["revenue_change"]),
                   "revenue_pct": clean(s["revenue_change"] / r.Predicted_Revenue * 100) if r.Predicted_Revenue else None},
        "exceeds_capacity": bool(occ is not None and occ > 100),
        "label": "Scenario estimate based on assumptions — not a guaranteed outcome."})

@router.get("/data-quality")
def data_quality():
    st = S()
    return out({"audit": st.dq, "coverage": rows(st.cov, list(st.cov.columns)), "coverage_threshold_percent": 95.0,
        "limitations": [f"{c['service']}: {c['coverage_percent']:.1f}% date coverage — not forecast (threshold 95%)" for c in
                        [route_card(s) for s in st.services] if not c["forecast_eligible"]],
        "chain": ["Data quality", "Model confidence", "Decision confidence"]})

@router.get("/model-performance")
def model_performance():
    st = S()
    return out({"comparison": rows(st.mc, list(st.mc.columns)), "selected": rows(st.best, list(st.best.columns)),
        "selection_rule": "Lowest WMAPE on the last 30 observed validation days, per service (notebook 04).",
        "pipeline": [{"component": "Demand", "model": "Route-specific selected time-series model"},
                     {"component": "Cancellation rate", "model": "Random Forest"}, {"component": "Revenue", "model": "Random Forest"}],
        "forecast_horizon_days": 30, "validation_days": 30, "coverage_threshold_percent": 95.0,
        "candidates": ["Seasonal Naive", "Holt-Winters ETS", "SARIMA"]})

def _decisions() -> dict:
    try: return json.loads(settings.DECISION_LOG.read_text())
    except Exception: return {}

@router.get("/decisions")
def decisions(): return out({"decisions": _decisions()})

@router.post("/decisions")
def record_decision(body: DecisionRequest):
    if S().rec_by_id(body.recommendation_id) is None: raise HTTPException(404, "Recommendation not found")
    d = _decisions(); d[body.recommendation_id] = {"decision": body.decision, "note": body.note, "at": datetime.now().isoformat(timespec="seconds")}
    settings.DECISION_LOG.parent.mkdir(parents=True, exist_ok=True); settings.DECISION_LOG.write_text(json.dumps(d, indent=2))
    return out({"recorded": d[body.recommendation_id], "notice": "Analytical record only. No booking or operational system was changed."})
