"""Train, backtest, and save the current-month spending forecast model."""

from calendar import monthrange
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "ml" / "data" / "processed"
MODEL_DIR = PROJECT_ROOT / "ml" / "models"
MODEL_FILE = MODEL_DIR / "current_month_model.pkl"

SNAPSHOT_DAYS = (5, 10, 15, 20, 25)
BACKTEST_MONTHS = ("2026-10", "2026-11")
FEATURE_COLUMNS = [
    "current_spending",
    "day_of_month",
    "days_remaining",
    "transaction_count",
    "average_daily_spending",
    "previous_month_spending",
]


def wape(actual: pd.Series, predicted) -> float:
    return float((abs(actual - predicted).sum() / actual.sum()) * 100)


def build_snapshots(expenses_df: pd.DataFrame) -> pd.DataFrame:
    df = expenses_df.copy()
    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    df["month"] = df["created_at"].dt.strftime("%Y-%m")

    monthly = (
        df.groupby(["username", "month"], as_index=False)["amount"]
        .sum()
        .sort_values(["username", "month"])
        .rename(columns={"amount": "final_monthly_spending"})
    )
    monthly["previous_month_spending"] = monthly.groupby("username")["final_monthly_spending"].shift(1)

    rows = []
    for row in monthly.dropna(subset=["previous_month_spending"]).itertuples(index=False):
        subset = df[(df["username"] == row.username) & (df["month"] == row.month)]
        year, month_num = int(row.month[:4]), int(row.month[5:7])
        days_in_month = monthrange(year, month_num)[1]

        for day in SNAPSHOT_DAYS:
            upto = subset[subset["created_at"].dt.day <= day]
            spent = float(upto["amount"].sum())
            rows.append(
                {
                    "username": row.username,
                    "month": row.month,
                    "day_of_month": day,
                    "current_spending": spent,
                    "days_remaining": days_in_month - day,
                    "transaction_count": len(upto),
                    "average_daily_spending": spent / day,
                    "previous_month_spending": float(row.previous_month_spending),
                    "final_monthly_spending": float(row.final_monthly_spending),
                }
            )
    return pd.DataFrame(rows)


def run_backtests(snapshots: pd.DataFrame) -> pd.DataFrame:
    actual_parts, lr_parts, rf_parts, baseline_parts = [], [], [], []
    day_frames = []

    for month in BACKTEST_MONTHS:
        train = snapshots[snapshots["month"] < month]
        test = snapshots[snapshots["month"] == month]
        if train.empty or test.empty:
            continue

        X_train, y_train = train[FEATURE_COLUMNS], train["final_monthly_spending"]
        X_test, y_test = test[FEATURE_COLUMNS], test["final_monthly_spending"]

        lr = LinearRegression().fit(X_train, y_train)
        rf = RandomForestRegressor(n_estimators=100, random_state=42).fit(X_train, y_train)
        lr_pred = lr.predict(X_test)
        rf_pred = rf.predict(X_test)
        base_pred = test["current_spending"] + test["average_daily_spending"] * test["days_remaining"]

        actual_parts.append(y_test.reset_index(drop=True))
        lr_parts.append(pd.Series(lr_pred))
        rf_parts.append(pd.Series(rf_pred))
        baseline_parts.append(base_pred.reset_index(drop=True))

        day_frames.append(
            pd.DataFrame(
                {
                    "day_of_month": test["day_of_month"].values,
                    "Linear Error": abs(y_test.values - lr_pred),
                    "Forest Error": abs(y_test.values - rf_pred),
                }
            )
        )

    y_all = pd.concat(actual_parts, ignore_index=True)
    summary = []
    for name, series in [
        ("Daily Spending Baseline", pd.concat(baseline_parts, ignore_index=True)),
        ("Linear Regression", pd.concat(lr_parts, ignore_index=True)),
        ("Random Forest", pd.concat(rf_parts, ignore_index=True)),
    ]:
        summary.append(
            {
                "Model": name,
                "MAE": mean_absolute_error(y_all, series),
                "WAPE_%": wape(y_all, series),
            }
        )

    print("Backtest summary:\n", pd.DataFrame(summary).round(2).to_string(index=False))
    print("\nMean error by day:\n", pd.concat(day_frames).groupby("day_of_month").mean().round(2))
    return pd.DataFrame(summary)


def train_and_save(snapshots: pd.DataFrame, path: Path = MODEL_FILE) -> LinearRegression:
    model = LinearRegression().fit(snapshots[FEATURE_COLUMNS], snapshots["final_monthly_spending"])
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)
    return model


def predict_month_end(
    current_spending: float,
    day_of_month: int,
    days_remaining: int,
    transaction_count: int,
    average_daily_spending: float,
    previous_month_spending: float,
    model=None,
) -> float:
    clf = model or joblib.load(MODEL_FILE)
    row = pd.DataFrame(
        [
            {
                "current_spending": current_spending,
                "day_of_month": day_of_month,
                "days_remaining": days_remaining,
                "transaction_count": transaction_count,
                "average_daily_spending": average_daily_spending,
                "previous_month_spending": previous_month_spending,
            }
        ]
    )
    return float(clf.predict(row)[0])


def main() -> None:
    snapshots = build_snapshots(pd.read_csv(DATA_DIR / "raw_expenses.csv"))
    run_backtests(snapshots)
    model = train_and_save(snapshots)
    print(f"\nSaved model to {MODEL_FILE} ({len(snapshots)} snapshot rows)")
    sample = predict_month_end(3028.78, 5, 25, 4, 605.756, 20122.17, model=model)
    print(f"Sample prediction: Rs. {sample:.2f}")


if __name__ == "__main__":
    main()
