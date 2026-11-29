"""Post-hoc time-ordered holdout check of the cancellation-rate and revenue models (notebook 07 specification),
run on CORRECTED seat counts. Mirrors deployment: the test window's demand comes from the selected demand model
trained only on earlier dates; cancellation -> active seats -> revenue are then chained exactly as in notebook 07.
Author's supplementary validation for the white paper; not part of the nine supplied notebooks."""
import os, sys, warnings
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX
warnings.filterwarnings("ignore")
BASE = sys.argv[1] if len(sys.argv) > 1 else "fixed"
OUT = os.path.join(BASE, "outputs")
hist = pd.read_excel(f"{OUT}/unified_prediction/Suhara_Unified_Prediction_Layer.xlsx", sheet_name="Historical Daily Data")
best = pd.read_excel(f"{OUT}/Suhara_Best_Model_By_Service.xlsx")
hist["Journey Date"] = pd.to_datetime(hist["Journey Date"])
CUT = pd.Timestamp("2026-08-02"); END = pd.Timestamp("2026-08-31")
elig = list(best["Service"])
train = hist[hist["Journey Date"] < CUT].copy()
test_days = pd.date_range(CUT, END)

def demand_forecast(service, model_name):
    s = hist[(hist.Service == service) & (hist["Journey Date"] < CUT)].set_index("Journey Date")["Seats_Booked"].astype(float)
    full = pd.date_range(s.index.min(), CUT - pd.Timedelta(days=1))
    s = s.reindex(full).interpolate(method="time", limit_direction="both").clip(lower=0)
    if model_name == "Holt-Winters ETS":
        f = ExponentialSmoothing(s, trend="add", seasonal="add", seasonal_periods=7, initialization_method="estimated").fit(optimized=True).forecast(len(test_days))
    elif model_name == "SARIMA":
        f = SARIMAX(s, order=(1,1,1), seasonal_order=(1,1,1,7), enforce_stationarity=False, enforce_invertibility=False).fit(disp=False).forecast(steps=len(test_days))
    else:
        f = pd.Series(np.tile(s.values[-7:], 5)[:len(test_days)])
    return np.maximum(np.asarray(f, float), 0)

canc_feat = ["Service_Code","DayOfWeek","Month","DayOfMonth","IsWeekend","Seats_Booked"]
rev_feat = canc_feat + ["Cancelled_Seats","Cancellation_Rate","Historical_Active_Seats"]
ct = train[canc_feat + ["Cancellation_Rate"]].replace([np.inf,-np.inf],np.nan).dropna()
canc_m = RandomForestRegressor(n_estimators=300, max_depth=8, min_samples_leaf=3, random_state=42, n_jobs=-1).fit(ct[canc_feat], ct["Cancellation_Rate"])
rt = train[rev_feat + ["Historical_Revenue"]].replace([np.inf,-np.inf],np.nan).dropna()
rt = rt[rt["Historical_Revenue"] >= 0]
rev_m = RandomForestRegressor(n_estimators=300, max_depth=10, min_samples_leaf=3, random_state=42, n_jobs=-1).fit(rt[rev_feat], rt["Historical_Revenue"])
svc_code = hist.drop_duplicates("Service").set_index("Service")["Service_Code"].to_dict()
svc_canc_mean = train.groupby("Service")["Cancellation_Rate"].mean()
svc_rev_mean = train.groupby("Service")["Historical_Revenue"].mean()
svc_rps = train.groupby("Service")["Revenue_Per_Seat"].mean()

rows = []
for svc, mdl in zip(best["Service"], best["Model"]):
    d = demand_forecast(svc, mdl)
    f = pd.DataFrame({"Journey Date": test_days, "Service": svc, "Pred_Demand": d})
    f["Service_Code"] = svc_code[svc]; f["DayOfWeek"] = f["Journey Date"].dt.dayofweek; f["Month"] = f["Journey Date"].dt.month
    f["DayOfMonth"] = f["Journey Date"].dt.day; f["IsWeekend"] = (f["DayOfWeek"] >= 5).astype(int); f["Seats_Booked"] = f["Pred_Demand"]
    f["Pred_Cancel"] = np.clip(canc_m.predict(f[canc_feat]), 0, 100)
    f["Pred_Active"] = f["Pred_Demand"] * (1 - f["Pred_Cancel"]/100)
    f["Cancelled_Seats"] = f["Pred_Demand"] * f["Pred_Cancel"]/100; f["Cancellation_Rate"] = f["Pred_Cancel"]; f["Historical_Active_Seats"] = f["Pred_Active"]
    f["Pred_Revenue"] = np.clip(rev_m.predict(f[rev_feat]), 0, None)
    f["Base_Cancel"] = svc_canc_mean[svc]; f["Base_Rev_Mean"] = svc_rev_mean[svc]; f["Base_Rev_RPS"] = f["Pred_Active"] * svc_rps[svc]
    a = hist[(hist.Service == svc) & (hist["Journey Date"].between(CUT, END))][["Journey Date","Seats_Booked","Cancellation_Rate","Historical_Revenue","Cancelled_Seats","Historical_Active_Seats"]]
    a.columns = ["Journey Date","Act_Demand","Act_Cancel","Act_Revenue","Act_CancelledSeats","Act_Active"]
    rows.append(f.merge(a, on="Journey Date", how="inner"))
R = pd.concat(rows, ignore_index=True)
def wmape(a, p): return float(np.abs(a - p).sum() / np.abs(a).sum() * 100)
out = []
for svc, g in list(R.groupby("Service")) + [("All three services", R)]:
    tot_c_act = g.Act_CancelledSeats.sum() / g.Act_Demand.sum() * 100
    out.append({
        "Service": svc, "Observed_Test_Days": len(g),
        "Demand_WMAPE_%": wmape(g.Act_Demand, g.Pred_Demand),
        "Cancel_MAE_pp_RF": float(np.abs(g.Act_Cancel - g.Pred_Cancel).mean()),
        "Cancel_MAE_pp_Baseline(train mean)": float(np.abs(g.Act_Cancel - g.Base_Cancel).mean()),
        "Cancel_Rate_Actual_%": float(tot_c_act), "Cancel_Rate_Pred_Avg_%": float(g.Pred_Cancel.mean()),
        "Revenue_WMAPE_%_RF": wmape(g.Act_Revenue, g.Pred_Revenue),
        "Revenue_WMAPE_%_Baseline(train mean)": wmape(g.Act_Revenue, g.Base_Rev_Mean),
        "Revenue_WMAPE_%_Baseline(rev/seat x pred active)": wmape(g.Act_Revenue, g.Base_Rev_RPS),
        "Revenue_Actual_Total": float(g.Act_Revenue.sum()), "Revenue_Pred_Total": float(g.Pred_Revenue.sum()),
    })
res = pd.DataFrame(out).round(2)
res.to_csv(f"{OUT}/holdout_validation_summary.csv", index=False)
R.to_csv(f"{OUT}/holdout_validation_rows.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(res.T.to_string())
