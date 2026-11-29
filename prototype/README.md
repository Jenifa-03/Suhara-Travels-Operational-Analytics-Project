# Suhara Decision Intelligence

An end-to-end analytics + decision-intelligence application for Suhara Travels:

```
DATA → PREDICTION → BUSINESS IMPACT → DIAGNOSIS → WHAT-IF → AI RECOMMENDATION → MANAGEMENT ACTION
```

It turns the outputs of the capstone notebooks (01–09) into a management command center. It is **not** a customer-data viewer and it never changes Suhara's booking system.

## Architecture
```
notebooks (offline) → data/outputs (aggregated artifacts) → FastAPI (privacy allow-list) → React + ECharts
                                                              └─ RecommendationProvider: rules (default) | Groq | Anthropic
```
- **Frontend** – React 19 + TypeScript + Vite, ECharts, lazy-loaded pages, typed API contract (`src/types/api.ts`).
- **Backend** – FastAPI + pandas + Pydantic. Read-only over pre-computed artifacts; no model training at start-up.
- **Analytics rules** – `backend/app/analytics/rules.py` is a direct port of notebook 07/08 (business-state thresholds, gap categories, ordered diagnosis, scenario assumptions, `simulate_action`). Thresholds must not be tuned there.
- **Recommendations** – Actionability, confidence, action, DO/DON'T come from notebook 08 output (source of truth). The LLM layer (notebook 09 design) only *explains*; a consistency check, unsupported-number check and rule fallback are applied.

## Run locally
```bash
# 1. one-time: copy ONLY aggregated outputs from the notebook folder (allow-listed columns)
python3 scripts/sync_outputs.py            # optional path arg: notebook outputs dir

# 2. backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
python3 -m uvicorn app.main:app --app-dir backend --port 8000

# 3. frontend
cd frontend && npm install && npm run dev   # http://localhost:5173 (proxies /api → :8000)
```
Tests: `cd backend && python3 -m pytest -q` · `cd frontend && npm test` · type-check/build: `npm run build`.

## Data modes
| Mode | When | Label |
|---|---|---|
| **LIVE ANALYTICS** | `data/outputs/` exists (created by `sync_outputs.py`) | green badge |
| **DEMO MODE** | no live outputs, `SUHARA_DATA_MODE=demo`, or the user clicks *Open DEMO MODE* when the backend is unreachable | amber badge + banner; fictional routes ("Demo Alpha…"), values are synthetic |

Regenerate synthetic data: `python3 scripts/generate_demo_data.py && python3 scripts/build_demo_bundle.py`. Synthetic and live data are never mixed.

## Environment variables (`.env`, see `.env.example`)
`SUHARA_DATA_MODE`, `CORS_ORIGINS`, `LLM_PROVIDER` (`rules`|`groq`|`anthropic`), `LLM_API_KEY`, `LLM_MODEL`, `BACKEND_URL`. Keys are read only from the environment, never logged.

## API
See [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md). Also: [ARCHITECTURE](docs/ARCHITECTURE.md), [DATA_PRIVACY](docs/DATA_PRIVACY.md), [MODEL_DOCUMENTATION](docs/MODEL_DOCUMENTATION.md).

## Production considerations
Add authentication/authorization in front of the API (none is implemented), serve behind HTTPS, run the training notebooks on a schedule and re-run `sync_outputs.py`, move the decision log from `data/decisions.json` to a database, and review data-retention policy for `data/outputs`.

## Known limitations
- Only 3 of 6 services meet the 95% date-coverage rule and are forecast; the other 3 are shown as "coverage limited".
- Selected demand models give point forecasts only (no prediction interval); validation WMAPE is 22–33%.
- Scenario impacts are assumptions from notebook 08, not learned causal effects. Scenario occupancy can exceed 100% (unserved demand), as in the notebook.
- Expected occupancy in the recommendation output is capped at 100% while scenario occupancy is not (notebook behaviour, preserved).
- The Suhara logo is a stand-in wordmark; supply an official asset if desired.
