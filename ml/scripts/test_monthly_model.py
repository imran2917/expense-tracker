"""Compare Linear Regression vs Random Forest on lag-based monthly features."""

from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "ml" / "data" / "processed"
FEATURE_COLUMNS = ["lag_1", "lag_2", "lag_3", "rolling_avg_3", "month_number"]


def wape(y_true: pd.Series, y_pred) -> float:
    return float((abs(y_true - y_pred).sum() / y_true.sum()) * 100)


def evaluate_models(train_df: pd.DataFrame, test_df: pd.DataFrame) -> pd.DataFrame:
    X_train, y_train = train_df[FEATURE_COLUMNS], train_df["target"]
    X_test, y_test = test_df[FEATURE_COLUMNS], test_df["target"]

    candidates = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=100, random_state=42),
    }

    rows = []
    for name, model in candidates.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        rows.append({"Model": name, "MAE": mean_absolute_error(y_test, preds), "WAPE_%": wape(y_test, preds)})
    return pd.DataFrame(rows)


def main() -> None:
    train_df = pd.read_csv(DATA_DIR / "train_data.csv")
    test_df = pd.read_csv(DATA_DIR / "test_data.csv")
    print(evaluate_models(train_df, test_df).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
