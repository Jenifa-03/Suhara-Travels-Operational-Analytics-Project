"""Allow-list privacy layer. Data is column-allow-listed at load time; every API payload and every
LLM evidence package is additionally scrubbed of blocked keys and identifier-like values."""
from __future__ import annotations
import re

BLOCKED_KEYS = {"passenger_name", "passenger_number", "pnr", "gds_pnr_number", "transaction_id", "email",
                "phone", "mobile", "address", "seat_numbers", "booked_by", "on_behalf", "cancelled_by",
                "number", "booking_id", "cancellation_id", "coach_no", "api_key", "password", "token", "secret"}

# Allow-list for LLM evidence packages (explicit; anything else is dropped)
LLM_ALLOWED = {"service", "date", "forecast_demand", "estimated_capacity", "active_seats", "occupancy",
               "cancellation_rate", "revenue", "historical_avg_demand", "historical_avg_occupancy",
               "historical_avg_cancellation", "historical_avg_revenue", "demand_gap_pct", "occupancy_gap_pts",
               "cancellation_gap_pts", "revenue_gap_pct", "diagnosis", "root_cause", "rule_based_action",
               "actionability", "priority", "confidence_percent", "confidence_band", "do", "dont",
               "scenario_results"}

_PATTERNS = [
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),           # email
    re.compile(r"(?<!\d)(?:\+?91[- ]?)?[6-9]\d{9}(?!\d)"),  # Indian mobile
    re.compile(r"\bTN ?\d{2} ?[A-Z]{1,3} ?\d{3,4}\b"),      # vehicle registration
]

def redact(text: str) -> str:
    for p in _PATTERNS:
        text = p.sub("[redacted]", text)
    return text

def scrub(obj):
    if isinstance(obj, dict):
        return {k: scrub(v) for k, v in obj.items() if str(k).lower() not in BLOCKED_KEYS}
    if isinstance(obj, (list, tuple)):
        return [scrub(v) for v in obj]
    if isinstance(obj, str):
        return redact(obj)
    return obj

def allowlist(d: dict, allowed: set[str]) -> dict:
    return {k: v for k, v in d.items() if k in allowed}
