import os
# ============================================================
# SUHARA TRAVELS
# 04 - SEAT-BASED DEMAND FORECASTING
# ============================================================
#
# IMPORTANT:
# DEMAND = NUMBER OF SEATS
# NOT NUMBER OF BOOKING TRANSACTIONS
#
# MODEL COMPARISON:
#   1. Seasonal Naive
#   2. Holt-Winters ETS
#   3. SARIMA
#
# FORECASTING POLICY:
#   - Only services with >=95% date coverage are forecasted
#   - Missing service dates are NOT treated as zero demand
#   - Missing historical observations may be interpolated ONLY
#     temporarily for model fitting
#   - Validation is performed only on genuinely observed dates
#
# OUTPUT:
#   Seat-based demand forecast for the next 30 days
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

from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

warnings.filterwarnings("ignore")

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 180)


print("=" * 80)
print("SUHARA TRAVELS - SEAT-BASED DEMAND FORECASTING")
print("=" * 80)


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

FORECAST_OUTPUT_DIR = (
    OUTPUT_DIR
    / "forecast_plots"
)

FORECAST_OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


BOOKINGS_FILE = (
    CLEANED_DIR
    / "Bookings_Cleaned.xlsx"
)


if not BOOKINGS_FILE.exists():

    raise FileNotFoundError(
        f"\nBookings file not found:\n{BOOKINGS_FILE}"
    )


# ============================================================
# 3. SAFE DATE CONVERSION
# ============================================================

def safe_parse_date(value):

    if pd.isna(value):
        return pd.NaT

    if isinstance(value, pd.Timestamp):

        return value.normalize()

    if isinstance(value, np.datetime64):

        try:
            return pd.Timestamp(value).normalize()

        except:
            return pd.NaT

    text = str(value).strip()

    if text == "":
        return pd.NaT

    # --------------------------------------------------------
    # Numeric Excel serial dates
    # --------------------------------------------------------

    try:

        number = float(text)

    except:

        number = None

    if number is not None and np.isfinite(number):

        if 20000 <= number <= 100000:

            try:

                return (
                    pd.Timestamp("1899-12-30")
                    +
                    pd.to_timedelta(
                        number,
                        unit="D"
                    )
                ).normalize()

            except:

                return pd.NaT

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

        return pd.to_datetime(
            text,
            errors="coerce",
            dayfirst=True
        )

    except:

        return pd.NaT


# ============================================================
# 4. SERVICE STANDARDIZATION
# ============================================================

def standardize_service(value):

    if pd.isna(value):

        return pd.NA

    value = str(value).strip()

    replacements = {

        "Dindigul* to Chennai":
            "Dindigul to Chennai",

        "Dindigul * to Chennai":
            "Dindigul to Chennai",

        "Chennai to Dindigul*":
            "Chennai to Dindigul",

        "Chennai to Dindigul *":
            "Chennai to Dindigul"

    }

    return replacements.get(
        value,
        value
    )


# ============================================================
# 5. SEAT NUMBER PARSER
# ============================================================
#
# PURPOSE:
# Convert the Seat Numbers field into a reliable seat count.
#
# Examples:
#
#   "1"           -> 1 seat
#   "1,2"         -> 2 seats
#   "1, 2, 3"     -> 3 seats
#   "A1,B1"       -> 2 seats
#   "A1 / B1"     -> 2 seats
#
# We deliberately do NOT use row count as demand.
#
# ============================================================

def parse_seat_tokens(value):

    if pd.isna(value):

        return []

    text = str(value).strip()

    if text == "":
        return []

    # --------------------------------------------------------
    # Normalize separators
    # --------------------------------------------------------

    text = text.replace(
        "\n",
        ","
    )

    text = text.replace(
        "\r",
        ","
    )

    text = text.replace(
        ";",
        ","
    )

    text = text.replace(
        "/",
        ","
    )

    text = text.replace(
        "|",
        ","
    )

    text = text.replace(
        "+",
        ","
    )

    # --------------------------------------------------------
    # Split first on commas
    # --------------------------------------------------------

    parts = []

    for part in text.split(","):

        part = part.strip()

        if part == "":
            continue

        # If spaces separate multiple seat identifiers,
        # split them as well.
        subparts = re.split(
            r"\s+",
            part
        )

        for item in subparts:

            item = item.strip()

            if item != "":
                parts.append(item)

    # --------------------------------------------------------
    # Clean seat tokens
    # --------------------------------------------------------

    clean_tokens = []

    for token in parts:

        token = token.strip()

        # Remove surrounding brackets
        token = token.strip(
            "[](){}"
        )

        if token == "":
            continue

        # Keep alphanumeric seat identifiers
        # Examples: 1, 12, A1, 1A, U1
        match = re.fullmatch(
            r"[A-Za-z]*\d+[A-Za-z]*",
            token
        )

        if match:

            clean_tokens.append(
                token.upper()
            )

        else:

            # If the token contains embedded
            # seat-like values, extract them.
            extracted = re.findall(
                r"[A-Za-z]*\d+[A-Za-z]*",
                token
            )

            for item in extracted:

                clean_tokens.append(
                    item.upper()
                )

    # --------------------------------------------------------
    # Remove duplicate seats within one booking
    # --------------------------------------------------------

    unique_tokens = list(
        dict.fromkeys(
            clean_tokens
        )
    )

    return unique_tokens


def count_seats(value):
    value = re.sub(r'\d+\s*seats?\s*$', '', str(value), flags=re.I) if not pd.isna(value) else value

    return len(
        parse_seat_tokens(value)
    )


# ============================================================
# 6. LOAD BOOKINGS
# ============================================================

print("\nLoading bookings...")

bookings = pd.read_excel(
    BOOKINGS_FILE
)

bookings.columns = (
    bookings.columns
    .astype(str)
    .str.strip()
)


print(
    "Original booking rows:",
    len(bookings)
)


# ============================================================
# 7. VALIDATE REQUIRED COLUMNS
# ============================================================

required_columns = [
    "Journey Date",
    "Service",
    "Seat Numbers",
    "Number"
]


missing_columns = [

    col

    for col in required_columns

    if col not in bookings.columns

]


if missing_columns:

    raise ValueError(
        "\nRequired columns are missing:\n"
        + "\n".join(
            missing_columns
        )
    )


# ============================================================
# 8. CLEAN JOURNEY DATE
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


bookings = bookings[
    bookings[
        "Journey Date"
    ].notna()
].copy()


# ============================================================
# 9. STANDARDIZE SERVICE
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


bookings = bookings[
    bookings[
        "Service"
    ].notna()
].copy()


# ============================================================
# 10. CALCULATE SEATS PER BOOKING
# ============================================================

print(
    "\nCalculating seats from Seat Numbers..."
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


# ============================================================
# 11. SEAT PARSING QUALITY CHECK
# ============================================================

total_rows = len(
    bookings
)

rows_with_seats = int(
    (
        bookings[
            "Seats_Booked"
        ] > 0
    ).sum()
)

rows_without_seats = (
    total_rows
    -
    rows_with_seats
)


print(
    "\nSeat parsing results:"
)

print(
    "Booking rows:",
    total_rows
)

print(
    "Rows with valid seat count:",
    rows_with_seats
)

print(
    "Rows with no valid seat count:",
    rows_without_seats
)

print(
    "Seat parsing coverage:",
    round(
        rows_with_seats
        /
        max(
            total_rows,
            1
        )
        * 100,
        2
    ),
    "%"
)


# ============================================================
# 12. STOP IF SEAT PARSING FAILED
# ============================================================

if rows_with_seats == 0:

    raise ValueError(
        "\nNo valid seat numbers could be extracted.\n"
        "The Seat Numbers format needs to be inspected "
        "before forecasting."
    )


# ============================================================
# 13. PREVIEW SEAT PARSING
# ============================================================

seat_preview = bookings[
    [
        "Number",
        "Seat Numbers",
        "Seats_Booked"
    ]
].head(15)


print(
    "\nSeat parsing preview:"
)

print(
    seat_preview.to_string(
        index=False
    )
)


# ============================================================
# 14. REMOVE INVALID SEAT RECORDS
# ============================================================

bookings = bookings[
    bookings[
        "Seats_Booked"
    ] > 0
].copy()


# ============================================================
# 15. DAILY SEAT DEMAND
# ============================================================
#
# THIS IS THE KEY CORRECTION.
#
# Previously:
#     Number.nunique()
#
# Now:
#     SUM(Seats_Booked)
#
# Therefore the forecasting target is actual passenger/seat
# demand.
#
# ============================================================

daily_seat_demand = (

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

        Booking_Transactions=(
            "Number",
            "nunique"
        )

    )

)


daily_seat_demand = (
    daily_seat_demand
    .sort_values(
        [
            "Service",
            "Journey Date"
        ]
    )
    .reset_index(drop=True)
)


print(
    "\nDaily seat demand created."
)

print(
    daily_seat_demand.head(10)
)


# ============================================================
# 16. SERVICE COVERAGE
# ============================================================
#
# We do NOT assume missing dates = zero.
#
# Coverage:
#
# observed service dates /
# expected calendar dates
#
# ============================================================

coverage_rows = []


for service in sorted(
    daily_seat_demand[
        "Service"
    ].unique()
):

    service_data = (
        daily_seat_demand[
            daily_seat_demand[
                "Service"
            ] == service
        ]
    )

    min_date = (
        service_data[
            "Journey Date"
        ].min()
    )

    max_date = (
        service_data[
            "Journey Date"
        ].max()
    )

    expected_dates = pd.date_range(
        min_date,
        max_date,
        freq="D"
    )

    observed_dates = (
        service_data[
            "Journey Date"
        ]
        .nunique()
    )

    expected_count = len(
        expected_dates
    )

    coverage = (

        observed_dates
        /
        expected_count
        *
        100

    )

    coverage_rows.append({

        "Service":
            service,

        "Observed_Dates":
            observed_dates,

        "Expected_Dates":
            expected_count,

        "Coverage_Percent":
            coverage,

        "Min_Date":
            min_date,

        "Max_Date":
            max_date

    })


coverage_df = pd.DataFrame(
    coverage_rows
)


coverage_df[
    "Forecast_Eligible"
] = (
    coverage_df[
        "Coverage_Percent"
    ] >= 95
)


print(
    "\n" + "=" * 80
)

print(
    "SERVICE COVERAGE"
)

print(
    "=" * 80
)

print(
    coverage_df.to_string(
        index=False
    )
)


# ============================================================
# 17. IDENTIFY HIGH-COVERAGE SERVICES
# ============================================================

HIGH_COVERAGE_THRESHOLD = 95.0


high_coverage_services = (

    coverage_df[
        coverage_df[
            "Coverage_Percent"
        ] >= HIGH_COVERAGE_THRESHOLD
    ][
        "Service"
    ]
    .tolist()

)


low_coverage_services = (

    coverage_df[
        coverage_df[
            "Coverage_Percent"
        ] < HIGH_COVERAGE_THRESHOLD
    ][
        "Service"
    ]
    .tolist()

)


print(
    "\nHigh-coverage services:"
)

for service in high_coverage_services:

    print(
        "  ✓",
        service
    )


print(
    "\nLow-coverage services:"
)

for service in low_coverage_services:

    print(
        "  -",
        service
    )


# ============================================================
# 18. FUNCTION: PREPARE REGULAR SERIES
# ============================================================
#
# Missing dates remain NaN.
#
# They are NOT converted to zero.
#
# For model fitting only, we interpolate time-wise.
#
# ============================================================

def prepare_service_series(
    service
):

    service_data = (
        daily_seat_demand[
            daily_seat_demand[
                "Service"
            ] == service
        ]
        .copy()
        .sort_values(
            "Journey Date"
        )
    )

    service_data = (
        service_data
        .drop_duplicates(
            subset=[
                "Journey Date"
            ]
        )
    )

    service_data = (
        service_data
        .set_index(
            "Journey Date"
        )
    )

    full_index = pd.date_range(
        service_data.index.min(),
        service_data.index.max(),
        freq="D"
    )

    observed_series = (
        service_data[
            "Seats_Booked"
        ]
        .reindex(
            full_index
        )
    )

    observed_series.index.name = (
        "Journey Date"
    )

    # --------------------------------------------------------
    # IMPORTANT:
    # Do NOT fill missing dates with zero.
    #
    # Interpolation is ONLY used to create a regular modelling
    # series.
    # --------------------------------------------------------

    model_series = (
        observed_series
        .interpolate(
            method="time",
            limit_direction="both"
        )
    )

    model_series = (
        model_series
        .astype(float)
        .clip(lower=0)
    )

    return (
        observed_series,
        model_series
    )


# ============================================================
# 19. FORECAST FUNCTIONS
# ============================================================

def seasonal_naive_forecast(
    train_series,
    horizon,
    seasonal_period=7
):

    values = np.asarray(
        train_series,
        dtype=float
    )

    values = values[
        np.isfinite(values)
    ]

    if len(values) < seasonal_period:

        raise ValueError(
            "Not enough observations for Seasonal Naive."
        )

    last_season = values[
        -seasonal_period:
    ]

    repeats = int(
        np.ceil(
            horizon
            /
            seasonal_period
        )
    )

    forecast = np.tile(
        last_season,
        repeats
    )[:horizon]

    return np.maximum(
        forecast,
        0
    )


def holt_winters_forecast(
    train_series,
    horizon
):

    model = ExponentialSmoothing(

        train_series,

        trend="add",

        seasonal="add",

        seasonal_periods=7,

        initialization_method="estimated"

    )

    fitted = model.fit(
        optimized=True
    )

    forecast = fitted.forecast(
        horizon
    )

    return np.maximum(
        np.asarray(
            forecast,
            dtype=float
        ),
        0
    )


def sarima_forecast(
    train_series,
    horizon
):

    model = SARIMAX(

        train_series,

        order=(
            1,
            1,
            1
        ),

        seasonal_order=(
            1,
            1,
            1,
            7
        ),

        enforce_stationarity=False,

        enforce_invertibility=False

    )

    fitted = model.fit(
        disp=False
    )

    forecast = fitted.forecast(
        steps=horizon
    )

    return np.maximum(
        np.asarray(
            forecast,
            dtype=float
        ),
        0
    )


# ============================================================
# 20. METRIC FUNCTIONS
# ============================================================

def calculate_metrics(
    actual,
    predicted
):

    actual = np.asarray(
        actual,
        dtype=float
    )

    predicted = np.asarray(
        predicted,
        dtype=float
    )

    predicted = np.maximum(
        predicted,
        0
    )

    mae = np.mean(
        np.abs(
            actual - predicted
        )
    )

    rmse = np.sqrt(
        np.mean(
            (
                actual - predicted
            ) ** 2
        )
    )

    denominator = np.sum(
        np.abs(actual)
    )

    if denominator > 0:

        wmape = (

            np.sum(
                np.abs(
                    actual - predicted
                )
            )

            /

            denominator

            *

            100

        )

    else:

        wmape = np.nan

    return (
        mae,
        rmse,
        wmape
    )


# ============================================================
# 21. MODEL VALIDATION
# ============================================================

VALIDATION_DAYS = 30


model_results = []

best_models = []

forecast_results = []


# ============================================================
# 22. FORECAST EACH HIGH-COVERAGE SERVICE
# ============================================================

for service in high_coverage_services:

    print(
        "\n" + "=" * 80
    )

    print(
        "SERVICE:",
        service
    )

    print(
        "=" * 80
    )


    # --------------------------------------------------------
    # Prepare series
    # --------------------------------------------------------

    observed_series, model_series = (
        prepare_service_series(
            service
        )
    )


    if len(model_series) <= (
        VALIDATION_DAYS + 14
    ):

        print(
            "Skipped - insufficient history."
        )

        continue


    # --------------------------------------------------------
    # Train / validation split
    # --------------------------------------------------------

    train_series = (
        model_series.iloc[
            :-VALIDATION_DAYS
        ]
    )

    validation_dates = (
        model_series.index[
            -VALIDATION_DAYS:
        ]
    )


    # --------------------------------------------------------
    # IMPORTANT:
    # Evaluate only dates where the ORIGINAL data actually
    # contained observations.
    # --------------------------------------------------------

    actual_validation = (
        observed_series
        .reindex(
            validation_dates
        )
    )


    observed_mask = (
        actual_validation.notna()
    )


    if observed_mask.sum() == 0:

        print(
            "Skipped - no observed validation dates."
        )

        continue


    actual_values = (
        actual_validation[
            observed_mask
        ]
        .astype(float)
        .to_numpy()
    )


    validation_positions = np.where(
        observed_mask.to_numpy()
    )[0]


    # --------------------------------------------------------
    # Model 1 - Seasonal Naive
    # --------------------------------------------------------

    try:

        naive_full_forecast = (
            seasonal_naive_forecast(
                train_series,
                VALIDATION_DAYS,
                seasonal_period=7
            )
        )

        naive_validation = (
            naive_full_forecast[
                validation_positions
            ]
        )

        mae, rmse, wmape = (
            calculate_metrics(
                actual_values,
                naive_validation
            )
        )

        model_results.append({

            "Service":
                service,

            "Model":
                "Seasonal Naive",

            "MAE":
                mae,

            "RMSE":
                rmse,

            "WMAPE_Percent":
                wmape,

            "Validation_Observed_Days":
                int(
                    observed_mask.sum()
                )

        })

        print(
            f"Seasonal Naive | "
            f"MAE={mae:.2f} | "
            f"RMSE={rmse:.2f} | "
            f"WMAPE={wmape:.2f}%"
        )

    except Exception as e:

        print(
            "Seasonal Naive failed:",
            str(e)
        )


    # --------------------------------------------------------
    # Model 2 - Holt Winters
    # --------------------------------------------------------

    try:

        hw_full_forecast = (
            holt_winters_forecast(
                train_series,
                VALIDATION_DAYS
            )
        )

        hw_validation = (
            hw_full_forecast[
                validation_positions
            ]
        )

        mae, rmse, wmape = (
            calculate_metrics(
                actual_values,
                hw_validation
            )
        )

        model_results.append({

            "Service":
                service,

            "Model":
                "Holt-Winters ETS",

            "MAE":
                mae,

            "RMSE":
                rmse,

            "WMAPE_Percent":
                wmape,

            "Validation_Observed_Days":
                int(
                    observed_mask.sum()
                )

        })

        print(
            f"Holt-Winters ETS | "
            f"MAE={mae:.2f} | "
            f"RMSE={rmse:.2f} | "
            f"WMAPE={wmape:.2f}%"
        )

    except Exception as e:

        print(
            "Holt-Winters failed:",
            str(e)
        )


    # --------------------------------------------------------
    # Model 3 - SARIMA
    # --------------------------------------------------------

    try:

        sarima_full_forecast = (
            sarima_forecast(
                train_series,
                VALIDATION_DAYS
            )
        )

        sarima_validation = (
            sarima_full_forecast[
                validation_positions
            ]
        )

        mae, rmse, wmape = (
            calculate_metrics(
                actual_values,
                sarima_validation
            )
        )

        model_results.append({

            "Service":
                service,

            "Model":
                "SARIMA",

            "MAE":
                mae,

            "RMSE":
                rmse,

            "WMAPE_Percent":
                wmape,

            "Validation_Observed_Days":
                int(
                    observed_mask.sum()
                )

        })

        print(
            f"SARIMA | "
            f"MAE={mae:.2f} | "
            f"RMSE={rmse:.2f} | "
            f"WMAPE={wmape:.2f}%"
        )

    except Exception as e:

        print(
            "SARIMA failed:",
            str(e)
        )


# ============================================================
# 23. MODEL RESULTS DATAFRAME
# ============================================================

model_results_df = pd.DataFrame(
    model_results
)


if model_results_df.empty:

    raise ValueError(
        "\nNo forecasting model completed successfully."
    )


model_results_df = (
    model_results_df
    .sort_values(
        [
            "Service",
            "WMAPE_Percent"
        ]
    )
    .reset_index(drop=True)
)


print(
    "\n" + "=" * 80
)

print(
    "MODEL COMPARISON"
)

print(
    "=" * 80
)

print(
    model_results_df.to_string(
        index=False
    )
)


# ============================================================
# 24. SELECT BEST MODEL PER SERVICE
# ============================================================

best_model_df = (

    model_results_df

    .sort_values(
        "WMAPE_Percent"
    )

    .groupby(
        "Service",
        as_index=False
    )

    .first()

)


best_model_df = best_model_df[
    [
        "Service",
        "Model",
        "MAE",
        "RMSE",
        "WMAPE_Percent",
        "Validation_Observed_Days"
    ]
]


print(
    "\n" + "=" * 80
)

print(
    "BEST MODEL BY SERVICE"
)

print(
    "=" * 80
)

print(
    best_model_df.to_string(
        index=False
    )
)


# ============================================================
# 25. REFIT BEST MODEL ON FULL HISTORY
# ============================================================

FORECAST_HORIZON = 30


for _, best_row in best_model_df.iterrows():

    service = best_row[
        "Service"
    ]

    model_name = best_row[
        "Model"
    ]


    observed_series, model_series = (
        prepare_service_series(
            service
        )
    )


    # --------------------------------------------------------
    # Final model
    # --------------------------------------------------------

    if model_name == "Seasonal Naive":

        future_forecast = (
            seasonal_naive_forecast(
                model_series,
                FORECAST_HORIZON,
                seasonal_period=7
            )
        )


    elif model_name == "Holt-Winters ETS":

        future_forecast = (
            holt_winters_forecast(
                model_series,
                FORECAST_HORIZON
            )
        )


    elif model_name == "SARIMA":

        future_forecast = (
            sarima_forecast(
                model_series,
                FORECAST_HORIZON
            )
        )


    else:

        raise ValueError(
            f"Unknown model: {model_name}"
        )


    # --------------------------------------------------------
    # Future dates
    # --------------------------------------------------------

    last_date = (
        model_series.index.max()
    )

    future_dates = pd.date_range(

        start=(
            last_date
            +
            pd.Timedelta(days=1)
        ),

        periods=FORECAST_HORIZON,

        freq="D"

    )


    # --------------------------------------------------------
    # Store forecasts
    # --------------------------------------------------------

    service_forecast = pd.DataFrame({

        "Forecast_Date":
            future_dates,

        "Service":
            service,

        "Forecasted_Demand_Seats":
            np.maximum(
                future_forecast,
                0
            ),

        "Selected_Model":
            model_name

    })


    forecast_results.append(
        service_forecast
    )


# ============================================================
# 26. COMBINE ALL FORECASTS
# ============================================================

if len(forecast_results) == 0:

    raise ValueError(
        "No future forecasts were generated."
    )


forecast_df = pd.concat(
    forecast_results,
    ignore_index=True
)


forecast_df[
    "Forecasted_Demand_Seats"
] = pd.to_numeric(
    forecast_df[
        "Forecasted_Demand_Seats"
    ],
    errors="coerce"
)


forecast_df[
    "Forecasted_Demand_Seats"
] = (
    forecast_df[
        "Forecasted_Demand_Seats"
    ]
    .clip(lower=0)
)


forecast_df = (
    forecast_df
    .sort_values(
        [
            "Forecast_Date",
            "Service"
        ]
    )
    .reset_index(drop=True)
)


# ============================================================
# 27. FORECAST SUMMARY
# ============================================================

forecast_summary = (

    forecast_df

    .groupby(
        "Service",
        as_index=False
    )

    .agg(

        Average_Forecasted_Seats=(
            "Forecasted_Demand_Seats",
            "mean"
        ),

        Minimum_Forecasted_Seats=(
            "Forecasted_Demand_Seats",
            "min"
        ),

        Maximum_Forecasted_Seats=(
            "Forecasted_Demand_Seats",
            "max"
        )

    )

)


print(
    "\n" + "=" * 80
)

print(
    "30-DAY SEAT DEMAND FORECAST SUMMARY"
)

print(
    "=" * 80
)

print(
    forecast_summary.to_string(
        index=False
    )
)


# ============================================================
# 28. IMPORTANT VALIDATION:
# HISTORICAL SEATS VS FORECASTED SEATS
# ============================================================

historical_summary = (

    daily_seat_demand

    .groupby(
        "Service",
        as_index=False
    )

    .agg(

        Historical_Average_Seats=(
            "Seats_Booked",
            "mean"
        ),

        Historical_Median_Seats=(
            "Seats_Booked",
            "median"
        ),

        Historical_Min_Seats=(
            "Seats_Booked",
            "min"
        ),

        Historical_Max_Seats=(
            "Seats_Booked",
            "max"
        )

    )

)


forecast_comparison = (
    historical_summary
    .merge(
        forecast_summary,
        on="Service",
        how="left"
    )
)


forecast_comparison[
    "Forecast_vs_Historical_Percent"
] = (

    forecast_comparison[
        "Average_Forecasted_Seats"
    ]

    /

    forecast_comparison[
        "Historical_Average_Seats"
    ]

    *

    100

)


print(
    "\n" + "=" * 80
)

print(
    "HISTORICAL SEAT DEMAND VS FORECAST"
)

print(
    "=" * 80
)

print(
    forecast_comparison.to_string(
        index=False
    )
)


# ============================================================
# 29. SAVE DAILY SEAT DEMAND
# ============================================================

daily_seat_file = (
    OUTPUT_DIR
    /
    "Suhara_Daily_Seat_Demand.xlsx"
)


daily_seat_demand.to_excel(
    daily_seat_file,
    index=False
)


# ============================================================
# 30. SAVE MODEL COMPARISON
# ============================================================

model_comparison_file = (
    OUTPUT_DIR
    /
    "Suhara_Forecasting_Model_Comparison.xlsx"
)


with pd.ExcelWriter(
    model_comparison_file,
    engine="openpyxl"
) as writer:

    model_results_df.to_excel(
        writer,
        sheet_name="Model Comparison",
        index=False
    )

    best_model_df.to_excel(
        writer,
        sheet_name="Best Model",
        index=False
    )

    coverage_df.to_excel(
        writer,
        sheet_name="Service Coverage",
        index=False
    )


# ============================================================
# 31. SAVE BEST MODEL FILE
# ============================================================

best_model_file = (
    OUTPUT_DIR
    /
    "Suhara_Best_Model_By_Service.xlsx"
)


best_model_df.to_excel(
    best_model_file,
    index=False
)


# ============================================================
# 32. SAVE FINAL SEAT FORECAST
# ============================================================

forecast_file = (
    OUTPUT_DIR
    /
    "Suhara_Demand_Forecasts.xlsx"
)


with pd.ExcelWriter(
    forecast_file,
    engine="openpyxl"
) as writer:

    forecast_df.to_excel(
        writer,
        sheet_name="Seat Forecast",
        index=False
    )

    forecast_summary.to_excel(
        writer,
        sheet_name="Forecast Summary",
        index=False
    )

    forecast_comparison.to_excel(
        writer,
        sheet_name="Historical vs Forecast",
        index=False
    )


# ============================================================
# 33. SAVE COVERAGE FILE
# ============================================================

coverage_file = (
    OUTPUT_DIR
    /
    "Suhara_Forecasting_Service_Coverage.xlsx"
)


coverage_df.to_excel(
    coverage_file,
    index=False
)


# ============================================================
# 34. FORECAST PLOTS
# ============================================================

for service in high_coverage_services:

    historical = (
        daily_seat_demand[
            daily_seat_demand[
                "Service"
            ] == service
        ]
        .sort_values(
            "Journey Date"
        )
    )

    future = (
        forecast_df[
            forecast_df[
                "Service"
            ] == service
        ]
        .sort_values(
            "Forecast_Date"
        )
    )


    if historical.empty:
        continue

    if future.empty:
        continue


    plt.figure(
        figsize=(14, 6)
    )


    # Historical observed seats
    plt.plot(

        historical[
            "Journey Date"
        ],

        historical[
            "Seats_Booked"
        ],

        label="Historical Seats",

        linewidth=1.5

    )


    # Forecast
    plt.plot(

        future[
            "Forecast_Date"
        ],

        future[
            "Forecasted_Demand_Seats"
        ],

        linestyle="--",

        marker="o",

        markersize=3,

        label="Forecasted Seats"

    )


    # Boundary between historical and future
    forecast_start = (
        future[
            "Forecast_Date"
        ].min()
    )


    plt.axvline(

        forecast_start,

        linestyle=":",

        linewidth=1,

        label="Forecast Start"

    )


    plt.title(
        f"Seat Demand Forecast - {service}"
    )

    plt.xlabel(
        "Journey Date"
    )

    plt.ylabel(
        "Number of Seats"
    )

    plt.legend()

    plt.grid(
        alpha=0.25
    )

    plt.tight_layout()


    safe_name = re.sub(
        r"[^A-Za-z0-9]+",
        "_",
        service
    )


    plot_path = (
        FORECAST_OUTPUT_DIR
        /
        f"{safe_name}_Seat_Demand_Forecast.png"
    )


    plt.savefig(
        plot_path,
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()

    plt.close()


# ============================================================
# 35. FINAL VALIDATION CHECKS
# ============================================================

print(
    "\n" + "=" * 80
)

print(
    "FINAL VALIDATION"
)

print(
    "=" * 80
)


# Check 1
print(
    "\n1. Demand unit:"
)

print(
    "   SEATS"
)


# Check 2
print(
    "\n2. Forecast services:"
)

for service in (
    forecast_df[
        "Service"
    ]
    .unique()
):

    print(
        "   ✓",
        service
    )


# Check 3
print(
    "\n3. Forecast horizon:"
)

print(
    forecast_df[
        "Forecast_Date"
    ].min(),
    "to",
    forecast_df[
        "Forecast_Date"
    ].max()
)


# Check 4
print(
    "\n4. Forecast rows:"
)

print(
    len(
        forecast_df
    )
)


# Check 5
print(
    "\n5. Negative forecast values:"
)

negative_count = int(
    (
        forecast_df[
            "Forecasted_Demand_Seats"
        ]
        < 0
    ).sum()
)

print(
    negative_count
)


# Check 6
print(
    "\n6. Missing forecast values:"
)

missing_count = int(
    forecast_df[
        "Forecasted_Demand_Seats"
    ]
    .isna()
    .sum()
)

print(
    missing_count
)


# ============================================================
# 36. FINAL OUTPUT
# ============================================================

print(
    "\n" + "=" * 80
)

print(
    "SEAT-BASED DEMAND FORECASTING COMPLETE"
)

print(
    "=" * 80
)


print(
    "\nDaily seat demand:"
)

print(
    daily_seat_file
)


print(
    "\nModel comparison:"
)

print(
    model_comparison_file
)


print(
    "\nBest model by service:"
)

print(
    best_model_file
)


print(
    "\nFinal 30-day seat forecast:"
)

print(
    forecast_file
)


print(
    "\nCoverage:"
)

print(
    coverage_file
)


print(
    "\nForecast plots:"
)

print(
    FORECAST_OUTPUT_DIR
)


print(
    "\n" + "=" * 80
)

print(
    "READY FOR THE UNIFIED PREDICTION LAYER"
)

print(
    "=" * 80
)