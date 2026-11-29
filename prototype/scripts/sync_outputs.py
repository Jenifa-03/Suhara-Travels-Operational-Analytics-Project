"""Copy ONLY aggregated, allow-listed analytics outputs from the notebook output folder
into data/outputs. Raw bookings/cancellations are never read or copied."""
import json, sys
from datetime import datetime
from pathlib import Path
import pandas as pd

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Desktop/Suhara Travels Analytics/outputs"
DST = Path(__file__).resolve().parents[1] / "data" / "outputs"
DST.mkdir(parents=True, exist_ok=True)

REC_COLS = ['Forecast_Date','Service','Forecasted_Demand_Seats','Historical_Avg_Demand','Demand_Gap_Percent',
 'Estimated_Capacity','Expected_Active_Seats','Expected_Occupancy_Percentage','Historical_Avg_Occupancy',
 'Occupancy_Gap_Points','Predicted_Cancellation_Rate','Historical_Avg_Cancellation','Cancellation_Gap_Points',
 'Predicted_Revenue','Historical_Avg_Revenue','Revenue_Gap_Percent','Business_Diagnosis','Root_Cause',
 'Actionability_Percent','Final_Priority','Recommended_Action','Scenario_Demand','Scenario_Active_Seats',
 'Scenario_Occupancy','Scenario_Cancellation','Scenario_Revenue','Final_Confidence_Percent',
 'Final_Confidence_Band','DO','DONT','AI_Recommendation']
HIST_COLS = ['Journey Date','Service','Seats_Booked','Cancelled_Seats','Cancellation_Rate','Historical_Revenue',
 'Historical_Active_Seats','Estimated_Capacity','Historical_Occupancy']

ai = pd.ExcelFile(SRC/"ai_recommendation_engine/Suhara_AI_Recommendation_Engine.xlsx")
ai.parse("AI Recommendations")[REC_COLS].to_csv(DST/"recommendations.csv", index=False)
ai.parse("Historical Benchmarks").to_csv(DST/"benchmarks.csv", index=False)
un = pd.ExcelFile(SRC/"unified_prediction/Suhara_Unified_Prediction_Layer.xlsx")
un.parse("Future Predictions").to_csv(DST/"predictions.csv", index=False)
un.parse("Capacity").to_csv(DST/"capacity.csv", index=False)
h = un.parse("Historical Daily Data")[HIST_COLS]
h = h[pd.to_datetime(h["Journey Date"]) <= "2026-08-31"]
h.to_csv(DST/"daily_history.csv", index=False)
mc = pd.ExcelFile(SRC/"Suhara_Forecasting_Model_Comparison.xlsx")
mc.parse("Model Comparison").to_csv(DST/"model_comparison.csv", index=False)
mc.parse("Best Model").to_csv(DST/"best_model.csv", index=False)
mc.parse("Service Coverage").to_csv(DST/"coverage.csv", index=False)
rv = pd.read_csv(SRC/"revenue_cancellation/Suhara_Service_Revenue_Summary.csv")
rv[["Service","Bookings","Gross_Fare","Final_Net_Revenue","Cancellation_Revenue","Cancellation_Rate_Revenue",
    "Revenue_per_Booking","Cancelled_Bookings_Cancellation"]].to_csv(DST/"revenue_summary.csv", index=False)

# Audit findings transcribed from notebook 01/02 printed outputs (aggregate counts only).
dq = {
 "source": "Notebooks 01_data_audit and 02_standardize_data (printed outputs)",
 "bookings": {"rows": 22419, "columns": 28, "duplicate_rows": 0, "unique_business_key": True,
   "business_key": "Number", "missing_transaction_id_pct": 100.0, "missing_coach_no": 40,
   "raw_journey_dates_as_excel_serial": 15421, "outside_project_period_after_cleaning": 1771},
 "cancellations": {"rows": 1305, "columns": 33, "duplicate_rows": 0, "unique_business_key": True,
   "business_key": "Number", "missing_transaction_id_pct": 100.0, "missing_coach_no": 16,
   "raw_journey_dates_as_excel_serial": 849, "outside_project_period_after_cleaning": 85},
 "linkage": {"cancellations_found_in_bookings": 1273, "cancellations_not_found": 32, "linkage_rate_pct": 97.55},
 "project_period": {"start": "2025-09-01", "end": "2026-08-31"},
 "service_name_standardisation": ["'Dindigul* to Chennai' -> 'Dindigul to Chennai'", "'Chennai to Dindigul*' -> 'Chennai to Dindigul'"],
 "status_values": {"bookings": "Booked", "cancellations": "Cancel"},
 "seat_count": {
   "finding": "The raw Seat Numbers field ends with a descriptor such as '5 seats'. The as-submitted notebooks counted that descriptor as an extra seat for every booking.",
   "as_submitted_seat_tokens": 55091, "as_submitted_avg_per_booking": 2.46,
   "corrected_seats": 32672, "corrected_avg_per_booking": 1.46,
   "check": "sum of seat labels = sum of declared N = 32,672 across 22,419 bookings",
   "treatment": "All analytics in this application use the corrected seat count (descriptor removed) via a re-run of notebooks 03-08 in a separate folder; the original notebooks are unchanged."},
}
(DST/"data_quality.json").write_text(json.dumps(dq, indent=2))
(DST/"meta.json").write_text(json.dumps({"synced_at": datetime.now().isoformat(timespec="seconds"),
    "source": "notebooks 04-08 outputs"}, indent=2))
print("synced ->", DST)
