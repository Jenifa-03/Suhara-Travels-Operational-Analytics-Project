# Analytics Capstone Project – Group 3

Bus service analytics for Suhara routes (Chennai ↔ Dindigul, Palani and Vadipatti): data auditing, cleaning, exploratory analysis, seat-demand forecasting, occupancy and revenue/cancellation analysis, a unified prediction layer, and AI/LLM-based business recommendations.

## Notebooks

Run them in order from the `notebooks/` folder:

| # | Notebook | Purpose |
|---|----------|---------|
| 01 | `01_data_audit.ipynb` | Audit raw bookings and cancellations data |
| 02 | `02_standardize_data.ipynb` | Clean and standardise the data |
| 03 | `03_eda.ipynb` | Exploratory data analysis |
| 04 | `04_demand_forecasting.ipynb` | Seat-demand forecasting per service |
| 05 | `05_occupancy_analysis.ipynb` | Historical trip occupancy |
| 06 | `06_revenue_cancellation.ipynb` | Revenue and cancellation analysis |
| 07 | `07_unified_prediction_layer.ipynb` | Combined occupancy, revenue and cancellation predictions |
| 08 | `08_ai_recommendation_engine.ipynb` | Rule-based recommendation engine |
| 09 | `09_llm_recommendation_layer.ipynb` | LLM-generated recommendations (Groq) |

## Outputs

`outputs/` holds the charts, forecasts and summary tables the notebooks produce.

## Data

The raw booking and cancellation exports, and the row-level files derived from them, are **not included** because they contain passenger personal details. To re-run the notebooks, place `Bookings.xlsx` and `Cancellations.xlsx` in the project root.

## LLM layer setup

Notebook 09 reads the Groq API key from the `GROQ_API_KEY` environment variable, or asks for it when run:

```bash
export GROQ_API_KEY="your-key-here"
```
