
from pathlib import Path

import pandas as pd

# --------------------------------------------------
# 1. Load complete features dataset
# --------------------------------------------------

from pathlib import Path
import pandas as pd

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = PROJECT_ROOT / "ml" / "data" / "processed"

features_df = pd.read_csv(
    DATA_PATH / "monthly_features.csv"
)

print("Features dataset loaded successfully!")
print("Dataset shape:", features_df.shape)
# --------------------------------------------------
# 1. Project paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = PROJECT_ROOT / "ml" / "data" / "processed"

MONTHLY_FILE = DATA_PATH / "monthly_spending.csv"


# --------------------------------------------------
# 2. Load monthly spending data
# --------------------------------------------------

monthly_df = pd.read_csv(MONTHLY_FILE)

print("Monthly spending dataset loaded successfully!")

print("\nDataset preview:")
print(monthly_df.head())

print("\nDataset shape:")
print(monthly_df.shape)


# --------------------------------------------------
# 3. Sort monthly records
# --------------------------------------------------

monthly_df = monthly_df.sort_values(
    by=["username", "month"]
)

monthly_df = monthly_df.reset_index(drop=True)

print("\nMonthly records sorted successfully!")

print(monthly_df.head(10))


# --------------------------------------------------
# 4. Create previous month spending feature
# --------------------------------------------------

monthly_df["lag_1"] = monthly_df.groupby(
    "username"
)["monthly_spending"].shift(1)

print("\nFirst lag feature created!")

print(
    monthly_df[
        ["username", "month", "monthly_spending", "lag_1"]
    ].head(12)
)


# --------------------------------------------------
# 5. Create spending feature from two months ago
# --------------------------------------------------

monthly_df["lag_2"] = monthly_df.groupby(
    "username"
)["monthly_spending"].shift(2)

print("\nSecond lag feature created!")

print(
    monthly_df[
        ["username", "month", "monthly_spending", "lag_1", "lag_2"]
    ].head(12)
)


# --------------------------------------------------
# 6. Create spending feature from three months ago
# --------------------------------------------------

monthly_df["lag_3"] = monthly_df.groupby(
    "username"
)["monthly_spending"].shift(3)

print("\nThird lag feature created!")

print(
    monthly_df[
        [
            "username",
            "month",
            "monthly_spending",
            "lag_1",
            "lag_2",
            "lag_3"
        ]
    ].head(12)
)


# --------------------------------------------------
# 7. Create three-month rolling average
# --------------------------------------------------

monthly_df["rolling_avg_3"] = monthly_df.groupby(
    "username"
)["monthly_spending"].transform(
    lambda spending: spending.shift(1).rolling(
        window=3
    ).mean()
)

print("\nThree-month rolling average created!")

print(
    monthly_df[
        [
            "username",
            "month",
            "monthly_spending",
            "lag_1",
            "lag_2",
            "lag_3",
            "rolling_avg_3"
        ]
    ].head(12)
)


# --------------------------------------------------
# 8. Extract calendar month number
# --------------------------------------------------

monthly_df["month_number"] = pd.to_datetime(
    monthly_df["month"]
).dt.month

print("\nMonth number feature created!")

print(
    monthly_df[
        ["username", "month", "month_number"]
    ].head(12)
)


# --------------------------------------------------
# 9. Create monthly prediction target
# --------------------------------------------------

monthly_df["target"] = monthly_df["monthly_spending"]

print("\nMonthly prediction target created!")

print(
    monthly_df[
        [
            "username",
            "month",
            "lag_1",
            "lag_2",
            "lag_3",
            "rolling_avg_3",
            "month_number",
            "target"
        ]
    ].head(12)
)


# --------------------------------------------------
# 10. Remove incomplete training records
# --------------------------------------------------

training_df = monthly_df.dropna(
    subset=[
        "lag_1",
        "lag_2",
        "lag_3",
        "rolling_avg_3",
        "target"
    ]
).copy()

print("\nIncomplete training records removed!")

print("Original dataset rows:", len(monthly_df))
print("Training dataset rows:", len(training_df))

print("\nClean training dataset:")
print(training_df.to_string(index=False))


# --------------------------------------------------
# 11. Inspect engineered features
# --------------------------------------------------

print("\n" + "=" * 60)
print("ENGINEERED MONTHLY FEATURES")
print("=" * 60)

print("\nOriginal dataset shape:")
print(monthly_df.shape)

print("\nTraining dataset shape:")
print(training_df.shape)

print("\nFeature columns:")
print(training_df.columns.tolist())

print("\nComplete training dataset:")
print(training_df.to_string(index=False))



# --------------------------------------------------
# 12. Separate input features and target
# --------------------------------------------------

FEATURE_COLUMNS = [
    "lag_1",
    "lag_2",
    "lag_3",
    "rolling_avg_3",
    "month_number"
]

X = training_df[FEATURE_COLUMNS]

y = training_df["target"]

print("\nInput features (X):")
print(X.head())

print("\nPrediction target (y):")
print(y.head())

print("\nInput dataset shape:", X.shape)
print("Target dataset shape:", y.shape)


# --------------------------------------------------
# 13. Split data into training and testing sets
# --------------------------------------------------

train_indices = training_df["month"] != "2026-11"

test_indices = training_df["month"] == "2026-11"

X_train = X[train_indices]
X_test = X[test_indices]

y_train = y[train_indices]
y_test = y[test_indices]

print("\nTraining and testing data prepared!")

print("X_train shape:", X_train.shape)
print("X_test shape:", X_test.shape)

print("y_train shape:", y_train.shape)
print("y_test shape:", y_test.shape)






# --------------------------------------------------
# 14. Save training and testing datasets
# --------------------------------------------------

train_data = X_train.copy()
train_data["target"] = y_train

test_data = X_test.copy()
test_data["target"] = y_test

train_data.to_csv(
    DATA_PATH / "train_data.csv",
    index=False
)

test_data.to_csv(
    DATA_PATH / "test_data.csv",
    index=False
)

print("\nTraining and testing datasets saved!")

print("Training records:", len(train_data))
print("Testing records:", len(test_data))



# --------------------------------------------------
# 15. Save complete features dataset
# --------------------------------------------------

training_df.to_csv(
    DATA_PATH / "monthly_features.csv",
    index=False
)

print("Complete features dataset saved!")
print("Total records:", len(training_df))



