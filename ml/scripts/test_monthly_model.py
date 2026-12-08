from pathlib import Path

import pandas as pd

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor


# --------------------------------------------------
# 1. Set project and dataset paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = PROJECT_ROOT / "ml" / "data" / "processed"

MONTHLY_FILE = DATA_PATH / "monthly_spending.csv"

print("Project root:", PROJECT_ROOT)
print("Monthly dataset:", MONTHLY_FILE)


# --------------------------------------------------
# 2. Load training and testing datasets
# --------------------------------------------------

train_df = pd.read_csv(
    DATA_PATH / "train_data.csv"
)

test_df = pd.read_csv(
    DATA_PATH / "test_data.csv"
)

print("\nTraining and testing datasets loaded!")

print("\nTraining dataset:")
print(train_df.head())

print("\nTesting dataset:")
print(test_df.head())

print("\nTraining dataset shape:", train_df.shape)
print("Testing dataset shape:", test_df.shape)




# --------------------------------------------------
# 3. Separate input features and target
# --------------------------------------------------

FEATURE_COLUMNS = [
    "lag_1",
    "lag_2",
    "lag_3",
    "rolling_avg_3",
    "month_number"
]

X_train = train_df[FEATURE_COLUMNS]
y_train = train_df["target"]

X_test = test_df[FEATURE_COLUMNS]
y_test = test_df["target"]

print("\nInput features and targets separated!")

print("X_train shape:", X_train.shape)
print("y_train shape:", y_train.shape)

print("X_test shape:", X_test.shape)
print("y_test shape:", y_test.shape)



# Linear REgression


model = LinearRegression()


# Train the model 


model.fit(X_train, y_train)


y_pred = model.predict(X_test)

print(y_pred)





# --------------------------------------------------
# 7. Compare actual and predicted spending
# --------------------------------------------------

results = pd.DataFrame({
    "Actual Spending": y_test,
    "Predicted Spending": y_pred
})

results["Error"] = (
    results["Actual Spending"] -
    results["Predicted Spending"]
)

results["Absolute Error"] = results["Error"].abs()

print("\nActual vs Predicted Spending:")
print(results.round(2))




# --------------------------------------------------
# 8. Calculate Mean Absolute Error
# --------------------------------------------------

from sklearn.metrics import mean_absolute_error

mae = mean_absolute_error(y_test, y_pred)

print("\nModel Evaluation:")
print("Mean Absolute Error (MAE):", round(mae, 2))



# --------------------------------------------------
# 9. Calculate Weighted Absolute Percentage Error
# --------------------------------------------------

total_absolute_error = results["Absolute Error"].sum()

total_actual_spending = results["Actual Spending"].sum()

wape = (
    total_absolute_error / total_actual_spending
) * 100

print("\nWeighted Absolute Percentage Error (WAPE):")
print(round(wape, 2), "%")




# --------------------------------------------------
# 10. Create Random Forest model
# --------------------------------------------------

model_rf = RandomForestRegressor(
    n_estimators=100,
    random_state=42
)

print("\nRandom Forest model created successfully!")




# --------------------------------------------------
# 11. Train Random Forest model
# --------------------------------------------------

model_rf.fit(X_train, y_train)

# --------------------------------------------------
# 12. Generate Random Forest predictions
# --------------------------------------------------

y_pred_rf = model_rf.predict(X_test)

print("\nRandom Forest predictions generated!")

print(y_pred_rf)





# --------------------------------------------------
# 13. Evaluate Random Forest model
# --------------------------------------------------

mae_rf = mean_absolute_error(y_test, y_pred_rf)

results_rf = pd.DataFrame({
    "Actual Spending": y_test,
    "Predicted Spending": y_pred_rf
})

results_rf["Absolute Error"] = (
    results_rf["Actual Spending"] -
    results_rf["Predicted Spending"]
).abs()

total_absolute_error_rf = results_rf["Absolute Error"].sum()

total_actual_spending_rf = results_rf["Actual Spending"].sum()

wape_rf = (
    total_absolute_error_rf / total_actual_spending_rf
) * 100

print("\nRandom Forest Evaluation:")
print("MAE:", round(mae_rf, 2))
print("WAPE:", round(wape_rf, 2), "%")





# --------------------------------------------------
# 14. Compare model performance
# --------------------------------------------------

comparison_df = pd.DataFrame({
    "Model": [
        "Linear Regression",
        "Random Forest"
    ],
    "MAE": [
        mae,
        mae_rf
    ],
    "WAPE": [
        wape,
        wape_rf
    ]
})

print("\n" + "=" * 55)
print("MODEL PERFORMANCE COMPARISON")
print("=" * 55)

print(comparison_df.round(2).to_string(index=False))