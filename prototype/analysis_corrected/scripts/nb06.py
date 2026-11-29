import os
# ============================================================
# SUHARA TRAVELS
# REVENUE & CANCELLATION ANALYSIS
# ============================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
import warnings

warnings.filterwarnings("ignore")

pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", 100)


# ============================================================
# CELL 1 - PROJECT PATHS
# ============================================================

BASE_DIR = Path(os.environ["SUHARA_BASE"])

CLEANED_DIR = BASE_DIR / "cleaned_data"
OUTPUT_DIR = BASE_DIR / "outputs"

REVENUE_DIR = OUTPUT_DIR / "revenue_cancellation"
PLOT_DIR = REVENUE_DIR / "plots"

REVENUE_DIR.mkdir(parents=True, exist_ok=True)
PLOT_DIR.mkdir(parents=True, exist_ok=True)

BOOKINGS_FILE = CLEANED_DIR / "Bookings_Cleaned.xlsx"
CANCELLATIONS_FILE = CLEANED_DIR / "Cancellations_Cleaned.xlsx"

print("Project folder:")
print(BASE_DIR)


# ============================================================
# CELL 2 - CHECK FILES
# ============================================================

if not BOOKINGS_FILE.exists():
    raise FileNotFoundError(
        f"Bookings file not found:\n{BOOKINGS_FILE}"
    )

if not CANCELLATIONS_FILE.exists():
    raise FileNotFoundError(
        f"Cancellations file not found:\n{CANCELLATIONS_FILE}"
    )

print("Input files found successfully.")


# ============================================================
# CELL 3 - LOAD DATA
# ============================================================

bookings = pd.read_excel(
    BOOKINGS_FILE
)

cancellations = pd.read_excel(
    CANCELLATIONS_FILE
)

print("Bookings:", bookings.shape)
print("Cancellations:", cancellations.shape)


# ============================================================
# CELL 4 - CLEAN COLUMN NAMES
# ============================================================

def clean_columns(df):

    df = df.copy()

    df.columns = (
        df.columns
        .astype(str)
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )

    return df


bookings = clean_columns(bookings)
cancellations = clean_columns(cancellations)


# ============================================================
# CELL 5 - REQUIRED COLUMN CHECK
# ============================================================

booking_required = [
    "Journey Date",
    "Number",
    "Service",
    "Fare",
    "Net Amount",
    "Final Net Amount"
]

cancellation_required = [
    "Journey Date",
    "Number",
    "Service",
    "Cancellation Charges",
    "Cancellation Revenue",
    "Cust Rfnd",
    "Net Amount",
    "Final Net Amount"
]

missing_booking = [
    c for c in booking_required
    if c not in bookings.columns
]

missing_cancellation = [
    c for c in cancellation_required
    if c not in cancellations.columns
]

if missing_booking:

    raise ValueError(
        "Missing booking columns:\n"
        + "\n".join(missing_booking)
    )

if missing_cancellation:

    raise ValueError(
        "Missing cancellation columns:\n"
        + "\n".join(missing_cancellation)
    )

print("Required columns verified.")


# ============================================================
# CELL 6 - SAFE DATE FUNCTION
# ============================================================

def safe_parse_date(value):

    if pd.isna(value):
        return pd.NaT

    if isinstance(value, pd.Timestamp):
        return value.normalize()

    text = str(value).strip()

    if text == "":
        return pd.NaT

    # Numeric values
    try:

        numeric = float(text)

        if not np.isfinite(numeric):
            return pd.NaT

    except:

        numeric = None

    if numeric is not None:

        # Excel serial date
        if 20000 <= numeric <= 100000:

            try:

                return (
                    pd.Timestamp("1899-12-30")
                    + pd.to_timedelta(
                        numeric,
                        unit="D"
                    )
                ).normalize()

            except:

                return pd.NaT

        # Unix seconds
        if (
            1_000_000_000
            <= numeric
            < 100_000_000_000
        ):

            return pd.to_datetime(
                numeric,
                unit="s",
                errors="coerce"
            )

        # Unix milliseconds
        if (
            100_000_000_000
            <= numeric
            < 100_000_000_000_000
        ):

            return pd.to_datetime(
                numeric,
                unit="ms",
                errors="coerce"
            )

        # Unix microseconds
        if (
            100_000_000_000_000
            <= numeric
            < 100_000_000_000_000_000
        ):

            return pd.to_datetime(
                numeric,
                unit="us",
                errors="coerce"
            )

        return pd.NaT

    # String formats
    formats = [
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d/%m/%y",
        "%d-%m-%y"
    ]

    for fmt in formats:

        result = pd.to_datetime(
            text,
            format=fmt,
            errors="coerce"
        )

        if pd.notna(result):
            return result.normalize()

    return pd.to_datetime(
        text,
        errors="coerce",
        dayfirst=True
    )


# ============================================================
# CELL 7 - DATE CONVERSION
# ============================================================

bookings["Journey Date"] = (
    bookings["Journey Date"]
    .apply(safe_parse_date)
)

cancellations["Journey Date"] = (
    cancellations["Journey Date"]
    .apply(safe_parse_date)
)

bookings = bookings[
    bookings["Journey Date"].notna()
].copy()

cancellations = cancellations[
    cancellations["Journey Date"].notna()
].copy()

print(
    "Booking date range:",
    bookings["Journey Date"].min(),
    "to",
    bookings["Journey Date"].max()
)

print(
    "Cancellation date range:",
    cancellations["Journey Date"].min(),
    "to",
    cancellations["Journey Date"].max()
)


# ============================================================
# CELL 8 - SERVICE STANDARDIZATION
# ============================================================

def standardize_service(value):

    if pd.isna(value):
        return pd.NA

    value = str(value).strip()

    replacements = {

        "Dindigul* to Chennai":
            "Dindigul to Chennai",

        "Chennai to Dindigul*":
            "Chennai to Dindigul",

        "Dindigul * to Chennai":
            "Dindigul to Chennai",

        "Chennai to Dindigul *":
            "Chennai to Dindigul"

    }

    return replacements.get(
        value,
        value
    )


bookings["Service"] = (
    bookings["Service"]
    .apply(standardize_service)
)

cancellations["Service"] = (
    cancellations["Service"]
    .apply(standardize_service)
)


# ============================================================
# CELL 9 - NUMERIC FINANCIAL COLUMNS
# ============================================================

booking_financial_columns = [
    "Fare",
    "Additional Fare",
    "Ext.Cmsn/Disc",
    "GST",
    "Convenience Charges",
    "Cmsn",
    "TDS Amount",
    "Offer Discount",
    "Agent Payable Amount",
    "Net Amount",
    "Tcs amount",
    "TDS 194O",
    "Final Net Amount"
]

cancellation_financial_columns = [
    "Fare",
    "Additional Fare",
    "Disc",
    "GST",
    "Convenience Charges",
    "Net Fare",
    "Cancellation Charges",
    "Cust Rfnd",
    "Agnt Rfnd",
    "Cmsn",
    "TDS Amount",
    "Offer Discount",
    "Cancellation Revenue",
    "Agent Payable Amount",
    "Net Amount",
    "Tcs amount",
    "TDS 194O",
    "Final Net Amount"
]

for col in booking_financial_columns:

    if col in bookings.columns:

        bookings[col] = pd.to_numeric(
            bookings[col],
            errors="coerce"
        )

for col in cancellation_financial_columns:

    if col in cancellations.columns:

        cancellations[col] = pd.to_numeric(
            cancellations[col],
            errors="coerce"
        )


# ============================================================
# CELL 10 - CANCELLATION LINKAGE
# ============================================================

cancel_lookup = (
    cancellations[
        [
            "Number",
            "Cancellation Charges",
            "Cust Rfnd",
            "Agnt Rfnd",
            "Cancellation Revenue"
        ]
    ]
    .drop_duplicates("Number")
    .copy()
)

cancel_lookup["Is_Cancelled"] = 1

cancel_lookup = cancel_lookup.rename(
    columns={
        "Cancellation Charges":
            "Linked_Cancellation_Charges",

        "Cust Rfnd":
            "Linked_Customer_Refund",

        "Agnt Rfnd":
            "Linked_Agent_Refund",

        "Cancellation Revenue":
            "Linked_Cancellation_Revenue"
    }
)

bookings_enriched = bookings.merge(
    cancel_lookup,
    on="Number",
    how="left"
)


# ============================================================
# CELL 11 - CREATE CANCELLATION FLAGS
# ============================================================

bookings_enriched[
    "Is_Cancelled"
] = (
    bookings_enriched[
        "Is_Cancelled"
    ]
    .fillna(0)
    .astype(int)
)

for col in [
    "Linked_Cancellation_Charges",
    "Linked_Customer_Refund",
    "Linked_Agent_Refund",
    "Linked_Cancellation_Revenue"
]:

    bookings_enriched[col] = (
        bookings_enriched[col]
        .fillna(0)
    )


# ============================================================
# CELL 12 - BOOKING-LEVEL METRICS
# ============================================================

bookings_enriched[
    "Gross_Fare"
] = (
    bookings_enriched[
        "Fare"
    ].fillna(0)
)

bookings_enriched[
    "Final_Net_Revenue"
] = (
    bookings_enriched[
        "Final Net Amount"
    ].fillna(
        bookings_enriched[
            "Net Amount"
        ]
    )
    .fillna(0)
)

bookings_enriched[
    "Effective_Revenue_After_Cancellation"
] = np.where(

    bookings_enriched[
        "Is_Cancelled"
    ] == 1,

    bookings_enriched[
        "Linked_Cancellation_Revenue"
    ],

    bookings_enriched[
        "Final_Net_Revenue"
    ]

)


# ============================================================
# CELL 13 - OVERALL REVENUE SUMMARY
# ============================================================

total_bookings = len(
    bookings_enriched
)

cancelled_bookings = (
    bookings_enriched[
        "Is_Cancelled"
    ].sum()
)

total_gross_fare = (
    bookings_enriched[
        "Gross_Fare"
    ].sum()
)

total_final_net_revenue = (
    bookings_enriched[
        "Final_Net_Revenue"
    ].sum()
)

total_cancellation_revenue = (
    bookings_enriched[
        "Linked_Cancellation_Revenue"
    ].sum()
)

cancellation_rate = (

    cancelled_bookings
    /
    total_bookings
    * 100

    if total_bookings > 0
    else np.nan
)

print("\n========== OVERALL REVENUE ==========")

print(
    "Total bookings:",
    total_bookings
)

print(
    "Cancelled bookings:",
    cancelled_bookings
)

print(
    "Cancellation rate:",
    round(
        cancellation_rate,
        2
    ),
    "%"
)

print(
    "Gross fare:",
    round(
        total_gross_fare,
        2
    )
)

print(
    "Final net revenue:",
    round(
        total_final_net_revenue,
        2
    )
)

print(
    "Cancellation revenue:",
    round(
        total_cancellation_revenue,
        2
    )
)


# ============================================================
# CELL 14 - SERVICE REVENUE ANALYSIS
# ============================================================

service_revenue = (

    bookings_enriched

    .groupby("Service")

    .agg(

        Bookings=(
            "Number",
            "nunique"
        ),

        Cancelled_Bookings=(
            "Is_Cancelled",
            "sum"
        ),

        Gross_Fare=(
            "Gross_Fare",
            "sum"
        ),

        Final_Net_Revenue=(
            "Final_Net_Revenue",
            "sum"
        ),

        Cancellation_Revenue=(
            "Linked_Cancellation_Revenue",
            "sum"
        ),

        Average_Booking_Revenue=(
            "Final_Net_Revenue",
            "mean"
        )

    )

    .reset_index()
)


service_revenue[
    "Cancellation_Rate"
] = (

    service_revenue[
        "Cancelled_Bookings"
    ]

    /

    service_revenue[
        "Bookings"
    ]

    * 100

)


service_revenue[
    "Revenue_per_Booking"
] = (

    service_revenue[
        "Final_Net_Revenue"
    ]

    /

    service_revenue[
        "Bookings"
    ]

)


print(
    "\n========== SERVICE REVENUE =========="
)

print(
    service_revenue
)


# ============================================================
# CELL 15 - DAILY REVENUE
# ============================================================

daily_revenue = (

    bookings_enriched

    .groupby(
        "Journey Date"
    )

    .agg(

        Bookings=(
            "Number",
            "nunique"
        ),

        Cancelled_Bookings=(
            "Is_Cancelled",
            "sum"
        ),

        Gross_Fare=(
            "Gross_Fare",
            "sum"
        ),

        Final_Net_Revenue=(
            "Final_Net_Revenue",
            "sum"
        ),

        Cancellation_Revenue=(
            "Linked_Cancellation_Revenue",
            "sum"
        )

    )

    .reset_index()
)


daily_revenue[
    "Cancellation_Rate"
] = np.where(

    daily_revenue[
        "Bookings"
    ] > 0,

    daily_revenue[
        "Cancelled_Bookings"
    ]
    /
    daily_revenue[
        "Bookings"
    ]
    * 100,

    np.nan

)


# ============================================================
# CELL 16 - MONTHLY REVENUE
# ============================================================

bookings_enriched[
    "Month"
] = (
    bookings_enriched[
        "Journey Date"
    ]
    .dt.to_period("M")
    .astype(str)
)

monthly_revenue = (

    bookings_enriched

    .groupby(
        [
            "Month",
            "Service"
        ]
    )

    .agg(

        Bookings=(
            "Number",
            "nunique"
        ),

        Cancelled_Bookings=(
            "Is_Cancelled",
            "sum"
        ),

        Gross_Fare=(
            "Gross_Fare",
            "sum"
        ),

        Final_Net_Revenue=(
            "Final_Net_Revenue",
            "sum"
        ),

        Cancellation_Revenue=(
            "Linked_Cancellation_Revenue",
            "sum"
        )

    )

    .reset_index()
)


monthly_revenue[
    "Cancellation_Rate"
] = np.where(

    monthly_revenue[
        "Bookings"
    ] > 0,

    monthly_revenue[
        "Cancelled_Bookings"
    ]
    /
    monthly_revenue[
        "Bookings"
    ]
    * 100,

    np.nan

)


# ============================================================
# CELL 17 - DAY OF WEEK REVENUE
# ============================================================

bookings_enriched[
    "Day_of_Week"
] = (
    bookings_enriched[
        "Journey Date"
    ]
    .dt.day_name()
)

day_order = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]

day_revenue = (

    bookings_enriched

    .groupby(
        "Day_of_Week"
    )

    .agg(

        Bookings=(
            "Number",
            "nunique"
        ),

        Cancelled_Bookings=(
            "Is_Cancelled",
            "sum"
        ),

        Final_Net_Revenue=(
            "Final_Net_Revenue",
            "sum"
        )

    )

    .reset_index()
)

day_revenue[
    "Day_of_Week"
] = pd.Categorical(
    day_revenue[
        "Day_of_Week"
    ],
    categories=day_order,
    ordered=True
)

day_revenue = (
    day_revenue
    .sort_values("Day_of_Week")
)

day_revenue[
    "Cancellation_Rate"
] = np.where(

    day_revenue[
        "Bookings"
    ] > 0,

    day_revenue[
        "Cancelled_Bookings"
    ]
    /
    day_revenue[
        "Bookings"
    ]
    * 100,

    np.nan
)


# ============================================================
# CELL 18 - CANCELLATION ANALYSIS
# ============================================================

cancellation_summary = (

    cancellations

    .groupby("Service")

    .agg(

        Cancellation_Records=(
            "Number",
            "nunique"
        ),

        Cancellation_Revenue=(
            "Cancellation Revenue",
            "sum"
        ),

        Cancellation_Charges=(
            "Cancellation Charges",
            "sum"
        ),

        Customer_Refund=(
            "Cust Rfnd",
            "sum"
        ),

        Agent_Refund=(
            "Agnt Rfnd",
            "sum"
        ),

        Average_Cancellation_Charge=(
            "Cancellation Charges",
            "mean"
        )

    )

    .reset_index()
)


print(
    "\n========== CANCELLATION SUMMARY =========="
)

print(
    cancellation_summary
)


# ============================================================
# CELL 19 - SERVICE CANCELLATION RATE
# ============================================================

service_cancellation = (

    bookings_enriched

    .groupby("Service")

    .agg(

        Total_Bookings=(
            "Number",
            "nunique"
        ),

        Cancelled_Bookings=(
            "Is_Cancelled",
            "sum"
        )

    )

    .reset_index()
)

service_cancellation[
    "Cancellation_Rate"
] = (

    service_cancellation[
        "Cancelled_Bookings"
    ]

    /

    service_cancellation[
        "Total_Bookings"
    ]

    * 100

)


# ============================================================
# CELL 20 - REVENUE PER BOOKING
# ============================================================

service_revenue[
    "Revenue_per_Booking"
] = (

    service_revenue[
        "Final_Net_Revenue"
    ]

    /

    service_revenue[
        "Bookings"
    ]

)


# ============================================================
# CELL 21 - SERVICE BUSINESS SIGNALS
# ============================================================

def revenue_signal(row):

    cancellation_rate = (
        row["Cancellation_Rate"]
    )

    revenue_per_booking = (
        row["Revenue_per_Booking"]
    )

    if (
        pd.notna(cancellation_rate)
        and cancellation_rate >= 10
    ):

        return "High Cancellation Monitoring"

    elif (
        pd.notna(revenue_per_booking)
        and revenue_per_booking > 0
    ):

        return "Revenue Monitoring"

    else:

        return "Insufficient Revenue Data"


service_revenue[
    "Business_Signal"
] = service_revenue.apply(
    revenue_signal,
    axis=1
)


# ============================================================
# CELL 22 - DAILY REVENUE PLOT
# ============================================================

plt.figure(
    figsize=(14, 7)
)

plt.plot(
    daily_revenue[
        "Journey Date"
    ],
    daily_revenue[
        "Final_Net_Revenue"
    ]
)

plt.title(
    "Daily Final Net Revenue"
)

plt.xlabel(
    "Journey Date"
)

plt.ylabel(
    "Final Net Revenue"
)

plt.tight_layout()

daily_revenue_plot = (
    PLOT_DIR /
    "Daily_Final_Net_Revenue.png"
)

plt.savefig(
    daily_revenue_plot,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ============================================================
# CELL 23 - SERVICE REVENUE PLOT
# ============================================================

service_plot = (
    service_revenue
    .sort_values(
        "Final_Net_Revenue"
    )
)

plt.figure(
    figsize=(12, 7)
)

plt.barh(
    service_plot[
        "Service"
    ],
    service_plot[
        "Final_Net_Revenue"
    ]
)

plt.xlabel(
    "Final Net Revenue"
)

plt.ylabel(
    "Service"
)

plt.title(
    "Final Net Revenue by Service"
)

plt.tight_layout()

service_revenue_plot = (
    PLOT_DIR /
    "Revenue_By_Service.png"
)

plt.savefig(
    service_revenue_plot,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ============================================================
# CELL 24 - CANCELLATION RATE BY SERVICE
# ============================================================

cancel_plot = (
    service_cancellation
    .sort_values(
        "Cancellation_Rate"
    )
)

plt.figure(
    figsize=(12, 7)
)

plt.barh(
    cancel_plot[
        "Service"
    ],
    cancel_plot[
        "Cancellation_Rate"
    ]
)

plt.xlabel(
    "Cancellation Rate (%)"
)

plt.ylabel(
    "Service"
)

plt.title(
    "Cancellation Rate by Service"
)

plt.tight_layout()

cancellation_plot = (
    PLOT_DIR /
    "Cancellation_Rate_By_Service.png"
)

plt.savefig(
    cancellation_plot,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ============================================================
# CELL 25 - DAY OF WEEK REVENUE
# ============================================================

plt.figure(
    figsize=(12, 6)
)

plt.bar(
    day_revenue[
        "Day_of_Week"
    ].astype(str),
    day_revenue[
        "Final_Net_Revenue"
    ]
)

plt.xlabel(
    "Day of Week"
)

plt.ylabel(
    "Final Net Revenue"
)

plt.title(
    "Revenue by Day of Week"
)

plt.xticks(
    rotation=30
)

plt.tight_layout()

day_revenue_plot = (
    PLOT_DIR /
    "Revenue_By_Day_Of_Week.png"
)

plt.savefig(
    day_revenue_plot,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ============================================================
# CELL 26 - MONTHLY REVENUE PLOT
# ============================================================

monthly_total = (

    monthly_revenue

    .groupby("Month")

    .agg(
        Final_Net_Revenue=(
            "Final_Net_Revenue",
            "sum"
        )
    )

    .reset_index()
)

plt.figure(
    figsize=(14, 7)
)

plt.plot(
    monthly_total[
        "Month"
    ],
    monthly_total[
        "Final_Net_Revenue"
    ],
    marker="o"
)

plt.xlabel(
    "Month"
)

plt.ylabel(
    "Final Net Revenue"
)

plt.title(
    "Monthly Final Net Revenue"
)

plt.xticks(
    rotation=45
)

plt.tight_layout()

monthly_revenue_plot = (
    PLOT_DIR /
    "Monthly_Revenue.png"
)

plt.savefig(
    monthly_revenue_plot,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ============================================================
# CELL 27 - CREATE FINAL BUSINESS SUMMARY
# ============================================================

final_business_summary = (

    service_revenue

    .merge(
        service_cancellation,
        on="Service",
        how="left",
        suffixes=(
            "_Revenue",
            "_Cancellation"
        )
    )

)


# ============================================================
# CELL 28 - SAVE COMPLETE ANALYSIS
# ============================================================

output_file = (
    REVENUE_DIR /
    "Suhara_Revenue_Cancellation_Analysis.xlsx"
)

with pd.ExcelWriter(
    output_file,
    engine="openpyxl"
) as writer:

    bookings_enriched.to_excel(
        writer,
        sheet_name="Booking Revenue",
        index=False
    )

    service_revenue.to_excel(
        writer,
        sheet_name="Service Revenue",
        index=False
    )

    cancellation_summary.to_excel(
        writer,
        sheet_name="Cancellation Summary",
        index=False
    )

    service_cancellation.to_excel(
        writer,
        sheet_name="Cancellation Rate",
        index=False
    )

    daily_revenue.to_excel(
        writer,
        sheet_name="Daily Revenue",
        index=False
    )

    monthly_revenue.to_excel(
        writer,
        sheet_name="Monthly Revenue",
        index=False
    )

    day_revenue.to_excel(
        writer,
        sheet_name="Day Revenue",
        index=False
    )

    final_business_summary.to_excel(
        writer,
        sheet_name="Business Summary",
        index=False
    )

print(
    "\nAnalysis saved:"
)

print(
    output_file
)


# ============================================================
# CELL 29 - SAVE CSV SUMMARY
# ============================================================

summary_csv = (
    REVENUE_DIR /
    "Suhara_Service_Revenue_Summary.csv"
)

final_business_summary.to_csv(
    summary_csv,
    index=False
)

print(
    "CSV saved:"
)

print(
    summary_csv
)


# ============================================================
# CELL 30 - FINAL OUTPUT
# ============================================================

print("\n")
print("=" * 70)
print("SUHARA TRAVELS - REVENUE & CANCELLATION ANALYSIS COMPLETE")
print("=" * 70)

print(
    "\nTotal bookings:",
    total_bookings
)

print(
    "Cancelled bookings:",
    cancelled_bookings
)

print(
    "Overall cancellation rate:",
    round(
        cancellation_rate,
        2
    ),
    "%"
)

print(
    "Final net revenue:",
    round(
        total_final_net_revenue,
        2
    )
)

print(
    "\nOutput folder:"
)

print(
    REVENUE_DIR
)

print(
    "\nMain file:"
)

print(
    output_file
)

print(
    "\nDONE!"
)

print("=" * 70)