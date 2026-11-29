import os
# ============================================================
# SUHARA TRAVELS
# OCCUPANCY & CAPACITY ANALYSIS
# ============================================================
#
# PURPOSE
# ------------------------------------------------------------
# 1. Load cleaned bookings and cancellations
# 2. Safely handle mixed date formats
# 3. Analyze seat-number structure
# 4. Determine observed bus capacity
# 5. Link cancellations with bookings
# 6. Calculate net active seats
# 7. Calculate historical occupancy
# 8. Analyze occupancy by service/day/month
# 9. Load demand forecasts
# 10. Calculate expected future occupancy
# 11. Generate utilization flags
# 12. Save Excel + CSV + PNG outputs
#
# IMPORTANT
# ------------------------------------------------------------
# - No arbitrary bus capacity is assumed.
# - Missing service dates are NOT treated as zero demand.
# - Original files are not modified.
# - Cancellation linkage uses Number.
# - Capacity is inferred only from observed seat numbers.
# ============================================================


# ============================================================
# CELL 1 - IMPORT LIBRARIES
# ============================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from datetime import datetime, date
import re
import warnings

warnings.filterwarnings("ignore")

pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", 100)

print("Libraries loaded successfully.")


# ============================================================
# CELL 2 - PROJECT PATHS
# ============================================================

BASE_DIR = Path(os.environ["SUHARA_BASE"])

CLEANED_DIR = BASE_DIR / "cleaned_data"
OUTPUT_DIR = BASE_DIR / "outputs"

OCCUPANCY_DIR = OUTPUT_DIR / "occupancy"
PLOT_DIR = OCCUPANCY_DIR / "plots"

OCCUPANCY_DIR.mkdir(parents=True, exist_ok=True)
PLOT_DIR.mkdir(parents=True, exist_ok=True)

BOOKINGS_FILE = (
    CLEANED_DIR / "Bookings_Cleaned.xlsx"
)

CANCELLATIONS_FILE = (
    CLEANED_DIR / "Cancellations_Cleaned.xlsx"
)

print("Project folder:")
print(BASE_DIR)

print("\nBookings:")
print(BOOKINGS_FILE)

print("\nCancellations:")
print(CANCELLATIONS_FILE)


# ============================================================
# CELL 3 - CHECK FILES
# ============================================================

if not BOOKINGS_FILE.exists():
    raise FileNotFoundError(
        f"Bookings file not found:\n{BOOKINGS_FILE}"
    )

if not CANCELLATIONS_FILE.exists():
    raise FileNotFoundError(
        f"Cancellations file not found:\n{CANCELLATIONS_FILE}"
    )

print("\nBoth input files found successfully.")


# ============================================================
# CELL 4 - LOAD DATA
# ============================================================

bookings = pd.read_excel(
    BOOKINGS_FILE
)

cancellations = pd.read_excel(
    CANCELLATIONS_FILE
)

print("Bookings shape:", bookings.shape)
print("Cancellations shape:", cancellations.shape)


# ============================================================
# CELL 5 - CLEAN COLUMN NAMES
# ============================================================

def clean_column_names(df):

    df = df.copy()

    df.columns = (
        df.columns
        .astype(str)
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )

    return df


bookings = clean_column_names(bookings)
cancellations = clean_column_names(cancellations)

print("Column names cleaned.")


# ============================================================
# CELL 6 - VERIFY REQUIRED COLUMNS
# ============================================================

required_booking_columns = [
    "Journey Date",
    "Number",
    "Service",
    "Coach No",
    "Seat Numbers"
]

required_cancellation_columns = [
    "Journey Date",
    "Number",
    "Service",
    "Coach No",
    "Seat Numbers"
]

missing_booking_columns = [
    col
    for col in required_booking_columns
    if col not in bookings.columns
]

missing_cancellation_columns = [
    col
    for col in required_cancellation_columns
    if col not in cancellations.columns
]

if missing_booking_columns:

    raise ValueError(
        "Missing columns in Bookings:\n"
        + "\n".join(missing_booking_columns)
    )

if missing_cancellation_columns:

    raise ValueError(
        "Missing columns in Cancellations:\n"
        + "\n".join(missing_cancellation_columns)
    )

print("Required columns verified.")


# ============================================================
# CELL 7 - SAFE DATE PARSER
# ============================================================
#
# THIS FIXES THE OutOfBoundsDatetime ERROR.
#
# It supports:
#   1. Excel serial dates
#   2. DD/MM/YYYY
#   3. YYYY-MM-DD
#   4. datetime objects
#   5. Unix seconds
#   6. Unix milliseconds
#   7. Unix microseconds
#   8. Unix nanoseconds
#
# Invalid values become NaT instead of crashing.
# ============================================================

def safe_parse_date(value):

    # --------------------------------------------------------
    # Missing value
    # --------------------------------------------------------

    if pd.isna(value):
        return pd.NaT

    # --------------------------------------------------------
    # Already a datetime
    # --------------------------------------------------------

    if isinstance(value, pd.Timestamp):
        return value.normalize()

    if isinstance(value, datetime):
        return pd.Timestamp(value).normalize()

    if isinstance(value, date):
        return pd.Timestamp(value)

    # --------------------------------------------------------
    # Convert text representation
    # --------------------------------------------------------

    text = str(value).strip()

    if text == "":
        return pd.NaT

    # --------------------------------------------------------
    # Numeric detection
    # --------------------------------------------------------

    numeric_value = None

    try:

        numeric_value = float(text)

        if not np.isfinite(numeric_value):
            numeric_value = None

    except:

        numeric_value = None

    # --------------------------------------------------------
    # Numeric date handling
    # --------------------------------------------------------

    if numeric_value is not None:

        # Excel serial date
        #
        # Normal Excel dates for your dataset are around
        # 45,000 - 50,000.
        #
        # We deliberately restrict the range so huge numbers
        # cannot cause OutOfBoundsDatetime.
        if (
            20000
            <= numeric_value
            <= 100000
        ):

            try:

                return (
                    pd.Timestamp("1899-12-30")
                    +
                    pd.to_timedelta(
                        numeric_value,
                        unit="D"
                    )
                ).normalize()

            except:

                return pd.NaT

        # ----------------------------------------------------
        # Unix timestamp in seconds
        # ----------------------------------------------------

        if (
            1_000_000_000
            <= numeric_value
            < 100_000_000_000
        ):

            try:

                result = pd.to_datetime(
                    numeric_value,
                    unit="s",
                    errors="coerce"
                )

                if pd.notna(result):
                    return result.normalize()

            except:
                pass

        # ----------------------------------------------------
        # Unix timestamp in milliseconds
        # ----------------------------------------------------

        if (
            100_000_000_000
            <= numeric_value
            < 100_000_000_000_000
        ):

            try:

                result = pd.to_datetime(
                    numeric_value,
                    unit="ms",
                    errors="coerce"
                )

                if pd.notna(result):
                    return result.normalize()

            except:
                pass

        # ----------------------------------------------------
        # Unix timestamp in microseconds
        # ----------------------------------------------------

        if (
            100_000_000_000_000
            <= numeric_value
            < 100_000_000_000_000_000
        ):

            try:

                result = pd.to_datetime(
                    numeric_value,
                    unit="us",
                    errors="coerce"
                )

                if pd.notna(result):
                    return result.normalize()

            except:
                pass

        # ----------------------------------------------------
        # Unix timestamp in nanoseconds
        # ----------------------------------------------------

        if (
            100_000_000_000_000_000
            <= numeric_value
            < 10_000_000_000_000_000_000
        ):

            try:

                result = pd.to_datetime(
                    numeric_value,
                    unit="ns",
                    errors="coerce"
                )

                if pd.notna(result):
                    return result.normalize()

            except:
                pass

        # ----------------------------------------------------
        # If numeric but unsupported, don't force it.
        # ----------------------------------------------------

        return pd.NaT

    # --------------------------------------------------------
    # Text date formats
    # --------------------------------------------------------

    date_formats = [
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d/%m/%y",
        "%d-%m-%y"
    ]

    for fmt in date_formats:

        try:

            result = pd.to_datetime(
                text,
                format=fmt,
                errors="coerce"
            )

            if pd.notna(result):
                return result.normalize()

        except:
            continue

    # --------------------------------------------------------
    # Final safe fallback
    # --------------------------------------------------------

    try:

        result = pd.to_datetime(
            text,
            errors="coerce",
            dayfirst=True
        )

        if pd.notna(result):
            return result.normalize()

    except:
        pass

    return pd.NaT


# ============================================================
# CELL 8 - APPLY SAFE DATE PARSER
# ============================================================

print("Converting Booking Journey Date...")

bookings["Journey Date"] = (
    bookings["Journey Date"]
    .apply(safe_parse_date)
)

print("Converting Cancellation Journey Date...")

cancellations["Journey Date"] = (
    cancellations["Journey Date"]
    .apply(safe_parse_date)
)

print("\nDate conversion completed successfully.")


# ============================================================
# CELL 9 - DATE QUALITY CHECK
# ============================================================

print("\n========== DATE QUALITY ==========")

print(
    "Bookings missing dates:",
    bookings["Journey Date"].isna().sum()
)

print(
    "Cancellations missing dates:",
    cancellations["Journey Date"].isna().sum()
)

print(
    "Bookings date range:",
    bookings["Journey Date"].min(),
    "to",
    bookings["Journey Date"].max()
)

print(
    "Cancellations date range:",
    cancellations["Journey Date"].min(),
    "to",
    cancellations["Journey Date"].max()
)


# ============================================================
# CELL 10 - REMOVE ONLY INVALID DATE RECORDS FOR ANALYSIS
# ============================================================
#
# IMPORTANT:
# We don't modify the original Excel file.
#
# Records with invalid Journey Date cannot participate in
# journey-date based occupancy analysis.
# ============================================================

invalid_booking_dates = bookings[
    bookings["Journey Date"].isna()
].copy()

invalid_cancellation_dates = cancellations[
    cancellations["Journey Date"].isna()
].copy()

print(
    "Bookings with invalid dates:",
    len(invalid_booking_dates)
)

print(
    "Cancellations with invalid dates:",
    len(invalid_cancellation_dates)
)

bookings_analysis = bookings[
    bookings["Journey Date"].notna()
].copy()

cancellations_analysis = cancellations[
    cancellations["Journey Date"].notna()
].copy()

print(
    "\nBookings available for occupancy analysis:",
    len(bookings_analysis)
)

print(
    "Cancellations available for occupancy analysis:",
    len(cancellations_analysis)
)


# ============================================================
# CELL 11 - STANDARDIZE IMPORTANT TEXT COLUMNS
# ============================================================

text_columns = [
    "Service",
    "From/To",
    "Coach No",
    "Seat Numbers",
    "Number",
    "GDS PNR Number"
]

for col in text_columns:

    if col in bookings_analysis.columns:

        bookings_analysis[col] = (
            bookings_analysis[col]
            .astype("string")
            .str.strip()
        )

    if col in cancellations_analysis.columns:

        cancellations_analysis[col] = (
            cancellations_analysis[col]
            .astype("string")
            .str.strip()
        )


# ============================================================
# CELL 12 - STANDARDIZE SERVICE NAMES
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


bookings_analysis["Service"] = (
    bookings_analysis["Service"]
    .apply(standardize_service)
)

cancellations_analysis["Service"] = (
    cancellations_analysis["Service"]
    .apply(standardize_service)
)

print("Services found:")

print(
    sorted(
        bookings_analysis["Service"]
        .dropna()
        .unique()
    )
)


# ============================================================
# CELL 13 - BASIC DATA QUALITY
# ============================================================

print("\n========== BOOKINGS ==========")

print(
    "Rows:",
    len(bookings_analysis)
)

print(
    "Duplicate rows:",
    bookings_analysis.duplicated().sum()
)

print(
    "Duplicate Number:",
    bookings_analysis["Number"]
    .duplicated()
    .sum()
)

print(
    "Missing Service:",
    bookings_analysis["Service"]
    .isna()
    .sum()
)

print(
    "Missing Coach No:",
    bookings_analysis["Coach No"]
    .isna()
    .sum()
)

print(
    "Missing Seat Numbers:",
    bookings_analysis["Seat Numbers"]
    .isna()
    .sum()
)


print("\n========== CANCELLATIONS ==========")

print(
    "Rows:",
    len(cancellations_analysis)
)

print(
    "Duplicate rows:",
    cancellations_analysis.duplicated().sum()
)

print(
    "Duplicate Number:",
    cancellations_analysis["Number"]
    .duplicated()
    .sum()
)


# ============================================================
# CELL 14 - INSPECT RAW SEAT NUMBERS
# ============================================================

print("\n========== SAMPLE SEAT NUMBERS ==========")

print(
    bookings_analysis[
        "Seat Numbers"
    ]
    .dropna()
    .head(30)
    .to_string(index=False)
)


# ============================================================
# CELL 15 - SEAT PARSER
# ============================================================

def parse_seat_numbers(value):

    if pd.isna(value):
        return []

    text = str(value).strip()
    text = re.sub(r'\s*,?\s*\d+\s*seats?\s*$', '', text, flags=re.I)

    if text == "":
        return []

    # Normalize common separators
    text = re.sub(
        r"[;/|]+",
        ",",
        text
    )

    # Handle spaces
    text = re.sub(
        r"\s+",
        ",",
        text
    )

    parts = [
        part.strip()
        for part in text.split(",")
        if part.strip()
    ]

    seats = []

    for part in parts:

        # Numeric seat
        if re.fullmatch(
            r"\d+(?:\.0)?",
            part
        ):

            try:

                seats.append(
                    str(
                        int(
                            float(part)
                        )
                    )
                )

            except:

                seats.append(part)

        else:

            seats.append(part)

    return seats


# ============================================================
# CELL 16 - PARSE SEATS
# ============================================================

bookings_analysis[
    "Parsed Seats"
] = (
    bookings_analysis[
        "Seat Numbers"
    ]
    .apply(parse_seat_numbers)
)

cancellations_analysis[
    "Parsed Seats"
] = (
    cancellations_analysis[
        "Seat Numbers"
    ]
    .apply(parse_seat_numbers)
)

bookings_analysis[
    "Seat Count"
] = (
    bookings_analysis[
        "Parsed Seats"
    ]
    .apply(len)
)

cancellations_analysis[
    "Seat Count"
] = (
    cancellations_analysis[
        "Parsed Seats"
    ]
    .apply(len)
)


# ============================================================
# CELL 17 - SEAT COUNT CHECK
# ============================================================

print(
    "Single-seat bookings:",
    (
        bookings_analysis["Seat Count"] == 1
    ).sum()
)

print(
    "Multi-seat bookings:",
    (
        bookings_analysis["Seat Count"] > 1
    ).sum()
)

print(
    "Bookings with zero parsed seats:",
    (
        bookings_analysis["Seat Count"] == 0
    ).sum()
)


# ============================================================
# CELL 18 - NUMERIC SEAT ANALYSIS
# ============================================================

numeric_seats = []

for seat_list in bookings_analysis[
    "Parsed Seats"
]:

    for seat in seat_list:

        if re.fullmatch(
            r"\d+",
            str(seat)
        ):

            numeric_seats.append(
                int(seat)
            )


if numeric_seats:

    numeric_seat_series = pd.Series(
        numeric_seats
    )

    print(
        "Minimum observed seat:",
        numeric_seat_series.min()
    )

    print(
        "Maximum observed seat:",
        numeric_seat_series.max()
    )

    print(
        "Unique observed numeric seats:",
        numeric_seat_series.nunique()
    )

else:

    print(
        "No numeric seat structure identified."
    )


# ============================================================
# CELL 19 - BUILD COACH/SEAT TABLE
# ============================================================

coach_seat_records = []

for _, row in bookings_analysis.iterrows():

    coach = row["Coach No"]

    if pd.isna(coach):
        continue

    for seat in row["Parsed Seats"]:

        coach_seat_records.append({

            "Coach No": str(coach),

            "Seat": str(seat)

        })


if len(coach_seat_records) > 0:

    coach_seats = pd.DataFrame(
        coach_seat_records
    )

    coach_seats = (
        coach_seats
        .drop_duplicates(
            ["Coach No", "Seat"]
        )
    )

else:

    coach_seats = pd.DataFrame(
        columns=[
            "Coach No",
            "Seat"
        ]
    )


# ============================================================
# CELL 20 - OBSERVED CAPACITY BY COACH
# ============================================================

if len(coach_seats) > 0:

    coach_capacity = (
        coach_seats
        .groupby("Coach No")
        .size()
        .reset_index(
            name="Observed_Capacity"
        )
    )

else:

    coach_capacity = pd.DataFrame(
        columns=[
            "Coach No",
            "Observed_Capacity"
        ]
    )


print(
    "\n========== COACH CAPACITY =========="
)

print(
    coach_capacity
    .sort_values(
        "Observed_Capacity",
        ascending=False
    )
    .head(50)
)


# ============================================================
# CELL 21 - SERVICE + COACH + SEAT STRUCTURE
# ============================================================

service_coach_seat_records = []

for _, row in bookings_analysis.iterrows():

    service = row["Service"]
    coach = row["Coach No"]

    if pd.isna(service) or pd.isna(coach):
        continue

    for seat in row["Parsed Seats"]:

        service_coach_seat_records.append({

            "Service": str(service),

            "Coach No": str(coach),

            "Seat": str(seat)

        })


if len(service_coach_seat_records) > 0:

    service_coach_seats = pd.DataFrame(
        service_coach_seat_records
    )

    service_coach_seats = (
        service_coach_seats
        .drop_duplicates(
            [
                "Service",
                "Coach No",
                "Seat"
            ]
        )
    )

else:

    service_coach_seats = pd.DataFrame(
        columns=[
            "Service",
            "Coach No",
            "Seat"
        ]
    )


# ============================================================
# CELL 22 - OBSERVED CAPACITY BY SERVICE + COACH
# ============================================================

if len(service_coach_seats) > 0:

    service_coach_capacity = (
        service_coach_seats
        .groupby(
            [
                "Service",
                "Coach No"
            ]
        )
        .size()
        .reset_index(
            name="Observed_Capacity"
        )
    )

else:

    service_coach_capacity = pd.DataFrame(
        columns=[
            "Service",
            "Coach No",
            "Observed_Capacity"
        ]
    )


print(
    "\n========== SERVICE + COACH CAPACITY =========="
)

print(
    service_coach_capacity
    .sort_values(
        [
            "Service",
            "Observed_Capacity"
        ],
        ascending=[
            True,
            False
        ]
    )
    .head(100)
)


# ============================================================
# CELL 23 - CAPACITY CONSISTENCY
# ============================================================

if len(service_coach_capacity) > 0:

    capacity_consistency = (
        service_coach_capacity
        .groupby("Service")[
            "Observed_Capacity"
        ]
        .agg(
            Minimum_Capacity="min",
            Maximum_Capacity="max",
            Median_Capacity="median",
            Unique_Capacity_Values="nunique"
        )
        .reset_index()
    )

else:

    capacity_consistency = pd.DataFrame(
        columns=[
            "Service",
            "Minimum_Capacity",
            "Maximum_Capacity",
            "Median_Capacity",
            "Unique_Capacity_Values"
        ]
    )


print(
    "\n========== CAPACITY CONSISTENCY =========="
)

print(
    capacity_consistency
)


# ============================================================
# CELL 24 - IDENTIFY RELIABLE SERVICE CAPACITY
# ============================================================
#
# A service is considered stable only when all observed
# service/coach capacity values are identical.
#
# We do NOT invent capacity.
# ============================================================

if len(capacity_consistency) > 0:

    reliable_capacity = (
        capacity_consistency[
            capacity_consistency[
                "Unique_Capacity_Values"
            ] == 1
        ]
        .copy()
    )

    reliable_capacity[
        "Capacity"
    ] = (
        reliable_capacity[
            "Median_Capacity"
        ]
        .round()
        .astype(int)
    )

else:

    reliable_capacity = pd.DataFrame(
        columns=[
            "Service",
            "Capacity"
        ]
    )


print(
    "\n========== RELIABLE SERVICE CAPACITY =========="
)

print(
    reliable_capacity[
        [
            "Service",
            "Capacity"
        ]
    ]
)


# ============================================================
# CELL 25 - SAVE CAPACITY AUDIT
# ============================================================

capacity_audit_file = (
    OCCUPANCY_DIR
    / "Suhara_Capacity_Audit.xlsx"
)

with pd.ExcelWriter(
    capacity_audit_file,
    engine="openpyxl"
) as writer:

    coach_capacity.to_excel(
        writer,
        sheet_name="Coach Capacity",
        index=False
    )

    service_coach_capacity.to_excel(
        writer,
        sheet_name="Service Coach Capacity",
        index=False
    )

    capacity_consistency.to_excel(
        writer,
        sheet_name="Capacity Consistency",
        index=False
    )

    reliable_capacity.to_excel(
        writer,
        sheet_name="Reliable Capacity",
        index=False
    )

print(
    "\nCapacity audit saved:"
)

print(
    capacity_audit_file
)


# ============================================================
# CELL 26 - CANCELLATION LOOKUP
# ============================================================

cancel_lookup = (
    cancellations_analysis[
        [
            "Number",
            "Seat Count"
        ]
    ]
    .drop_duplicates(
        "Number"
    )
    .copy()
)

cancel_lookup = cancel_lookup.rename(
    columns={
        "Seat Count":
            "Cancelled_Seat_Count"
    }
)

print(
    "Cancellation records available:",
    len(cancel_lookup)
)


# ============================================================
# CELL 27 - LINK CANCELLATIONS TO BOOKINGS
# ============================================================

occupancy_data = bookings_analysis.copy()

occupancy_data = occupancy_data.merge(
    cancel_lookup,
    on="Number",
    how="left"
)

occupancy_data[
    "Cancelled_Seat_Count"
] = (
    occupancy_data[
        "Cancelled_Seat_Count"
    ]
    .fillna(0)
)


# ============================================================
# CELL 28 - CALCULATE SEAT METRICS
# ============================================================

occupancy_data[
    "Gross_Booked_Seats"
] = (
    occupancy_data[
        "Seat Count"
    ]
)

occupancy_data[
    "Cancelled_Seats"
] = (
    occupancy_data[
        "Cancelled_Seat_Count"
    ]
)

occupancy_data[
    "Net_Active_Seats"
] = (
    occupancy_data[
        "Gross_Booked_Seats"
    ]
    -
    occupancy_data[
        "Cancelled_Seats"
    ]
)

occupancy_data[
    "Net_Active_Seats"
] = (
    occupancy_data[
        "Net_Active_Seats"
    ]
    .clip(lower=0)
)


# ============================================================
# CELL 29 - CREATE TRIP-LEVEL DATA
# ============================================================
#
# Trip grain:
#
# Journey Date + Service + Coach No
# ============================================================

trip_group_columns = [
    "Journey Date",
    "Service",
    "Coach No"
]

trip_occupancy = (
    occupancy_data
    .groupby(
        trip_group_columns,
        dropna=False
    )
    .agg(

        Gross_Booked_Seats=(
            "Gross_Booked_Seats",
            "sum"
        ),

        Cancelled_Seats=(
            "Cancelled_Seats",
            "sum"
        ),

        Net_Active_Seats=(
            "Net_Active_Seats",
            "sum"
        ),

        Booking_Count=(
            "Number",
            "nunique"
        )

    )
    .reset_index()
)


print(
    "\nTrip-level records:",
    len(trip_occupancy)
)


# ============================================================
# CELL 30 - MERGE OBSERVED CAPACITY
# ============================================================

trip_occupancy = trip_occupancy.merge(

    service_coach_capacity,

    on=[
        "Service",
        "Coach No"
    ],

    how="left"
)

trip_occupancy = (
    trip_occupancy
    .rename(
        columns={
            "Observed_Capacity":
                "Capacity"
        }
    )
)


# ============================================================
# CELL 31 - VALIDATE CAPACITY
# ============================================================

trip_occupancy[
    "Capacity_Valid"
] = (

    trip_occupancy[
        "Capacity"
    ].notna()

    &

    (
        trip_occupancy[
            "Capacity"
        ] > 0
    )

)


trip_occupancy[
    "Seats_Exceed_Capacity"
] = (

    trip_occupancy[
        "Net_Active_Seats"
    ]

    >

    trip_occupancy[
        "Capacity"
    ]

)


print(
    "Trips with valid capacity:",
    trip_occupancy[
        "Capacity_Valid"
    ].sum()
)

print(
    "Trips with unknown capacity:",
    (
        ~trip_occupancy[
            "Capacity_Valid"
        ]
    ).sum()
)

print(
    "Trips where seats exceed capacity:",
    trip_occupancy[
        "Seats_Exceed_Capacity"
    ].sum()
)


# ============================================================
# CELL 32 - CALCULATE HISTORICAL OCCUPANCY
# ============================================================

trip_occupancy[
    "Occupancy_Rate"
] = np.nan

valid_occupancy = (

    trip_occupancy[
        "Capacity_Valid"
    ]

    &

    ~trip_occupancy[
        "Seats_Exceed_Capacity"
    ]

)


trip_occupancy.loc[
    valid_occupancy,
    "Occupancy_Rate"
] = (

    trip_occupancy.loc[
        valid_occupancy,
        "Net_Active_Seats"
    ]

    /

    trip_occupancy.loc[
        valid_occupancy,
        "Capacity"
    ]

)


trip_occupancy[
    "Occupancy_Percentage"
] = (

    trip_occupancy[
        "Occupancy_Rate"
    ]

    * 100

)


# ============================================================
# CELL 33 - OCCUPANCY CATEGORY
# ============================================================

def occupancy_category(value):

    if pd.isna(value):

        return "Capacity Unknown"

    if value < 50:

        return "Under-utilized"

    elif value < 75:

        return "Moderate"

    elif value < 90:

        return "High"

    else:

        return "Very High"


trip_occupancy[
    "Occupancy_Category"
] = (

    trip_occupancy[
        "Occupancy_Percentage"
    ]
    .apply(
        occupancy_category
    )
)


# ============================================================
# CELL 34 - TIME FEATURES
# ============================================================

trip_occupancy[
    "Day_of_Week"
] = (
    trip_occupancy[
        "Journey Date"
    ]
    .dt.day_name()
)

trip_occupancy[
    "Month"
] = (
    trip_occupancy[
        "Journey Date"
    ]
    .dt.to_period("M")
    .astype(str)
)

trip_occupancy[
    "Month_Name"
] = (
    trip_occupancy[
        "Journey Date"
    ]
    .dt.strftime("%b")
)

trip_occupancy[
    "Year"
] = (
    trip_occupancy[
        "Journey Date"
    ]
    .dt.year
)


# ============================================================
# CELL 35 - SERVICE OCCUPANCY SUMMARY
# ============================================================

service_occupancy_summary = (

    trip_occupancy

    .groupby("Service")

    .agg(

        Trips=(
            "Journey Date",
            "count"
        ),

        Valid_Capacity_Trips=(
            "Capacity_Valid",
            "sum"
        ),

        Average_Gross_Booked=(
            "Gross_Booked_Seats",
            "mean"
        ),

        Average_Cancelled=(
            "Cancelled_Seats",
            "mean"
        ),

        Average_Net_Active_Seats=(
            "Net_Active_Seats",
            "mean"
        ),

        Average_Capacity=(
            "Capacity",
            "mean"
        ),

        Average_Occupancy=(
            "Occupancy_Percentage",
            "mean"
        ),

        Median_Occupancy=(
            "Occupancy_Percentage",
            "median"
        ),

        Minimum_Occupancy=(
            "Occupancy_Percentage",
            "min"
        ),

        Maximum_Occupancy=(
            "Occupancy_Percentage",
            "max"
        )

    )

    .reset_index()
)


print(
    "\n========== SERVICE OCCUPANCY =========="
)

print(
    service_occupancy_summary
)


# ============================================================
# CELL 36 - DAY-OF-WEEK ANALYSIS
# ============================================================

day_order = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]

day_occupancy = (

    trip_occupancy

    .groupby(
        [
            "Service",
            "Day_of_Week"
        ]
    )

    .agg(

        Trips=(
            "Journey Date",
            "count"
        ),

        Average_Net_Seats=(
            "Net_Active_Seats",
            "mean"
        ),

        Average_Occupancy=(
            "Occupancy_Percentage",
            "mean"
        ),

        Median_Occupancy=(
            "Occupancy_Percentage",
            "median"
        )

    )

    .reset_index()
)


day_occupancy[
    "Day_of_Week"
] = pd.Categorical(

    day_occupancy[
        "Day_of_Week"
    ],

    categories=day_order,

    ordered=True

)


day_occupancy = (
    day_occupancy
    .sort_values(
        [
            "Service",
            "Day_of_Week"
        ]
    )
)


# ============================================================
# CELL 37 - MONTHLY ANALYSIS
# ============================================================

monthly_occupancy = (

    trip_occupancy

    .groupby(
        [
            "Service",
            "Month"
        ]
    )

    .agg(

        Trips=(
            "Journey Date",
            "count"
        ),

        Average_Net_Seats=(
            "Net_Active_Seats",
            "mean"
        ),

        Average_Capacity=(
            "Capacity",
            "mean"
        ),

        Average_Occupancy=(
            "Occupancy_Percentage",
            "mean"
        )

    )

    .reset_index()
)


# ============================================================
# CELL 38 - UNDER-UTILIZED TRIPS
# ============================================================

underutilized_trips = (

    trip_occupancy[
        trip_occupancy[
            "Occupancy_Percentage"
        ] < 50
    ]

    .copy()

    .sort_values(
        "Occupancy_Percentage"
    )

)


print(
    "\nUnder-utilized trips:",
    len(underutilized_trips)
)


# ============================================================
# CELL 39 - HIGH UTILIZATION TRIPS
# ============================================================

high_utilization_trips = (

    trip_occupancy[
        trip_occupancy[
            "Occupancy_Percentage"
        ] >= 90
    ]

    .copy()

    .sort_values(
        "Occupancy_Percentage",
        ascending=False
    )

)


print(
    "High-utilization trips:",
    len(high_utilization_trips)
)


# ============================================================
# CELL 40 - SERVICE BUSINESS SUMMARY
# ============================================================

business_summary = (
    service_occupancy_summary
    .copy()
)


underutilized_counts = (

    trip_occupancy

    .groupby("Service")[
        "Occupancy_Percentage"
    ]

    .apply(
        lambda x:
        (x < 50).sum()
    )

)


high_utilization_counts = (

    trip_occupancy

    .groupby("Service")[
        "Occupancy_Percentage"
    ]

    .apply(
        lambda x:
        (x >= 90).sum()
    )

)


business_summary[
    "Under_Utilized_Trips"
] = (

    business_summary[
        "Service"
    ]

    .map(
        underutilized_counts
    )

    .fillna(0)

    .astype(int)

)


business_summary[
    "High_Utilization_Trips"
] = (

    business_summary[
        "Service"
    ]

    .map(
        high_utilization_counts
    )

    .fillna(0)

    .astype(int)

)


# ============================================================
# CELL 41 - FIND FORECAST FILE
# ============================================================

forecast_candidates = [

    OUTPUT_DIR /
    "Suhara_Demand_Forecasts.xlsx",

    OUTPUT_DIR /
    "forecasting" /
    "Suhara_Demand_Forecasts.xlsx",

    BASE_DIR /
    "outputs" /
    "Suhara_Demand_Forecasts.xlsx"

]

forecast_file = None

for candidate in forecast_candidates:

    if candidate.exists():

        forecast_file = candidate

        break


if forecast_file is not None:

    print(
        "\nForecast file found:"
    )

    print(
        forecast_file
    )

else:

    print(
        "\nForecast file was not found."
    )

    print(
        "Historical occupancy analysis will still be completed."
    )


# ============================================================
# CELL 42 - READ FORECAST FILE
# ============================================================

forecast_with_capacity = None

if forecast_file is not None:

    forecast_excel = pd.ExcelFile(
        forecast_file
    )

    print(
        "\nForecast sheets:"
    )

    print(
        forecast_excel.sheet_names
    )

    forecast_frames = []

    for sheet in forecast_excel.sheet_names:

        temp = pd.read_excel(
            forecast_file,
            sheet_name=sheet
        )

        if len(temp) > 0:

            temp[
                "Source_Sheet"
            ] = sheet

            forecast_frames.append(
                temp
            )

    if forecast_frames:

        forecast_raw = pd.concat(
            forecast_frames,
            ignore_index=True
        )

    else:

        forecast_raw = pd.DataFrame()

    print(
        "\nForecast rows:",
        len(forecast_raw)
    )


# ============================================================
# CELL 43 - IDENTIFY FORECAST COLUMNS
# ============================================================

if (
    forecast_file is not None
    and len(forecast_raw) > 0
):

    print(
        "\nForecast columns:"
    )

    print(
        forecast_raw.columns.tolist()
    )


# ============================================================
# CELL 44 - PREPARE FORECAST DATA
# ============================================================

if (
    forecast_file is not None
    and len(forecast_raw) > 0
):

    date_candidates = [
        "Journey Date",
        "Forecast Date",
        "Date",
        "ds"
    ]

    service_candidates = [
        "Service",
        "service"
    ]

    demand_candidates = [
        "Forecast",
        "Forecasted Demand",
        "Predicted Demand",
        "Predicted",
        "Demand Forecast",
        "yhat"
    ]

    forecast_date_col = None

    for col in date_candidates:

        if col in forecast_raw.columns:

            forecast_date_col = col
            break


    forecast_service_col = None

    for col in service_candidates:

        if col in forecast_raw.columns:

            forecast_service_col = col
            break


    forecast_demand_col = None

    for col in demand_candidates:

        if col in forecast_raw.columns:

            forecast_demand_col = col
            break


    print(
        "Forecast date column:",
        forecast_date_col
    )

    print(
        "Forecast service column:",
        forecast_service_col
    )

    print(
        "Forecast demand column:",
        forecast_demand_col
    )


# ============================================================
# CELL 45 - CREATE STANDARD FORECAST DATASET
# ============================================================

if (

    forecast_file is not None

    and len(forecast_raw) > 0

    and forecast_date_col is not None

    and forecast_service_col is not None

    and forecast_demand_col is not None

):

    forecast = pd.DataFrame()

    forecast[
        "Forecast_Date"
    ] = (
        forecast_raw[
            forecast_date_col
        ]
        .apply(
            safe_parse_date
        )
    )

    forecast[
        "Service"
    ] = (
        forecast_raw[
            forecast_service_col
        ]
        .apply(
            standardize_service
        )
    )

    forecast[
        "Forecasted_Demand"
    ] = pd.to_numeric(
        forecast_raw[
            forecast_demand_col
        ],
        errors="coerce"
    )

    forecast = forecast[
        [
            "Forecast_Date",
            "Service",
            "Forecasted_Demand"
        ]
    ]

    forecast = forecast.dropna(
        subset=[
            "Forecast_Date",
            "Service",
            "Forecasted_Demand"
        ]
    )

    print(
        "\nPrepared forecast rows:",
        len(forecast)
    )


# ============================================================
# CELL 46 - MATCH FORECAST WITH RELIABLE CAPACITY
# ============================================================

if "forecast" in locals():

    service_capacity_forecast = (

        reliable_capacity[
            [
                "Service",
                "Capacity"
            ]
        ]

        .drop_duplicates(
            "Service"
        )

    )

    forecast_with_capacity = (
        forecast.merge(
            service_capacity_forecast,
            on="Service",
            how="left"
        )
    )

    print(
        forecast_with_capacity.head(
            20
        )
    )


# ============================================================
# CELL 47 - CALCULATE EXPECTED OCCUPANCY
# ============================================================

if (
    forecast_with_capacity is not None
):

    forecast_with_capacity[
        "Expected_Occupancy"
    ] = np.nan

    valid_forecast = (

        forecast_with_capacity[
            "Capacity"
        ].notna()

        &

        (
            forecast_with_capacity[
                "Capacity"
            ] > 0
        )

    )

    forecast_with_capacity.loc[
        valid_forecast,
        "Expected_Occupancy"
    ] = (

        forecast_with_capacity.loc[
            valid_forecast,
            "Forecasted_Demand"
        ]

        /

        forecast_with_capacity.loc[
            valid_forecast,
            "Capacity"
        ]

    )

    forecast_with_capacity[
        "Expected_Occupancy_Percentage"
    ] = (

        forecast_with_capacity[
            "Expected_Occupancy"
        ]

        * 100

    )


# ============================================================
# CELL 48 - FUTURE OCCUPANCY CATEGORY
# ============================================================

if (
    forecast_with_capacity is not None
):

    forecast_with_capacity[
        "Expected_Occupancy_Category"
    ] = (

        forecast_with_capacity[
            "Expected_Occupancy_Percentage"
        ]

        .apply(
            occupancy_category
        )

    )


# ============================================================
# CELL 49 - BUSINESS FLAGS
# ============================================================

def future_business_flag(value):

    if pd.isna(value):

        return "Capacity Unknown"

    if value < 50:

        return "Potential Under-utilization"

    elif value < 75:

        return "Moderate Utilization"

    elif value < 90:

        return "High Utilization"

    else:

        return "Potential Capacity Pressure"


if (
    forecast_with_capacity is not None
):

    forecast_with_capacity[
        "Business_Flag"
    ] = (

        forecast_with_capacity[
            "Expected_Occupancy_Percentage"
        ]

        .apply(
            future_business_flag
        )

    )


# ============================================================
# CELL 50 - HISTORICAL OCCUPANCY PLOT
# ============================================================

plt.figure(
    figsize=(14, 7)
)

for service in (

    trip_occupancy[
        "Service"
    ]
    .dropna()
    .unique()

):

    service_data = (

        trip_occupancy[
            trip_occupancy[
                "Service"
            ] == service
        ]

        .sort_values(
            "Journey Date"
        )

    )

    plt.plot(

        service_data[
            "Journey Date"
        ],

        service_data[
            "Occupancy_Percentage"
        ],

        label=service,

        alpha=0.7

    )


plt.axhline(
    50,
    linestyle="--",
    linewidth=1
)

plt.axhline(
    75,
    linestyle="--",
    linewidth=1
)

plt.axhline(
    90,
    linestyle="--",
    linewidth=1
)

plt.title(
    "Historical Occupancy Rate by Service"
)

plt.xlabel(
    "Journey Date"
)

plt.ylabel(
    "Occupancy (%)"
)

plt.legend(
    bbox_to_anchor=(1.05, 1),
    loc="upper left"
)

plt.tight_layout()

historical_plot = (
    PLOT_DIR /
    "Historical_Occupancy_By_Service.png"
)

plt.savefig(
    historical_plot,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ============================================================
# CELL 51 - AVERAGE OCCUPANCY BY SERVICE
# ============================================================

service_plot_data = (

    service_occupancy_summary

    .sort_values(
        "Average_Occupancy"
    )

)

plt.figure(
    figsize=(12, 7)
)

plt.barh(

    service_plot_data[
        "Service"
    ],

    service_plot_data[
        "Average_Occupancy"
    ]

)

plt.xlabel(
    "Average Occupancy (%)"
)

plt.ylabel(
    "Service"
)

plt.title(
    "Average Historical Occupancy by Service"
)

plt.tight_layout()

service_plot = (
    PLOT_DIR /
    "Average_Occupancy_By_Service.png"
)

plt.savefig(
    service_plot,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ============================================================
# CELL 52 - DAY-OF-WEEK PLOT
# ============================================================

day_plot = (

    trip_occupancy

    .groupby(
        "Day_of_Week"
    )[
        "Occupancy_Percentage"
    ]

    .mean()

    .reindex(
        day_order
    )

)

plt.figure(
    figsize=(12, 6)
)

plt.bar(
    day_plot.index,
    day_plot.values
)

plt.xlabel(
    "Day of Week"
)

plt.ylabel(
    "Average Occupancy (%)"
)

plt.title(
    "Average Occupancy by Day of Week"
)

plt.xticks(
    rotation=30
)

plt.tight_layout()

day_plot_file = (
    PLOT_DIR /
    "Occupancy_By_Day_Of_Week.png"
)

plt.savefig(
    day_plot_file,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ============================================================
# CELL 53 - OCCUPANCY CATEGORY DISTRIBUTION
# ============================================================

category_counts = (

    trip_occupancy[
        "Occupancy_Category"
    ]

    .value_counts()

)

plt.figure(
    figsize=(10, 6)
)

plt.bar(
    category_counts.index,
    category_counts.values
)

plt.xlabel(
    "Occupancy Category"
)

plt.ylabel(
    "Number of Trips"
)

plt.title(
    "Trip Distribution by Occupancy Category"
)

plt.xticks(
    rotation=20
)

plt.tight_layout()

category_plot = (
    PLOT_DIR /
    "Occupancy_Category_Distribution.png"
)

plt.savefig(
    category_plot,
    dpi=300,
    bbox_inches="tight"
)

plt.show()

plt.close()


# ============================================================
# CELL 54 - FUTURE OCCUPANCY PLOT
# ============================================================

if (
    forecast_with_capacity is not None
    and len(forecast_with_capacity) > 0
):

    plt.figure(
        figsize=(14, 7)
    )

    for service in (

        forecast_with_capacity[
            "Service"
        ]
        .dropna()
        .unique()

    ):

        service_data = (

            forecast_with_capacity[
                forecast_with_capacity[
                    "Service"
                ] == service
            ]

            .sort_values(
                "Forecast_Date"
            )

        )

        plt.plot(

            service_data[
                "Forecast_Date"
            ],

            service_data[
                "Expected_Occupancy_Percentage"
            ],

            marker="o",

            markersize=3,

            label=service

        )


    plt.axhline(
        50,
        linestyle="--",
        linewidth=1
    )

    plt.axhline(
        75,
        linestyle="--",
        linewidth=1
    )

    plt.axhline(
        90,
        linestyle="--",
        linewidth=1
    )

    plt.xlabel(
        "Forecast Date"
    )

    plt.ylabel(
        "Expected Occupancy (%)"
    )

    plt.title(
        "Forecasted Expected Occupancy"
    )

    plt.legend(
        bbox_to_anchor=(1.05, 1),
        loc="upper left"
    )

    plt.tight_layout()

    future_plot = (
        PLOT_DIR /
        "Forecasted_Expected_Occupancy.png"
    )

    plt.savefig(
        future_plot,
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()

    plt.close()


# ============================================================
# CELL 55 - SAVE HISTORICAL OUTPUT
# ============================================================

historical_output = (
    OCCUPANCY_DIR /
    "Suhara_Historical_Occupancy_Analysis.xlsx"
)

with pd.ExcelWriter(
    historical_output,
    engine="openpyxl"
) as writer:

    trip_occupancy.to_excel(
        writer,
        sheet_name="Trip Occupancy",
        index=False
    )

    service_occupancy_summary.to_excel(
        writer,
        sheet_name="Service Summary",
        index=False
    )

    day_occupancy.to_excel(
        writer,
        sheet_name="Day of Week",
        index=False
    )

    monthly_occupancy.to_excel(
        writer,
        sheet_name="Monthly",
        index=False
    )

    underutilized_trips.to_excel(
        writer,
        sheet_name="Under Utilized",
        index=False
    )

    high_utilization_trips.to_excel(
        writer,
        sheet_name="High Utilization",
        index=False
    )

    business_summary.to_excel(
        writer,
        sheet_name="Business Summary",
        index=False
    )

    invalid_booking_dates.to_excel(
        writer,
        sheet_name="Invalid Booking Dates",
        index=False
    )

    invalid_cancellation_dates.to_excel(
        writer,
        sheet_name="Invalid Cancellation Dates",
        index=False
    )

print(
    "\nHistorical occupancy file saved:"
)

print(
    historical_output
)


# ============================================================
# CELL 56 - SAVE FORECASTED OCCUPANCY
# ============================================================

if (
    forecast_with_capacity is not None
):

    future_output = (
        OCCUPANCY_DIR /
        "Suhara_Forecasted_Occupancy.xlsx"
    )

    with pd.ExcelWriter(
        future_output,
        engine="openpyxl"
    ) as writer:

        forecast_with_capacity.to_excel(
            writer,
            sheet_name="Forecast Occupancy",
            index=False
        )

        underutil_future = (
            forecast_with_capacity[
                forecast_with_capacity[
                    "Business_Flag"
                ]
                ==
                "Potential Under-utilization"
            ]
        )

        pressure_future = (
            forecast_with_capacity[
                forecast_with_capacity[
                    "Business_Flag"
                ]
                ==
                "Potential Capacity Pressure"
            ]
        )

        underutil_future.to_excel(
            writer,
            sheet_name="Under Utilization",
            index=False
        )

        pressure_future.to_excel(
            writer,
            sheet_name="Capacity Pressure",
            index=False
        )

    print(
        "\nForecast occupancy file saved:"
    )

    print(
        future_output
    )


# ============================================================
# CELL 57 - SAVE TRIP CSV
# ============================================================

trip_csv = (
    OCCUPANCY_DIR /
    "Suhara_Trip_Occupancy.csv"
)

trip_occupancy.to_csv(
    trip_csv,
    index=False
)

print(
    "\nTrip occupancy CSV saved:"
)

print(
    trip_csv
)


# ============================================================
# CELL 58 - FINAL SUMMARY
# ============================================================

print("\n")
print("=" * 70)
print("SUHARA TRAVELS - OCCUPANCY ANALYSIS COMPLETE")
print("=" * 70)

print(
    "\nTotal trip-level records:",
    len(trip_occupancy)
)

print(
    "Trips with valid capacity:",
    trip_occupancy[
        "Capacity_Valid"
    ].sum()
)

print(
    "Trips with unknown capacity:",
    (
        ~trip_occupancy[
            "Capacity_Valid"
        ]
    ).sum()
)

print(
    "Trips exceeding capacity:",
    trip_occupancy[
        "Seats_Exceed_Capacity"
    ].sum()
)

print(
    "Under-utilized trips:",
    len(underutilized_trips)
)

print(
    "High-utilization trips:",
    len(high_utilization_trips)
)

print(
    "\nOutput folder:"
)

print(
    OCCUPANCY_DIR
)

print("\nGenerated files:")

print(
    "1. Suhara_Capacity_Audit.xlsx"
)

print(
    "2. Suhara_Historical_Occupancy_Analysis.xlsx"
)

if forecast_with_capacity is not None:

    print(
        "3. Suhara_Forecasted_Occupancy.xlsx"
    )

print(
    "4. Suhara_Trip_Occupancy.csv"
)

print(
    "5. Occupancy visualization PNG files"
)

print("\n" + "=" * 70)
print("DONE")
print("=" * 70)