# Suhara Travels – Operational Analytics Project

**An end-to-end analytics and decision-intelligence pipeline for an intercity bus operator.** It turns raw ticket bookings and cancellations into seat-demand forecasts, occupancy and revenue insight, and prioritised, explainable management recommendations.

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-Notebooks-F37626?logo=jupyter&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-data%20wrangling-150458?logo=pandas&logoColor=white)
![statsmodels](https://img.shields.io/badge/statsmodels-SARIMA%20%7C%20Holt--Winters-4B8BBE)
![scikit-learn](https://img.shields.io/badge/scikit--learn-Random%20Forest-F7931E?logo=scikitlearn&logoColor=white)
![Groq](https://img.shields.io/badge/LLM-Groq-F55036)
![React](https://img.shields.io/badge/React%2019-TypeScript-61DAFB?logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)

> Analytics Capstone Project · Group 3

**▶ [Open the live prototype](https://jenifa-03.github.io/Suhara-Travels-Operational-Analytics-Project/prototype/)** (demo mode with synthetic data; the screenshots below show the app running on the real data)

![Suhara Decision Intelligence: Command Center](docs/screenshots/app/01_command_center.png)

---

## Table of contents

1. [Business problem](#business-problem)
2. [Key results at a glance](#key-results-at-a-glance)
3. [Solution architecture](#solution-architecture)
4. [Prototype: Suhara Decision Intelligence app](#prototype-suhara-decision-intelligence-app)
5. [Notebook walkthrough](#notebook-walkthrough)
   - [01 Data audit](#01--data-quality-audit)
   - [02 Standardisation](#02--data-standardisation)
   - [03 Exploratory data analysis](#03--exploratory-data-analysis-eda)
   - [04 Demand forecasting](#04--seat-based-demand-forecasting)
   - [05 Occupancy](#05--occupancy--capacity-analysis)
   - [06 Revenue & cancellations](#06--revenue--cancellation-analysis)
   - [07 Unified prediction layer](#07--unified-prediction-layer)
   - [08 AI recommendation engine](#08--adaptive-decision-intelligence-engine)
   - [09 LLM recommendation layer](#09--llm-recommendation-layer-groq)
6. [Repository structure](#repository-structure)
7. [How to run](#how-to-run)
8. [Data privacy](#data-privacy)
9. [Limitations & future work](#limitations--future-work)

---

## Business problem

Suhara Travels runs overnight bus services between Chennai and towns in Tamil Nadu (Dindigul, Palani and Vadipatti). Management needed answers to four operational questions:

| Question | Where it is answered |
|---|---|
| How many **seats** will each route sell on each of the next 30 days? | Notebook 04 |
| How full are our buses, and where is capacity tight or wasted? | Notebook 05 |
| Where is revenue being lost to cancellations? | Notebook 06 |
| **What should we do** on each route and date, and why? | Notebooks 07 → 08 → 09 |

The data comes from the operator's booking-platform exports: **22,419 booking records** and **1,305 cancellation records** across six services.

---

## Key results at a glance

| Metric | Value |
|---|---|
| Bookings analysed | **22,419** |
| Cancellations analysed | **1,305** (5.82% cancellation rate) |
| Total booking revenue | **₹2.80 crore** (₹28,017,291) |
| Average fare | **₹1,486** |
| Services analysed | 6 (3 met the ≥95% date-coverage bar for forecasting) |
| Forecast horizon | 30 days (1–30 Sept 2026) × 3 services = 90 service-dates |
| Best forecast accuracy (WMAPE) | **22.2%** – Vadipatti → Chennai (SARIMA) |
| Forecast business states | 64 *Capacity Pressure* · 21 *High Utilisation* · 5 *Moderate* |
| Recommendations generated | 90, of which **54 high-priority** |
| Avg. actionability / confidence | **76.7%** / **93.6%** |

<p align="center">
  <img src="docs/screenshots/output/03_business_kpis.png" width="620" alt="Overall business KPIs printed by the EDA notebook">
</p>

---

## Solution architecture

```mermaid
flowchart LR
    A[(Raw exports<br>Bookings.xlsx<br>Cancellations.xlsx)] --> B[01 Data audit]
    B --> C[02 Standardise<br>& feature engineering]
    C --> D[03 EDA]
    C --> E[04 Seat-demand<br>forecasting<br><i>Seasonal Naive · Holt-Winters · SARIMA</i>]
    C --> F[05 Occupancy &<br>capacity]
    C --> G[06 Revenue &<br>cancellations]
    E --> H[07 Unified prediction layer<br><i>Random Forest: cancellation & revenue</i>]
    F --> H
    G --> H
    H --> I[08 Decision Intelligence engine<br><i>diagnose → simulate → score → recommend</i>]
    I --> J[09 LLM layer – Groq<br><i>explainable narrative + consistency check</i>]
    I --> K[[Decision Intelligence app<br><i>FastAPI + React</i>]]
    J --> K
```

**Design principles used throughout:**

- **Demand is measured in seats, not booking transactions.** One booking can hold several seats.
- **Missing dates are never treated as zero demand.** Only services with ≥95% date coverage are forecast.
- **No assumed bus capacity.** Capacity is inferred from the seat numbers actually sold.
- **The deterministic layer is the source of truth.** The LLM explains decisions; it never changes the numbers.

---

## Prototype: Suhara Decision Intelligence app

The notebooks' outputs feed a full-stack **management command center**. It is not a customer-data viewer and never touches the booking system. A manager uses it to see where to focus, why, and what each action is likely to change. The source code is in [`prototype/`](prototype).

**[▶ Open the live prototype](https://jenifa-03.github.io/Suhara-Travels-Operational-Analytics-Project/prototype/)**

> The live link runs on GitHub Pages without a backend, so it opens in **DEMO MODE with synthetic routes** ("Demo Alpha", "Demo Beta", …). The screenshots below were taken from the app running locally in **LIVE ANALYTICS** mode on the real, aggregated project outputs.

### How it is built

```
notebooks (offline) → aggregated outputs → FastAPI (privacy allow-list) → React + ECharts
                                            └─ recommendation provider: rules (default) | Groq | Anthropic
```

| Layer | Technology | What it does |
|---|---|---|
| Frontend | React 19, TypeScript, Vite, ECharts | 12 lazy-loaded pages, typed API contract, evidence drawer, demo mode |
| Backend | FastAPI, pandas, Pydantic | Read-only API over pre-computed outputs. No model training at start-up. |
| Analytics rules | `backend/app/analytics/rules.py` | Direct port of notebooks 07/08: business-state thresholds, gap categories, diagnosis order, what-if simulation |
| Recommendations | Rule engine, optional LLM | The notebook 08 output is the source of truth. An LLM only *explains*, with consistency and unsupported-number checks and a rule-based fallback. |
| Privacy | `backend/app/privacy.py` | Column allow-list on ingestion and a scrub of every response that removes names, phones, PNRs and transaction IDs. Tests fail if any identifier leaks. |

The app runs on the **corrected seat counts** from [`prototype/analysis_corrected/`](prototype/analysis_corrected). See [Limitations](#limitations--future-work).

### Pages

**Command Center:** where management should focus right now, with a route network of forecast demand and signals compared with normal.

![Command Center](docs/screenshots/app/01_command_center.png)

**AI Decision Center:** prioritised recommendations for each route and day. Each card shows the diagnosis, action, actionability and confidence, with buttons to view the evidence, run a what-if, or accept/dismiss the decision.

![AI Decision Center](docs/screenshots/app/02_ai_decision_center.png)

**What-if Simulator:** compares the base forecast with a scenario such as a targeted promotion, channel activation, cancellation intervention or capacity planning, or with custom assumptions.

![What-if Simulator](docs/screenshots/app/03_what_if_simulator.png)

**Business Diagnosis:** the ordered diagnosis rules and a live diagnosis flow for the selected route-day: signals → diagnosis → root cause → business implication.

![Business Diagnosis](docs/screenshots/app/04_business_diagnosis.png)

<details>
<summary><b>More pages:</b> Route Intelligence, Demand, Capacity, Cancellations, Revenue, Model Lab, Data Quality, How it works</summary>

**Route Intelligence**
![Route Intelligence](docs/screenshots/app/05_route_intelligence.png)

**Demand Intelligence:** historical vs forecast seat demand against each route's benchmark
![Demand Intelligence](docs/screenshots/app/06_demand_intelligence.png)

**Capacity & Occupancy:** utilisation gauges and seat utilisation vs capacity
![Capacity & Occupancy](docs/screenshots/app/07_capacity_occupancy.png)

**Cancellations:** predicted cancellation risk vs the historical norm
![Cancellations](docs/screenshots/app/08_cancellations.png)

**Revenue:** forecast revenue vs each route's normal earnings
![Revenue](docs/screenshots/app/09_revenue.png)

**Model Lab:** which model won for each service and its validation metrics
![Model Lab](docs/screenshots/app/10_model_lab.png)

**Data Quality:** data checks and the seat-count correction applied in the app
![Data Quality](docs/screenshots/app/11_data_quality.png)

**How it works:** a step-by-step walkthrough of the pipeline
![How it works](docs/screenshots/app/12_how_it_works.png)
</details>

### Run the app locally

See [`prototype/README.md`](prototype/README.md) for full details. In short:

```bash
cd prototype
python3 scripts/sync_outputs.py /path/to/notebook/outputs   # copies only aggregated, allow-listed columns
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
python3 -m uvicorn app.main:app --app-dir backend --port 8000
```

```bash
cd prototype/frontend && npm install && npm run dev        # http://localhost:5173
```

Without synced outputs, the app runs in demo mode on synthetic data.

---

## Notebook walkthrough

All notebooks are in [`notebooks/`](notebooks) and are meant to be run in order.

### 01 · Data quality audit

[`01_data_audit.ipynb`](notebooks/01_data_audit.ipynb) profiles both raw files before any transformation. It covers:

- row counts, data types, missing values and zero/negative values
- record identifiers: confirms `Number` is a unique key that can link cancellations to bookings
- date validity, plus cleaning of mixed date formats
- service, route and status distributions

Results are written to [`outputs/Bookings_Audit.xlsx`](outputs/Bookings_Audit.xlsx) and [`outputs/Cancellations_Audit.xlsx`](outputs/Cancellations_Audit.xlsx).

<img src="docs/screenshots/output/01_data_audit.png" width="620" alt="Data audit output">

### 02 · Data standardisation

[`02_standardize_data.ipynb`](notebooks/02_standardize_data.ipynb) produces analysis-ready tables:

- snake_case column names and trimmed text
- parsed dates and numeric financial columns
- unified service names
- time features: day of week, month, weekend flag
- **booking lead time**: days between booking and journey

<img src="docs/screenshots/code/02_standardize.png" width="620" alt="Standardisation code">

### 03 · Exploratory data analysis (EDA)

[`03_eda.ipynb`](notebooks/03_eda.ipynb) contains 19 analysis cells. They cover:

- service performance
- monthly and day-of-week seasonality
- departure times and booking lead time
- booking channels
- a service × month heatmap
- seat and coach capacity investigation
- repeated-seat checks
- linking cancellations to bookings

| | |
|---|---|
| ![Bookings by service](docs/screenshots/eda/bookings_by_service.png) | ![Revenue by service](docs/screenshots/eda/revenue_by_service.png) |
| ![Monthly booking demand](docs/screenshots/eda/monthly_booking_demand.png) | ![Bookings by day of week](docs/screenshots/eda/bookings_by_day_of_week.png) |
| ![Booking lead time](docs/screenshots/eda/booking_lead_time.png) | ![Cancellation rate by service](docs/screenshots/eda/cancellation_rate_by_service.png) |
| ![Departure hour](docs/screenshots/eda/bookings_by_departure_hour.png) | ![Service × month heatmap](docs/screenshots/eda/service_month_heatmap.png) |

**Insights**
- **Chennai → Vadipatti** is the largest service by bookings (5,281) and revenue (₹6.25M).
- **Sunday** is the busiest day of the week and also has the highest average fare (₹1,774).
- **Most tickets are bought the same day or one day before travel.** Same-day bookings rarely cancel (3.5%), while tickets booked 15–30 days ahead cancel most often (10.8%).
- Almost all bookings come through a single online channel. All departures are evening/overnight (20:00–23:00).

### 04 · Seat-based demand forecasting

[`04_demand_forecasting.ipynb`](notebooks/04_demand_forecasting.ipynb) converts each booking's seat list into a seat count and builds a daily seat-demand series per service. Each series is then checked for **date coverage**:

<img src="docs/screenshots/output/04_service_coverage.png" width="820" alt="Service coverage output">

![Service coverage](outputs/Suhara_Service_Coverage.png)

The three services with ≥95% coverage are each forecast with three models, which are validated on the last 30 *observed* days:

<img src="docs/screenshots/code/04_forecast_models.png" width="420" alt="Holt-Winters and SARIMA code">

<img src="docs/screenshots/output/04_model_comparison.png" width="820" alt="Model comparison output">

| Service | Best model | MAE (seats) | RMSE | WMAPE |
|---|---|---|---|---|
| Dindigul → Chennai | Holt-Winters ETS | 6.97 | 8.82 | 29.1% |
| Palani → Chennai | SARIMA (1,1,1)(1,1,1,7) | 11.10 | 14.99 | 32.6% |
| Vadipatti → Chennai | SARIMA (1,1,1)(1,1,1,7) | 7.46 | 9.14 | **22.2%** |

**30-day seat-demand forecasts**

![Dindigul → Chennai forecast](outputs/forecast_plots/Dindigul_to_Chennai_Seat_Demand_Forecast.png)
![Palani → Chennai forecast](outputs/forecast_plots/Palani_Chennai_Seat_Demand_Forecast.png)
![Vadipatti → Chennai forecast](outputs/forecast_plots/Vadipatti_To_Chennai_Seat_Demand_Forecast.png)

<details>
<summary>Model validation plots (actual vs. Seasonal Naive / Holt-Winters / SARIMA)</summary>

![Dindigul → Chennai model comparison](outputs/Dindigul_to_Chennai_model_comparison.png)
![Palani → Chennai model comparison](outputs/Palani_Chennai_model_comparison.png)
![Vadipatti → Chennai model comparison](outputs/Vadipatti_To_Chennai_model_comparison.png)
</details>

### 05 · Occupancy & capacity analysis

[`05_occupancy_analysis.ipynb`](notebooks/05_occupancy_analysis.ipynb) builds trip-level occupancy (1,794 trips):

1. **Capacity** is inferred from the seat numbers observed on each trip, with no assumed bus size.
2. **Net active seats** are seats booked minus seats cancelled. Cancellations are linked to bookings through the shared `Number` key.
3. Each trip is then flagged as **under-utilised** or **high-utilisation**.

<img src="docs/screenshots/output/05_occupancy_summary.png" width="620" alt="Occupancy summary">

| | |
|---|---|
| ![Average occupancy by service](outputs/occupancy/plots/Average_Occupancy_By_Service.png) | ![Occupancy by day of week](outputs/occupancy/plots/Occupancy_By_Day_Of_Week.png) |

![Occupancy category distribution](outputs/occupancy/plots/Occupancy_Category_Distribution.png)

**Insights**
- **Chennai → Vadipatti** has the highest average occupancy (83.5%), followed by **Palani → Chennai** (80.3%).
- **Chennai → Dindigul** has the lowest (69.5%).
- 210 trips ran at high utilisation, against 97 that were under-utilised.

### 06 · Revenue & cancellation analysis

[`06_revenue_cancellation.ipynb`](notebooks/06_revenue_cancellation.ipynb) breaks down net revenue, cancellation charges and refunds by service, month and day of week.

| | |
|---|---|
| ![Revenue by service](outputs/revenue_cancellation/plots/Revenue_By_Service.png) | ![Cancellation rate by service](outputs/revenue_cancellation/plots/Cancellation_Rate_By_Service.png) |
| ![Monthly revenue](outputs/revenue_cancellation/plots/Monthly_Revenue.png) | ![Revenue by day of week](outputs/revenue_cancellation/plots/Revenue_By_Day_Of_Week.png) |

![Daily final net revenue](outputs/revenue_cancellation/plots/Daily_Final_Net_Revenue.png)

**Insights**
- **Dindigul → Chennai** has the highest cancellation rate (7.1%). **Chennai → Dindigul** has the lowest (4.5%).
- On average the operator keeps only **₹210–₹293** in cancellation charges per cancelled booking, while customers are refunded about **₹1,400–₹1,560**. Cancellations are therefore a real revenue leak.

### 07 · Unified prediction layer

[`07_unified_prediction_layer.ipynb`](notebooks/07_unified_prediction_layer.ipynb) chains everything into one forward-looking table for each service-date:

**Demand forecast → cancellation prediction → expected active seats → occupancy → revenue → business state → priority**

Two **Random Forest regressors** predict the cancellation rate and the revenue. They use service, calendar features and seats booked, and fall back safely if there is too little training data. Expected occupancy is then mapped to a business state.

<img src="docs/screenshots/code/07_business_state_and_rf.png" width="560" alt="Random Forest and business state code">

<img src="docs/screenshots/output/07_prediction_validation.png" width="620" alt="Prediction layer validation output">

| | |
|---|---|
| ![Forecasted demand vs active seats](outputs/unified_prediction/Forecasted_Demand_vs_Active_Seats.png) | ![Expected occupancy by service](outputs/unified_prediction/Expected_Occupancy_By_Service.png) |
| ![Future business states](outputs/unified_prediction/Future_Business_State_Distribution.png) | ![Predicted revenue by service](outputs/unified_prediction/Predicted_Revenue_By_Service.png) |

### 08 · Adaptive Decision Intelligence engine

[`08_ai_recommendation_engine.ipynb`](notebooks/08_ai_recommendation_engine.ipynb) is the core of the decision layer. For every service-date it runs these steps in order:

1. **Benchmark:** compares the predictions with the route's historical averages to get gaps in demand, occupancy, cancellation and revenue.
2. **Diagnose:** classifies the situation as *Capacity Pressure*, *Cancellation Leakage*, *Demand Weakness*, *Revenue Weakness*, *Mixed Signals* or *Healthy / Monitor*.
3. **Find the root cause** in plain language.
4. **Simulate:** runs what-if scenarios for each candidate action. These are clearly labelled as scenario assumptions, not causal claims.
5. **Score:** rates actionability from severity, impact, urgency and evidence strength, and attaches a confidence band.
6. **Recommend:** gives the final action, DO / DON'T guidance and an evidence package for audit.

<img src="docs/screenshots/code/08_diagnosis_engine.png" width="560" alt="Business diagnosis rules">

<img src="docs/screenshots/output/08_engine_validation.png" width="620" alt="Decision engine validation output">

| | |
|---|---|
| ![Business diagnosis distribution](outputs/ai_recommendation_engine/Business_Diagnosis_Distribution.png) | ![Recommendation distribution](outputs/ai_recommendation_engine/Recommendation_Distribution.png) |
| ![Actionability by service](outputs/ai_recommendation_engine/Actionability_By_Service.png) | ![Revenue gap by service](outputs/ai_recommendation_engine/Revenue_Gap_By_Service.png) |

![Forecasted occupancy and capacity pressure](outputs/ai_recommendation_engine/Forecasted_Occupancy_and_Capacity_Pressure.png)

**Result.** The engine produced 90 recommendations:

| Recommended action | Count |
|---|---|
| Maintain Current Strategy | 36 |
| Targeted Promotion | 36 |
| Capacity / Service Planning | 18 |

### 09 · LLM recommendation layer (Groq)

[`09_llm_recommendation_layer.ipynb`](notebooks/09_llm_recommendation_layer.ipynb) sends each evidence package to a Groq-hosted LLM, which writes a management-ready explanation. Safeguards:

- **A strict system prompt.** The supplied numbers are authoritative, nothing may be invented, scenarios must not be presented as causal, and no passenger-level data may appear.
- **JSON-only output** at a low temperature (0.2).
- **Output validation plus retries** with backoff.
- **A consistency check** against the deterministic recommendation, with a fallback to the engine's own text if the LLM fails or disagrees.

<img src="docs/screenshots/code/09_llm_guardrails.png" width="560" alt="LLM system prompt and Groq call">

---

## Repository structure

```
.
├── notebooks/                      # 01 → 09 analysis pipeline
├── outputs/
│   ├── forecast_plots/             # final 30-day seat-demand forecasts
│   ├── occupancy/                  # capacity audit, trip occupancy, plots
│   ├── revenue_cancellation/       # revenue summary + plots
│   ├── unified_prediction/         # combined predictions + plots
│   ├── prediction_layer/           # model results & scenario inputs
│   ├── ai_recommendation_engine/   # recommendations, evidence package, plots
│   └── *.xlsx / *.png              # audits, coverage, model comparison
├── analysis_ready/
│   └── Active_Seat_Demand_Analysis.xlsx
├── docs/
│   ├── prototype/                  # static GitHub Pages build of the app (demo mode)
│   └── screenshots/                # code, output and EDA screenshots used here
├── prototype/                      # Suhara Decision Intelligence web app
│   ├── backend/                    # FastAPI API, rules engine, privacy layer, tests
│   ├── frontend/                   # React + TypeScript + ECharts UI
│   ├── analysis_corrected/         # re-run of notebooks 03–08 with the seat-count fix
│   ├── scripts/                    # output sync and demo-data generation
│   └── docs/                       # architecture, API, model and privacy docs
├── requirements.txt
└── README.md
```

---

## How to run

1. **Install the dependencies**
   ```bash
   pip install -r requirements.txt
   ```
2. **Add the data.** Place `Bookings.xlsx` and `Cancellations.xlsx` in the project root. They are not included; see [Data privacy](#data-privacy).
3. **Set the project path.** The notebooks expect the project at `~/Desktop/Suhara Travels Analytics`. Either clone it there, or change `BASE_DIR` / `PROJECT_DIR` near the top of each notebook.
4. **Run notebooks `01` → `09` in order.** Each one reads the previous one's outputs.
5. **Optional, for the LLM layer:** set a Groq API key before running notebook 09. If it isn't set, the notebook asks for it.
   ```bash
   export GROQ_API_KEY="your-key-here"
   ```
   The model can be overridden with `GROQ_MODEL`.
6. **Run the prototype app.** See [Run the app locally](#run-the-app-locally).

---

## Data privacy

The raw exports contain passenger names, phone numbers, PNRs and transaction IDs. Therefore **none of the raw or row-level data is published**. That covers:

- the raw files
- `cleaned_data/`
- the row-level analysis files
- trip-level files that carry passenger columns

The `.gitignore` keeps these files out of the repository. Every output and chart here is aggregated by service, date or category, and notebook outputs that displayed passenger-level rows have been cleared.

---

## Limitations & future work

- **Seat-count correction.** The raw `Seat Numbers` field ends with a descriptor such as `2 seats`. The notebooks as submitted counted that number as one extra seat per booking, giving 55,091 seats (2.46 per booking) instead of **32,672 (1.46)**.
  - **Affected:** seat-based results (demand, capacity, occupancy, diagnoses). Booking, revenue and cancellation figures are unaffected.
  - **Corrected re-run:** [`prototype/analysis_corrected/`](prototype/analysis_corrected) re-runs notebooks 03–08 with the fix, and the app uses those corrected results.
  - **Corrected figures:** WMAPE 31.2% / 32.8% / 21.6% (same models selected) and 0 trips over capacity.
  - **Notebooks here:** they are kept as submitted, so their seat figures are the uncorrected ones.
- **Forecast coverage.** Only 3 of 6 services had enough continuous history (≥95% of dates) to forecast reliably. The outbound Chennai services need more data.
- **Forecast accuracy.** WMAPE is 22–33%. Daily seat demand on a single route is noisy, so adding holiday/festival calendars and fare as an input could improve it.
- **Scenario effects are assumptions.** The what-if uplifts in notebook 08 are business assumptions, not causal estimates. A/B testing promotions would allow them to be calibrated.
- **LLM layer.** The recorded run hit the Groq free tier's output-token-per-minute limit, so the deterministic fallback text was used for those service-dates. Use a higher tier or a smaller `max_completion_tokens` for full runs.
- **Next steps.**
  - Host the app with its backend (with authentication added) so the live link shows real data.
  - Schedule a daily re-forecast.
  - Add dynamic-pricing recommendations for *Capacity Pressure* dates.
