import os
# ============================================================
# SUHARA TRAVELS
# UNIFIED PREDICTION LAYER
# ============================================================
#
# PURPOSE
# -------
# Combine all analytical prediction outputs into one layer:
#
# 1. Seat-based Demand Forecast
# 2. Cancellation Rate Prediction
# 3. Expected Active Seats
# 4. Capacity
# 5. Expected Occupancy
# 6. Revenue Prediction
# 7. Business State
# 8. Priority
#
# FINAL FLOW
# ----------
# Demand Forecast
#       ↓
# Cancellation Prediction
#       ↓
# Expected Active Seats
#       ↓
# Occupancy
#       ↓
# Revenue
#       ↓
# Business State
#       ↓
# Priority
#       ↓
# AI Recommendation Engine
#
# MODELS
# ------
# Demand:
#     Already generated in 04_demand_forecasting
#
# Cancellation:
#     Random Forest Regressor
#
# Revenue:
#     Random Forest Regressor
#     with a safe fallback if training is insufficient
#
# IMPORTANT
# ---------
# Demand is measured in SEATS, not booking transactions.
#
# ============================================================


# ============================================================
# 1. IMPORT LIBRARIES
# ============================================================

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from pathlib import Path
import re
import warnings

from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder

warnings.filterwarnings("ignore")

pd.set_option(
    "display.max_columns",
    None
)

pd.set_option(
    "display.width",
    200
)

pd.set_option(
    "display.max_rows",
    100
)


print("=" * 90)
print("SUHARA TRAVELS - UNIFIED PREDICTION LAYER")
print("=" * 90)


# ============================================================
# 2. PROJECT PATHS
# ============================================================

BASE_DIR = Path(os.environ["SUHARA_BASE"])

CLEANED_DIR = (
    BASE_DIR
    / "cleaned_data"
)

OUTPUT_DIR = (
    BASE_DIR
    / "outputs"
)

UNIFIED_DIR = (
    OUTPUT_DIR
    / "unified_prediction"
)

UNIFIED_DIR.mkdir(
    parents=True,
    exist_ok=True
)


BOOKINGS_FILE = (
    CLEANED_DIR
    / "Bookings_Cleaned.xlsx"
)

CANCELLATIONS_FILE = (
    CLEANED_DIR
    / "Cancellations_Cleaned.xlsx"
)

FORECAST_FILE = (
    OUTPUT_DIR
    / "Suhara_Demand_Forecasts.xlsx"
)


# ============================================================
# 3. CHECK INPUT FILES
# ============================================================

print("\nChecking input files...")


input_files = {
    "Bookings": BOOKINGS_FILE,
    "Cancellations": CANCELLATIONS_FILE,
    "Demand Forecast": FORECAST_FILE
}


for name, path in input_files.items():

    if not path.exists():

        raise FileNotFoundError(
            f"\n{name} file was not found:\n{path}"
        )

    print(
        f"✓ {name}: {path}"
    )


# ============================================================
# 4. SAFE DATE CONVERSION
# ============================================================

def safe_parse_date(value):

    if pd.isna(value):

        return pd.NaT


    if isinstance(
        value,
        pd.Timestamp
    ):

        return value.normalize()


    if isinstance(
        value,
        np.datetime64
    ):

        try:

            return pd.Timestamp(
                value
            ).normalize()

        except:

            return pd.NaT


    text = str(
        value
    ).strip()


    if text == "":

        return pd.NaT


    # --------------------------------------------------------
    # Excel serial date
    # --------------------------------------------------------

    try:

        number = float(
            text
        )

        if (
            np.isfinite(number)
            and
            20000 <= number <= 100000
        ):

            return (

                pd.Timestamp(
                    "1899-12-30"
                )

                +

                pd.to_timedelta(
                    number,
                    unit="D"
                )

            ).normalize()

    except:

        pass


    # --------------------------------------------------------
    # Common date formats
    # --------------------------------------------------------

    formats = [

        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d/%m/%y",
        "%d-%m-%y"

    ]


    for fmt in formats:

        try:

            result = pd.to_datetime(

                text,

                format=fmt,

                errors="coerce"

            )

            if pd.notna(result):

                return result.normalize()

        except:

            pass


    # --------------------------------------------------------
    # Final fallback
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
# 5. SERVICE STANDARDIZATION
# ============================================================

def standardize_service(value):

    if pd.isna(value):

        return pd.NA


    value = str(
        value
    ).strip()


    mapping = {

        "Dindigul* to Chennai":
            "Dindigul to Chennai",

        "Dindigul * to Chennai":
            "Dindigul to Chennai",

        "Dindigul to Chennai*":
            "Dindigul to Chennai",

        "Chennai to Dindigul*":
            "Chennai to Dindigul",

        "Chennai to Dindigul *":
            "Chennai to Dindigul"

    }


    return mapping.get(
        value,
        value
    )


# ============================================================
# 6. SEAT NUMBER PARSER
# ============================================================

def parse_seat_tokens(value):
    if not pd.isna(value):
        value = re.sub(r'\d+\s*seats?\s*$', '', str(value), flags=re.I)

    if pd.isna(value):

        return []


    text = str(
        value
    ).strip()


    if text == "":

        return []


    # Normalize separators

    for separator in [
        "\n",
        "\r",
        ";",
        "/",
        "|",
        "+"
    ]:

        text = text.replace(
            separator,
            ","
        )


    tokens = []


    for part in text.split(","):

        part = part.strip()


        if part == "":

            continue


        # Handle spaces

        pieces = re.split(
            r"\s+",
            part
        )


        for piece in pieces:

            piece = piece.strip(
                "[](){}"
            )


            if piece == "":

                continue


            matches = re.findall(

                r"[A-Za-z]*\d+[A-Za-z]*",

                piece

            )


            for match in matches:

                tokens.append(
                    match.upper()
                )


    # Remove duplicates within one booking

    return list(
        dict.fromkeys(
            tokens
        )
    )


def count_seats(value):

    return len(
        parse_seat_tokens(
            value
        )
    )


# ============================================================
# 7. LOAD DATA
# ============================================================

print("\nLoading data...")


bookings = pd.read_excel(
    BOOKINGS_FILE
)

cancellations = pd.read_excel(
    CANCELLATIONS_FILE
)

forecast = pd.read_excel(
    FORECAST_FILE,
    sheet_name="Seat Forecast"
)


# Clean column names

bookings.columns = (
    bookings.columns
    .astype(str)
    .str.strip()
)

cancellations.columns = (
    cancellations.columns
    .astype(str)
    .str.strip()
)

forecast.columns = (
    forecast.columns
    .astype(str)
    .str.strip()
)


print(
    "\nBookings:",
    bookings.shape
)

print(
    "Cancellations:",
    cancellations.shape
)

print(
    "Forecast:",
    forecast.shape
)


# ============================================================
# 8. VALIDATE FORECAST COLUMNS
# ============================================================

required_forecast_columns = [

    "Forecast_Date",
    "Service",
    "Forecasted_Demand_Seats",
    "Selected_Model"

]


missing_forecast_columns = [

    column

    for column in required_forecast_columns

    if column not in forecast.columns

]


if missing_forecast_columns:

    raise ValueError(

        "\nThe demand forecast file is missing these columns:\n"

        +

        "\n".join(
            missing_forecast_columns
        )

    )


# ============================================================
# 9. VALIDATE BOOKING COLUMNS
# ============================================================

required_booking_columns = [

    "Journey Date",
    "Service",
    "Seat Numbers",
    "Number"

]


missing_booking_columns = [

    column

    for column in required_booking_columns

    if column not in bookings.columns

]


if missing_booking_columns:

    raise ValueError(

        "\nBookings file is missing:\n"

        +

        "\n".join(
            missing_booking_columns
        )

    )


# ============================================================
# 10. VALIDATE CANCELLATION COLUMNS
# ============================================================

required_cancellation_columns = [

    "Journey Date",
    "Service",
    "Seat Numbers",
    "Number"

]


missing_cancellation_columns = [

    column

    for column in required_cancellation_columns

    if column not in cancellations.columns

]


if missing_cancellation_columns:

    raise ValueError(

        "\nCancellations file is missing:\n"

        +

        "\n".join(
            missing_cancellation_columns
        )

    )


# ============================================================
# 11. CLEAN DATES
# ============================================================

bookings[
    "Journey Date"
] = (

    bookings[
        "Journey Date"
    ]

    .apply(
        safe_parse_date
    )

)


cancellations[
    "Journey Date"
] = (

    cancellations[
        "Journey Date"
    ]

    .apply(
        safe_parse_date
    )

)


forecast[
    "Forecast_Date"
] = (

    forecast[
        "Forecast_Date"
    ]

    .apply(
        safe_parse_date
    )

)


# ============================================================
# 12. STANDARDIZE SERVICES
# ============================================================

bookings[
    "Service"
] = (

    bookings[
        "Service"
    ]

    .apply(
        standardize_service
    )

)


cancellations[
    "Service"
] = (

    cancellations[
        "Service"
    ]

    .apply(
        standardize_service
    )

)


forecast[
    "Service"
] = (

    forecast[
        "Service"
    ]

    .apply(
        standardize_service
    )

)


# ============================================================
# 13. REMOVE INVALID DATES
# ============================================================

bookings = bookings[
    bookings[
        "Journey Date"
    ].notna()
].copy()


cancellations = cancellations[
    cancellations[
        "Journey Date"
    ].notna()
].copy()


forecast = forecast[
    forecast[
        "Forecast_Date"
    ].notna()
].copy()


# ============================================================
# 14. CALCULATE SEATS
# ============================================================

print(
    "\nCalculating seat counts..."
)


bookings[
    "Seats_Booked"
] = (

    bookings[
        "Seat Numbers"
    ]

    .apply(
        count_seats
    )

)


cancellations[
    "Cancelled_Seats"
] = (

    cancellations[
        "Seat Numbers"
    ]

    .apply(
        count_seats
    )

)


# Remove rows with no valid seat information

bookings = bookings[
    bookings[
        "Seats_Booked"
    ] > 0
].copy()


cancellations = cancellations[
    cancellations[
        "Cancelled_Seats"
    ] > 0
].copy()


print(
    "Valid booking rows:",
    len(bookings)
)

print(
    "Valid cancellation rows:",
    len(cancellations)
)


# ============================================================
# 15. HISTORICAL DAILY BOOKINGS
# ============================================================

daily_bookings = (

    bookings

    .groupby(

        [
            "Journey Date",
            "Service"
        ],

        as_index=False

    )

    .agg(

        Seats_Booked=(
            "Seats_Booked",
            "sum"
        ),

        Booking_Count=(
            "Number",
            "nunique"
        )

    )

)


# ============================================================
# 16. HISTORICAL DAILY CANCELLATIONS
# ============================================================

daily_cancellations = (

    cancellations

    .groupby(

        [
            "Journey Date",
            "Service"
        ],

        as_index=False

    )

    .agg(

        Cancelled_Seats=(
            "Cancelled_Seats",
            "sum"
        ),

        Cancelled_Booking_Count=(
            "Number",
            "nunique"
        )

    )

)


# ============================================================
# 17. MERGE BOOKING + CANCELLATION DATA
# ============================================================

daily_history = daily_bookings.merge(

    daily_cancellations,

    on=[
        "Journey Date",
        "Service"
    ],

    how="left"

)


daily_history[
    "Cancelled_Seats"
] = (

    daily_history[
        "Cancelled_Seats"
    ]

    .fillna(0)

)


daily_history[
    "Cancelled_Booking_Count"
] = (

    daily_history[
        "Cancelled_Booking_Count"
    ]

    .fillna(0)

)


# ============================================================
# 18. HISTORICAL CANCELLATION RATE
# ============================================================

daily_history[
    "Cancellation_Rate"
] = np.where(

    daily_history[
        "Seats_Booked"
    ] > 0,

    (

        daily_history[
            "Cancelled_Seats"
        ]

        /

        daily_history[
            "Seats_Booked"
        ]

        *

        100

    ),

    0

)


daily_history[
    "Cancellation_Rate"
] = (

    daily_history[
        "Cancellation_Rate"
    ]

    .clip(
        0,
        100
    )

)


# ============================================================
# 19. IDENTIFY REVENUE COLUMN
# ============================================================

revenue_candidates = [

    "Final Net Amount",
    "Final_Net_Amount",
    "Net Amount",
    "Net_Amount",
    "Agent Payable Amount",
    "Agent_Payable_Amount",
    "Fare"

]


revenue_column = None


for column in revenue_candidates:

    if column in bookings.columns:

        revenue_column = column

        break


print(
    "\nRevenue column selected:",
    revenue_column
)


# ============================================================
# 20. HISTORICAL REVENUE
# ============================================================

if revenue_column is not None:

    bookings[
        "Revenue_Value"
    ] = pd.to_numeric(

        bookings[
            revenue_column
        ],

        errors="coerce"

    ).fillna(0)

else:

    bookings[
        "Revenue_Value"
    ] = 0.0


daily_revenue = (

    bookings

    .groupby(

        [
            "Journey Date",
            "Service"
        ],

        as_index=False

    )

    .agg(

        Historical_Revenue=(
            "Revenue_Value",
            "sum"
        )

    )

)


daily_history = daily_history.merge(

    daily_revenue,

    on=[
        "Journey Date",
        "Service"
    ],

    how="left"

)


daily_history[
    "Historical_Revenue"
] = (

    daily_history[
        "Historical_Revenue"
    ]

    .fillna(0)

)


# ============================================================
# 21. ACTIVE SEATS
# ============================================================

daily_history[
    "Historical_Active_Seats"
] = (

    daily_history[
        "Seats_Booked"
    ]

    -

    daily_history[
        "Cancelled_Seats"
    ]

).clip(
    lower=0
)


# ============================================================
# 22. REVENUE PER ACTIVE SEAT
# ============================================================

daily_history[
    "Revenue_Per_Seat"
] = np.where(

    daily_history[
        "Historical_Active_Seats"
    ] > 0,

    (

        daily_history[
            "Historical_Revenue"
        ]

        /

        daily_history[
            "Historical_Active_Seats"
        ]

    ),

    0

)


# ============================================================
# 23. CAPACITY ESTIMATION
# ============================================================
#
# We do not assume 30 / 40 / 45 seats.
#
# Capacity is inferred from observed seat structures.
#
# For each service:
#   - group by Journey Date + Coach No when Coach No exists
#   - identify unique seats observed
#   - use the 90th percentile as estimated capacity
#
# ============================================================

capacity_records = []


for service in sorted(

    bookings[
        "Service"
    ]
    .dropna()
    .unique()

):

    service_data = bookings[
        bookings[
            "Service"
        ] == service
    ].copy()


    # --------------------------------------------------------
    # Determine grouping
    # --------------------------------------------------------

    group_columns = [
        "Journey Date"
    ]


    if (
        "Coach No" in service_data.columns
        and
        service_data[
            "Coach No"
        ].notna().any()
    ):

        group_columns.append(
            "Coach No"
        )


    trip_capacities = []


    for _, trip in service_data.groupby(

        group_columns,

        dropna=False

    ):

        seat_set = set()


        for seat_value in trip[
            "Seat Numbers"
        ]:

            seat_set.update(

                parse_seat_tokens(
                    seat_value
                )

            )


        if len(seat_set) > 0:

            trip_capacities.append(
                len(seat_set)
            )


    if len(trip_capacities) == 0:

        estimated_capacity = np.nan

    else:

        estimated_capacity = float(

            np.percentile(
                trip_capacities,
                90
            )

        )


    capacity_records.append({

        "Service":
            service,

        "Estimated_Capacity":
            estimated_capacity,

        "Capacity_Observations":
            len(trip_capacities),

        "Observed_Max_Seats":
            max(trip_capacities)
            if trip_capacities
            else np.nan

    })


capacity_df = pd.DataFrame(
    capacity_records
)


print(
    "\n" + "=" * 90
)

print(
    "CAPACITY ESTIMATION"
)

print(
    "=" * 90
)

print(
    capacity_df.to_string(
        index=False
    )
)


# ============================================================
# 24. ADD CAPACITY TO HISTORY
# ============================================================

daily_history = daily_history.merge(

    capacity_df[
        [
            "Service",
            "Estimated_Capacity"
        ]
    ],

    on="Service",

    how="left"

)


# ============================================================
# 25. HISTORICAL OCCUPANCY
# ============================================================

daily_history[
    "Historical_Occupancy"
] = np.where(

    daily_history[
        "Estimated_Capacity"
    ] > 0,

    (

        daily_history[
            "Historical_Active_Seats"
        ]

        /

        daily_history[
            "Estimated_Capacity"
        ]

        *

        100

    ),

    np.nan

)


daily_history[
    "Historical_Occupancy"
] = (

    daily_history[
        "Historical_Occupancy"
    ]

    .clip(
        0,
        100
    )

)


# ============================================================
# 26. TIME FEATURES
# ============================================================

daily_history[
    "DayOfWeek"
] = (

    daily_history[
        "Journey Date"
    ]
    .dt.dayofweek

)


daily_history[
    "Month"
] = (

    daily_history[
        "Journey Date"
    ]
    .dt.month

)


daily_history[
    "DayOfMonth"
] = (

    daily_history[
        "Journey Date"
    ]
    .dt.day

)


daily_history[
    "IsWeekend"
] = (

    daily_history[
        "DayOfWeek"
    ] >= 5

).astype(int)


# ============================================================
# 27. SERVICE ENCODING
# ============================================================

all_services = sorted(

    set(
        daily_history[
            "Service"
        ]
        .dropna()
        .astype(str)
    )

    |

    set(
        forecast[
            "Service"
        ]
        .dropna()
        .astype(str)
    )

)


service_encoder = LabelEncoder()

service_encoder.fit(
    all_services
)


daily_history[
    "Service_Code"
] = service_encoder.transform(

    daily_history[
        "Service"
    ]
    .astype(str)

)


forecast[
    "Service_Code"
] = service_encoder.transform(

    forecast[
        "Service"
    ]
    .astype(str)

)


# ============================================================
# 28. CANCELLATION MODEL TRAINING
# ============================================================

cancellation_features = [

    "Service_Code",
    "DayOfWeek",
    "Month",
    "DayOfMonth",
    "IsWeekend",
    "Seats_Booked"

]


cancel_training = daily_history[
    cancellation_features
    +
    [
        "Cancellation_Rate"
    ]
].copy()


cancel_training = (

    cancel_training

    .replace(
        [
            np.inf,
            -np.inf
        ],
        np.nan
    )

    .dropna()

)


print(
    "\nCancellation training rows:",
    len(cancel_training)
)


if len(cancel_training) >= 20:

    cancellation_model = RandomForestRegressor(

        n_estimators=300,

        max_depth=8,

        min_samples_leaf=3,

        random_state=42,

        n_jobs=-1

    )


    cancellation_model.fit(

        cancel_training[
            cancellation_features
        ],

        cancel_training[
            "Cancellation_Rate"
        ]

    )


    cancellation_model_name = (
        "Random Forest"
    )


else:

    cancellation_model = None

    cancellation_model_name = (
        "Historical Service Average"
    )


# ============================================================
# 29. HISTORICAL SERVICE CANCELLATION AVERAGES
# ============================================================

service_cancel_average = (

    daily_history

    .groupby(
        "Service"
    )[

        "Cancellation_Rate"

    ]

    .mean()

)


overall_cancel_average = (

    daily_history[
        "Cancellation_Rate"
    ]
    .mean()

)


if pd.isna(
    overall_cancel_average
):

    overall_cancel_average = 0.0


# ============================================================
# 30. PREPARE FUTURE DATA
# ============================================================

future = forecast.copy()


future[
    "DayOfWeek"
] = (

    future[
        "Forecast_Date"
    ]
    .dt.dayofweek

)


future[
    "Month"
] = (

    future[
        "Forecast_Date"
    ]
    .dt.month

)


future[
    "DayOfMonth"
] = (

    future[
        "Forecast_Date"
    ]
    .dt.day

)


future[
    "IsWeekend"
] = (

    future[
        "DayOfWeek"
    ] >= 5

).astype(int)


future[
    "Forecasted_Demand_Seats"
] = pd.to_numeric(

    future[
        "Forecasted_Demand_Seats"
    ],

    errors="coerce"

).fillna(0)


# ============================================================
# 31. CRITICAL FIX:
# FUTURE SEAT DEMAND → Seats_Booked
# ============================================================
#
# The cancellation model was trained using:
#
#     Seats_Booked
#
# Future demand is stored as:
#
#     Forecasted_Demand_Seats
#
# Therefore we explicitly map the future forecast into the
# feature expected by the cancellation model.
#
# ============================================================

future[
    "Seats_Booked"
] = (

    future[
        "Forecasted_Demand_Seats"
    ]

)


# ============================================================
# 32. PREDICT CANCELLATION RATE
# ============================================================

if cancellation_model is not None:

    X_future_cancel = future[
        cancellation_features
    ].copy()


    X_future_cancel = (

        X_future_cancel

        .replace(
            [
                np.inf,
                -np.inf
            ],
            np.nan
        )

        .fillna(0)

    )


    future[
        "Predicted_Cancellation_Rate"
    ] = (

        cancellation_model.predict(
            X_future_cancel
        )

    )

else:

    future[
        "Predicted_Cancellation_Rate"
    ] = (

        future[
            "Service"
        ]

        .map(
            service_cancel_average
        )

    )


# Fill missing service predictions

future[
    "Predicted_Cancellation_Rate"
] = (

    future[
        "Predicted_Cancellation_Rate"
    ]

    .fillna(
        overall_cancel_average
    )

    .clip(
        0,
        100
    )

)


# ============================================================
# 33. EXPECTED ACTIVE SEATS
# ============================================================

future[
    "Expected_Active_Seats"
] = (

    future[
        "Forecasted_Demand_Seats"
    ]

    *

    (

        1

        -

        future[
            "Predicted_Cancellation_Rate"
        ]

        /

        100

    )

)


future[
    "Expected_Active_Seats"
] = (

    future[
        "Expected_Active_Seats"
    ]

    .clip(
        lower=0
    )

)


# ============================================================
# 34. ADD CAPACITY
# ============================================================

future = future.merge(

    capacity_df[
        [
            "Service",
            "Estimated_Capacity"
        ]
    ],

    on="Service",

    how="left"

)


# ============================================================
# 35. EXPECTED OCCUPANCY
# ============================================================

future[
    "Expected_Occupancy_Percentage"
] = np.where(

    future[
        "Estimated_Capacity"
    ] > 0,

    (

        future[
            "Expected_Active_Seats"
        ]

        /

        future[
            "Estimated_Capacity"
        ]

        *

        100

    ),

    np.nan

)


future[
    "Expected_Occupancy_Percentage"
] = (

    future[
        "Expected_Occupancy_Percentage"
    ]

    .clip(
        0,
        100
    )

)


# ============================================================
# 36. REVENUE MODEL
# ============================================================
#
# Revenue target:
#     Historical_Revenue
#
# Features:
#     Service
#     Time
#     Seats
#     Cancellation
#     Active seats
#
# ============================================================

revenue_features = [

    "Service_Code",
    "DayOfWeek",
    "Month",
    "DayOfMonth",
    "IsWeekend",
    "Seats_Booked",
    "Cancelled_Seats",
    "Cancellation_Rate",
    "Historical_Active_Seats"

]


# ------------------------------------------------------------
# Create historical revenue training data
# ------------------------------------------------------------

revenue_training = daily_history[
    revenue_features
    +
    [
        "Historical_Revenue"
    ]
].copy()


revenue_training = (

    revenue_training

    .replace(
        [
            np.inf,
            -np.inf
        ],
        np.nan
    )

    .dropna()

)


revenue_training = revenue_training[
    revenue_training[
        "Historical_Revenue"
    ] >= 0
]


print(
    "\nRevenue training rows:",
    len(revenue_training)
)


# ============================================================
# 37. TRAIN REVENUE MODEL
# ============================================================

if len(revenue_training) >= 30:

    revenue_model = RandomForestRegressor(

        n_estimators=300,

        max_depth=10,

        min_samples_leaf=3,

        random_state=42,

        n_jobs=-1

    )


    revenue_model.fit(

        revenue_training[
            revenue_features
        ],

        revenue_training[
            "Historical_Revenue"
        ]

    )


    revenue_model_name = (
        "Random Forest"
    )


else:

    revenue_model = None

    revenue_model_name = (
        "Revenue per Active Seat"
    )


# ============================================================
# 38. PREPARE FUTURE REVENUE FEATURES
# ============================================================
#
# Future equivalents:
#
# Seats_Booked
#       = Forecasted Demand Seats
#
# Cancelled_Seats
#       = Forecasted Demand × cancellation %
#
# Historical_Active_Seats
#       = Expected Active Seats
#
# ============================================================

future[
    "Seats_Booked"
] = (

    future[
        "Forecasted_Demand_Seats"
    ]

)


future[
    "Cancelled_Seats"
] = (

    future[
        "Forecasted_Demand_Seats"
    ]

    *

    future[
        "Predicted_Cancellation_Rate"
    ]

    /

    100

)


future[
    "Cancellation_Rate"
] = (

    future[
        "Predicted_Cancellation_Rate"
    ]

)


future[
    "Historical_Active_Seats"
] = (

    future[
        "Expected_Active_Seats"
    ]

)


future[
    "Historical_Active_Seats"
] = (

    future[
        "Historical_Active_Seats"
    ]

    .fillna(0)

)


# ============================================================
# 39. SERVICE REVENUE PER ACTIVE SEAT FALLBACK
# ============================================================

service_revenue_per_seat = (

    daily_history

    .groupby(
        "Service"
    )[

        "Revenue_Per_Seat"

    ]

    .mean()

)


overall_revenue_per_seat = (

    daily_history[
        "Revenue_Per_Seat"
    ]
    .replace(
        [
            np.inf,
            -np.inf
        ],
        np.nan
    )
    .dropna()
    .mean()

)


if (
    pd.isna(
        overall_revenue_per_seat
    )
    or
    overall_revenue_per_seat < 0
):

    overall_revenue_per_seat = 0.0


# ============================================================
# 40. PREDICT REVENUE
# ============================================================

if revenue_model is not None:

    X_future_revenue = future[
        revenue_features
    ].copy()


    X_future_revenue = (

        X_future_revenue

        .replace(
            [
                np.inf,
                -np.inf
            ],
            np.nan
        )

        .fillna(0)

    )


    future[
        "Predicted_Revenue"
    ] = (

        revenue_model.predict(
            X_future_revenue
        )

    )

else:

    future[
        "Revenue_Per_Seat_Estimate"
    ] = (

        future[
            "Service"
        ]

        .map(
            service_revenue_per_seat
        )

    )


    future[
        "Revenue_Per_Seat_Estimate"
    ] = (

        future[
            "Revenue_Per_Seat_Estimate"
        ]

        .fillna(
            overall_revenue_per_seat
        )

    )


    future[
        "Predicted_Revenue"
    ] = (

        future[
            "Expected_Active_Seats"
        ]

        *

        future[
            "Revenue_Per_Seat_Estimate"
        ]

    )


future[
    "Predicted_Revenue"
] = (

    pd.to_numeric(

        future[
            "Predicted_Revenue"
        ],

        errors="coerce"

    )

    .fillna(0)

    .clip(
        lower=0
    )

)


# ============================================================
# 41. BUSINESS STATE
# ============================================================
#
# < 50%       Under-utilization
# 50-75%      Moderate Utilization
# 75-90%      High Utilization
# >= 90%      Capacity Pressure
#
# These are analytical thresholds.
#
# ============================================================

def classify_business_state(
    occupancy
):

    if pd.isna(
        occupancy
    ):

        return "Capacity Unknown"


    if occupancy < 50:

        return "Under-utilization"


    elif occupancy < 75:

        return "Moderate Utilization"


    elif occupancy < 90:

        return "High Utilization"


    else:

        return "Capacity Pressure"


future[
    "Business_State"
] = (

    future[
        "Expected_Occupancy_Percentage"
    ]

    .apply(
        classify_business_state
    )

)


# ============================================================
# 42. PRIORITY
# ============================================================

priority_mapping = {

    "Capacity Pressure":
        "High Priority",

    "High Utilization":
        "Medium-High Priority",

    "Moderate Utilization":
        "Medium Priority",

    "Under-utilization":
        "Low Priority",

    "Capacity Unknown":
        "Review Required"

}


future[
    "Priority_Band"
] = (

    future[
        "Business_State"
    ]

    .map(
        priority_mapping
    )

    .fillna(
        "Review Required"
    )

)


# ============================================================
# 43. INITIAL BUSINESS SIGNAL
# ============================================================

def generate_business_signal(
    state
):

    if state == "Under-utilization":

        return (
            "Demand stimulation / "
            "promotional action"
        )


    if state == "Moderate Utilization":

        return (
            "Monitor demand and "
            "optimize pricing"
        )


    if state == "High Utilization":

        return (
            "Monitor capacity and "
            "pricing opportunity"
        )


    if state == "Capacity Pressure":

        return (
            "Consider capacity or "
            "service expansion"
        )


    return (
        "Validate capacity data"
    )


future[
    "Initial_Action_Signal"
] = (

    future[
        "Business_State"
    ]

    .apply(
        generate_business_signal
    )

)


# ============================================================
# 44. FINAL OUTPUT COLUMNS
# ============================================================

final_columns = [

    "Forecast_Date",

    "Service",

    "Selected_Model",

    "Forecasted_Demand_Seats",

    "Predicted_Cancellation_Rate",

    "Expected_Active_Seats",

    "Estimated_Capacity",

    "Expected_Occupancy_Percentage",

    "Predicted_Revenue",

    "Business_State",

    "Priority_Band",

    "Initial_Action_Signal"

]


future = future[
    [
        column

        for column in final_columns

        if column in future.columns

    ]

].copy()


future = (

    future

    .sort_values(

        [
            "Forecast_Date",
            "Service"
        ]

    )

    .reset_index(
        drop=True
    )

)


# ============================================================
# 45. SERVICE SUMMARY
# ============================================================

service_summary = (

    future

    .groupby(
        "Service",
        as_index=False
    )

    .agg(

        Average_Forecasted_Seats=(
            "Forecasted_Demand_Seats",
            "mean"
        ),

        Average_Active_Seats=(
            "Expected_Active_Seats",
            "mean"
        ),

        Average_Capacity=(
            "Estimated_Capacity",
            "mean"
        ),

        Average_Occupancy=(
            "Expected_Occupancy_Percentage",
            "mean"
        ),

        Average_Cancellation_Rate=(
            "Predicted_Cancellation_Rate",
            "mean"
        ),

        Average_Predicted_Revenue=(
            "Predicted_Revenue",
            "mean"
        )

    )

)


# ============================================================
# 46. DOMINANT BUSINESS STATE BY SERVICE
# ============================================================

dominant_state = (

    future

    .groupby(
        "Service"
    )[

        "Business_State"

    ]

    .agg(

        lambda x:

        x.value_counts()
        .index[0]

        if len(x) > 0

        else "Unknown"

    )

    .reset_index(
        name="Dominant_Business_State"
    )

)


service_summary = service_summary.merge(

    dominant_state,

    on="Service",

    how="left"

)


# ============================================================
# 47. BUSINESS STATE DISTRIBUTION
# ============================================================

business_state_summary = (

    future[
        "Business_State"
    ]

    .value_counts()

    .rename_axis(
        "Business_State"
    )

    .reset_index(
        name="Number_of_Service_Dates"
    )

)


# ============================================================
# 48. PRIORITY DISTRIBUTION
# ============================================================

priority_summary = (

    future[
        "Priority_Band"
    ]

    .value_counts()

    .rename_axis(
        "Priority_Band"
    )

    .reset_index(
        name="Number_of_Service_Dates"
    )

)


# ============================================================
# 49. MODEL SUMMARY
# ============================================================

model_summary = pd.DataFrame({

    "Prediction_Component": [

        "Demand",
        "Cancellation Rate",
        "Revenue"

    ],

    "Model_Used": [

        "Route-specific selected time-series model",
        cancellation_model_name,
        revenue_model_name

    ]

})


# ============================================================
# 50. PRINT MAIN RESULTS
# ============================================================

print(
    "\n" + "=" * 90
)

print(
    "UNIFIED PREDICTION RESULTS"
)

print(
    "=" * 90
)

print(
    future.head(20).to_string(
        index=False
    )
)


print(
    "\n" + "=" * 90
)

print(
    "SERVICE SUMMARY"
)

print(
    "=" * 90
)

print(
    service_summary.to_string(
        index=False
    )
)


print(
    "\n" + "=" * 90
)

print(
    "BUSINESS STATE DISTRIBUTION"
)

print(
    "=" * 90
)

print(
    business_state_summary.to_string(
        index=False
    )
)


print(
    "\n" + "=" * 90
)

print(
    "PRIORITY DISTRIBUTION"
)

print(
    "=" * 90
)

print(
    priority_summary.to_string(
        index=False
    )
)


# ============================================================
# 51. CHART 1 - EXPECTED OCCUPANCY
# ============================================================

plt.figure(
    figsize=(12, 6)
)


plt.bar(

    service_summary[
        "Service"
    ],

    service_summary[
        "Average_Occupancy"
    ]

)


plt.axhline(

    50,

    linestyle="--",

    linewidth=1,

    label="50%"

)


plt.axhline(

    75,

    linestyle="--",

    linewidth=1,

    label="75%"

)


plt.axhline(

    90,

    linestyle="--",

    linewidth=1,

    label="90%"

)


plt.title(
    "Expected Future Occupancy by Service"
)

plt.xlabel(
    "Service"
)

plt.ylabel(
    "Average Expected Occupancy (%)"
)

plt.xticks(
    rotation=35,
    ha="right"
)

plt.legend()

plt.tight_layout()


occupancy_plot = (

    UNIFIED_DIR
    /
    "Expected_Occupancy_By_Service.png"

)


plt.savefig(

    occupancy_plot,

    dpi=300,

    bbox_inches="tight"

)

plt.show()

plt.close()


# ============================================================
# 52. CHART 2 - BUSINESS STATES
# ============================================================

plt.figure(
    figsize=(10, 6)
)


plt.bar(

    business_state_summary[
        "Business_State"
    ],

    business_state_summary[
        "Number_of_Service_Dates"
    ]

)


plt.title(
    "Future Business State Distribution"
)

plt.xlabel(
    "Business State"
)

plt.ylabel(
    "Number of Service-Dates"
)

plt.xticks(
    rotation=25,
    ha="right"
)

plt.tight_layout()


state_plot = (

    UNIFIED_DIR
    /
    "Future_Business_State_Distribution.png"

)


plt.savefig(

    state_plot,

    dpi=300,

    bbox_inches="tight"

)

plt.show()

plt.close()


# ============================================================
# 53. CHART 3 - DEMAND VS ACTIVE SEATS
# ============================================================

plt.figure(
    figsize=(14, 7)
)


for service in sorted(

    future[
        "Service"
    ]
    .dropna()
    .unique()

):

    temp = future[
        future[
            "Service"
        ] == service
    ]


    plt.plot(

        temp[
            "Forecast_Date"
        ],

        temp[
            "Forecasted_Demand_Seats"
        ],

        label=f"{service} - Demand"

    )


    plt.plot(

        temp[
            "Forecast_Date"
        ],

        temp[
            "Expected_Active_Seats"
        ],

        linestyle="--",

        label=f"{service} - Active"

    )


plt.title(
    "Forecasted Demand vs Expected Active Seats"
)

plt.xlabel(
    "Forecast Date"
)

plt.ylabel(
    "Seats"
)

plt.legend(
    bbox_to_anchor=(
        1.02,
        1
    ),
    loc="upper left"
)

plt.tight_layout()


demand_plot = (

    UNIFIED_DIR
    /
    "Forecasted_Demand_vs_Active_Seats.png"

)


plt.savefig(

    demand_plot,

    dpi=300,

    bbox_inches="tight"

)

plt.show()

plt.close()


# ============================================================
# 54. CHART 4 - REVENUE
# ============================================================

plt.figure(
    figsize=(12, 6)
)


plt.bar(

    service_summary[
        "Service"
    ],

    service_summary[
        "Average_Predicted_Revenue"
    ]

)


plt.title(
    "Average Predicted Revenue by Service"
)

plt.xlabel(
    "Service"
)

plt.ylabel(
    "Predicted Revenue"
)

plt.xticks(
    rotation=35,
    ha="right"
)

plt.tight_layout()


revenue_plot = (

    UNIFIED_DIR
    /
    "Predicted_Revenue_By_Service.png"

)


plt.savefig(

    revenue_plot,

    dpi=300,

    bbox_inches="tight"

)

plt.show()

plt.close()


# ============================================================
# 55. SAVE COMPLETE EXCEL OUTPUT
# ============================================================

main_output = (

    UNIFIED_DIR
    /
    "Suhara_Unified_Prediction_Layer.xlsx"

)


with pd.ExcelWriter(

    main_output,

    engine="openpyxl"

) as writer:

    future.to_excel(

        writer,

        sheet_name="Future Predictions",

        index=False

    )


    service_summary.to_excel(

        writer,

        sheet_name="Service Summary",

        index=False

    )


    business_state_summary.to_excel(

        writer,

        sheet_name="Business States",

        index=False

    )


    priority_summary.to_excel(

        writer,

        sheet_name="Priority Summary",

        index=False

    )


    model_summary.to_excel(

        writer,

        sheet_name="Models Used",

        index=False

    )


    capacity_df.to_excel(

        writer,

        sheet_name="Capacity",

        index=False

    )


    daily_history.to_excel(

        writer,

        sheet_name="Historical Daily Data",

        index=False

    )


# ============================================================
# 56. SAVE CSV FOR EASY INSPECTION
# ============================================================

csv_output = (

    UNIFIED_DIR
    /
    "Suhara_Unified_Predictions.csv"

)


future.to_csv(

    csv_output,

    index=False

)


# ============================================================
# 57. FINAL VALIDATION
# ============================================================

print(
    "\n" + "=" * 90
)

print(
    "FINAL VALIDATION"
)

print(
    "=" * 90
)


print(
    "\n1. Historical booking rows:",
    len(bookings)
)


print(
    "2. Historical cancellation rows:",
    len(cancellations)
)


print(
    "3. Future prediction rows:",
    len(future)
)


print(
    "4. Future services:",
    future[
        "Service"
    ].nunique()
)


print(
    "5. Future dates:",
    future[
        "Forecast_Date"
    ].nunique()
)


print(
    "\n6. Missing demand forecasts:",
    future[
        "Forecasted_Demand_Seats"
    ]
    .isna()
    .sum()
)


print(
    "7. Missing cancellation predictions:",
    future[
        "Predicted_Cancellation_Rate"
    ]
    .isna()
    .sum()
)


print(
    "8. Missing occupancy predictions:",
    future[
        "Expected_Occupancy_Percentage"
    ]
    .isna()
    .sum()
)


print(
    "9. Missing revenue predictions:",
    future[
        "Predicted_Revenue"
    ]
    .isna()
    .sum()
)


print(
    "\n10. Negative demand values:",
    (
        future[
            "Forecasted_Demand_Seats"
        ] < 0
    )
    .sum()
)


print(
    "11. Negative revenue values:",
    (
        future[
            "Predicted_Revenue"
        ] < 0
    )
    .sum()
)


print(
    "\n12. Cancellation rate range:"
)

print(

    round(
        future[
            "Predicted_Cancellation_Rate"
        ].min(),
        2
    ),

    "% to",

    round(
        future[
            "Predicted_Cancellation_Rate"
        ].max(),
        2
    ),

    "%"

)


print(
    "\n13. Expected occupancy range:"
)

print(

    round(
        future[
            "Expected_Occupancy_Percentage"
        ].min(),
        2
    ),

    "% to",

    round(
        future[
            "Expected_Occupancy_Percentage"
        ].max(),
        2
    ),

    "%"

)


# ============================================================
# 58. OUTPUT PATHS
# ============================================================

print(
    "\n" + "=" * 90
)

print(
    "UNIFIED PREDICTION LAYER COMPLETE"
)

print(
    "=" * 90
)


print(
    "\nMain Excel file:"
)

print(
    main_output
)


print(
    "\nCSV file:"
)

print(
    csv_output
)


print(
    "\nOutput folder:"
)

print(
    UNIFIED_DIR
)


print(
    "\nCharts saved:"
)

print(
    occupancy_plot
)

print(
    state_plot
)

print(
    demand_plot
)

print(
    revenue_plot
)


print(
    "\n" + "=" * 90
)

print(
    "READY FOR THE AI RECOMMENDATION ENGINE"
)

print(
    "=" * 90
)