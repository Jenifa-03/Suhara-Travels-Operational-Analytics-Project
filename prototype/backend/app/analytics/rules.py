"""Business rules ported unchanged from notebooks 07 (business state) and 08 (gap categories,
diagnosis, scenario assumptions, what-if simulator). Do not tune thresholds here."""
from __future__ import annotations
import math

# ---- Notebook 07: business-state thresholds on expected occupancy % -------------------
def business_state(occ: float | None) -> str:
    if occ is None or (isinstance(occ, float) and math.isnan(occ)):
        return "Unknown"
    if occ < 50: return "Under-utilization"
    if occ < 75: return "Moderate Utilization"
    if occ < 90: return "High Utilization"
    return "Capacity Pressure"

BUSINESS_STATES = [
    {"state": "Under-utilization", "rule": "< 50%"},
    {"state": "Moderate Utilization", "rule": "50% – <75%"},
    {"state": "High Utilization", "rule": "75% – <90%"},
    {"state": "Capacity Pressure", "rule": "≥ 90%"},
]

# ---- Notebook 08: gap categories ----------------------------------------------------
def _pct_cat(v):
    if v is None or math.isnan(v): return "Unknown"
    if v <= -20: return "Significantly Below Normal"
    if v <= -10: return "Below Normal"
    if v < 10: return "Near Normal"
    if v < 20: return "Above Normal"
    return "Significantly Above Normal"

demand_gap_category = revenue_gap_category = _pct_cat

def occupancy_gap_category(v):
    if v is None or math.isnan(v): return "Unknown"
    if v <= -15: return "Significantly Below Normal"
    if v <= -5: return "Below Normal"
    if v < 5: return "Near Normal"
    if v < 15: return "Above Normal"
    return "Significantly Above Normal"

def cancellation_gap_category(v):
    if v is None or math.isnan(v): return "Unknown"
    if v >= 5: return "Significantly Above Normal"
    if v >= 2: return "Above Normal"
    if v > -2: return "Near Normal"
    if v > -5: return "Below Normal"
    return "Significantly Below Normal"

# ---- Notebook 08: diagnosis ---------------------------------------------------------
def diagnose(demand_gap, revenue_gap, occupancy_gap, cancellation_gap, occupancy) -> str:
    if occupancy >= 90 and demand_gap >= 10: return "Capacity Pressure"
    if cancellation_gap >= 3 and demand_gap >= -10 and occupancy < 85: return "Cancellation Leakage"
    if demand_gap <= -20 and occupancy_gap <= -10: return "Demand Weakness"
    if revenue_gap <= -20 and demand_gap > -20: return "Revenue Weakness"
    if demand_gap >= 10 and revenue_gap >= 10 and occupancy >= 75 and cancellation_gap <= 2: return "Strong Performance"
    if occupancy < 50: return "Under-utilization"
    if 50 <= occupancy < 90 and cancellation_gap < 3 and revenue_gap > -20: return "Healthy / Monitor"
    return "Mixed Signals"

DIAGNOSIS_RULES = [
    {"diagnosis": "Capacity Pressure", "rule": "Expected occupancy ≥ 90% AND demand gap ≥ +10%"},
    {"diagnosis": "Cancellation Leakage", "rule": "Cancellation gap ≥ +3 pp AND demand gap ≥ −10% AND occupancy < 85%"},
    {"diagnosis": "Demand Weakness", "rule": "Demand gap ≤ −20% AND occupancy gap ≤ −10 pp"},
    {"diagnosis": "Revenue Weakness", "rule": "Revenue gap ≤ −20% AND demand gap > −20%"},
    {"diagnosis": "Strong Performance", "rule": "Demand gap ≥ +10%, revenue gap ≥ +10%, occupancy ≥ 75%, cancellation gap ≤ +2 pp"},
    {"diagnosis": "Under-utilization", "rule": "Expected occupancy < 50%"},
    {"diagnosis": "Healthy / Monitor", "rule": "Occupancy 50–<90%, cancellation gap < +3 pp, revenue gap > −20%"},
    {"diagnosis": "Mixed Signals", "rule": "None of the above (evaluated in this order)"},
]

def confidence_band(v): return "High" if v >= 80 else "Medium" if v >= 60 else "Low"
def priority_from_actionability(s): return "High Priority" if s >= 75 else "Medium Priority" if s >= 50 else "Low Priority" if s >= 25 else "Monitor"

# ---- Notebook 08: scenario assumptions (NOT learned causal effects) -------------------
SCENARIOS = {
    "Targeted Promotion": {"demand_lift": 0.10, "cancellation_reduction": 0.00},
    "Agent / Channel Activation": {"demand_lift": 0.08, "cancellation_reduction": 0.00},
    "Cancellation Intervention": {"demand_lift": 0.00, "cancellation_reduction": 0.20},
    "Capacity / Service Planning": {"demand_lift": 0.00, "cancellation_reduction": 0.00},
    "Maintain Current Strategy": {"demand_lift": 0.00, "cancellation_reduction": 0.00},
}

def simulate_action(demand, capacity, cancel_pct, revenue, active, occupancy, demand_lift, cancellation_reduction):
    """Exact port of notebook 08 simulate_action()."""
    base_demand = max(float(demand), 0)
    cap = max(float(capacity or 0), 0)
    base_cancel = min(max(float(cancel_pct), 0), 100)
    s_demand = base_demand * (1 + demand_lift)
    s_cancel = min(max(base_cancel * (1 - cancellation_reduction), 0), 100)
    s_active = s_demand * (1 - s_cancel / 100)
    s_occ = s_active / cap * 100 if cap > 0 else None
    base_rev = max(float(revenue), 0)
    base_active = max(float(active), 0)
    # scenario proxy only: revenue scaled by active-seat change (not a causal forecast)
    s_rev = base_rev * (s_active / base_active) if base_active > 0 else base_rev
    return {
        "demand": s_demand, "cancellation_rate": s_cancel, "active_seats": s_active, "occupancy": s_occ,
        "revenue": s_rev,
        "occupancy_change": None if s_occ is None else s_occ - occupancy,
        "revenue_change": s_rev - base_rev,
    }
