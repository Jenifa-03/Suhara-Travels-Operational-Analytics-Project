"""Generate SYNTHETIC demo data with the same schema as data/outputs. Fictional routes, random values.
Diagnosis uses the real rule functions; actionability/confidence are simple synthetic stand-ins."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.analytics import rules

OUT = Path(__file__).resolve().parents[1] / "data" / "sample"; OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(7)
SERV = {"Demo Alpha to Demo Beta": 30, "Demo Beta to Demo Alpha": 26, "Demo Gamma to Demo Alpha": 34}
ACTION = {"Capacity Pressure": "Capacity / Service Planning", "Demand Weakness": "Targeted Promotion",
          "Revenue Weakness": "Targeted Promotion", "Cancellation Leakage": "Cancellation Intervention"}
dates = pd.date_range("2026-09-01", periods=30)
hist_dates = pd.date_range("2026-03-01", "2026-08-31")
bench, rows, hist, caps, pred = [], [], [], [], []
for s, cap in SERV.items():
    base = cap * rng.uniform(0.7, 1.0)
    h = np.clip(base + rng.normal(0, 4, len(hist_dates)) + 3*np.sin(np.arange(len(hist_dates))/7*2*np.pi/1), 3, cap*1.4)
    canc = np.clip(rng.normal(5.5, 1.5, len(hist_dates)), 1, 12); rps = rng.uniform(430, 520)
    for d, v, c in zip(hist_dates, h, canc):
        act = v*(1-c/100)
        hist.append([d.date(), s, round(v,1), round(v*c/100,1), round(c,2), round(act*rps,0), round(act,1), cap, round(min(act/cap*100,100),1)])
    ha, hc = h.mean(), canc.mean(); ho = np.mean([min(v*(1-c/100)/cap*100,100) for v,c in zip(h,canc)])
    hr = ha*(1-hc/100)*rps
    bench.append([s, ha, np.median(h), hc, ho, ho, hr, hr, ha*(1-hc/100), rps, h.std(), 0])
    caps.append([s, cap, len(hist_dates), int(h.max())])
    tilt = rng.uniform(-0.3, 0.25)
    for i, d in enumerate(dates):
        dem = max(ha*(1+tilt+0.08*np.sin(i/7*2*np.pi)+rng.normal(0,.05)), 1)
        cr = max(hc + rng.normal(0.5, 2), 0.5); act = dem*(1-cr/100); occ = min(act/cap*100, 100)
        rev = act*rps*rng.uniform(.9, 1.05)
        dg, rg = (dem-ha)/ha*100, (rev-hr)/hr*100; og, cg = occ-ho, cr-hc
        dx = rules.diagnose(dg, rg, og, cg, occ)
        a = float(np.clip(35 + abs(dg)*1.6 + abs(og)*.8 + rng.normal(0,5), 5, 98)); conf = float(rng.uniform(62, 92))
        action = ACTION.get(dx, "Maintain Current Strategy")
        sc = rules.simulate_action(dem, cap, cr, rev, act, occ, *[rules.SCENARIOS[action][k] for k in ("demand_lift","cancellation_reduction")])
        rows.append([d.date(), s, dem, ha, dg, cap, act, occ, ho, og, cr, hc, cg, rev, hr, rg, dx,
            f"Synthetic demo record: {dx} derived from synthetic gaps.", a, rules.priority_from_actionability(a), action,
            sc["demand"], sc["active_seats"], sc["occupancy"], sc["cancellation_rate"], sc["revenue"], conf, rules.confidence_band(conf),
            "Review the synthetic evidence before acting.", "Do not treat synthetic values as real.",
            f"[SYNTHETIC] {s} on {d.date()}: {dx}; suggested action {action}."])
        pred.append([d.date(), s, "Synthetic", dem, cr, act, cap, occ, rev, rules.business_state(occ), "", ""])
cols = ['Forecast_Date','Service','Forecasted_Demand_Seats','Historical_Avg_Demand','Demand_Gap_Percent','Estimated_Capacity','Expected_Active_Seats','Expected_Occupancy_Percentage','Historical_Avg_Occupancy','Occupancy_Gap_Points','Predicted_Cancellation_Rate','Historical_Avg_Cancellation','Cancellation_Gap_Points','Predicted_Revenue','Historical_Avg_Revenue','Revenue_Gap_Percent','Business_Diagnosis','Root_Cause','Actionability_Percent','Final_Priority','Recommended_Action','Scenario_Demand','Scenario_Active_Seats','Scenario_Occupancy','Scenario_Cancellation','Scenario_Revenue','Final_Confidence_Percent','Final_Confidence_Band','DO','DONT','AI_Recommendation']
pd.DataFrame(rows, columns=cols).round(2).to_csv(OUT/"recommendations.csv", index=False)
pd.DataFrame(bench, columns=['Service','Historical_Avg_Demand','Historical_Median_Demand','Historical_Avg_Cancellation','Historical_Avg_Occupancy','Historical_Median_Occupancy','Historical_Avg_Revenue','Historical_Median_Revenue','Historical_Avg_Active_Seats','Historical_Avg_Revenue_Per_Seat','Historical_Demand_Std','Historical_Revenue_Std']).round(2).to_csv(OUT/"benchmarks.csv", index=False)
pd.DataFrame(pred, columns=['Forecast_Date','Service','Selected_Model','Forecasted_Demand_Seats','Predicted_Cancellation_Rate','Expected_Active_Seats','Estimated_Capacity','Expected_Occupancy_Percentage','Predicted_Revenue','Business_State','Priority_Band','Initial_Action_Signal']).round(2).to_csv(OUT/"predictions.csv", index=False)
pd.DataFrame(caps, columns=['Service','Estimated_Capacity','Capacity_Observations','Observed_Max_Seats']).to_csv(OUT/"capacity.csv", index=False)
pd.DataFrame(hist, columns=['Journey Date','Service','Seats_Booked','Cancelled_Seats','Cancellation_Rate','Historical_Revenue','Historical_Active_Seats','Estimated_Capacity','Historical_Occupancy']).to_csv(OUT/"daily_history.csv", index=False)
mc = [[s, m, w*0.3, w*0.4, w, 30] for s in SERV for m, w in zip(["Seasonal Naive","Holt-Winters ETS","SARIMA"], rng.uniform(20, 38, 3))]
mcd = pd.DataFrame(mc, columns=['Service','Model','MAE','RMSE','WMAPE_Percent','Validation_Observed_Days']).round(2)
mcd.to_csv(OUT/"model_comparison.csv", index=False); mcd.loc[mcd.groupby("Service").WMAPE_Percent.idxmin()].to_csv(OUT/"best_model.csv", index=False)
cov = [[s, 180, 184, 97.8, "2026-03-01", "2026-08-31", True] for s in SERV] + [["Demo Delta to Demo Alpha", 90, 184, 48.9, "2026-03-01", "2026-08-31", False]]
pd.DataFrame(cov, columns=['Service','Observed_Dates','Expected_Dates','Coverage_Percent','Min_Date','Max_Date','Forecast_Eligible']).to_csv(OUT/"coverage.csv", index=False)
pd.DataFrame([[s, 1000, 900000, 800000, 5000, 5.5, 800, 55] for s in list(SERV)+["Demo Delta to Demo Alpha"]], columns=["Service","Bookings","Gross_Fare","Final_Net_Revenue","Cancellation_Revenue","Cancellation_Rate_Revenue","Revenue_per_Booking","Cancelled_Bookings_Cancellation"]).to_csv(OUT/"revenue_summary.csv", index=False)
(OUT/"data_quality.json").write_text(json.dumps({"source":"SYNTHETIC demo","bookings":{"rows":0,"columns":0,"duplicate_rows":0,"unique_business_key":True,"business_key":"n/a","missing_transaction_id_pct":0,"missing_coach_no":0,"raw_journey_dates_as_excel_serial":0,"outside_project_period_after_cleaning":0},"cancellations":{"rows":0,"columns":0,"duplicate_rows":0,"unique_business_key":True,"business_key":"n/a","missing_transaction_id_pct":0,"missing_coach_no":0,"raw_journey_dates_as_excel_serial":0,"outside_project_period_after_cleaning":0},"linkage":{"cancellations_found_in_bookings":0,"cancellations_not_found":0,"linkage_rate_pct":0},"project_period":{"start":"2026-03-01","end":"2026-08-31"},"service_name_standardisation":[],"status_values":{}},indent=2))
(OUT/"meta.json").write_text(json.dumps({"synced_at":"synthetic","source":"SYNTHETIC generator"}))
print("demo data ->", OUT)
