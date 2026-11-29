import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as _plt
_n=[0]
def _show(*a,**k):
    _n[0]+=1
    _plt.savefig(r"" + os.environ["SUHARA_BASE"] + "/figs03/fig_%02d.png"%_n[0],dpi=150,bbox_inches="tight")
    _plt.close("all")
_plt.show=_show
from IPython.display import display
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path

# ============================================================
# PATH
# ============================================================

base_path = Path(os.environ["SUHARA_BASE"])
analysis_path = base_path / "analysis_ready"

bookings_file = analysis_path / "Bookings_Analysis_Ready.xlsx"
cancellations_file = analysis_path / "Cancellations_Analysis_Ready.xlsx"

# ============================================================
# LOAD DATA
# ============================================================

bookings = pd.read_excel(bookings_file)
bookings['seat_numbers'] = bookings['seat_numbers'].astype(str).str.replace(r'\s*,?\s*\d+\s*seats?\s*$','',regex=True)
cancellations = pd.read_excel(cancellations_file)

print("=" * 70)
print("EDA DATA LOADED")
print("=" * 70)

print(f"Bookings      : {bookings.shape}")
print(f"Cancellations : {cancellations.shape}")

print("\nBookings columns:")
print(bookings.columns.tolist())

print("\nCancellation columns:")
print(cancellations.columns.tolist())
# ============================================================
# CELL 2 — OVERALL BUSINESS KPIs
# ============================================================

total_bookings = len(bookings)
total_cancellations = len(cancellations)

cancellation_rate = (
    total_cancellations / total_bookings
) * 100

total_booking_revenue = bookings["final_net_amount"].sum()
total_cancellation_revenue = cancellations["cancellation_revenue"].sum()

average_booking_value = bookings["final_net_amount"].mean()
average_fare = bookings["fare"].mean()

print("=" * 70)
print("OVERALL BUSINESS KPIs")
print("=" * 70)

print(f"Total Bookings              : {total_bookings:,}")
print(f"Total Cancellations         : {total_cancellations:,}")
print(f"Cancellation Rate           : {cancellation_rate:.2f}%")

print(f"\nTotal Booking Revenue       : ₹{total_booking_revenue:,.2f}")
print(f"Cancellation Revenue        : ₹{total_cancellation_revenue:,.2f}")

print(f"\nAverage Booking Value       : ₹{average_booking_value:,.2f}")
print(f"Average Fare                : ₹{average_fare:,.2f}")

print("\nJourney Date Range:")
print(
    f"{bookings['journey_date'].min().strftime('%d-%m-%Y')}"
    f" to "
    f"{bookings['journey_date'].max().strftime('%d-%m-%Y')}"
)
# ============================================================
# CELL 3 — DETAILED SERVICE-WISE PERFORMANCE
# ============================================================

# -----------------------------
# 1. SERVICE-WISE SUMMARY
# -----------------------------

service_analysis = (
    bookings
    .groupby("service")
    .agg(
        bookings=("booking_id", "count"),
        revenue=("final_net_amount", "sum"),
        average_booking_value=("final_net_amount", "mean"),
        average_fare=("fare", "mean")
    )
    .reset_index()
)

# Cancellation counts
cancellation_by_service = (
    cancellations
    .groupby("service")
    .agg(
        cancellations=("cancellation_id", "count")
    )
    .reset_index()
)

# Merge cancellations
service_analysis = service_analysis.merge(
    cancellation_by_service,
    on="service",
    how="left"
)

service_analysis["cancellations"] = (
    service_analysis["cancellations"]
    .fillna(0)
)

# Cancellation rate
service_analysis["cancellation_rate"] = (
    service_analysis["cancellations"]
    / service_analysis["bookings"]
) * 100

# Revenue share
service_analysis["revenue_share"] = (
    service_analysis["revenue"]
    / service_analysis["revenue"].sum()
) * 100

# Sort
service_analysis = service_analysis.sort_values(
    "bookings",
    ascending=False
).reset_index(drop=True)


# ============================================================
# 2. DISPLAY SUMMARY TABLE
# ============================================================

print("=" * 80)
print("SERVICE-WISE PERFORMANCE")
print("=" * 80)

display(
    service_analysis.style
    .format({
        "bookings": "{:,.0f}",
        "cancellations": "{:,.0f}",
        "revenue": "₹{:,.2f}",
        "average_booking_value": "₹{:,.2f}",
        "average_fare": "₹{:,.2f}",
        "cancellation_rate": "{:.2f}%",
        "revenue_share": "{:.2f}%"
    })
)


# ============================================================
# 3. VISUALIZATION — BOOKINGS BY SERVICE
# ============================================================

plt.figure(figsize=(12, 6))

bars = plt.bar(
    service_analysis["service"],
    service_analysis["bookings"]
)

plt.title(
    "Total Bookings by Service",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Service")
plt.ylabel("Number of Bookings")

plt.xticks(
    rotation=30,
    ha="right"
)

# Add values on bars
for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{int(height):,}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 4. VISUALIZATION — REVENUE BY SERVICE
# ============================================================

revenue_sorted = service_analysis.sort_values(
    "revenue",
    ascending=False
)

plt.figure(figsize=(12, 6))

bars = plt.bar(
    revenue_sorted["service"],
    revenue_sorted["revenue"]
)

plt.title(
    "Revenue by Service",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Service")
plt.ylabel("Revenue (₹)")

plt.xticks(
    rotation=30,
    ha="right"
)

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"₹{height/1_000_000:.2f}M",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 5. VISUALIZATION — CANCELLATION RATE
# ============================================================

cancellation_sorted = service_analysis.sort_values(
    "cancellation_rate",
    ascending=False
)

plt.figure(figsize=(12, 6))

bars = plt.bar(
    cancellation_sorted["service"],
    cancellation_sorted["cancellation_rate"]
)

plt.title(
    "Cancellation Rate by Service",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Service")
plt.ylabel("Cancellation Rate (%)")

plt.xticks(
    rotation=30,
    ha="right"
)

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{height:.2f}%",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 6. VISUALIZATION — AVERAGE FARE
# ============================================================

fare_sorted = service_analysis.sort_values(
    "average_fare",
    ascending=False
)

plt.figure(figsize=(12, 6))

bars = plt.bar(
    fare_sorted["service"],
    fare_sorted["average_fare"]
)

plt.title(
    "Average Fare by Service",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Service")
plt.ylabel("Average Fare (₹)")

plt.xticks(
    rotation=30,
    ha="right"
)

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"₹{height:,.0f}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 7. VISUALIZATION — REVENUE SHARE
# ============================================================

plt.figure(figsize=(8, 8))

plt.pie(
    service_analysis["revenue"],
    labels=service_analysis["service"],
    autopct="%1.1f%%",
    startangle=90
)

plt.title(
    "Revenue Contribution by Service",
    fontsize=16,
    fontweight="bold"
)

plt.tight_layout()
plt.show()


# ============================================================
# 8. KEY SERVICE METRICS
# ============================================================

highest_booking_service = service_analysis.loc[
    service_analysis["bookings"].idxmax(),
    "service"
]

highest_revenue_service = service_analysis.loc[
    service_analysis["revenue"].idxmax(),
    "service"
]

highest_cancellation_service = service_analysis.loc[
    service_analysis["cancellation_rate"].idxmax(),
    "service"
]

highest_fare_service = service_analysis.loc[
    service_analysis["average_fare"].idxmax(),
    "service"
]


print("\n" + "=" * 80)
print("KEY SERVICE FINDINGS")
print("=" * 80)

print(
    f"Highest booking volume       : "
    f"{highest_booking_service}"
)

print(
    f"Highest revenue contribution : "
    f"{highest_revenue_service}"
)

print(
    f"Highest cancellation rate    : "
    f"{highest_cancellation_service}"
)

print(
    f"Highest average fare        : "
    f"{highest_fare_service}"
)

# ============================================================
# CELL 4 — MONTHLY DEMAND, REVENUE & CANCELLATION ANALYSIS
# ============================================================

# ------------------------------------------------------------
# 1. CREATE MONTH PERIOD
# ------------------------------------------------------------

bookings["journey_month_period"] = (
    bookings["journey_date"].dt.to_period("M")
)

cancellations["journey_month_period"] = (
    cancellations["journey_date"].dt.to_period("M")
)


# ------------------------------------------------------------
# 2. MONTHLY BOOKING ANALYSIS
# ------------------------------------------------------------

monthly_bookings = (
    bookings
    .groupby("journey_month_period")
    .agg(
        bookings=("booking_id", "count"),
        revenue=("final_net_amount", "sum"),
        average_fare=("fare", "mean"),
        average_booking_value=("final_net_amount", "mean")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 3. MONTHLY CANCELLATION ANALYSIS
# ------------------------------------------------------------

monthly_cancellations = (
    cancellations
    .groupby("journey_month_period")
    .agg(
        cancellations=("cancellation_id", "count")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 4. COMBINE BOOKING + CANCELLATION DATA
# ------------------------------------------------------------

monthly_analysis = monthly_bookings.merge(
    monthly_cancellations,
    on="journey_month_period",
    how="left"
)

monthly_analysis["cancellations"] = (
    monthly_analysis["cancellations"]
    .fillna(0)
)

monthly_analysis["cancellation_rate"] = (
    monthly_analysis["cancellations"]
    / monthly_analysis["bookings"]
) * 100


# ------------------------------------------------------------
# 5. MONTH-OVER-MONTH BOOKING GROWTH
# ------------------------------------------------------------

monthly_analysis["booking_growth_pct"] = (
    monthly_analysis["bookings"]
    .pct_change()
    * 100
)


# ------------------------------------------------------------
# 6. YEAR + MONTH LABEL
# ------------------------------------------------------------

monthly_analysis["month_label"] = (
    monthly_analysis["journey_month_period"]
    .astype(str)
)


# ------------------------------------------------------------
# 7. DISPLAY MONTHLY TABLE
# ------------------------------------------------------------

print("=" * 100)
print("MONTHLY BUSINESS PERFORMANCE")
print("=" * 100)

display(
    monthly_analysis[
        [
            "month_label",
            "bookings",
            "cancellations",
            "cancellation_rate",
            "revenue",
            "average_fare",
            "average_booking_value",
            "booking_growth_pct"
        ]
    ]
    .style
    .format({
        "bookings": "{:,.0f}",
        "cancellations": "{:,.0f}",
        "cancellation_rate": "{:.2f}%",
        "revenue": "₹{:,.2f}",
        "average_fare": "₹{:,.2f}",
        "average_booking_value": "₹{:,.2f}",
        "booking_growth_pct": "{:.2f}%"
    })
)


# ============================================================
# VISUALIZATION 1 — MONTHLY BOOKINGS
# ============================================================

plt.figure(figsize=(14, 6))

plt.plot(
    monthly_analysis["month_label"],
    monthly_analysis["bookings"],
    marker="o"
)

plt.title(
    "Monthly Booking Demand",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Journey Month")
plt.ylabel("Number of Bookings")

plt.xticks(
    rotation=45,
    ha="right"
)

plt.grid(
    axis="y",
    alpha=0.3
)

plt.tight_layout()
plt.show()


# ============================================================
# VISUALIZATION 2 — MONTHLY REVENUE
# ============================================================

plt.figure(figsize=(14, 6))

plt.plot(
    monthly_analysis["month_label"],
    monthly_analysis["revenue"],
    marker="o"
)

plt.title(
    "Monthly Revenue",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Journey Month")
plt.ylabel("Revenue (₹)")

plt.xticks(
    rotation=45,
    ha="right"
)

plt.grid(
    axis="y",
    alpha=0.3
)

plt.tight_layout()
plt.show()


# ============================================================
# VISUALIZATION 3 — MONTHLY CANCELLATIONS
# ============================================================

plt.figure(figsize=(14, 6))

plt.plot(
    monthly_analysis["month_label"],
    monthly_analysis["cancellations"],
    marker="o"
)

plt.title(
    "Monthly Cancellation Volume",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Journey Month")
plt.ylabel("Number of Cancellations")

plt.xticks(
    rotation=45,
    ha="right"
)

plt.grid(
    axis="y",
    alpha=0.3
)

plt.tight_layout()
plt.show()


# ============================================================
# VISUALIZATION 4 — MONTHLY CANCELLATION RATE
# ============================================================

plt.figure(figsize=(14, 6))

plt.plot(
    monthly_analysis["month_label"],
    monthly_analysis["cancellation_rate"],
    marker="o"
)

plt.title(
    "Monthly Cancellation Rate",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Journey Month")
plt.ylabel("Cancellation Rate (%)")

plt.xticks(
    rotation=45,
    ha="right"
)

plt.grid(
    axis="y",
    alpha=0.3
)

plt.tight_layout()
plt.show()


# ============================================================
# VISUALIZATION 5 — MONTHLY AVERAGE FARE
# ============================================================

plt.figure(figsize=(14, 6))

plt.plot(
    monthly_analysis["month_label"],
    monthly_analysis["average_fare"],
    marker="o"
)

plt.title(
    "Monthly Average Fare",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Journey Month")
plt.ylabel("Average Fare (₹)")

plt.xticks(
    rotation=45,
    ha="right"
)

plt.grid(
    axis="y",
    alpha=0.3
)

plt.tight_layout()
plt.show()


# ============================================================
# 8. IDENTIFY KEY MONTHS
# ============================================================

highest_demand_month = monthly_analysis.loc[
    monthly_analysis["bookings"].idxmax()
]

highest_revenue_month = monthly_analysis.loc[
    monthly_analysis["revenue"].idxmax()
]

highest_cancellation_month = monthly_analysis.loc[
    monthly_analysis["cancellation_rate"].idxmax()
]


print("\n" + "=" * 80)
print("KEY MONTHLY FINDINGS")
print("=" * 80)

print(
    f"Highest booking demand month : "
    f"{highest_demand_month['month_label']} "
    f"({highest_demand_month['bookings']:,.0f} bookings)"
)

print(
    f"Highest revenue month        : "
    f"{highest_revenue_month['month_label']} "
    f"(₹{highest_revenue_month['revenue']:,.2f})"
)

print(
    f"Highest cancellation-rate month : "
    f"{highest_cancellation_month['month_label']} "
    f"({highest_cancellation_month['cancellation_rate']:.2f}%)"
)
# ============================================================
# CELL 5 — DAY-OF-WEEK DEMAND ANALYSIS
# ============================================================

# ------------------------------------------------------------
# 1. CREATE DAY-OF-WEEK ORDER
# ------------------------------------------------------------

day_order = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]


# ------------------------------------------------------------
# 2. BOOKING DAY ANALYSIS
# ------------------------------------------------------------

weekday_bookings = (
    bookings
    .groupby("journey_day_name")
    .agg(
        bookings=("booking_id", "count"),
        revenue=("final_net_amount", "sum"),
        average_fare=("fare", "mean"),
        average_booking_value=("final_net_amount", "mean")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 3. CANCELLATION DAY ANALYSIS
# ------------------------------------------------------------

weekday_cancellations = (
    cancellations
    .groupby("journey_day_name")
    .agg(
        cancellations=("cancellation_id", "count")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 4. COMBINE
# ------------------------------------------------------------

weekday_analysis = weekday_bookings.merge(
    weekday_cancellations,
    on="journey_day_name",
    how="left"
)

weekday_analysis["cancellations"] = (
    weekday_analysis["cancellations"]
    .fillna(0)
)

weekday_analysis["cancellation_rate"] = (
    weekday_analysis["cancellations"]
    / weekday_analysis["bookings"]
) * 100


# ------------------------------------------------------------
# 5. ORDER DAYS CORRECTLY
# ------------------------------------------------------------

weekday_analysis["journey_day_name"] = pd.Categorical(
    weekday_analysis["journey_day_name"],
    categories=day_order,
    ordered=True
)

weekday_analysis = (
    weekday_analysis
    .sort_values("journey_day_name")
    .reset_index(drop=True)
)


# ============================================================
# 6. DISPLAY TABLE
# ============================================================

print("=" * 100)
print("DAY-OF-WEEK PERFORMANCE")
print("=" * 100)

display(
    weekday_analysis.style
    .format({
        "bookings": "{:,.0f}",
        "cancellations": "{:,.0f}",
        "revenue": "₹{:,.2f}",
        "average_fare": "₹{:,.2f}",
        "average_booking_value": "₹{:,.2f}",
        "cancellation_rate": "{:.2f}%"
    })
)


# ============================================================
# 7. VISUALIZATION — BOOKINGS BY DAY
# ============================================================

plt.figure(figsize=(11, 6))

bars = plt.bar(
    weekday_analysis["journey_day_name"],
    weekday_analysis["bookings"]
)

plt.title(
    "Booking Demand by Day of Week",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Day of Week")
plt.ylabel("Number of Bookings")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{int(height):,}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 8. VISUALIZATION — REVENUE BY DAY
# ============================================================

plt.figure(figsize=(11, 6))

bars = plt.bar(
    weekday_analysis["journey_day_name"],
    weekday_analysis["revenue"]
)

plt.title(
    "Revenue by Day of Week",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Day of Week")
plt.ylabel("Revenue (₹)")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"₹{height/1_000_000:.2f}M",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 9. VISUALIZATION — CANCELLATION RATE
# ============================================================

plt.figure(figsize=(11, 6))

bars = plt.bar(
    weekday_analysis["journey_day_name"],
    weekday_analysis["cancellation_rate"]
)

plt.title(
    "Cancellation Rate by Day of Week",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Day of Week")
plt.ylabel("Cancellation Rate (%)")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{height:.2f}%",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 10. VISUALIZATION — AVERAGE FARE
# ============================================================

plt.figure(figsize=(11, 6))

bars = plt.bar(
    weekday_analysis["journey_day_name"],
    weekday_analysis["average_fare"]
)

plt.title(
    "Average Fare by Day of Week",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Day of Week")
plt.ylabel("Average Fare (₹)")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"₹{height:,.0f}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 11. WEEKDAY VS WEEKEND
# ============================================================

bookings["day_type"] = np.where(
    bookings["is_weekend"],
    "Weekend",
    "Weekday"
)

cancellations["day_type"] = np.where(
    cancellations["is_weekend"],
    "Weekend",
    "Weekday"
)

day_type_bookings = (
    bookings
    .groupby("day_type")
    .agg(
        bookings=("booking_id", "count"),
        revenue=("final_net_amount", "sum"),
        average_fare=("fare", "mean")
    )
    .reset_index()
)

day_type_cancellations = (
    cancellations
    .groupby("day_type")
    .agg(
        cancellations=("cancellation_id", "count")
    )
    .reset_index()
)

day_type_analysis = day_type_bookings.merge(
    day_type_cancellations,
    on="day_type",
    how="left"
)

day_type_analysis["cancellation_rate"] = (
    day_type_analysis["cancellations"]
    / day_type_analysis["bookings"]
) * 100


# ============================================================
# 12. DISPLAY WEEKDAY VS WEEKEND
# ============================================================

print("\n" + "=" * 100)
print("WEEKDAY VS WEEKEND")
print("=" * 100)

display(
    day_type_analysis.style
    .format({
        "bookings": "{:,.0f}",
        "cancellations": "{:,.0f}",
        "revenue": "₹{:,.2f}",
        "average_fare": "₹{:,.2f}",
        "cancellation_rate": "{:.2f}%"
    })
)


# ============================================================
# 13. WEEKDAY VS WEEKEND VISUALIZATION
# ============================================================

plt.figure(figsize=(8, 6))

bars = plt.bar(
    day_type_analysis["day_type"],
    day_type_analysis["bookings"]
)

plt.title(
    "Weekday vs Weekend Booking Demand",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Day Type")
plt.ylabel("Number of Bookings")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{int(height):,}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 14. KEY FINDINGS
# ============================================================

highest_booking_day = weekday_analysis.loc[
    weekday_analysis["bookings"].idxmax()
]

highest_revenue_day = weekday_analysis.loc[
    weekday_analysis["revenue"].idxmax()
]

highest_cancellation_day = weekday_analysis.loc[
    weekday_analysis["cancellation_rate"].idxmax()
]

highest_fare_day = weekday_analysis.loc[
    weekday_analysis["average_fare"].idxmax()
]


print("\n" + "=" * 80)
print("KEY DAY-OF-WEEK FINDINGS")
print("=" * 80)

print(
    f"Highest booking volume day : "
    f"{highest_booking_day['journey_day_name']} "
    f"({highest_booking_day['bookings']:,.0f})"
)

print(
    f"Highest revenue day        : "
    f"{highest_revenue_day['journey_day_name']} "
    f"(₹{highest_revenue_day['revenue']:,.2f})"
)

print(
    f"Highest cancellation rate  : "
    f"{highest_cancellation_day['journey_day_name']} "
    f"({highest_cancellation_day['cancellation_rate']:.2f}%)"
)

print(
    f"Highest average fare       : "
    f"{highest_fare_day['journey_day_name']} "
    f"(₹{highest_fare_day['average_fare']:,.2f})"
)
# ============================================================
# CELL 6 — DEPARTURE TIME DATA INSPECTION
# ============================================================

print("=" * 80)
print("DEPARTURE TIME DATA INSPECTION")
print("=" * 80)

print("\nBookings - Dept Time dtype:")
print(bookings["dept_time"].dtype)

print("\nFirst 20 raw departure-time values:")
print(bookings["dept_time"].head(20).to_string(index=False))

print("\nUnique Python data types:")
print(
    bookings["dept_time"]
    .apply(lambda x: type(x).__name__)
    .value_counts()
)

print("\nNumber of unique departure times:")
print(bookings["dept_time"].nunique())

print("\nSample unique departure times:")
print(
    bookings["dept_time"]
    .dropna()
    .unique()[:30]
)
# ============================================================
# CELL 7 — DETAILED DEPARTURE-TIME ANALYSIS
# ============================================================

# ------------------------------------------------------------
# 1. CONVERT DEPARTURE TIME
# ------------------------------------------------------------

bookings["departure_time"] = pd.to_datetime(
    bookings["dept_time"],
    format="%H:%M:%S",
    errors="coerce"
)

cancellations["departure_time"] = pd.to_datetime(
    cancellations["dept_time"],
    format="%H:%M:%S",
    errors="coerce"
)


# ------------------------------------------------------------
# 2. EXTRACT HOUR AND MINUTE
# ------------------------------------------------------------

bookings["departure_hour"] = (
    bookings["departure_time"].dt.hour
)

bookings["departure_minute"] = (
    bookings["departure_time"].dt.minute
)

cancellations["departure_hour"] = (
    cancellations["departure_time"].dt.hour
)

cancellations["departure_minute"] = (
    cancellations["departure_time"].dt.minute
)


# ------------------------------------------------------------
# 3. CREATE EXACT TIME LABEL
# ------------------------------------------------------------

bookings["departure_time_label"] = (
    bookings["departure_time"]
    .dt.strftime("%H:%M")
)

cancellations["departure_time_label"] = (
    cancellations["departure_time"]
    .dt.strftime("%H:%M")
)


# ============================================================
# 4. EXACT DEPARTURE-TIME PERFORMANCE
# ============================================================

time_bookings = (
    bookings
    .groupby("departure_time_label")
    .agg(
        bookings=("booking_id", "count"),
        revenue=("final_net_amount", "sum"),
        average_fare=("fare", "mean"),
        average_booking_value=("final_net_amount", "mean")
    )
    .reset_index()
)


time_cancellations = (
    cancellations
    .groupby("departure_time_label")
    .agg(
        cancellations=("cancellation_id", "count")
    )
    .reset_index()
)


time_analysis = time_bookings.merge(
    time_cancellations,
    on="departure_time_label",
    how="left"
)

time_analysis["cancellations"] = (
    time_analysis["cancellations"]
    .fillna(0)
)

time_analysis["cancellation_rate"] = (
    time_analysis["cancellations"]
    / time_analysis["bookings"]
) * 100


# Sort chronologically
time_analysis["sort_time"] = pd.to_datetime(
    time_analysis["departure_time_label"],
    format="%H:%M"
)

time_analysis = (
    time_analysis
    .sort_values("sort_time")
    .drop(columns="sort_time")
    .reset_index(drop=True)
)


# ============================================================
# 5. DISPLAY EXACT DEPARTURE-TIME TABLE
# ============================================================

print("=" * 100)
print("DEPARTURE-TIME PERFORMANCE")
print("=" * 100)

display(
    time_analysis.style
    .format({
        "bookings": "{:,.0f}",
        "cancellations": "{:,.0f}",
        "revenue": "₹{:,.2f}",
        "average_fare": "₹{:,.2f}",
        "average_booking_value": "₹{:,.2f}",
        "cancellation_rate": "{:.2f}%"
    })
)


# ============================================================
# 6. VISUALIZATION — BOOKINGS BY EXACT DEPARTURE TIME
# ============================================================

plt.figure(figsize=(15, 6))

bars = plt.bar(
    time_analysis["departure_time_label"],
    time_analysis["bookings"]
)

plt.title(
    "Booking Demand by Departure Time",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Departure Time")
plt.ylabel("Number of Bookings")

plt.xticks(
    rotation=45,
    ha="right"
)

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{int(height):,}",
        ha="center",
        va="bottom",
        fontsize=8
    )

plt.tight_layout()
plt.show()


# ============================================================
# 7. VISUALIZATION — REVENUE BY DEPARTURE TIME
# ============================================================

plt.figure(figsize=(15, 6))

bars = plt.bar(
    time_analysis["departure_time_label"],
    time_analysis["revenue"]
)

plt.title(
    "Revenue by Departure Time",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Departure Time")
plt.ylabel("Revenue (₹)")

plt.xticks(
    rotation=45,
    ha="right"
)

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"₹{height/1_000_000:.2f}M",
        ha="center",
        va="bottom",
        fontsize=8
    )

plt.tight_layout()
plt.show()


# ============================================================
# 8. VISUALIZATION — CANCELLATION RATE
# ============================================================

plt.figure(figsize=(15, 6))

bars = plt.bar(
    time_analysis["departure_time_label"],
    time_analysis["cancellation_rate"]
)

plt.title(
    "Cancellation Rate by Departure Time",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Departure Time")
plt.ylabel("Cancellation Rate (%)")

plt.xticks(
    rotation=45,
    ha="right"
)

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{height:.1f}%",
        ha="center",
        va="bottom",
        fontsize=8
    )

plt.tight_layout()
plt.show()


# ============================================================
# 9. DEPARTURE-HOUR ANALYSIS
# ============================================================

hour_analysis = (
    bookings
    .groupby("departure_hour")
    .agg(
        bookings=("booking_id", "count"),
        revenue=("final_net_amount", "sum"),
        average_fare=("fare", "mean")
    )
    .reset_index()
)

hour_cancellations = (
    cancellations
    .groupby("departure_hour")
    .agg(
        cancellations=("cancellation_id", "count")
    )
    .reset_index()
)

hour_analysis = hour_analysis.merge(
    hour_cancellations,
    on="departure_hour",
    how="left"
)

hour_analysis["cancellations"] = (
    hour_analysis["cancellations"]
    .fillna(0)
)

hour_analysis["cancellation_rate"] = (
    hour_analysis["cancellations"]
    / hour_analysis["bookings"]
) * 100


# ============================================================
# 10. DISPLAY HOURLY ANALYSIS
# ============================================================

print("\n" + "=" * 100)
print("DEPARTURE-HOUR PERFORMANCE")
print("=" * 100)

display(
    hour_analysis.style
    .format({
        "bookings": "{:,.0f}",
        "cancellations": "{:,.0f}",
        "revenue": "₹{:,.2f}",
        "average_fare": "₹{:,.2f}",
        "cancellation_rate": "{:.2f}%"
    })
)


# ============================================================
# 11. VISUALIZATION — BOOKINGS BY HOUR
# ============================================================

plt.figure(figsize=(9, 6))

bars = plt.bar(
    hour_analysis["departure_hour"].astype(str),
    hour_analysis["bookings"]
)

plt.title(
    "Booking Demand by Departure Hour",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Departure Hour")
plt.ylabel("Number of Bookings")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{int(height):,}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 12. KEY FINDINGS
# ============================================================

highest_time = time_analysis.loc[
    time_analysis["bookings"].idxmax()
]

highest_revenue_time = time_analysis.loc[
    time_analysis["revenue"].idxmax()
]

highest_cancellation_time = time_analysis.loc[
    time_analysis["cancellation_rate"].idxmax()
]

highest_fare_time = time_analysis.loc[
    time_analysis["average_fare"].idxmax()
]


print("\n" + "=" * 90)
print("KEY DEPARTURE-TIME FINDINGS")
print("=" * 90)

print(
    f"Highest booking volume time : "
    f"{highest_time['departure_time_label']} "
    f"({highest_time['bookings']:,.0f} bookings)"
)

print(
    f"Highest revenue time        : "
    f"{highest_revenue_time['departure_time_label']} "
    f"(₹{highest_revenue_time['revenue']:,.2f})"
)

print(
    f"Highest cancellation rate   : "
    f"{highest_cancellation_time['departure_time_label']} "
    f"({highest_cancellation_time['cancellation_rate']:.2f}%)"
)

print(
    f"Highest average fare       : "
    f"{highest_fare_time['departure_time_label']} "
    f"(₹{highest_fare_time['average_fare']:,.2f})"
)
# ============================================================
# CELL 8 — BOOKING LEAD-TIME ANALYSIS
# ============================================================

# ------------------------------------------------------------
# 1. BASIC LEAD-TIME STATISTICS
# ------------------------------------------------------------

lead_time_stats = bookings["booking_lead_days"].describe()

print("=" * 80)
print("BOOKING LEAD-TIME STATISTICS")
print("=" * 80)

print(lead_time_stats)


# ------------------------------------------------------------
# 2. CHECK INVALID LEAD TIMES
# ------------------------------------------------------------

negative_lead_times = (
    bookings["booking_lead_days"] < 0
).sum()

missing_lead_times = (
    bookings["booking_lead_days"].isna()
).sum()

print("\nNegative lead times :", negative_lead_times)
print("Missing lead times  :", missing_lead_times)


# ------------------------------------------------------------
# 3. CREATE LEAD-TIME BUCKETS
# ------------------------------------------------------------

bins = [
    -1,
    0,
    1,
    3,
    7,
    14,
    30,
    60,
    90,
    float("inf")
]

labels = [
    "Same day",
    "1 day",
    "2–3 days",
    "4–7 days",
    "8–14 days",
    "15–30 days",
    "31–60 days",
    "61–90 days",
    "90+ days"
]

bookings["lead_time_bucket"] = pd.cut(
    bookings["booking_lead_days"],
    bins=bins,
    labels=labels
)


# ------------------------------------------------------------
# 4. LEAD-TIME BUCKET ANALYSIS
# ------------------------------------------------------------

lead_time_analysis = (
    bookings
    .groupby(
        "lead_time_bucket",
        observed=False
    )
    .agg(
        bookings=("booking_id", "count"),
        revenue=("final_net_amount", "sum"),
        average_fare=("fare", "mean"),
        average_booking_value=("final_net_amount", "mean")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 5. CANCELLATIONS BY LEAD-TIME BUCKET
# ------------------------------------------------------------

cancellations["lead_time_bucket"] = pd.cut(
    cancellations["booking_lead_days"],
    bins=bins,
    labels=labels
)

lead_time_cancellations = (
    cancellations
    .groupby(
        "lead_time_bucket",
        observed=False
    )
    .agg(
        cancellations=("cancellation_id", "count")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 6. MERGE
# ------------------------------------------------------------

lead_time_analysis = lead_time_analysis.merge(
    lead_time_cancellations,
    on="lead_time_bucket",
    how="left"
)

lead_time_analysis["cancellations"] = (
    lead_time_analysis["cancellations"]
    .fillna(0)
)

lead_time_analysis["cancellation_rate"] = (
    lead_time_analysis["cancellations"]
    / lead_time_analysis["bookings"]
) * 100


# ------------------------------------------------------------
# 7. DISPLAY TABLE
# ------------------------------------------------------------

print("\n" + "=" * 100)
print("BOOKING LEAD-TIME ANALYSIS")
print("=" * 100)

display(
    lead_time_analysis.style
    .format({
        "bookings": "{:,.0f}",
        "cancellations": "{:,.0f}",
        "revenue": "₹{:,.2f}",
        "average_fare": "₹{:,.2f}",
        "average_booking_value": "₹{:,.2f}",
        "cancellation_rate": "{:.2f}%"
    })
)


# ============================================================
# 8. VISUALIZATION — BOOKING DISTRIBUTION
# ============================================================

plt.figure(figsize=(12, 6))

bars = plt.bar(
    lead_time_analysis["lead_time_bucket"].astype(str),
    lead_time_analysis["bookings"]
)

plt.title(
    "Booking Volume by Booking Lead Time",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Days Before Journey")
plt.ylabel("Number of Bookings")

plt.xticks(
    rotation=35,
    ha="right"
)

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{int(height):,}",
        ha="center",
        va="bottom",
        fontsize=9
    )

plt.tight_layout()
plt.show()


# ============================================================
# 9. VISUALIZATION — REVENUE
# ============================================================

plt.figure(figsize=(12, 6))

bars = plt.bar(
    lead_time_analysis["lead_time_bucket"].astype(str),
    lead_time_analysis["revenue"]
)

plt.title(
    "Revenue by Booking Lead Time",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Days Before Journey")
plt.ylabel("Revenue (₹)")

plt.xticks(
    rotation=35,
    ha="right"
)

plt.tight_layout()
plt.show()


# ============================================================
# 10. VISUALIZATION — CANCELLATION RATE
# ============================================================

plt.figure(figsize=(12, 6))

bars = plt.bar(
    lead_time_analysis["lead_time_bucket"].astype(str),
    lead_time_analysis["cancellation_rate"]
)

plt.title(
    "Cancellation Rate by Booking Lead Time",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Days Before Journey")
plt.ylabel("Cancellation Rate (%)")

plt.xticks(
    rotation=35,
    ha="right"
)

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{height:.1f}%",
        ha="center",
        va="bottom",
        fontsize=9
    )

plt.tight_layout()
plt.show()


# ============================================================
# 11. SERVICE-WISE AVERAGE LEAD TIME
# ============================================================

service_lead_time = (
    bookings
    .groupby("service")
    .agg(
        average_lead_time=("booking_lead_days", "mean"),
        median_lead_time=("booking_lead_days", "median"),
        bookings=("booking_id", "count")
    )
    .reset_index()
    .sort_values(
        "average_lead_time",
        ascending=False
    )
)


print("\n" + "=" * 100)
print("SERVICE-WISE BOOKING LEAD TIME")
print("=" * 100)

display(
    service_lead_time.style
    .format({
        "average_lead_time": "{:.2f}",
        "median_lead_time": "{:.0f}",
        "bookings": "{:,.0f}"
    })
)


# ============================================================
# 12. SERVICE-WISE LEAD-TIME VISUALIZATION
# ============================================================

plt.figure(figsize=(12, 6))

bars = plt.bar(
    service_lead_time["service"],
    service_lead_time["average_lead_time"]
)

plt.title(
    "Average Booking Lead Time by Service",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Service")
plt.ylabel("Average Lead Time (Days)")

plt.xticks(
    rotation=30,
    ha="right"
)

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{height:.1f}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 13. KEY FINDINGS
# ============================================================

average_lead = bookings["booking_lead_days"].mean()
median_lead = bookings["booking_lead_days"].median()

highest_volume_bucket = lead_time_analysis.loc[
    lead_time_analysis["bookings"].idxmax()
]

highest_cancellation_bucket = lead_time_analysis.loc[
    lead_time_analysis["cancellation_rate"].idxmax()
]

longest_lead_service = service_lead_time.loc[
    service_lead_time["average_lead_time"].idxmax()
]

shortest_lead_service = service_lead_time.loc[
    service_lead_time["average_lead_time"].idxmin()
]


print("\n" + "=" * 90)
print("KEY BOOKING LEAD-TIME FINDINGS")
print("=" * 90)

print(
    f"Average booking lead time : "
    f"{average_lead:.2f} days"
)

print(
    f"Median booking lead time  : "
    f"{median_lead:.0f} days"
)

print(
    f"Highest booking-volume bucket : "
    f"{highest_volume_bucket['lead_time_bucket']} "
    f"({highest_volume_bucket['bookings']:,.0f} bookings)"
)

print(
    f"Highest cancellation-rate bucket : "
    f"{highest_cancellation_bucket['lead_time_bucket']} "
    f"({highest_cancellation_bucket['cancellation_rate']:.2f}%)"
)

print(
    f"Longest average lead time service : "
    f"{longest_lead_service['service']} "
    f"({longest_lead_service['average_lead_time']:.2f} days)"
)

print(
    f"Shortest average lead time service : "
    f"{shortest_lead_service['service']} "
    f"({shortest_lead_service['average_lead_time']:.2f} days)"
)
# ============================================================
# CELL 9 — CUSTOMER IDENTIFIER ANALYSIS
# ============================================================

print("=" * 80)
print("CUSTOMER IDENTIFIER ANALYSIS")
print("=" * 80)

# ------------------------------------------------------------
# PASSENGER NUMBER
# ------------------------------------------------------------

print("\nPassenger Number:")
print("Total records       :", len(bookings))
print("Unique values       :", bookings["passenger_number"].nunique())
print("Missing values      :", bookings["passenger_number"].isna().sum())

passenger_number_duplicates = (
    bookings["passenger_number"].duplicated(keep=False).sum()
)

print(
    "Records with repeated Passenger Number:",
    passenger_number_duplicates
)


# ------------------------------------------------------------
# PASSENGER NAME
# ------------------------------------------------------------

print("\nPassenger Name:")
print("Total records       :", len(bookings))
print("Unique values       :", bookings["passenger_name"].nunique())
print("Missing values      :", bookings["passenger_name"].isna().sum())

passenger_name_duplicates = (
    bookings["passenger_name"].duplicated(keep=False).sum()
)

print(
    "Records with repeated Passenger Name:",
    passenger_name_duplicates
)


# ------------------------------------------------------------
# PNR
# ------------------------------------------------------------

print("\nGDS PNR Number:")
print("Total records       :", len(bookings))
print("Unique PNRs         :", bookings["gds_pnr_number"].nunique())
print("Missing PNRs        :", bookings["gds_pnr_number"].isna().sum())


# ------------------------------------------------------------
# BOOKED BY
# ------------------------------------------------------------

print("\nBooked By:")
print(
    bookings["booked_by"]
    .value_counts(dropna=False)
    .head(20)
)


# ------------------------------------------------------------
# ON BEHALF
# ------------------------------------------------------------

print("\nOn Behalf:")
print(
    bookings["on_behalf"]
    .value_counts(dropna=False)
    .head(20)
)
# ============================================================
# CELL 10 — REPEAT CUSTOMER ANALYSIS
# ============================================================

# ------------------------------------------------------------
# 1. CUSTOMER-LEVEL BOOKING FREQUENCY
# ------------------------------------------------------------

customer_frequency = (
    bookings
    .groupby("passenger_number")
    .agg(
        total_bookings=("booking_id", "count"),
        total_revenue=("final_net_amount", "sum"),
        average_booking_value=("final_net_amount", "mean"),
        average_fare=("fare", "mean"),
        average_lead_time=("booking_lead_days", "mean")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 2. CLASSIFY CUSTOMERS
# ------------------------------------------------------------

customer_frequency["customer_type"] = np.where(
    customer_frequency["total_bookings"] == 1,
    "One-time Customer",
    "Repeat Customer"
)


# ------------------------------------------------------------
# 3. CUSTOMER TYPE SUMMARY
# ------------------------------------------------------------

customer_type_summary = (
    customer_frequency
    .groupby("customer_type")
    .agg(
        customers=("passenger_number", "count"),
        bookings=("total_bookings", "sum"),
        revenue=("total_revenue", "sum"),
        average_bookings_per_customer=("total_bookings", "mean"),
        average_revenue_per_customer=("total_revenue", "mean")
    )
    .reset_index()
)


# Customer percentage
total_customers = customer_type_summary["customers"].sum()

customer_type_summary["customer_share"] = (
    customer_type_summary["customers"]
    / total_customers
) * 100


# ------------------------------------------------------------
# 4. DISPLAY SUMMARY
# ------------------------------------------------------------

print("=" * 100)
print("CUSTOMER TYPE ANALYSIS")
print("=" * 100)

display(
    customer_type_summary.style
    .format({
        "customers": "{:,.0f}",
        "bookings": "{:,.0f}",
        "revenue": "₹{:,.2f}",
        "average_bookings_per_customer": "{:.2f}",
        "average_revenue_per_customer": "₹{:,.2f}",
        "customer_share": "{:.2f}%"
    })
)


# ============================================================
# 5. BOOKING FREQUENCY DISTRIBUTION
# ============================================================

frequency_distribution = (
    customer_frequency
    .groupby("total_bookings")
    .agg(
        customers=("passenger_number", "count")
    )
    .reset_index()
    .sort_values("total_bookings")
)


print("\n" + "=" * 100)
print("BOOKING FREQUENCY DISTRIBUTION")
print("=" * 100)

display(frequency_distribution.head(20))


# ============================================================
# 6. VISUALIZATION — ONE-TIME VS REPEAT
# ============================================================

plt.figure(figsize=(9, 6))

bars = plt.bar(
    customer_type_summary["customer_type"],
    customer_type_summary["customers"]
)

plt.title(
    "One-Time vs Repeat Customers",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Customer Type")
plt.ylabel("Number of Customers")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{int(height):,}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 7. VISUALIZATION — BOOKINGS PER CUSTOMER
# ============================================================

frequency_plot = frequency_distribution[
    frequency_distribution["total_bookings"] <= 15
]

plt.figure(figsize=(12, 6))

bars = plt.bar(
    frequency_plot["total_bookings"],
    frequency_plot["customers"]
)

plt.title(
    "Customer Distribution by Number of Bookings",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Number of Bookings per Customer")
plt.ylabel("Number of Customers")

plt.tight_layout()
plt.show()


# ============================================================
# 8. TOP REPEAT CUSTOMERS
# ============================================================

top_customers = (
    customer_frequency
    .sort_values(
        "total_bookings",
        ascending=False
    )
    .head(20)
)

print("\n" + "=" * 100)
print("TOP 20 CUSTOMERS BY BOOKING FREQUENCY")
print("=" * 100)

display(
    top_customers[
        [
            "passenger_number",
            "total_bookings",
            "total_revenue",
            "average_booking_value",
            "average_fare",
            "average_lead_time"
        ]
    ]
    .style
    .format({
        "total_bookings": "{:,.0f}",
        "total_revenue": "₹{:,.2f}",
        "average_booking_value": "₹{:,.2f}",
        "average_fare": "₹{:,.2f}",
        "average_lead_time": "{:.2f}"
    })
)
# ============================================================
# CELL 11 — BOOKING CHANNEL ANALYSIS
# ============================================================

# ------------------------------------------------------------
# 1. STANDARDIZE BOOKING CHANNEL
# ------------------------------------------------------------

def standardize_booking_channel(value):

    if pd.isna(value):
        return "Unknown"

    value = str(value).strip().lower()

    if "red bus" in value or "redbus" in value:
        return "RedBus"

    elif "admin" in value:
        return "Admin"

    else:
        return "Other"


bookings["booking_channel"] = (
    bookings["booked_by"]
    .apply(standardize_booking_channel)
)

cancellations["booking_channel"] = (
    cancellations["booked_by"]
    .apply(standardize_booking_channel)
)


# ============================================================
# 2. BOOKING CHANNEL SUMMARY
# ============================================================

channel_bookings = (
    bookings
    .groupby("booking_channel")
    .agg(
        bookings=("booking_id", "count"),
        revenue=("final_net_amount", "sum"),
        average_booking_value=("final_net_amount", "mean"),
        average_fare=("fare", "mean")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 3. CANCELLATIONS BY CHANNEL
# ------------------------------------------------------------

channel_cancellations = (
    cancellations
    .groupby("booking_channel")
    .agg(
        cancellations=("cancellation_id", "count")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 4. MERGE
# ------------------------------------------------------------

channel_analysis = channel_bookings.merge(
    channel_cancellations,
    on="booking_channel",
    how="left"
)

channel_analysis["cancellations"] = (
    channel_analysis["cancellations"]
    .fillna(0)
)

channel_analysis["cancellation_rate"] = (
    channel_analysis["cancellations"]
    / channel_analysis["bookings"]
) * 100

channel_analysis["booking_share"] = (
    channel_analysis["bookings"]
    / channel_analysis["bookings"].sum()
) * 100

channel_analysis["revenue_share"] = (
    channel_analysis["revenue"]
    / channel_analysis["revenue"].sum()
) * 100


# ============================================================
# 5. DISPLAY TABLE
# ============================================================

print("=" * 100)
print("BOOKING CHANNEL PERFORMANCE")
print("=" * 100)

display(
    channel_analysis.style
    .format({
        "bookings": "{:,.0f}",
        "cancellations": "{:,.0f}",
        "revenue": "₹{:,.2f}",
        "average_booking_value": "₹{:,.2f}",
        "average_fare": "₹{:,.2f}",
        "cancellation_rate": "{:.2f}%",
        "booking_share": "{:.2f}%",
        "revenue_share": "{:.2f}%"
    })
)


# ============================================================
# 6. VISUALIZATION — BOOKINGS BY CHANNEL
# ============================================================

plt.figure(figsize=(9, 6))

bars = plt.bar(
    channel_analysis["booking_channel"],
    channel_analysis["bookings"]
)

plt.title(
    "Bookings by Booking Channel",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Booking Channel")
plt.ylabel("Number of Bookings")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{int(height):,}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 7. VISUALIZATION — REVENUE BY CHANNEL
# ============================================================

plt.figure(figsize=(9, 6))

bars = plt.bar(
    channel_analysis["booking_channel"],
    channel_analysis["revenue"]
)

plt.title(
    "Revenue by Booking Channel",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Booking Channel")
plt.ylabel("Revenue (₹)")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"₹{height/1_000_000:.2f}M",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 8. VISUALIZATION — CANCELLATION RATE
# ============================================================

plt.figure(figsize=(9, 6))

bars = plt.bar(
    channel_analysis["booking_channel"],
    channel_analysis["cancellation_rate"]
)

plt.title(
    "Cancellation Rate by Booking Channel",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Booking Channel")
plt.ylabel("Cancellation Rate (%)")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{height:.2f}%",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 9. VISUALIZATION — AVERAGE FARE
# ============================================================

plt.figure(figsize=(9, 6))

bars = plt.bar(
    channel_analysis["booking_channel"],
    channel_analysis["average_fare"]
)

plt.title(
    "Average Fare by Booking Channel",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Booking Channel")
plt.ylabel("Average Fare (₹)")

for bar in bars:
    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"₹{height:,.0f}",
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.show()


# ============================================================
# 10. KEY FINDINGS
# ============================================================

highest_volume_channel = channel_analysis.loc[
    channel_analysis["bookings"].idxmax(),
    "booking_channel"
]

highest_revenue_channel = channel_analysis.loc[
    channel_analysis["revenue"].idxmax(),
    "booking_channel"
]

highest_cancellation_channel = channel_analysis.loc[
    channel_analysis["cancellation_rate"].idxmax(),
    "booking_channel"
]

highest_fare_channel = channel_analysis.loc[
    channel_analysis["average_fare"].idxmax(),
    "booking_channel"
]


print("\n" + "=" * 90)
print("KEY BOOKING-CHANNEL FINDINGS")
print("=" * 90)

print(
    f"Highest booking volume channel : "
    f"{highest_volume_channel}"
)

print(
    f"Highest revenue channel        : "
    f"{highest_revenue_channel}"
)

print(
    f"Highest cancellation-rate channel : "
    f"{highest_cancellation_channel}"
)

print(
    f"Highest average-fare channel   : "
    f"{highest_fare_channel}"
)
# ============================================================
# CELL 12 — SERVICE × MONTH DEMAND ANALYSIS
# ============================================================

# ------------------------------------------------------------
# 1. CREATE MONTH PERIOD
# ------------------------------------------------------------

bookings["journey_month_period"] = (
    bookings["journey_date"].dt.to_period("M")
)

cancellations["journey_month_period"] = (
    cancellations["journey_date"].dt.to_period("M")
)


# ============================================================
# 2. SERVICE × MONTH BOOKINGS
# ============================================================

service_month_bookings = (
    bookings
    .groupby(
        ["journey_month_period", "service"]
    )
    .agg(
        bookings=("booking_id", "count"),
        revenue=("final_net_amount", "sum"),
        average_fare=("fare", "mean")
    )
    .reset_index()
)


# ============================================================
# 3. SERVICE × MONTH CANCELLATIONS
# ============================================================

service_month_cancellations = (
    cancellations
    .groupby(
        ["journey_month_period", "service"]
    )
    .agg(
        cancellations=("cancellation_id", "count")
    )
    .reset_index()
)


# ============================================================
# 4. COMBINE BOOKINGS + CANCELLATIONS
# ============================================================

service_month_analysis = service_month_bookings.merge(
    service_month_cancellations,
    on=["journey_month_period", "service"],
    how="left"
)

service_month_analysis["cancellations"] = (
    service_month_analysis["cancellations"]
    .fillna(0)
)

service_month_analysis["cancellation_rate"] = (
    service_month_analysis["cancellations"]
    / service_month_analysis["bookings"]
) * 100


# ============================================================
# 5. MONTH LABEL
# ============================================================

service_month_analysis["month_label"] = (
    service_month_analysis["journey_month_period"]
    .astype(str)
)


# ============================================================
# 6. DISPLAY DATA
# ============================================================

print("=" * 100)
print("SERVICE × MONTH ANALYSIS")
print("=" * 100)

display(
    service_month_analysis.head(30).style
    .format({
        "bookings": "{:,.0f}",
        "cancellations": "{:,.0f}",
        "revenue": "₹{:,.2f}",
        "average_fare": "₹{:,.2f}",
        "cancellation_rate": "{:.2f}%"
    })
)


# ============================================================
# 7. BOOKING HEATMAP
# ============================================================

booking_heatmap = (
    service_month_analysis
    .pivot(
        index="service",
        columns="month_label",
        values="bookings"
    )
    .fillna(0)
)

plt.figure(figsize=(18, 7))

plt.imshow(
    booking_heatmap,
    aspect="auto"
)

plt.colorbar(
    label="Number of Bookings"
)

plt.title(
    "Service × Month Booking Demand Heatmap",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Journey Month")
plt.ylabel("Service")

plt.xticks(
    range(len(booking_heatmap.columns)),
    booking_heatmap.columns,
    rotation=45,
    ha="right"
)

plt.yticks(
    range(len(booking_heatmap.index)),
    booking_heatmap.index
)

# Add values inside cells
for i in range(len(booking_heatmap.index)):
    for j in range(len(booking_heatmap.columns)):

        value = booking_heatmap.iloc[i, j]

        plt.text(
            j,
            i,
            f"{int(value):,}",
            ha="center",
            va="center",
            fontsize=7
        )

plt.tight_layout()
plt.show()


# ============================================================
# 8. REVENUE HEATMAP
# ============================================================

revenue_heatmap = (
    service_month_analysis
    .pivot(
        index="service",
        columns="month_label",
        values="revenue"
    )
    .fillna(0)
)

plt.figure(figsize=(18, 7))

plt.imshow(
    revenue_heatmap,
    aspect="auto"
)

plt.colorbar(
    label="Revenue (₹)"
)

plt.title(
    "Service × Month Revenue Heatmap",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Journey Month")
plt.ylabel("Service")

plt.xticks(
    range(len(revenue_heatmap.columns)),
    revenue_heatmap.columns,
    rotation=45,
    ha="right"
)

plt.yticks(
    range(len(revenue_heatmap.index)),
    revenue_heatmap.index
)

plt.tight_layout()
plt.show()


# ============================================================
# 9. MONTHLY TREND — ALL SERVICES
# ============================================================

plt.figure(figsize=(15, 7))

for service in service_month_analysis["service"].unique():

    service_data = (
        service_month_analysis[
            service_month_analysis["service"] == service
        ]
        .sort_values("journey_month_period")
    )

    plt.plot(
        service_data["month_label"],
        service_data["bookings"],
        marker="o",
        label=service
    )

plt.title(
    "Monthly Booking Demand by Service",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Journey Month")
plt.ylabel("Number of Bookings")

plt.xticks(
    rotation=45,
    ha="right"
)

plt.legend(
    bbox_to_anchor=(1.02, 1),
    loc="upper left"
)

plt.grid(
    axis="y",
    alpha=0.3
)

plt.tight_layout()
plt.show()


# ============================================================
# 10. FIND PEAK MONTH FOR EACH SERVICE
# ============================================================

service_peak_month = (
    service_month_analysis
    .loc[
        service_month_analysis
        .groupby("service")["bookings"]
        .idxmax()
    ]
    [
        [
            "service",
            "month_label",
            "bookings",
            "revenue",
            "cancellation_rate"
        ]
    ]
    .sort_values(
        "bookings",
        ascending=False
    )
    .reset_index(drop=True)
)


# ============================================================
# 11. DISPLAY SERVICE PEAK MONTHS
# ============================================================

print("\n" + "=" * 100)
print("PEAK DEMAND MONTH FOR EACH SERVICE")
print("=" * 100)

display(
    service_peak_month.style
    .format({
        "bookings": "{:,.0f}",
        "revenue": "₹{:,.2f}",
        "cancellation_rate": "{:.2f}%"
    })
)


# ============================================================
# 12. IDENTIFY MAY 2026 CONTRIBUTION
# ============================================================

may_2026 = service_month_analysis[
    service_month_analysis["journey_month_period"]
    == pd.Period("2026-05")
].copy()

may_2026["booking_share"] = (
    may_2026["bookings"]
    / may_2026["bookings"].sum()
) * 100


print("\n" + "=" * 100)
print("MAY 2026 — SERVICE CONTRIBUTION")
print("=" * 100)

display(
    may_2026[
        [
            "service",
            "bookings",
            "booking_share",
            "revenue",
            "cancellation_rate"
        ]
    ]
    .sort_values(
        "bookings",
        ascending=False
    )
    .style
    .format({
        "bookings": "{:,.0f}",
        "booking_share": "{:.2f}%",
        "revenue": "₹{:,.2f}",
        "cancellation_rate": "{:.2f}%"
    })
)
# ============================================================
# CELL 13 — SEAT & COACH CAPACITY INVESTIGATION
# ============================================================

print("=" * 90)
print("SEAT & COACH CAPACITY INVESTIGATION")
print("=" * 90)


# ------------------------------------------------------------
# 1. SEAT NUMBER DATA
# ------------------------------------------------------------

print("\nSeat Numbers")
print("-" * 50)

print("Data type:")
print(bookings["seat_numbers"].dtype)

print("\nMissing:")
print(bookings["seat_numbers"].isna().sum())

print("\nUnique seat-number values:")
print(bookings["seat_numbers"].nunique())

print("\nSample seat numbers:")

print(
    bookings["seat_numbers"]
    .dropna()
    .head(30)
    .to_string(index=False)
)


# ------------------------------------------------------------
# 2. COACH DATA
# ------------------------------------------------------------

print("\n\nCoach No")
print("-" * 50)

print("Data type:")
print(bookings["coach_no"].dtype)

print("\nMissing:")
print(bookings["coach_no"].isna().sum())

print("\nUnique coach values:")
print(bookings["coach_no"].nunique())

print("\nCoach distribution:")

print(
    bookings["coach_no"]
    .value_counts(dropna=False)
    .head(30)
)


# ------------------------------------------------------------
# 3. SERVICE + COACH COMBINATION
# ------------------------------------------------------------

print("\n\nSERVICE × COACH")
print("-" * 50)

service_coach = (
    bookings
    .groupby(
        ["service", "coach_no"],
        dropna=False
    )
    .agg(
        bookings=("booking_id", "count"),
        unique_seats=("seat_numbers", "nunique")
    )
    .reset_index()
)

display(service_coach)


# ------------------------------------------------------------
# 4. UNIQUE SEAT VALUES BY SERVICE
# ------------------------------------------------------------

print("\n" + "=" * 90)
print("UNIQUE SEAT VALUES BY SERVICE")
print("=" * 90)

service_seats = (
    bookings
    .groupby("service")
    .agg(
        bookings=("booking_id", "count"),
        unique_seat_values=("seat_numbers", "nunique")
    )
    .reset_index()
)

display(service_seats)
# ============================================================
# CELL 14 — INSPECT SEAT NUMBER STRUCTURE
# ============================================================

print("=" * 90)
print("SEAT NUMBER STRUCTURE")
print("=" * 90)

print("\nData type:")
print(bookings["seat_numbers"].dtype)

print("\nFirst 50 seat-number values:")
print(
    bookings["seat_numbers"]
    .head(50)
    .to_string(index=False)
)

print("\nExamples of longest seat-number strings:")

seat_sample = (
    bookings["seat_numbers"]
    .dropna()
    .astype(str)
)

display(
    seat_sample
    .loc[
        seat_sample.str.len()
        .sort_values(ascending=False)
        .head(20)
        .index
    ]
)

print("\nNumber of comma-separated seat values:")

seat_count_per_booking = (
    bookings["seat_numbers"]
    .astype(str)
    .str.split(",")
    .apply(len)
)

print(
    seat_count_per_booking
    .value_counts()
    .sort_index()
    .head(20)
)
# ============================================================
# CELL 15 — SEATS SOLD & TRIP-LEVEL CAPACITY INVESTIGATION
# ============================================================

print("=" * 100)
print("SEATS SOLD & TRIP-LEVEL CAPACITY INVESTIGATION")
print("=" * 100)


# ------------------------------------------------------------
# 1. CALCULATE SEATS SOLD PER BOOKING
# ------------------------------------------------------------

def count_seats(value):

    if pd.isna(value):
        return 0

    value = str(value).strip()

    if value == "":
        return 0

    return len([
        seat.strip()
        for seat in value.split(",")
        if seat.strip() != ""
    ])


bookings["seats_sold"] = (
    bookings["seat_numbers"]
    .apply(count_seats)
)


# ------------------------------------------------------------
# 2. BASIC SEAT STATISTICS
# ------------------------------------------------------------

print("\nSeats sold per booking:")
print(
    bookings["seats_sold"]
    .value_counts()
    .sort_index()
)

print("\nTotal seats represented in bookings:")
print(
    bookings["seats_sold"].sum()
)

print("\nAverage seats per booking:")
print(
    bookings["seats_sold"].mean()
)


# ------------------------------------------------------------
# 3. CHECK ZERO-SEAT RECORDS
# ------------------------------------------------------------

zero_seat_records = (
    bookings["seats_sold"] == 0
).sum()

print("\nRecords with zero seats:", zero_seat_records)


# ============================================================
# 4. TRIP-LEVEL SEAT SALES
# ============================================================

trip_keys = [
    "service",
    "journey_date",
    "dept_time",
    "coach_no"
]

trip_seat_analysis = (
    bookings
    .groupby(
        trip_keys,
        dropna=False
    )
    .agg(
        booking_records=("booking_id", "count"),
        seats_sold=("seats_sold", "sum"),
        unique_seat_numbers=("seat_numbers", "nunique"),
        revenue=("final_net_amount", "sum")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 5. CHECK TRIP-LEVEL SEAT SALES
# ------------------------------------------------------------

print("\n" + "=" * 100)
print("TRIP-LEVEL SEAT SALES")
print("=" * 100)

display(
    trip_seat_analysis
    .sort_values(
        "seats_sold",
        ascending=False
    )
    .head(30)
)


# ============================================================
# 6. UNIQUE SEAT IDENTIFIERS PER TRIP
# ============================================================

def extract_seats(value):

    if pd.isna(value):
        return []

    value = str(value).strip()

    if value == "":
        return []

    return [
        seat.strip()
        for seat in value.split(",")
        if seat.strip() != ""
    ]


# Explode individual seat identifiers
seat_records = bookings[
    [
        "service",
        "journey_date",
        "dept_time",
        "coach_no",
        "seat_numbers"
    ]
].copy()

seat_records["individual_seat"] = (
    seat_records["seat_numbers"]
    .apply(extract_seats)
)

seat_records = seat_records.explode(
    "individual_seat"
)

seat_records = seat_records[
    seat_records["individual_seat"].notna()
]


# ------------------------------------------------------------
# 7. UNIQUE SEATS USED PER TRIP
# ------------------------------------------------------------

trip_unique_seats = (
    seat_records
    .groupby(
        trip_keys,
        dropna=False
    )
    .agg(
        unique_seats_used=(
            "individual_seat",
            "nunique"
        )
    )
    .reset_index()
)


# ------------------------------------------------------------
# 8. COMBINE
# ------------------------------------------------------------

trip_capacity_analysis = trip_seat_analysis.merge(
    trip_unique_seats,
    on=trip_keys,
    how="left"
)


# ============================================================
# 9. OBSERVED MAXIMUM SEATS BY COACH
# ============================================================

coach_capacity_observed = (
    trip_capacity_analysis[
        trip_capacity_analysis["coach_no"].notna()
    ]
    .groupby(
        ["service", "coach_no"]
    )
    .agg(
        maximum_unique_seats_observed=(
            "unique_seats_used",
            "max"
        ),
        average_unique_seats_observed=(
            "unique_seats_used",
            "mean"
        ),
        number_of_trips=(
            "journey_date",
            "count"
        ),
        maximum_seats_sold=(
            "seats_sold",
            "max"
        )
    )
    .reset_index()
    .sort_values(
        "maximum_unique_seats_observed",
        ascending=False
    )
)


# ============================================================
# 10. DISPLAY OBSERVED COACH CAPACITY
# ============================================================

print("\n" + "=" * 100)
print("OBSERVED SEAT INVENTORY BY SERVICE × COACH")
print("=" * 100)

display(
    coach_capacity_observed
    .head(50)
)


# ============================================================
# 11. CHECK WHETHER SEAT INVENTORY IS CONSISTENT
# ============================================================

capacity_consistency = (
    coach_capacity_observed
    .groupby("service")
    .agg(
        number_of_coaches=("coach_no", "nunique"),
        minimum_observed_capacity=(
            "maximum_unique_seats_observed",
            "min"
        ),
        maximum_observed_capacity=(
            "maximum_unique_seats_observed",
            "max"
        )
    )
    .reset_index()
)


print("\n" + "=" * 100)
print("OBSERVED CAPACITY RANGE BY SERVICE")
print("=" * 100)

display(capacity_consistency)


# ============================================================
# 12. KEY SUMMARY
# ============================================================

print("\n" + "=" * 100)
print("SEAT ANALYSIS SUMMARY")
print("=" * 100)

print(
    f"Total booking records : {len(bookings):,}"
)

print(
    f"Total seats represented : "
    f"{bookings['seats_sold'].sum():,}"
)

print(
    f"Average seats per booking : "
    f"{bookings['seats_sold'].mean():.2f}"
)

print(
    f"Zero-seat records : "
    f"{zero_seat_records:,}"
)

print(
    f"Trip-level records : "
    f"{len(trip_capacity_analysis):,}"
)
# ============================================================
# CELL 16 — INVESTIGATE REPEATED SEAT ASSIGNMENTS
# ============================================================

print("=" * 100)
print("REPEATED SEAT ASSIGNMENT INVESTIGATION")
print("=" * 100)


# ------------------------------------------------------------
# 1. CREATE INDIVIDUAL SEAT RECORDS
# ------------------------------------------------------------

seat_records = bookings[
    [
        "booking_id",
        "journey_date",
        "service",
        "dept_time",
        "coach_no",
        "seat_numbers"
    ]
].copy()


def extract_seats(value):

    if pd.isna(value):
        return []

    value = str(value).strip()

    if value == "":
        return []

    return [
        seat.strip()
        for seat in value.split(",")
        if seat.strip()
    ]


seat_records["individual_seat"] = (
    seat_records["seat_numbers"]
    .apply(extract_seats)
)

seat_records = seat_records.explode(
    "individual_seat"
)

seat_records = seat_records[
    seat_records["individual_seat"].notna()
]


# ------------------------------------------------------------
# 2. COUNT SEAT OCCURRENCES PER TRIP
# ------------------------------------------------------------

trip_keys = [
    "service",
    "journey_date",
    "dept_time",
    "coach_no"
]

seat_occurrences = (
    seat_records
    .groupby(
        trip_keys + ["individual_seat"],
        dropna=False
    )
    .agg(
        booking_records=("booking_id", "count")
    )
    .reset_index()
)


# ------------------------------------------------------------
# 3. FIND REPEATED SEATS
# ------------------------------------------------------------

repeated_seats = seat_occurrences[
    seat_occurrences["booking_records"] > 1
].copy()


print(
    "\nNumber of repeated seat assignments:",
    len(repeated_seats)
)

print(
    "Total repeated-seat occurrences:",
    repeated_seats["booking_records"].sum()
)


# ------------------------------------------------------------
# 4. HOW MANY TRIPS HAVE REPEATED SEATS?
# ------------------------------------------------------------

trips_with_repeated_seats = (
    repeated_seats[
        trip_keys
    ]
    .drop_duplicates()
)

print(
    "Trips containing repeated seats:",
    len(trips_with_repeated_seats)
)


# ------------------------------------------------------------
# 5. DISPLAY SAMPLE — NO PASSENGER INFORMATION
# ------------------------------------------------------------

print("\n" + "=" * 100)
print("SAMPLE REPEATED SEAT ASSIGNMENTS")
print("=" * 100)

display(
    repeated_seats
    .sort_values(
        "booking_records",
        ascending=False
    )
    .head(30)
)


# ============================================================
# 6. COMPARE BOOKING RECORDS VS UNIQUE SEATS
# ============================================================

trip_duplicate_summary = (
    seat_records
    .groupby(
        trip_keys,
        dropna=False
    )
    .agg(
        booking_records=(
            "booking_id",
            "nunique"
        ),
        total_seat_entries=(
            "individual_seat",
            "count"
        ),
        unique_seats=(
            "individual_seat",
            "nunique"
        )
    )
    .reset_index()
)

trip_duplicate_summary["duplicate_seat_entries"] = (
    trip_duplicate_summary["total_seat_entries"]
    - trip_duplicate_summary["unique_seats"]
)


print("\n" + "=" * 100)
print("TRIP-LEVEL SEAT DUPLICATION SUMMARY")
print("=" * 100)

display(
    trip_duplicate_summary
    .sort_values(
        "duplicate_seat_entries",
        ascending=False
    )
    .head(30)
)


# ============================================================
# 7. OVERALL SUMMARY
# ============================================================

print("\n" + "=" * 100)
print("OVERALL SEAT DUPLICATION SUMMARY")
print("=" * 100)

print(
    f"Total seat entries       : "
    f"{len(seat_records):,}"
)

print(
    f"Unique seat assignments  : "
    f"{seat_records['individual_seat'].nunique():,}"
)

print(
    f"Repeated seat records   : "
    f"{len(repeated_seats):,}"
)

print(
    f"Trips with repeated seats: "
    f"{len(trips_with_repeated_seats):,}"
)
# ============================================================
# CELL 17 — REPEATED SEATS VS CANCELLATIONS
# ============================================================

print("=" * 100)
print("REPEATED SEATS VS CANCELLATIONS")
print("=" * 100)


# ------------------------------------------------------------
# 1. CREATE INDIVIDUAL SEAT RECORDS FOR BOOKINGS
# ------------------------------------------------------------

booking_seats = bookings[
    [
        "booking_id",
        "journey_date",
        "service",
        "dept_time",
        "coach_no",
        "seat_numbers"
    ]
].copy()


booking_seats["individual_seat"] = (
    booking_seats["seat_numbers"]
    .apply(extract_seats)
)

booking_seats = booking_seats.explode(
    "individual_seat"
)

booking_seats = booking_seats[
    booking_seats["individual_seat"].notna()
]


# ------------------------------------------------------------
# 2. CREATE INDIVIDUAL SEAT RECORDS FOR CANCELLATIONS
# ------------------------------------------------------------

cancel_seats = cancellations[
    [
        "cancellation_id",
        "journey_date",
        "service",
        "dept_time",
        "coach_no",
        "seat_numbers"
    ]
].copy()


cancel_seats["individual_seat"] = (
    cancel_seats["seat_numbers"]
    .apply(extract_seats)
)

cancel_seats = cancel_seats.explode(
    "individual_seat"
)

cancel_seats = cancel_seats[
    cancel_seats["individual_seat"].notna()
]


# ------------------------------------------------------------
# 3. CREATE TRIP + SEAT KEY
# ------------------------------------------------------------

trip_seat_keys = [
    "service",
    "journey_date",
    "dept_time",
    "coach_no",
    "individual_seat"
]


booking_seat_counts = (
    booking_seats
    .groupby(
        trip_seat_keys,
        dropna=False
    )
    .agg(
        booking_records=(
            "booking_id",
            "nunique"
        )
    )
    .reset_index()
)


cancel_seat_counts = (
    cancel_seats
    .groupby(
        trip_seat_keys,
        dropna=False
    )
    .agg(
        cancellation_records=(
            "cancellation_id",
            "nunique"
        )
    )
    .reset_index()
)


# ------------------------------------------------------------
# 4. MERGE
# ------------------------------------------------------------

seat_comparison = booking_seat_counts.merge(
    cancel_seat_counts,
    on=trip_seat_keys,
    how="left"
)

seat_comparison["cancellation_records"] = (
    seat_comparison["cancellation_records"]
    .fillna(0)
)


# ------------------------------------------------------------
# 5. CLASSIFY SEATS
# ------------------------------------------------------------

seat_comparison["seat_status"] = np.select(
    [
        seat_comparison["cancellation_records"] > 0,
        seat_comparison["booking_records"] > 1
    ],
    [
        "Appears in cancellation data",
        "Repeated booking without linked cancellation"
    ],
    default="Single booking occurrence"
)


# ============================================================
# 6. SUMMARY
# ============================================================

seat_status_summary = (
    seat_comparison
    .groupby("seat_status")
    .agg(
        seat_records=("individual_seat", "count")
    )
    .reset_index()
)

seat_status_summary["share"] = (
    seat_status_summary["seat_records"]
    / seat_status_summary["seat_records"].sum()
) * 100


print("\n" + "=" * 90)
print("SEAT STATUS SUMMARY")
print("=" * 90)

display(
    seat_status_summary.style
    .format({
        "seat_records": "{:,.0f}",
        "share": "{:.2f}%"
    })
)


# ============================================================
# 7. REPEATED SEATS WITH CANCELLATION EVIDENCE
# ============================================================

repeated_with_cancellation = seat_comparison[
    (
        seat_comparison["booking_records"] > 1
    )
    &
    (
        seat_comparison["cancellation_records"] > 0
    )
].copy()


repeated_without_cancellation = seat_comparison[
    (
        seat_comparison["booking_records"] > 1
    )
    &
    (
        seat_comparison["cancellation_records"] == 0
    )
].copy()


print("\nRepeated seats with cancellation records:")
print(
    len(repeated_with_cancellation)
)

print(
    "Repeated seats without cancellation records:",
    len(repeated_without_cancellation)
)


# ============================================================
# 8. OVERALL COUNTS
# ============================================================

print("\n" + "=" * 90)
print("OVERALL SEAT INVESTIGATION")
print("=" * 90)

print(
    f"Total unique trip-seat combinations : "
    f"{len(seat_comparison):,}"
)

print(
    f"Repeated trip-seat combinations     : "
    f"{(seat_comparison['booking_records'] > 1).sum():,}"
)

print(
    f"Repeated + cancellation evidence    : "
    f"{len(repeated_with_cancellation):,}"
)

print(
    f"Repeated without cancellation evidence : "
    f"{len(repeated_without_cancellation):,}"
)
# ============================================================
# CELL 18 — BOOKING-LEVEL CANCELLATION LINKAGE
# ============================================================

print("=" * 100)
print("BOOKING-LEVEL CANCELLATION LINKAGE")
print("=" * 100)


# ------------------------------------------------------------
# 1. IDENTIFY CANCELLED BOOKING IDs
# ------------------------------------------------------------

cancelled_booking_ids = set(
    cancellations["cancellation_id"]
    .dropna()
    .astype(str)
)


# ------------------------------------------------------------
# 2. CREATE CANCELLATION FLAG ON BOOKINGS
# ------------------------------------------------------------

bookings["booking_id_check"] = (
    bookings["booking_id"]
    .astype(str)
)

bookings["is_cancelled"] = (
    bookings["booking_id_check"]
    .isin(cancelled_booking_ids)
)


# ------------------------------------------------------------
# 3. BASIC LINKAGE RESULTS
# ------------------------------------------------------------

total_bookings = len(bookings)

linked_cancelled_bookings = (
    bookings["is_cancelled"].sum()
)

active_bookings = (
    (~bookings["is_cancelled"]).sum()
)

print("\nTotal booking records:")
print(f"{total_bookings:,}")

print("\nBooking records linked to cancellation file:")
print(f"{linked_cancelled_bookings:,}")

print("\nBooking records not linked to cancellation file:")
print(f"{active_bookings:,}")

print("\nBooking-level cancellation linkage rate:")
print(
    f"{linked_cancelled_bookings / total_bookings * 100:.2f}%"
)


# ============================================================
# 4. CREATE INDIVIDUAL SEAT RECORDS
# ============================================================

booking_seats = bookings[
    [
        "booking_id",
        "journey_date",
        "service",
        "dept_time",
        "coach_no",
        "seat_numbers",
        "is_cancelled"
    ]
].copy()


booking_seats["individual_seat"] = (
    booking_seats["seat_numbers"]
    .apply(extract_seats)
)

booking_seats = booking_seats.explode(
    "individual_seat"
)

booking_seats = booking_seats[
    booking_seats["individual_seat"].notna()
]


# ============================================================
# 5. COUNT ACTIVE/CANCELLED OCCURRENCES
# ============================================================

trip_seat_status = (
    booking_seats
    .groupby(
        trip_keys + ["individual_seat"],
        dropna=False
    )
    .agg(
        booking_occurrences=(
            "booking_id",
            "nunique"
        ),
        cancelled_occurrences=(
            "is_cancelled",
            "sum"
        )
    )
    .reset_index()
)


trip_seat_status["active_occurrences"] = (
    trip_seat_status["booking_occurrences"]
    - trip_seat_status["cancelled_occurrences"]
)


# ============================================================
# 6. CLASSIFY TRIP-SEAT COMBINATIONS
# ============================================================

trip_seat_status["seat_status"] = np.select(
    [
        (
            trip_seat_status["active_occurrences"] == 0
        ),

        (
            (trip_seat_status["active_occurrences"] > 0)
            &
            (trip_seat_status["booking_occurrences"] > 1)
        ),

        (
            trip_seat_status["booking_occurrences"] == 1
        )
    ],
    [
        "All booking occurrences cancelled",
        "Repeated seat with active booking",
        "Single booking occurrence"
    ],
    default="Other"
)


# ============================================================
# 7. DISPLAY STATUS SUMMARY
# ============================================================

status_summary = (
    trip_seat_status
    .groupby("seat_status")
    .agg(
        trip_seat_combinations=(
            "individual_seat",
            "count"
        )
    )
    .reset_index()
)

status_summary["share"] = (
    status_summary["trip_seat_combinations"]
    / status_summary["trip_seat_combinations"].sum()
) * 100


print("\n" + "=" * 100)
print("BOOKING-LEVEL SEAT STATUS")
print("=" * 100)

display(
    status_summary.style
    .format({
        "trip_seat_combinations": "{:,.0f}",
        "share": "{:.2f}%"
    })
)


# ============================================================
# 8. REPEATED ACTIVE SEATS
# ============================================================

repeated_active = trip_seat_status[
    (
        trip_seat_status["active_occurrences"] > 0
    )
    &
    (
        trip_seat_status["booking_occurrences"] > 1
    )
].copy()


print("\nRepeated seats with at least one active booking:")
print(
    f"{len(repeated_active):,}"
)


# ============================================================
# 9. REPEATED SEATS WHERE ONE OCCURRENCE WAS CANCELLED
# ============================================================

rebooked_pattern = trip_seat_status[
    (
        trip_seat_status["booking_occurrences"] > 1
    )
    &
    (
        trip_seat_status["cancelled_occurrences"] > 0
    )
    &
    (
        trip_seat_status["active_occurrences"] > 0
    )
].copy()


print(
    "\nRepeated seats with both cancelled and active occurrences:"
)

print(
    f"{len(rebooked_pattern):,}"
)


# ============================================================
# 10. REPEATED SEATS WITH NO CANCELLATION
# ============================================================

repeated_no_cancellation = trip_seat_status[
    (
        trip_seat_status["booking_occurrences"] > 1
    )
    &
    (
        trip_seat_status["cancelled_occurrences"] == 0
    )
].copy()


print(
    "\nRepeated seats with NO cancelled occurrence:"
)

print(
    f"{len(repeated_no_cancellation):,}"
)


# ============================================================
# 11. FINAL SUMMARY
# ============================================================

print("\n" + "=" * 100)
print("FINAL SEAT RECONCILIATION SUMMARY")
print("=" * 100)

print(
    f"Total trip-seat combinations : "
    f"{len(trip_seat_status):,}"
)

print(
    f"Repeated trip-seat combinations : "
    f"{(trip_seat_status['booking_occurrences'] > 1).sum():,}"
)

print(
    f"Repeated + cancelled + active : "
    f"{len(rebooked_pattern):,}"
)

print(
    f"Repeated with NO cancellation : "
    f"{len(repeated_no_cancellation):,}"
)

print(
    f"All occurrences cancelled : "
    f""
    f"{(trip_seat_status['active_occurrences'] == 0).sum():,}"
)
# ============================================================
# CELL 19 — ACTIVE SEAT DEMAND BY TRIP
# ============================================================

print("=" * 100)
print("ACTIVE SEAT DEMAND BY TRIP")
print("=" * 100)


# ------------------------------------------------------------
# 1. USE BOOKING-LEVEL CANCELLATION FLAG
# ------------------------------------------------------------

active_booking_seats = bookings[
    ~bookings["is_cancelled"]
].copy()


# ------------------------------------------------------------
# 2. EXPLODE SEAT NUMBERS
# ------------------------------------------------------------

active_booking_seats["individual_seat"] = (
    active_booking_seats["seat_numbers"]
    .apply(extract_seats)
)

active_booking_seats = (
    active_booking_seats
    .explode("individual_seat")
)

active_booking_seats = active_booking_seats[
    active_booking_seats["individual_seat"].notna()
]


# ------------------------------------------------------------
# 3. TRIP-LEVEL ACTIVE SEAT DEMAND
# ------------------------------------------------------------

trip_keys = [
    "service",
    "journey_date",
    "dept_time",
    "coach_no"
]

active_trip_seats = (
    active_booking_seats
    .groupby(
        trip_keys,
        dropna=False
    )
    .agg(
        active_booking_records=(
            "booking_id",
            "nunique"
        ),

        active_seat_entries=(
            "individual_seat",
            "count"
        ),

        active_unique_seats=(
            "individual_seat",
            "nunique"
        ),

        revenue=(
            "final_net_amount",
            "sum"
        )
    )
    .reset_index()
)


# ------------------------------------------------------------
# 4. ADD DAY FEATURES
# ------------------------------------------------------------

active_trip_seats["day_of_week"] = (
    active_trip_seats["journey_date"]
    .dt.day_name()
)

active_trip_seats["journey_month"] = (
    active_trip_seats["journey_date"]
    .dt.to_period("M")
    .astype(str)
)


# ------------------------------------------------------------
# 5. SORT BY ACTIVE SEAT DEMAND
# ------------------------------------------------------------

active_trip_seats = (
    active_trip_seats
    .sort_values(
        "active_unique_seats",
        ascending=False
    )
    .reset_index(drop=True)
)


# ============================================================
# 6. DISPLAY TOP TRIPS
# ============================================================

print("\nTOP 30 TRIPS BY OBSERVED ACTIVE SEAT DEMAND")
print("-" * 100)

display(
    active_trip_seats[
        [
            "service",
            "journey_date",
            "dept_time",
            "coach_no",
            "active_booking_records",
            "active_seat_entries",
            "active_unique_seats",
            "revenue"
        ]
    ]
    .head(30)
    .style
    .format({
        "active_booking_records": "{:,.0f}",
        "active_seat_entries": "{:,.0f}",
        "active_unique_seats": "{:,.0f}",
        "revenue": "₹{:,.2f}"
    })
)


# ============================================================
# 7. SERVICE-LEVEL ACTIVE SEAT DEMAND
# ============================================================

service_active_seats = (
    active_trip_seats
    .groupby("service")
    .agg(
        trips=("journey_date", "count"),
        active_booking_records=(
            "active_booking_records",
            "sum"
        ),
        active_unique_seats=(
            "active_unique_seats",
            "sum"
        ),
        revenue=("revenue", "sum")
    )
    .reset_index()
)


print("\n" + "=" * 100)
print("SERVICE-LEVEL ACTIVE SEAT DEMAND")
print("=" * 100)

display(
    service_active_seats
    .sort_values(
        "active_unique_seats",
        ascending=False
    )
    .style
    .format({
        "trips": "{:,.0f}",
        "active_booking_records": "{:,.0f}",
        "active_unique_seats": "{:,.0f}",
        "revenue": "₹{:,.2f}"
    })
)


# ============================================================
# 8. VISUALIZATION — ACTIVE SEAT DEMAND BY SERVICE
# ============================================================

plt.figure(figsize=(11, 6))

plot_data = (
    service_active_seats
    .sort_values(
        "active_unique_seats",
        ascending=False
    )
)

bars = plt.bar(
    plot_data["service"],
    plot_data["active_unique_seats"]
)

plt.title(
    "Observed Active Seat Demand by Service",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Service")
plt.ylabel("Observed Active Unique Seats")

plt.xticks(
    rotation=35,
    ha="right"
)

for bar in bars:

    height = bar.get_height()

    plt.text(
        bar.get_x() + bar.get_width() / 2,
        height,
        f"{height:,.0f}",
        ha="center",
        va="bottom",
        fontsize=9
    )

plt.tight_layout()
plt.show()


# ============================================================
# 9. MONTHLY ACTIVE SEAT DEMAND
# ============================================================

monthly_active_seats = (
    active_trip_seats
    .groupby("journey_month")
    .agg(
        active_unique_seats=(
            "active_unique_seats",
            "sum"
        ),
        active_booking_records=(
            "active_booking_records",
            "sum"
        ),
        revenue=("revenue", "sum")
    )
    .reset_index()
)


print("\n" + "=" * 100)
print("MONTHLY OBSERVED ACTIVE SEAT DEMAND")
print("=" * 100)

display(
    monthly_active_seats.style
    .format({
        "active_unique_seats": "{:,.0f}",
        "active_booking_records": "{:,.0f}",
        "revenue": "₹{:,.2f}"
    })
)


# ============================================================
# 10. VISUALIZATION — MONTHLY ACTIVE SEAT DEMAND
# ============================================================

plt.figure(figsize=(15, 6))

plt.plot(
    monthly_active_seats["journey_month"],
    monthly_active_seats["active_unique_seats"],
    marker="o"
)

plt.title(
    "Monthly Observed Active Seat Demand",
    fontsize=16,
    fontweight="bold"
)

plt.xlabel("Journey Month")
plt.ylabel("Observed Active Unique Seats")

plt.xticks(
    rotation=45,
    ha="right"
)

plt.grid(
    axis="y",
    alpha=0.3
)

plt.tight_layout()
plt.show()


# ============================================================
# SAVE ACTIVE SEAT DEMAND DATASET
# ============================================================

from pathlib import Path

output_folder = Path(
    os.path.join(os.environ["SUHARA_BASE"],"analysis_ready")
)

output_folder.mkdir(
    parents=True,
    exist_ok=True
)

output_path = (
    output_folder /
    "Active_Seat_Demand_Analysis.xlsx"
)

active_trip_seats.to_excel(
    output_path,
    index=False
)

print("=" * 90)
print("ACTIVE SEAT DEMAND DATASET SAVED")
print("=" * 90)

print(f"\nFile: {output_path}")
print(f"Rows: {len(active_trip_seats):,}")
print(f"Columns: {len(active_trip_seats.columns):,}")