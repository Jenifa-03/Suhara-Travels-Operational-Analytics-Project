import os
# ============================================================
# SUHARA TRAVELS
# ADAPTIVE DECISION INTELLIGENCE ENGINE
# ============================================================
#
# FLOW
# ----
# Unified Predictions
#       ↓
# Historical Benchmark
#       ↓
# Gap Detection
#       ↓
# Business Diagnosis
#       ↓
# Root Cause
#       ↓
# Candidate Actions
#       ↓
# What-If Scenario Evaluation
#       ↓
# Actionability Score
#       ↓
# Confidence
#       ↓
# AI Recommendation
#       ↓
# DO / DON'T / WHY
#
# IMPORTANT
# ---------
# What-if effects are SCENARIO ASSUMPTIONS.
# They are NOT claimed to be causal ML predictions.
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
import warnings

warnings.filterwarnings("ignore")

pd.set_option(
    "display.max_columns",
    None
)

pd.set_option(
    "display.width",
    220
)

pd.set_option(
    "display.max_rows",
    100
)


print("=" * 100)
print("SUHARA TRAVELS - ADAPTIVE DECISION INTELLIGENCE ENGINE")
print("=" * 100)


# ============================================================
# 2. PROJECT PATHS
# ============================================================

BASE_DIR = Path(os.environ["SUHARA_BASE"])

OUTPUT_DIR = (
    BASE_DIR
    / "outputs"
)

UNIFIED_DIR = (
    OUTPUT_DIR
    / "unified_prediction"
)

RECOMMENDATION_DIR = (
    OUTPUT_DIR
    / "ai_recommendation_engine"
)

RECOMMENDATION_DIR.mkdir(
    parents=True,
    exist_ok=True
)


UNIFIED_FILE = (
    UNIFIED_DIR
    / "Suhara_Unified_Prediction_Layer.xlsx"
)


if not UNIFIED_FILE.exists():

    raise FileNotFoundError(
        "\nUnified prediction file not found:\n"
        f"{UNIFIED_FILE}\n\n"
        "Run the Unified Prediction Layer first."
    )


print(
    "\nInput file found:"
)

print(
    UNIFIED_FILE
)


# ============================================================
# 3. LOAD UNIFIED PREDICTION DATA
# ============================================================

print(
    "\nLoading unified prediction data..."
)


future = pd.read_excel(

    UNIFIED_FILE,

    sheet_name="Future Predictions"

)


historical = pd.read_excel(

    UNIFIED_FILE,

    sheet_name="Historical Daily Data"

)


capacity_df = pd.read_excel(

    UNIFIED_FILE,

    sheet_name="Capacity"

)


print(
    "\nFuture prediction shape:",
    future.shape
)

print(
    "Historical data shape:",
    historical.shape
)

print(
    "Capacity data shape:",
    capacity_df.shape
)


# ============================================================
# 4. STANDARDIZE COLUMN NAMES
# ============================================================

future.columns = (

    future.columns
    .astype(str)
    .str.strip()

)

historical.columns = (

    historical.columns
    .astype(str)
    .str.strip()

)

capacity_df.columns = (

    capacity_df.columns
    .astype(str)
    .str.strip()

)


# ============================================================
# 5. VALIDATE FUTURE DATA
# ============================================================

required_future = [

    "Forecast_Date",
    "Service",
    "Forecasted_Demand_Seats",
    "Predicted_Cancellation_Rate",
    "Expected_Active_Seats",
    "Estimated_Capacity",
    "Expected_Occupancy_Percentage",
    "Predicted_Revenue"

]


missing_future = [

    col

    for col in required_future

    if col not in future.columns

]


if missing_future:

    raise ValueError(

        "\nMissing columns in Future Predictions:\n"

        +

        "\n".join(
            missing_future
        )

    )


# ============================================================
# 6. VALIDATE HISTORICAL DATA
# ============================================================

required_historical = [

    "Journey Date",
    "Service",
    "Seats_Booked",
    "Cancelled_Seats",
    "Cancellation_Rate",
    "Historical_Active_Seats",
    "Historical_Revenue",
    "Revenue_Per_Seat",
    "Historical_Occupancy"

]


missing_historical = [

    col

    for col in required_historical

    if col not in historical.columns

]


if missing_historical:

    raise ValueError(

        "\nMissing columns in Historical Daily Data:\n"

        +

        "\n".join(
            missing_historical
        )

    )


# ============================================================
# 7. DATE CONVERSION
# ============================================================

future[
    "Forecast_Date"
] = pd.to_datetime(

    future[
        "Forecast_Date"
    ],

    errors="coerce"

)


historical[
    "Journey Date"
] = pd.to_datetime(

    historical[
        "Journey Date"
    ],

    errors="coerce"

)


future = future[
    future[
        "Forecast_Date"
    ].notna()
].copy()


historical = historical[
    historical[
        "Journey Date"
    ].notna()
].copy()


# ============================================================
# 8. NUMERIC CONVERSION
# ============================================================

numeric_future_columns = [

    "Forecasted_Demand_Seats",
    "Predicted_Cancellation_Rate",
    "Expected_Active_Seats",
    "Estimated_Capacity",
    "Expected_Occupancy_Percentage",
    "Predicted_Revenue"

]


for col in numeric_future_columns:

    future[col] = pd.to_numeric(

        future[col],

        errors="coerce"

    )


numeric_historical_columns = [

    "Seats_Booked",
    "Cancelled_Seats",
    "Cancellation_Rate",
    "Historical_Active_Seats",
    "Historical_Revenue",
    "Revenue_Per_Seat",
    "Historical_Occupancy"

]


for col in numeric_historical_columns:

    historical[col] = pd.to_numeric(

        historical[col],

        errors="coerce"

    )


# ============================================================
# 9. STANDARDIZE SERVICES
# ============================================================

def standardize_service(value):

    if pd.isna(value):

        return np.nan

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


future[
    "Service"
] = future[
    "Service"
].apply(
    standardize_service
)


historical[
    "Service"
] = historical[
    "Service"
].apply(
    standardize_service
)


# ============================================================
# 10. HISTORICAL BENCHMARKS BY SERVICE
# ============================================================
#
# Each future prediction is compared with its OWN service
# history rather than one universal benchmark.
#
# This is important because routes have different normal
# operating patterns.
#
# ============================================================

historical_benchmarks = (

    historical

    .groupby(
        "Service",
        as_index=False
    )

    .agg(

        Historical_Avg_Demand=(
            "Seats_Booked",
            "mean"
        ),

        Historical_Median_Demand=(
            "Seats_Booked",
            "median"
        ),

        Historical_Avg_Cancellation=(
            "Cancellation_Rate",
            "mean"
        ),

        Historical_Avg_Occupancy=(
            "Historical_Occupancy",
            "mean"
        ),

        Historical_Median_Occupancy=(
            "Historical_Occupancy",
            "median"
        ),

        Historical_Avg_Revenue=(
            "Historical_Revenue",
            "mean"
        ),

        Historical_Median_Revenue=(
            "Historical_Revenue",
            "median"
        ),

        Historical_Avg_Active_Seats=(
            "Historical_Active_Seats",
            "mean"
        ),

        Historical_Avg_Revenue_Per_Seat=(
            "Revenue_Per_Seat",
            "mean"
        ),

        Historical_Demand_Std=(
            "Seats_Booked",
            "std"
        ),

        Historical_Revenue_Std=(
            "Historical_Revenue",
            "std"
        )

    )

)


# ============================================================
# 11. FILL BENCHMARK NaNs
# ============================================================

benchmark_numeric = [

    col

    for col in historical_benchmarks.columns

    if col != "Service"

]


for col in benchmark_numeric:

    historical_benchmarks[col] = (

        historical_benchmarks[col]

        .replace(
            [
                np.inf,
                -np.inf
            ],
            np.nan
        )

        .fillna(0)

    )


# ============================================================
# 12. MERGE BENCHMARKS WITH FUTURE PREDICTIONS
# ============================================================

decision_df = future.merge(

    historical_benchmarks,

    on="Service",

    how="left"

)


# ============================================================
# 13. SAFE DIVISION FUNCTION
# ============================================================

def safe_pct_gap(
    future_value,
    historical_value
):

    if (
        pd.isna(
            historical_value
        )
        or
        historical_value == 0
    ):

        return np.nan

    return (

        (
            future_value
            -
            historical_value
        )

        /

        historical_value

        *

        100

    )


# ============================================================
# 14. CALCULATE BUSINESS GAPS
# ============================================================

decision_df[
    "Demand_Gap_Percent"
] = decision_df.apply(

    lambda row:

    safe_pct_gap(

        row[
            "Forecasted_Demand_Seats"
        ],

        row[
            "Historical_Avg_Demand"
        ]

    ),

    axis=1

)


decision_df[
    "Revenue_Gap_Percent"
] = decision_df.apply(

    lambda row:

    safe_pct_gap(

        row[
            "Predicted_Revenue"
        ],

        row[
            "Historical_Avg_Revenue"
        ]

    ),

    axis=1

)


decision_df[
    "Occupancy_Gap_Points"
] = (

    decision_df[
        "Expected_Occupancy_Percentage"
    ]

    -

    decision_df[
        "Historical_Avg_Occupancy"
    ]

)


decision_df[
    "Cancellation_Gap_Points"
] = (

    decision_df[
        "Predicted_Cancellation_Rate"
    ]

    -

    decision_df[
        "Historical_Avg_Cancellation"
    ]

)


# ============================================================
# 15. GAP CATEGORIES
# ============================================================

def demand_gap_category(value):

    if pd.isna(value):

        return "Unknown"

    if value <= -20:

        return "Significantly Below Normal"

    elif value <= -10:

        return "Below Normal"

    elif value < 10:

        return "Near Normal"

    elif value < 20:

        return "Above Normal"

    else:

        return "Significantly Above Normal"


def revenue_gap_category(value):

    if pd.isna(value):

        return "Unknown"

    if value <= -20:

        return "Significantly Below Normal"

    elif value <= -10:

        return "Below Normal"

    elif value < 10:

        return "Near Normal"

    elif value < 20:

        return "Above Normal"

    else:

        return "Significantly Above Normal"


def occupancy_gap_category(value):

    if pd.isna(value):

        return "Unknown"

    if value <= -15:

        return "Significantly Below Normal"

    elif value <= -5:

        return "Below Normal"

    elif value < 5:

        return "Near Normal"

    elif value < 15:

        return "Above Normal"

    else:

        return "Significantly Above Normal"


def cancellation_gap_category(value):

    if pd.isna(value):

        return "Unknown"

    if value >= 5:

        return "Significantly Above Normal"

    elif value >= 2:

        return "Above Normal"

    elif value > -2:

        return "Near Normal"

    elif value > -5:

        return "Below Normal"

    else:

        return "Significantly Below Normal"


decision_df[
    "Demand_Gap_Category"
] = (

    decision_df[
        "Demand_Gap_Percent"
    ]

    .apply(
        demand_gap_category
    )

)


decision_df[
    "Revenue_Gap_Category"
] = (

    decision_df[
        "Revenue_Gap_Percent"
    ]

    .apply(
        revenue_gap_category
    )

)


decision_df[
    "Occupancy_Gap_Category"
] = (

    decision_df[
        "Occupancy_Gap_Points"
    ]

    .apply(
        occupancy_gap_category
    )

)


decision_df[
    "Cancellation_Gap_Category"
] = (

    decision_df[
        "Cancellation_Gap_Points"
    ]

    .apply(
        cancellation_gap_category
    )

)


# ============================================================
# 16. BUSINESS DIAGNOSIS
# ============================================================
#
# The system first determines WHAT KIND OF PROBLEM exists.
#
# It does NOT immediately jump to a recommendation.
#
# ============================================================

def diagnose_business_situation(row):

    demand_gap = row[
        "Demand_Gap_Percent"
    ]

    revenue_gap = row[
        "Revenue_Gap_Percent"
    ]

    occupancy_gap = row[
        "Occupancy_Gap_Points"
    ]

    cancellation_gap = row[
        "Cancellation_Gap_Points"
    ]

    occupancy = row[
        "Expected_Occupancy_Percentage"
    ]


    # --------------------------------------------------------
    # CAPACITY PRESSURE
    # --------------------------------------------------------

    if (
        occupancy >= 90
        and
        demand_gap >= 10
    ):

        return "Capacity Pressure"


    # --------------------------------------------------------
    # CANCELLATION LEAKAGE
    # --------------------------------------------------------

    if (
        cancellation_gap >= 3
        and
        demand_gap >= -10
        and
        occupancy < 85
    ):

        return "Cancellation Leakage"


    # --------------------------------------------------------
    # DEMAND WEAKNESS
    # --------------------------------------------------------

    if (
        demand_gap <= -20
        and
        occupancy_gap <= -10
    ):

        return "Demand Weakness"


    # --------------------------------------------------------
    # REVENUE WEAKNESS
    # --------------------------------------------------------

    if (
        revenue_gap <= -20
        and
        demand_gap > -20
    ):

        return "Revenue Weakness"


    # --------------------------------------------------------
    # STRONG PERFORMANCE
    # --------------------------------------------------------

    if (
        demand_gap >= 10
        and
        revenue_gap >= 10
        and
        occupancy >= 75
        and
        cancellation_gap <= 2
    ):

        return "Strong Performance"


    # --------------------------------------------------------
    # UNDER UTILIZATION
    # --------------------------------------------------------

    if occupancy < 50:

        return "Under-utilization"


    # --------------------------------------------------------
    # HEALTHY
    # --------------------------------------------------------

    if (
        occupancy >= 50
        and
        occupancy < 90
        and
        cancellation_gap < 3
        and
        revenue_gap > -20
    ):

        return "Healthy / Monitor"


    return "Mixed Signals"


decision_df[
    "Business_Diagnosis"
] = decision_df.apply(

    diagnose_business_situation,

    axis=1

)


# ============================================================
# 17. ROOT-CAUSE LOGIC
# ============================================================

def determine_root_cause(row):

    diagnosis = row[
        "Business_Diagnosis"
    ]

    demand_gap = row[
        "Demand_Gap_Percent"
    ]

    revenue_gap = row[
        "Revenue_Gap_Percent"
    ]

    cancellation_gap = row[
        "Cancellation_Gap_Points"
    ]

    occupancy_gap = row[
        "Occupancy_Gap_Points"
    ]


    if diagnosis == "Demand Weakness":

        return (
            "Forecast demand is materially below "
            "the route's historical level."
        )


    if diagnosis == "Cancellation Leakage":

        return (
            "Forecast cancellations are above the "
            "route's historical level, reducing "
            "expected active seats."
        )


    if diagnosis == "Capacity Pressure":

        return (
            "Expected occupancy is near capacity "
            "and demand is above the historical level."
        )


    if diagnosis == "Revenue Weakness":

        return (
            "Predicted revenue is materially below "
            "the route's historical level."
        )


    if diagnosis == "Under-utilization":

        return (
            "Expected occupancy indicates substantial "
            "unused capacity."
        )


    if diagnosis == "Strong Performance":

        return (
            "Demand, revenue and occupancy are healthy "
            "relative to historical performance."
        )


    if diagnosis == "Healthy / Monitor":

        return (
            "Predicted operating conditions are broadly "
            "within the route's normal range."
        )


    return (
        "Multiple indicators show mixed movement; "
        "management review is recommended."
    )


decision_df[
    "Root_Cause"
] = decision_df.apply(

    determine_root_cause,

    axis=1

)


# ============================================================
# 18. ACTIONABILITY SCORE
# ============================================================
#
# Components:
#
# Severity
# Impact
# Evidence Strength
# Urgency
#
# Score = weighted combination.
#
# ============================================================

def calculate_severity(row):

    values = [

        abs(
            row[
                "Demand_Gap_Percent"
            ]
        )
        if pd.notna(
            row[
                "Demand_Gap_Percent"
            ]
        )
        else 0,

        abs(
            row[
                "Revenue_Gap_Percent"
            ]
        )
        if pd.notna(
            row[
                "Revenue_Gap_Percent"
            ]
        )
        else 0,

        abs(
            row[
                "Occupancy_Gap_Points"
            ]
        )
        if pd.notna(
            row[
                "Occupancy_Gap_Points"
            ]
        )
        else 0,

        abs(
            row[
                "Cancellation_Gap_Points"
            ]
        )
        if pd.notna(
            row[
                "Cancellation_Gap_Points"
            ]
        )
        else 0

    ]


    max_gap = max(
        values
    )


    return min(
        max_gap / 30,
        1
    )


def calculate_impact(row):

    revenue_gap = row[
        "Revenue_Gap_Percent"
    ]

    if pd.isna(
        revenue_gap
    ):

        return 0.5


    return min(

        max(
            abs(
                revenue_gap
            ) / 30,

            0

        ),

        1

    )


def calculate_urgency(row):

    diagnosis = row[
        "Business_Diagnosis"
    ]

    if diagnosis == "Capacity Pressure":

        return 1.0

    if diagnosis == "Cancellation Leakage":

        return 0.85

    if diagnosis == "Demand Weakness":

        return 0.75

    if diagnosis == "Revenue Weakness":

        return 0.75

    if diagnosis == "Under-utilization":

        return 0.65

    if diagnosis == "Mixed Signals":

        return 0.60

    if diagnosis == "Strong Performance":

        return 0.20

    return 0.30


decision_df[
    "Severity_Score"
] = decision_df.apply(

    calculate_severity,

    axis=1

)


decision_df[
    "Impact_Score"
] = decision_df.apply(

    calculate_impact,

    axis=1

)


decision_df[
    "Urgency_Score"
] = decision_df.apply(

    calculate_urgency,

    axis=1

)


# ============================================================
# 19. EVIDENCE STRENGTH
# ============================================================

def evidence_strength(row):

    benchmark_count = 0

    checks = [

        row[
            "Historical_Avg_Demand"
        ] > 0,

        row[
            "Historical_Avg_Revenue"
        ] > 0,

        row[
            "Historical_Avg_Occupancy"
        ] > 0,

        row[
            "Historical_Avg_Cancellation"
        ] >= 0

    ]


    benchmark_count = sum(
        checks
    )


    if benchmark_count >= 4:

        return 1.0

    elif benchmark_count == 3:

        return 0.85

    elif benchmark_count == 2:

        return 0.70

    else:

        return 0.50


decision_df[
    "Evidence_Strength"
] = decision_df.apply(

    evidence_strength,

    axis=1

)


# ============================================================
# 20. ACTIONABILITY SCORE
# ============================================================

decision_df[
    "Actionability_Score"
] = (

    0.35
    *
    decision_df[
        "Severity_Score"
    ]

    +

    0.25
    *
    decision_df[
        "Impact_Score"
    ]

    +

    0.20
    *
    decision_df[
        "Evidence_Strength"
    ]

    +

    0.20
    *
    decision_df[
        "Urgency_Score"
    ]

)


decision_df[
    "Actionability_Score"
] = (

    decision_df[
        "Actionability_Score"
    ]

    .clip(
        0,
        1
    )

)


decision_df[
    "Actionability_Percent"
] = (

    decision_df[
        "Actionability_Score"
    ]

    *

    100

)


# ============================================================
# 21. CONFIDENCE SCORE
# ============================================================

def calculate_confidence(row):

    evidence = row[
        "Evidence_Strength"
    ]

    severity = row[
        "Severity_Score"
    ]

    actionability = row[
        "Actionability_Score"
    ]


    # Confidence is deliberately separate from severity.
    # A severe situation is not automatically a high-confidence
    # situation.

    confidence = (

        0.50
        *
        evidence

        +

        0.25
        *
        min(
            severity + 0.25,
            1
        )

        +

        0.25
        *
        actionability

    )


    return min(
        max(
            confidence,
            0
        ),
        1
    )


decision_df[
    "Recommendation_Confidence_Score"
] = decision_df.apply(

    calculate_confidence,

    axis=1

)


decision_df[
    "Recommendation_Confidence_Percent"
] = (

    decision_df[
        "Recommendation_Confidence_Score"
    ]

    *

    100

)


def confidence_band(value):

    if value >= 80:

        return "High"

    elif value >= 60:

        return "Medium"

    else:

        return "Low"


decision_df[
    "Confidence_Band"
] = (

    decision_df[
        "Recommendation_Confidence_Percent"
    ]

    .apply(
        confidence_band
    )

)


# ============================================================
# 22. SCENARIO ASSUMPTIONS
# ============================================================
#
# These are NOT learned causal effects.
#
# They are conservative scenario assumptions used only to
# demonstrate how different actions could affect the current
# prediction.
#
# ============================================================

SCENARIOS = {

    "Targeted Promotion": {

        "Demand_Lift": 0.10,

        "Cancellation_Reduction": 0.00

    },

    "Agent / Channel Activation": {

        "Demand_Lift": 0.08,

        "Cancellation_Reduction": 0.00

    },

    "Cancellation Intervention": {

        "Demand_Lift": 0.00,

        "Cancellation_Reduction": 0.20

    },

    "Capacity / Service Planning": {

        "Demand_Lift": 0.00,

        "Cancellation_Reduction": 0.00

    },

    "Maintain Current Strategy": {

        "Demand_Lift": 0.00,

        "Cancellation_Reduction": 0.00

    }

}


# ============================================================
# 23. WHAT-IF SIMULATOR
# ============================================================

def simulate_action(
    row,
    action
):

    scenario = SCENARIOS[
        action
    ]


    base_demand = max(

        float(
            row[
                "Forecasted_Demand_Seats"
            ]
        ),

        0

    )


    capacity = row[
        "Estimated_Capacity"
    ]


    if pd.isna(
        capacity
    ):

        capacity = 0


    capacity = max(
        float(capacity),
        0
    )


    base_cancel = min(

        max(

            float(
                row[
                    "Predicted_Cancellation_Rate"
                ]
            ),

            0

        ),

        100

    )


    scenario_demand = (

        base_demand

        *

        (
            1
            +
            scenario[
                "Demand_Lift"
            ]
        )

    )


    scenario_cancel = (

        base_cancel

        *

        (
            1
            -
            scenario[
                "Cancellation_Reduction"
            ]
        )

    )


    scenario_cancel = min(

        max(
            scenario_cancel,
            0
        ),

        100

    )


    scenario_active = (

        scenario_demand

        *

        (
            1
            -
            scenario_cancel / 100
        )

    )


    if capacity > 0:

        scenario_occupancy = (

            scenario_active
            /
            capacity
            *
            100

        )

    else:

        scenario_occupancy = np.nan


    base_revenue = max(

        float(
            row[
                "Predicted_Revenue"
            ]
        ),

        0

    )


    # Revenue is scaled only as a scenario proxy based on
    # active-seat change. It is NOT claimed as a causal
    # revenue forecast.

    base_active = max(

        float(
            row[
                "Expected_Active_Seats"
            ]
        ),

        0

    )


    if base_active > 0:

        scenario_revenue = (

            base_revenue

            *

            (
                scenario_active
                /
                base_active
            )

        )

    else:

        scenario_revenue = base_revenue


    if pd.isna(
        scenario_occupancy
    ):

        occupancy_change = np.nan

    else:

        occupancy_change = (

            scenario_occupancy

            -

            row[
                "Expected_Occupancy_Percentage"
            ]

        )


    revenue_change = (

        scenario_revenue

        -

        base_revenue

    )


    return {

        "Scenario_Demand":
            scenario_demand,

        "Scenario_Cancellation":
            scenario_cancel,

        "Scenario_Active_Seats":
            scenario_active,

        "Scenario_Occupancy":
            scenario_occupancy,

        "Scenario_Revenue":
            scenario_revenue,

        "Scenario_Occupancy_Change":
            occupancy_change,

        "Scenario_Revenue_Change":
            revenue_change

    }


# ============================================================
# 24. SELECT CANDIDATE ACTIONS
# ============================================================

def candidate_actions(
    row
):

    diagnosis = row[
        "Business_Diagnosis"
    ]


    if diagnosis == "Demand Weakness":

        return [

            "Targeted Promotion",

            "Agent / Channel Activation",

            "Maintain Current Strategy"

        ]


    if diagnosis == "Under-utilization":

        return [

            "Targeted Promotion",

            "Agent / Channel Activation",

            "Maintain Current Strategy"

        ]


    if diagnosis == "Cancellation Leakage":

        return [

            "Cancellation Intervention",

            "Maintain Current Strategy"

        ]


    if diagnosis == "Capacity Pressure":

        return [

            "Capacity / Service Planning",

            "Maintain Current Strategy"

        ]


    if diagnosis == "Revenue Weakness":

        return [

            "Targeted Promotion",

            "Agent / Channel Activation",

            "Maintain Current Strategy"

        ]


    if diagnosis == "Strong Performance":

        return [

            "Maintain Current Strategy",

            "Capacity / Service Planning"

        ]


    if diagnosis == "Healthy / Monitor":

        return [

            "Maintain Current Strategy",

            "Capacity / Service Planning"

        ]


    return [

        "Maintain Current Strategy",

        "Targeted Promotion",

        "Cancellation Intervention"

    ]


# ============================================================
# 25. ACTION SCORING
# ============================================================

def score_action(
    row,
    action
):

    scenario = simulate_action(
        row,
        action
    )


    diagnosis = row[
        "Business_Diagnosis"
    ]


    occupancy = row[
        "Expected_Occupancy_Percentage"
    ]


    demand_gap = row[
        "Demand_Gap_Percent"
    ]


    cancellation_gap = row[
        "Cancellation_Gap_Points"
    ]


    revenue_gap = row[
        "Revenue_Gap_Percent"
    ]


    fit = 0.30


    # --------------------------------------------------------
    # Diagnosis-action fit
    # --------------------------------------------------------

    if diagnosis in [

        "Demand Weakness",
        "Under-utilization"

    ]:

        if action == "Targeted Promotion":

            fit = 1.00

        elif action == "Agent / Channel Activation":

            fit = 0.85

        elif action == "Maintain Current Strategy":

            fit = 0.35


    elif diagnosis == "Cancellation Leakage":

        if action == "Cancellation Intervention":

            fit = 1.00

        elif action == "Maintain Current Strategy":

            fit = 0.30


    elif diagnosis == "Capacity Pressure":

        if action == "Capacity / Service Planning":

            fit = 1.00

        elif action == "Maintain Current Strategy":

            fit = 0.50


    elif diagnosis == "Revenue Weakness":

        if action == "Targeted Promotion":

            fit = 0.90

        elif action == "Agent / Channel Activation":

            fit = 0.80

        else:

            fit = 0.35


    elif diagnosis == "Strong Performance":

        if action == "Maintain Current Strategy":

            fit = 1.00

        elif action == "Capacity / Service Planning":

            fit = 0.70


    else:

        if action == "Maintain Current Strategy":

            fit = 0.80


    # --------------------------------------------------------
    # Scenario impact
    # --------------------------------------------------------

    occupancy_improvement = (

        scenario[
            "Scenario_Occupancy_Change"
        ]

        if pd.notna(
            scenario[
                "Scenario_Occupancy_Change"
            ]
        )

        else 0

    )


    revenue_improvement = (

        scenario[
            "Scenario_Revenue_Change"
        ]

        if pd.notna(
            scenario[
                "Scenario_Revenue_Change"
            ]
        )

        else 0

    )


    # Normalize scenario impact

    occupancy_component = min(

        max(
            occupancy_improvement / 15,
            0
        ),

        1

    )


    if row[
        "Predicted_Revenue"
    ] > 0:

        revenue_component = min(

            max(

                revenue_improvement
                /
                row[
                    "Predicted_Revenue"
                ],

                0

            ),

            1

        )

    else:

        revenue_component = 0


    impact = (

        0.60
        *
        occupancy_component

        +

        0.40
        *
        revenue_component

    )


    # Maintain strategy should not receive artificial
    # scenario impact.

    if action == "Maintain Current Strategy":

        impact = 0.40


    # --------------------------------------------------------
    # Evidence
    # --------------------------------------------------------

    evidence = row[
        "Evidence_Strength"
    ]


    # --------------------------------------------------------
    # Final action score
    # --------------------------------------------------------

    score = (

        0.50
        *
        fit

        +

        0.25
        *
        impact

        +

        0.25
        *
        evidence

    )


    return {

        "Action":
            action,

        "Action_Fit":
            fit,

        "Action_Impact":
            impact,

        "Action_Score":
            score,

        **scenario

    }


# ============================================================
# 26. GENERATE BEST ACTION FOR EVERY FUTURE SERVICE-DATE
# ============================================================

recommendation_records = []


for idx, row in decision_df.iterrows():

    actions = candidate_actions(
        row
    )


    action_results = []


    for action in actions:

        result = score_action(

            row,

            action

        )

        action_results.append(
            result
        )


    action_results = sorted(

        action_results,

        key=lambda x:
        x[
            "Action_Score"
        ],

        reverse=True

    )


    best = action_results[0]


    second_best = (

        action_results[1]

        if len(
            action_results
        ) > 1

        else None

    )


    # --------------------------------------------------------
    # Margin between first and second action
    # --------------------------------------------------------

    if second_best is not None:

        action_margin = (

            best[
                "Action_Score"
            ]

            -

            second_best[
                "Action_Score"
            ]

        )

    else:

        action_margin = 0.25


    # --------------------------------------------------------
    # Adjust confidence when actions are very close
    # --------------------------------------------------------

    confidence = row[
        "Recommendation_Confidence_Score"
    ]


    if action_margin < 0.05:

        confidence *= 0.85


    elif action_margin >= 0.15:

        confidence = min(
            confidence + 0.05,
            1
        )


    # --------------------------------------------------------
    # Final confidence band
    # --------------------------------------------------------

    if confidence >= 0.80:

        confidence_band_value = "High"

    elif confidence >= 0.60:

        confidence_band_value = "Medium"

    else:

        confidence_band_value = "Low"


    recommendation_records.append({

        "Row_ID":
            idx,

        "Recommended_Action":
            best[
                "Action"
            ],

        "Recommended_Action_Score":
            best[
                "Action_Score"
            ],

        "Action_Margin":
            action_margin,

        "Final_Confidence_Score":
            confidence,

        "Final_Confidence_Percent":
            confidence * 100,

        "Final_Confidence_Band":
            confidence_band_value,

        "Scenario_Demand":
            best[
                "Scenario_Demand"
            ],

        "Scenario_Cancellation":
            best[
                "Scenario_Cancellation"
            ],

        "Scenario_Active_Seats":
            best[
                "Scenario_Active_Seats"
            ],

        "Scenario_Occupancy":
            best[
                "Scenario_Occupancy"
            ],

        "Scenario_Revenue":
            best[
                "Scenario_Revenue"
            ],

        "Scenario_Occupancy_Change":
            best[
                "Scenario_Occupancy_Change"
            ],

        "Scenario_Revenue_Change":
            best[
                "Scenario_Revenue_Change"
            ]

    })


recommendation_df = pd.DataFrame(
    recommendation_records
)


# ============================================================
# 27. MERGE RECOMMENDATIONS
# ============================================================

decision_df = decision_df.merge(

    recommendation_df,

    left_index=True,

    right_on="Row_ID",

    how="left"

)


# ============================================================
# 28. DO / DON'T LOGIC
# ============================================================

def generate_do(
    row
):

    action = row[
        "Recommended_Action"
    ]

    diagnosis = row[
        "Business_Diagnosis"
    ]


    if action == "Targeted Promotion":

        return (
            "Run a targeted promotion for this "
            "service-date and monitor booking response."
        )


    if action == "Agent / Channel Activation":

        return (
            "Activate relevant booking channels or "
            "agents to stimulate additional demand."
        )


    if action == "Cancellation Intervention":

        return (
            "Review cancellation drivers and strengthen "
            "booking confirmation or retention actions."
        )


    if action == "Capacity / Service Planning":

        return (
            "Review capacity allocation and operational "
            "planning for the affected service-date."
        )


    return (
        "Maintain the current strategy and continue "
        "monitoring the predicted indicators."
    )


def generate_dont(
    row
):

    action = row[
        "Recommended_Action"
    ]

    diagnosis = row[
        "Business_Diagnosis"
    ]


    if diagnosis == "Capacity Pressure":

        return (
            "Do not use broad promotions that could "
            "increase demand when capacity is already tight."
        )


    if diagnosis == "Cancellation Leakage":

        return (
            "Do not treat the problem as purely a "
            "demand-generation problem before addressing cancellations."
        )


    if diagnosis in [
        "Demand Weakness",
        "Under-utilization"
    ]:

        if action == "Targeted Promotion":

            return (
                "Do not apply blanket discounts across "
                "all services; target the affected service-date."
            )


    if diagnosis == "Strong Performance":

        return (
            "Do not introduce unnecessary discounts when "
            "the service is already performing strongly."
        )


    return (
        "Do not make broad operational changes without "
        "reviewing the supporting evidence."
    )


decision_df[
    "DO"
] = decision_df.apply(
    generate_do,
    axis=1
)


decision_df[
    "DONT"
] = decision_df.apply(
    generate_dont,
    axis=1
)


# ============================================================
# 29. GENERATE EXPLAINABLE RECOMMENDATION
# ============================================================

def generate_recommendation(
    row
):

    service = row[
        "Service"
    ]

    date = row[
        "Forecast_Date"
    ].strftime(
        "%d-%b-%Y"
    )

    action = row[
        "Recommended_Action"
    ]

    diagnosis = row[
        "Business_Diagnosis"
    ]

    demand = row[
        "Forecasted_Demand_Seats"
    ]

    occupancy = row[
        "Expected_Occupancy_Percentage"
    ]

    cancellation = row[
        "Predicted_Cancellation_Rate"
    ]

    revenue = row[
        "Predicted_Revenue"
    ]

    demand_gap = row[
        "Demand_Gap_Percent"
    ]

    revenue_gap = row[
        "Revenue_Gap_Percent"
    ]


    if action == "Targeted Promotion":

        recommendation = (

            f"For {service} on {date}, consider a "
            f"targeted demand-generation action. "

            f"Forecast demand is approximately "
            f"{demand:.1f} seats and expected occupancy "
            f"is {occupancy:.1f}%. "

            f"The service is diagnosed as "
            f"{diagnosis.lower()}, with demand movement "
            f"of {demand_gap:.1f}% versus its historical "
            f"average where available. "

            f"Use targeted rather than blanket promotions "
            f"and monitor the actual booking response."

        )


    elif action == "Agent / Channel Activation":

        recommendation = (

            f"For {service} on {date}, consider activating "
            f"booking channels or agents. "

            f"Expected occupancy is {occupancy:.1f}% and "
            f"forecast demand is {demand:.1f} seats. "

            f"The objective is to improve distribution "
            f"without applying a broad discount across "
            f"the network."

        )


    elif action == "Cancellation Intervention":

        recommendation = (

            f"For {service} on {date}, focus on reducing "
            f"cancellation leakage rather than simply "
            f"generating additional demand. "

            f"Predicted cancellation is "
            f"{cancellation:.1f}%, while expected occupancy "
            f"is {occupancy:.1f}%. "

            f"Review confirmation, retention and "
            f"cancellation-related processes."

        )


    elif action == "Capacity / Service Planning":

        recommendation = (

            f"For {service} on {date}, prioritize capacity "
            f"and operational planning. "

            f"Expected occupancy is {occupancy:.1f}% with "
            f"forecast demand of {demand:.1f} seats. "

            f"Additional demand-generation activity should "
            f"not be the first intervention while capacity "
            f"pressure exists."

        )


    else:

        recommendation = (

            f"For {service} on {date}, maintain the current "
            f"strategy and monitor performance. "

            f"Expected occupancy is {occupancy:.1f}%, "
            f"predicted cancellation is {cancellation:.1f}%, "
            f"and predicted revenue is ₹{revenue:,.0f}. "

            f"The current evidence does not indicate a need "
            f"for a broad intervention."

        )


    return recommendation


decision_df[
    "AI_Recommendation"
] = decision_df.apply(

    generate_recommendation,

    axis=1

)


# ============================================================
# 30. EVIDENCE PACKAGE
# ============================================================
#
# This is the structured information that an LLM could later
# consume safely.
#
# The LLM would NOT be allowed to alter these numbers.
#
# ============================================================

def generate_evidence(
    row
):

    return (

        f"Service={row['Service']} | "

        f"Date={row['Forecast_Date'].strftime('%Y-%m-%d')} | "

        f"ForecastDemandSeats="
        f"{row['Forecasted_Demand_Seats']:.2f} | "

        f"Capacity="
        f"{row['Estimated_Capacity']:.2f} | "

        f"ExpectedOccupancy="
        f"{row['Expected_Occupancy_Percentage']:.2f}% | "

        f"PredictedCancellation="
        f"{row['Predicted_Cancellation_Rate']:.2f}% | "

        f"PredictedRevenue="
        f"{row['Predicted_Revenue']:.2f} | "

        f"DemandGap="
        f"{row['Demand_Gap_Percent']:.2f}% | "

        f"RevenueGap="
        f"{row['Revenue_Gap_Percent']:.2f}% | "

        f"OccupancyGap="
        f"{row['Occupancy_Gap_Points']:.2f}pp | "

        f"CancellationGap="
        f"{row['Cancellation_Gap_Points']:.2f}pp | "

        f"Diagnosis="
        f"{row['Business_Diagnosis']}"

    )


decision_df[
    "Evidence_Package"
] = decision_df.apply(

    generate_evidence,

    axis=1

)


# ============================================================
# 31. PRIORITY
# ============================================================

def priority_from_actionability(
    score
):

    if score >= 75:

        return "High Priority"

    elif score >= 50:

        return "Medium Priority"

    elif score >= 25:

        return "Low Priority"

    else:

        return "Monitor"


decision_df[
    "Final_Priority"
] = (

    decision_df[
        "Actionability_Percent"
    ]

    .apply(
        priority_from_actionability
    )

)


# ============================================================
# 32. FINAL DECISION TABLE
# ============================================================

final_columns = [

    "Forecast_Date",
    "Service",

    "Forecasted_Demand_Seats",
    "Historical_Avg_Demand",
    "Demand_Gap_Percent",

    "Estimated_Capacity",

    "Expected_Active_Seats",

    "Expected_Occupancy_Percentage",
    "Historical_Avg_Occupancy",
    "Occupancy_Gap_Points",

    "Predicted_Cancellation_Rate",
    "Historical_Avg_Cancellation",
    "Cancellation_Gap_Points",

    "Predicted_Revenue",
    "Historical_Avg_Revenue",
    "Revenue_Gap_Percent",

    "Business_Diagnosis",
    "Root_Cause",

    "Actionability_Percent",
    "Final_Priority",

    "Recommended_Action",

    "Scenario_Demand",
    "Scenario_Active_Seats",
    "Scenario_Occupancy",
    "Scenario_Cancellation",
    "Scenario_Revenue",

    "Final_Confidence_Percent",
    "Final_Confidence_Band",

    "DO",
    "DONT",

    "AI_Recommendation",

    "Evidence_Package"

]


final_columns = [

    col

    for col in final_columns

    if col in decision_df.columns

]


final_decisions = decision_df[
    final_columns
].copy()


# ============================================================
# 33. ROUND NUMERIC VALUES
# ============================================================

numeric_output = [

    "Forecasted_Demand_Seats",
    "Historical_Avg_Demand",
    "Demand_Gap_Percent",
    "Estimated_Capacity",
    "Expected_Active_Seats",
    "Expected_Occupancy_Percentage",
    "Historical_Avg_Occupancy",
    "Occupancy_Gap_Points",
    "Predicted_Cancellation_Rate",
    "Historical_Avg_Cancellation",
    "Cancellation_Gap_Points",
    "Predicted_Revenue",
    "Historical_Avg_Revenue",
    "Revenue_Gap_Percent",
    "Actionability_Percent",
    "Scenario_Demand",
    "Scenario_Active_Seats",
    "Scenario_Occupancy",
    "Scenario_Cancellation",
    "Scenario_Revenue",
    "Final_Confidence_Percent"

]


for col in numeric_output:

    if col in final_decisions.columns:

        final_decisions[col] = (

            pd.to_numeric(

                final_decisions[col],

                errors="coerce"

            )

            .round(2)

        )


# ============================================================
# 34. SERVICE-LEVEL RECOMMENDATION SUMMARY
# ============================================================

service_summary = (

    final_decisions

    .groupby(
        "Service",
        as_index=False
    )

    .agg(

        Average_Forecast_Demand=(
            "Forecasted_Demand_Seats",
            "mean"
        ),

        Average_Expected_Occupancy=(
            "Expected_Occupancy_Percentage",
            "mean"
        ),

        Average_Cancellation=(
            "Predicted_Cancellation_Rate",
            "mean"
        ),

        Average_Predicted_Revenue=(
            "Predicted_Revenue",
            "mean"
        ),

        Average_Actionability=(
            "Actionability_Percent",
            "mean"
        )

    )

)


# ============================================================
# 35. DOMINANT DIAGNOSIS
# ============================================================

dominant_diagnosis = (

    final_decisions

    .groupby(
        "Service"
    )[

        "Business_Diagnosis"

    ]

    .agg(

        lambda x:

        x.value_counts()
        .index[0]

        if len(x) > 0

        else "Unknown"

    )

    .reset_index(

        name="Dominant_Diagnosis"

    )

)


service_summary = service_summary.merge(

    dominant_diagnosis,

    on="Service",

    how="left"

)


# ============================================================
# 36. DOMINANT RECOMMENDATION
# ============================================================

dominant_action = (

    final_decisions

    .groupby(
        "Service"
    )[

        "Recommended_Action"

    ]

    .agg(

        lambda x:

        x.value_counts()
        .index[0]

        if len(x) > 0

        else "Monitor"

    )

    .reset_index(

        name="Dominant_Recommendation"

    )

)


service_summary = service_summary.merge(

    dominant_action,

    on="Service",

    how="left"

)


# ============================================================
# 37. PRIORITY DISTRIBUTION
# ============================================================

priority_distribution = (

    final_decisions[
        "Final_Priority"
    ]

    .value_counts()

    .rename_axis(
        "Priority"
    )

    .reset_index(
        name="Service_Date_Count"
    )

)


# ============================================================
# 38. DIAGNOSIS DISTRIBUTION
# ============================================================

diagnosis_distribution = (

    final_decisions[
        "Business_Diagnosis"
    ]

    .value_counts()

    .rename_axis(
        "Business_Diagnosis"
    )

    .reset_index(
        name="Service_Date_Count"
    )

)


# ============================================================
# 39. RECOMMENDATION DISTRIBUTION
# ============================================================

recommendation_distribution = (

    final_decisions[
        "Recommended_Action"
    ]

    .value_counts()

    .rename_axis(
        "Recommended_Action"
    )

    .reset_index(
        name="Service_Date_Count"
    )

)


# ============================================================
# 40. HIGH-PRIORITY DECISIONS
# ============================================================

high_priority = final_decisions[

    final_decisions[
        "Final_Priority"
    ]

    ==

    "High Priority"

].copy()


# ============================================================
# 41. PRINT RESULTS
# ============================================================

print(
    "\n" + "=" * 100
)

print(
    "ADAPTIVE DECISION ENGINE - RESULTS"
)

print(
    "=" * 100
)


print(
    "\nTotal future service-date decisions:",
    len(final_decisions)
)


print(
    "\nBusiness diagnosis distribution:"
)

print(
    diagnosis_distribution.to_string(
        index=False
    )
)


print(
    "\nRecommendation distribution:"
)

print(
    recommendation_distribution.to_string(
        index=False
    )
)


print(
    "\nPriority distribution:"
)

print(
    priority_distribution.to_string(
        index=False
    )
)


print(
    "\n" + "=" * 100
)

print(
    "SAMPLE RECOMMENDATIONS"
)

print(
    "=" * 100
)


display_columns = [

    "Forecast_Date",
    "Service",
    "Business_Diagnosis",
    "Expected_Occupancy_Percentage",
    "Predicted_Cancellation_Rate",
    "Predicted_Revenue",
    "Final_Priority",
    "Recommended_Action",
    "Final_Confidence_Band"

]


print(

    final_decisions[
        display_columns
    ]
    .head(15)
    .to_string(
        index=False
    )

)


# ============================================================
# 42. PRINT DETAILED TOP PRIORITIES
# ============================================================

print(
    "\n" + "=" * 100
)

print(
    "TOP PRIORITY DECISIONS"
)

print(
    "=" * 100
)


if len(high_priority) > 0:

    top_priority_columns = [

        "Forecast_Date",
        "Service",
        "Business_Diagnosis",
        "Root_Cause",
        "Expected_Occupancy_Percentage",
        "Predicted_Cancellation_Rate",
        "Predicted_Revenue",
        "Final_Priority",
        "Recommended_Action",
        "Final_Confidence_Band"

    ]


    print(

        high_priority[
            [
                col

                for col in top_priority_columns

                if col in high_priority.columns
            ]
        ]

        .head(20)

        .to_string(
            index=False
        )

    )

else:

    print(
        "No high-priority service-date decisions."
    )


# ============================================================
# 43. CHART 1
# BUSINESS DIAGNOSIS
# ============================================================

plt.figure(
    figsize=(11, 6)
)


diagnosis_plot = (

    diagnosis_distribution
    .sort_values(
        "Service_Date_Count",
        ascending=False
    )

)


plt.bar(

    diagnosis_plot[
        "Business_Diagnosis"
    ],

    diagnosis_plot[
        "Service_Date_Count"
    ]

)


plt.title(
    "Business Diagnosis Across Future Service-Dates"
)

plt.xlabel(
    "Business Diagnosis"
)

plt.ylabel(
    "Number of Service-Dates"
)

plt.xticks(
    rotation=30,
    ha="right"
)

plt.tight_layout()


diagnosis_chart = (

    RECOMMENDATION_DIR
    /
    "Business_Diagnosis_Distribution.png"

)


plt.savefig(

    diagnosis_chart,

    dpi=300,

    bbox_inches="tight"

)

plt.show()

plt.close()


# ============================================================
# 44. CHART 2
# RECOMMENDATION DISTRIBUTION
# ============================================================

plt.figure(
    figsize=(11, 6)
)


recommendation_plot = (

    recommendation_distribution
    .sort_values(
        "Service_Date_Count",
        ascending=False
    )

)


plt.bar(

    recommendation_plot[
        "Recommended_Action"
    ],

    recommendation_plot[
        "Service_Date_Count"
    ]

)


plt.title(
    "Recommended Actions Across Future Service-Dates"
)

plt.xlabel(
    "Recommended Action"
)

plt.ylabel(
    "Number of Service-Dates"
)

plt.xticks(
    rotation=30,
    ha="right"
)

plt.tight_layout()


recommendation_chart = (

    RECOMMENDATION_DIR
    /
    "Recommendation_Distribution.png"

)


plt.savefig(

    recommendation_chart,

    dpi=300,

    bbox_inches="tight"

)

plt.show()

plt.close()


# ============================================================
# 45. CHART 3
# ACTIONABILITY BY SERVICE
# ============================================================

actionability_service = (

    final_decisions

    .groupby(
        "Service",
        as_index=False
    )[

        "Actionability_Percent"

    ]

    .mean()

)


plt.figure(
    figsize=(11, 6)
)


plt.bar(

    actionability_service[
        "Service"
    ],

    actionability_service[
        "Actionability_Percent"
    ]

)


plt.axhline(

    75,

    linestyle="--",

    linewidth=1,

    label="High Priority Threshold"

)


plt.axhline(

    50,

    linestyle="--",

    linewidth=1,

    label="Medium Priority Threshold"

)


plt.title(
    "Average Actionability by Service"
)

plt.xlabel(
    "Service"
)

plt.ylabel(
    "Actionability Score (%)"
)

plt.xticks(
    rotation=30,
    ha="right"
)

plt.legend()

plt.tight_layout()


actionability_chart = (

    RECOMMENDATION_DIR
    /
    "Actionability_By_Service.png"

)


plt.savefig(

    actionability_chart,

    dpi=300,

    bbox_inches="tight"

)

plt.show()

plt.close()


# ============================================================
# 46. CHART 4
# OCCUPANCY VS HISTORICAL OCCUPANCY
# ============================================================

plt.figure(
    figsize=(12, 7)
)


services = sorted(

    final_decisions[
        "Service"
    ]
    .dropna()
    .unique()

)


for service in services:

    temp = final_decisions[

        final_decisions[
            "Service"
        ]

        ==

        service

    ]


    plt.plot(

        temp[
            "Forecast_Date"
        ],

        temp[
            "Expected_Occupancy_Percentage"
        ],

        label=service

    )


plt.axhline(

    90,

    linestyle="--",

    linewidth=1,

    label="Capacity Pressure"

)


plt.axhline(

    75,

    linestyle="--",

    linewidth=1,

    label="High Utilization"

)


plt.title(
    "Forecasted Occupancy and Capacity Pressure"
)

plt.xlabel(
    "Forecast Date"
)

plt.ylabel(
    "Expected Occupancy (%)"
)

plt.legend(
    bbox_to_anchor=(
        1.02,
        1
    ),
    loc="upper left"
)

plt.tight_layout()


occupancy_chart = (

    RECOMMENDATION_DIR
    /
    "Forecasted_Occupancy_and_Capacity_Pressure.png"

)


plt.savefig(

    occupancy_chart,

    dpi=300,

    bbox_inches="tight"

)

plt.show()

plt.close()


# ============================================================
# 47. CHART 5
# REVENUE GAP
# ============================================================

revenue_gap_service = (

    final_decisions

    .groupby(
        "Service",
        as_index=False
    )[

        "Revenue_Gap_Percent"

    ]

    .mean()

)


plt.figure(
    figsize=(11, 6)
)


plt.bar(

    revenue_gap_service[
        "Service"
    ],

    revenue_gap_service[
        "Revenue_Gap_Percent"
    ]

)


plt.axhline(

    0,

    linewidth=1

)


plt.title(
    "Predicted Revenue Gap vs Historical Average"
)

plt.xlabel(
    "Service"
)

plt.ylabel(
    "Revenue Gap (%)"
)

plt.xticks(
    rotation=30,
    ha="right"
)

plt.tight_layout()


revenue_gap_chart = (

    RECOMMENDATION_DIR
    /
    "Revenue_Gap_By_Service.png"

)


plt.savefig(

    revenue_gap_chart,

    dpi=300,

    bbox_inches="tight"

)

plt.show()

plt.close()


# ============================================================
# 48. SAVE MAIN EXCEL FILE
# ============================================================

main_output = (

    RECOMMENDATION_DIR
    /
    "Suhara_AI_Recommendation_Engine.xlsx"

)


with pd.ExcelWriter(

    main_output,

    engine="openpyxl"

) as writer:

    final_decisions.to_excel(

        writer,

        sheet_name="AI Recommendations",

        index=False

    )


    service_summary.to_excel(

        writer,

        sheet_name="Service Summary",

        index=False

    )


    diagnosis_distribution.to_excel(

        writer,

        sheet_name="Diagnosis Distribution",

        index=False

    )


    recommendation_distribution.to_excel(

        writer,

        sheet_name="Recommendation Distribution",

        index=False

    )


    priority_distribution.to_excel(

        writer,

        sheet_name="Priority Distribution",

        index=False

    )


    historical_benchmarks.to_excel(

        writer,

        sheet_name="Historical Benchmarks",

        index=False

    )


    capacity_df.to_excel(

        writer,

        sheet_name="Capacity",

        index=False

    )


# ============================================================
# 49. SAVE CSV
# ============================================================

csv_output = (

    RECOMMENDATION_DIR
    /
    "Suhara_AI_Recommendations.csv"

)


final_decisions.to_csv(

    csv_output,

    index=False

)


# ============================================================
# 50. SAVE EVIDENCE PACKAGE
# ============================================================
#
# This file is specifically useful if you later connect an LLM.
#
# The LLM can receive this structured evidence and generate
# natural-language recommendations without accessing raw
# sensitive company data.
#
# ============================================================

evidence_columns = [

    "Forecast_Date",
    "Service",

    "Forecasted_Demand_Seats",
    "Estimated_Capacity",
    "Expected_Active_Seats",
    "Expected_Occupancy_Percentage",

    "Predicted_Cancellation_Rate",
    "Predicted_Revenue",

    "Historical_Avg_Demand",
    "Historical_Avg_Occupancy",
    "Historical_Avg_Cancellation",
    "Historical_Avg_Revenue",

    "Demand_Gap_Percent",
    "Occupancy_Gap_Points",
    "Cancellation_Gap_Points",
    "Revenue_Gap_Percent",

    "Business_Diagnosis",
    "Root_Cause",

    "Recommended_Action",
    "Actionability_Percent",
    "Final_Priority",

    "Final_Confidence_Percent",
    "Final_Confidence_Band",

    "DO",
    "DONT",

    "Evidence_Package"

]


evidence_columns = [

    col

    for col in evidence_columns

    if col in final_decisions.columns

]


evidence_package = final_decisions[
    evidence_columns
].copy()


evidence_file = (

    RECOMMENDATION_DIR
    /
    "Suhara_AI_Evidence_Package.xlsx"

)


evidence_package.to_excel(

    evidence_file,

    index=False

)


# ============================================================
# 51. FINAL VALIDATION
# ============================================================

print(
    "\n" + "=" * 100
)

print(
    "FINAL VALIDATION"
)

print(
    "=" * 100
)


print(
    "\n1. Future service-date rows:",
    len(final_decisions)
)


print(
    "2. Services:",
    final_decisions[
        "Service"
    ].nunique()
)


print(
    "3. Forecast dates:",
    final_decisions[
        "Forecast_Date"
    ].nunique()
)


print(
    "4. Missing business diagnosis:",

    final_decisions[
        "Business_Diagnosis"
    ]
    .isna()
    .sum()

)


print(
    "5. Missing recommendation:",

    final_decisions[
        "Recommended_Action"
    ]
    .isna()
    .sum()

)


print(
    "6. Missing confidence:",

    final_decisions[
        "Final_Confidence_Percent"
    ]
    .isna()
    .sum()

)


print(
    "7. Missing actionability:",

    final_decisions[
        "Actionability_Percent"
    ]
    .isna()
    .sum()

)


print(
    "8. Missing evidence:",

    final_decisions[
        "Evidence_Package"
    ]
    .isna()
    .sum()

)


print(
    "\n9. High-priority decisions:",
    len(high_priority)
)


print(
    "10. Average actionability:",

    round(

        final_decisions[
            "Actionability_Percent"
        ]
        .mean(),

        2

    ),

    "%"

)


print(
    "11. Average recommendation confidence:",

    round(

        final_decisions[
            "Final_Confidence_Percent"
        ]
        .mean(),

        2

    ),

    "%"

)


# ============================================================
# 52. CHECK FOR INVALID NUMBERS
# ============================================================

check_columns = [

    "Forecasted_Demand_Seats",
    "Expected_Active_Seats",
    "Expected_Occupancy_Percentage",
    "Predicted_Cancellation_Rate",
    "Predicted_Revenue",
    "Actionability_Percent",
    "Final_Confidence_Percent"

]


print(
    "\nInvalid numeric values:"
)


for col in check_columns:

    if col in final_decisions.columns:

        invalid = (

            final_decisions[
                col
            ]

            .isna()

            |

            np.isinf(
                final_decisions[
                    col
                ]
            )

        ).sum()


        print(
            f"{col}: {invalid}"
        )


# ============================================================
# 53. FINAL OUTPUT PATHS
# ============================================================

print(
    "\n" + "=" * 100
)

print(
    "ADAPTIVE DECISION INTELLIGENCE ENGINE COMPLETE"
)

print(
    "=" * 100
)


print(
    "\nMain Excel:"
)

print(
    main_output
)


print(
    "\nEvidence Package:"
)

print(
    evidence_file
)


print(
    "\nCSV:"
)

print(
    csv_output
)


print(
    "\nOutput folder:"
)

print(
    RECOMMENDATION_DIR
)


print(
    "\nCharts:"
)

print(
    diagnosis_chart
)

print(
    recommendation_chart
)

print(
    actionability_chart
)

print(
    occupancy_chart
)

print(
    revenue_gap_chart
)


print(
    "\n" + "=" * 100
)

print(
    "PREDICT → DIAGNOSE → SIMULATE → PRIORITIZE → RECOMMEND"
)

print(
    "READY FOR PRESENTATION / AI AGENT INTEGRATION"
)

print(
    "=" * 100
)