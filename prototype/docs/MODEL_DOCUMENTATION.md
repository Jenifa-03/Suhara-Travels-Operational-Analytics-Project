# Model & rule documentation (sourced from the notebooks; nothing invented)
- **Demand (nb 04):** Seasonal Naive, Holt-Winters ETS, SARIMA validated on the last 30 observed days; lowest WMAPE wins per service; refit on full history; 30-day horizon. Only services with ≥95% date coverage are forecast (3 of 6).
- **Cancellation rate & revenue (nb 06–07):** Random Forest. Expected active seats = demand × (1 − cancellation rate). Occupancy = active seats ÷ estimated capacity.
- **Business state (nb 07):** <50% Under-utilization · 50–<75% Moderate · 75–<90% High · ≥90% Capacity Pressure.
- **Gap categories (nb 08):** demand/revenue ±10/20%, occupancy ±5/15 pp, cancellation ±2/5 pp.
- **Diagnosis (nb 08), first match wins:** Capacity Pressure → Cancellation Leakage → Demand Weakness → Revenue Weakness → Strong Performance → Under-utilization → Healthy / Monitor → Mixed Signals (see `rules.py`).
- **Scenarios (nb 08, assumptions):** Targeted Promotion +10% demand; Agent/Channel +8%; Cancellation Intervention −20% cancellations; Capacity/Service Planning and Maintain: no change. Revenue scales with active seats (proxy).
- **Priority (nb 08):** actionability ≥75 High, ≥50 Medium, ≥25 Low, else Monitor. **Confidence band:** ≥80 High, ≥60 Medium, else Low.
- **Actionability & confidence scores** are consumed from notebook 08 output, not recomputed.
