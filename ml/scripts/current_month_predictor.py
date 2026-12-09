from pathlib import Path

import pandas as pd
from calendar import monthrange
import joblib


# --------------------------------------------------
# 1. Load historical transactions
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = PROJECT_ROOT / "ml" / "data" / "processed"

RAW_FILE = DATA_PATH / "raw_expenses.csv"

expenses_df = pd.read_csv(RAW_FILE)

expenses_df["created_at"] = pd.to_datetime(
    expenses_df["created_at"]
)

expenses_df = expenses_df.sort_values(
    by=["username", "created_at"]
)



# --------------------------------------------------
# 2. Calculate monthly spending totals
# --------------------------------------------------

expenses_df["month"] = expenses_df["created_at"].dt.strftime(
    "%Y-%m"
)

monthly_totals = expenses_df.groupby(
    ["username", "month"]
)["amount"].sum().reset_index()

monthly_totals = monthly_totals.sort_values(
    by=["username", "month"]
)

monthly_totals["previous_month_spending"] = (
    monthly_totals.groupby("username")["amount"].shift(1)
)

monthly_totals = monthly_totals.rename(
    columns={
        "amount": "final_monthly_spending"
    }
)

print("\nMonthly spending totals created!")

print(
    monthly_totals.head(10).to_string(index=False)
)


# --------------------------------------------------
# 3. Create daily spending snapshots
# --------------------------------------------------

snapshot_rows = []

snapshot_days = [5, 10, 15, 20, 25]

for index, row in monthly_totals.iterrows():

    # Skip months without previous month spending

    if pd.isna(row["previous_month_spending"]):
        continue

    username = row["username"]
    month = row["month"]

    final_spending = row["final_monthly_spending"]
    previous_spending = row["previous_month_spending"]

    month_expenses = expenses_df[
        (expenses_df["username"] == username) &
        (expenses_df["month"] == month)
    ]

    year = int(month[:4])
    month_number = int(month[5:7])

    days_in_month = monthrange(
        year,
        month_number
    )[1]

    for day in snapshot_days:

        current_expenses = month_expenses[
            month_expenses["created_at"].dt.day <= day
        ]

        current_spending = current_expenses["amount"].sum()

        transaction_count = len(current_expenses)

        average_daily_spending = current_spending / day

        days_remaining = days_in_month - day

        snapshot_rows.append({
            "username": username,
            "month": month,
            "day_of_month": day,
            "current_spending": current_spending,
            "days_remaining": days_remaining,
            "transaction_count": transaction_count,
            "average_daily_spending": average_daily_spending,
            "previous_month_spending": previous_spending,
            "final_monthly_spending": final_spending
        })


snapshots_df = pd.DataFrame(snapshot_rows)





# --------------------------------------------------
# 4. Prepare features and target
# --------------------------------------------------

FEATURE_COLUMNS = [
    "current_spending",
    "day_of_month",
    "days_remaining",
    "transaction_count",
    "average_daily_spending",
    "previous_month_spending"
]

X = snapshots_df[FEATURE_COLUMNS]

y = snapshots_df["final_monthly_spending"]


# --------------------------------------------------
# 5. Split training and testing data
# --------------------------------------------------

train_df = snapshots_df[
    snapshots_df["month"] < "2026-11"
]

test_df = snapshots_df[
    snapshots_df["month"] == "2026-11"
]

X_train = train_df[FEATURE_COLUMNS]
y_train = train_df["final_monthly_spending"]

X_test = test_df[FEATURE_COLUMNS]
y_test = test_df["final_monthly_spending"]




from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error


# --------------------------------------------------
# 6. Train machine learning models
# --------------------------------------------------

# Linear Regression

linear_model = LinearRegression()

linear_model.fit(X_train, y_train)

linear_predictions = linear_model.predict(X_test)


# Random Forest

forest_model = RandomForestRegressor(
    n_estimators=100,
    random_state=42
)

forest_model.fit(X_train, y_train)

forest_predictions = forest_model.predict(X_test)


print("\nBoth models trained successfully!")

print("\nLinear Regression predictions:")
print(linear_predictions[:10].round(2))

print("\nRandom Forest predictions:")
print(forest_predictions[:10].round(2))




# --------------------------------------------------
# 7. Evaluate and compare models
# --------------------------------------------------

# Calculate MAE

linear_mae = mean_absolute_error(
    y_test,
    linear_predictions
)

forest_mae = mean_absolute_error(
    y_test,
    forest_predictions
)


# Calculate WAPE

total_actual = y_test.sum()

linear_wape = (
    abs(y_test - linear_predictions).sum()
    / total_actual
) * 100

forest_wape = (
    abs(y_test - forest_predictions).sum()
    / total_actual
) * 100


# Compare model performance

comparison_df = pd.DataFrame({
    "Model": [
        "Linear Regression",
        "Random Forest"
    ],
    "MAE": [
        linear_mae,
        forest_mae
    ],
    "WAPE": [
        linear_wape,
        forest_wape
    ]
})


print("\n" + "=" * 50)
print("CURRENT MONTH PREDICTION RESULTS")
print("=" * 50)

print(comparison_df.round(2).to_string(index=False))




# --------------------------------------------------
# 8. Backtest October predictions
# --------------------------------------------------

train_october = snapshots_df[
    snapshots_df["month"] < "2026-10"
]

test_october = snapshots_df[
    snapshots_df["month"] == "2026-10"
]


X_train_october = train_october[FEATURE_COLUMNS]
y_train_october = train_october["final_monthly_spending"]

X_test_october = test_october[FEATURE_COLUMNS]
y_test_october = test_october["final_monthly_spending"]


# Train Linear Regression

october_linear_model = LinearRegression()

october_linear_model.fit(
    X_train_october,
    y_train_october
)

october_linear_predictions = october_linear_model.predict(
    X_test_october
)


# Train Random Forest

october_forest_model = RandomForestRegressor(
    n_estimators=100,
    random_state=42
)

october_forest_model.fit(
    X_train_october,
    y_train_october
)

october_forest_predictions = october_forest_model.predict(
    X_test_october
)


# Calculate model errors

october_linear_mae = mean_absolute_error(
    y_test_october,
    october_linear_predictions
)

october_forest_mae = mean_absolute_error(
    y_test_october,
    october_forest_predictions
)


october_linear_wape = (
    abs(y_test_october - october_linear_predictions).sum()
    / y_test_october.sum()
) * 100

october_forest_wape = (
    abs(y_test_october - october_forest_predictions).sum()
    / y_test_october.sum()
) * 100


print("\nOCTOBER BACKTEST RESULTS")

print("Linear Regression MAE:", round(october_linear_mae, 2))
print("Linear Regression WAPE:", round(october_linear_wape, 2), "%")

print("Random Forest MAE:", round(october_forest_mae, 2))
print("Random Forest WAPE:", round(october_forest_wape, 2), "%")



# --------------------------------------------------
# 9. Compare combined backtesting results
# --------------------------------------------------

all_actual = pd.concat(
    [
        y_test_october.reset_index(drop=True),
        y_test.reset_index(drop=True)
    ],
    ignore_index=True
)

all_linear_predictions = pd.Series(
    list(october_linear_predictions) +
    list(linear_predictions)
)

all_forest_predictions = pd.Series(
    list(october_forest_predictions) +
    list(forest_predictions)
)


# Calculate combined MAE

linear_total_mae = mean_absolute_error(
    all_actual,
    all_linear_predictions
)

forest_total_mae = mean_absolute_error(
    all_actual,
    all_forest_predictions
)


# Calculate combined WAPE

total_actual = all_actual.sum()

linear_total_wape = (
    (all_actual - all_linear_predictions).abs().sum()
    / total_actual
) * 100

forest_total_wape = (
    (all_actual - all_forest_predictions).abs().sum()
    / total_actual
) * 100






# Display comparison

comparison_df = pd.DataFrame({
    "Model": ["Linear Regression", "Random Forest"],
    "MAE": [linear_total_mae, forest_total_mae],
    "WAPE": [linear_total_wape, forest_total_wape]
})

print("\nCOMBINED BACKTESTING RESULTS")

print(comparison_df.round(2).to_string(index=False))

print("\nTotal prediction checkpoints:", len(all_actual))




# --------------------------------------------------
# 10. Compare with simple daily spending baseline
# --------------------------------------------------

baseline_october = (
    test_october["current_spending"] +
    test_october["average_daily_spending"] *
    test_october["days_remaining"]
)

baseline_november = (
    test_df["current_spending"] +
    test_df["average_daily_spending"] *
    test_df["days_remaining"]
)

all_baseline = pd.concat(
    [baseline_october, baseline_november],
    ignore_index=True
)


baseline_mae = mean_absolute_error(
    all_actual,
    all_baseline
)

baseline_wape = (
    (all_actual - all_baseline).abs().sum()
    / all_actual.sum()
) * 100


print("\nBASELINE MODEL RESULTS")

print("Baseline MAE:", round(baseline_mae, 2))
print("Baseline WAPE:", round(baseline_wape, 2), "%")


print("\nFINAL MODEL COMPARISON")

comparison_df = pd.DataFrame({
    "Model": [
        "Daily Spending Baseline",
        "Linear Regression",
        "Random Forest"
    ],
    "MAE": [
        baseline_mae,
        linear_total_mae,
        forest_total_mae
    ],
    "WAPE": [
        baseline_wape,
        linear_total_wape,
        forest_total_wape
    ]
})

print(comparison_df.round(2).to_string(index=False))




# --------------------------------------------------
# 11. Analyze prediction errors by day
# --------------------------------------------------

october_results = test_october[
    ["day_of_month", "final_monthly_spending"]
].copy()

october_results["Linear Error"] = (
    y_test_october.values - october_linear_predictions
).tolist()

october_results["Forest Error"] = (
    y_test_october.values - october_forest_predictions
).tolist()


november_results = test_df[
    ["day_of_month", "final_monthly_spending"]
].copy()

november_results["Linear Error"] = (
    y_test.values - linear_predictions
).tolist()

november_results["Forest Error"] = (
    y_test.values - forest_predictions
).tolist()


all_results = pd.concat(
    [october_results, november_results],
    ignore_index=True
)

all_results["Linear Error"] = all_results["Linear Error"].abs()
all_results["Forest Error"] = all_results["Forest Error"].abs()


day_analysis = all_results.groupby(
    "day_of_month"
)[["Linear Error", "Forest Error"]].mean()


print("\nPREDICTION ERROR BY DAY")

print(day_analysis.round(2))



# --------------------------------------------------
# 12. Train and save final candidate model
# --------------------------------------------------

final_model = LinearRegression()

final_model.fit(X, y)

MODEL_PATH = PROJECT_ROOT / "ml" / "models"

MODEL_PATH.mkdir(
    parents=True,
    exist_ok=True
)

joblib.dump(
    final_model,
    MODEL_PATH / "current_month_model.pkl"
)

print("\nFinal candidate model saved successfully!")





# --------------------------------------------------
# 13. Load saved model and test prediction
# --------------------------------------------------

loaded_model = joblib.load(
    MODEL_PATH / "current_month_model.pkl"
)

sample_input = X_test.iloc[[0]]

prediction = loaded_model.predict(sample_input)

print("\nSaved model loaded successfully!")

print("Input features:")
print(sample_input)

print("\nPredicted month-end spending:")

print("Rs.", round(prediction[0], 2))



# --------------------------------------------------
# 14. Create reusable prediction function
# --------------------------------------------------

def predict_month_end(
    current_spending,
    day_of_month,
    days_remaining,
    transaction_count,
    average_daily_spending,
    previous_month_spending
):

    input_data = pd.DataFrame([{
        "current_spending": current_spending,
        "day_of_month": day_of_month,
        "days_remaining": days_remaining,
        "transaction_count": transaction_count,
        "average_daily_spending": average_daily_spending,
        "previous_month_spending": previous_month_spending
    }])

    prediction = loaded_model.predict(input_data)

    return prediction[0]


# Test prediction function

result = predict_month_end(
    3028.78,
    5,
    25,
    4,
    605.756,
    20122.17
)

print("\nPrediction function tested!")
print("Expected month-end spending: Rs.", round(result, 2))