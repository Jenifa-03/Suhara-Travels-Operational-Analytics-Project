# API (all under `/api`, JSON; every response carries `mode` = LIVE|DEMO and `data_label`)
| Method | Path | Purpose |
|---|---|---|
| GET | /health | status, mode, LLM provider status |
| GET | /overview?horizon=7..30 | KPIs, Decision Pulse, daily series, top decisions, route cards, timeline |
| GET | /routes · /routes/{id} | route intelligence profile (`id` = slug of service); coverage-limited routes return `limitation` and no forecast |
| GET | /forecast?service= | history, forecast, trend, gap category, selected model |
| GET | /occupancy | thresholds, per-route occupancy/capacity/state counts |
| GET | /cancellations · /revenue | predicted vs historical, gaps, contribution |
| GET | /diagnosis | ordered rules, counts, items |
| GET | /recommendations?service&priority&diagnosis | decision feed |
| GET | /recommendations/{id} | detail + limitations + "what the AI does not know" |
| POST | /recommendations/{id}/explain `{question?}` | evidence-only explanation (LLM optional, rule fallback) |
| GET | /evidence/{id} | evidence trail, model source, timestamps |
| GET | /scenarios · POST /scenario `{recommendation_id, action?, demand_lift?, cancellation_reduction?}` | what-if (custom values bounded 0–0.5) |
| GET/POST | /decisions `{recommendation_id, decision: accepted|dismissed}` | analytical record only |
| GET | /data-quality · /model-performance | audit findings, coverage, model comparison |
Ids look like `dindigul-to-chennai_2026-09-13`. Errors: 404 unknown id, 422 validation, 500 generic (no payload details).
