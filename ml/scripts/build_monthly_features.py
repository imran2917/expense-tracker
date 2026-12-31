"""Build lag and rolling-average features from monthly_spending.csv."""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "ml" / "data" / "processed"
LAG_WINDOWS = (1, 2, 3)
FEATURE_COLUMNS = ["lag_1", "lag_2", "lag_3", "rolling_avg_3", "month_number"]
TEST_MONTH = "2026-11"


def build_features(monthly_df: pd.DataFrame) -> pd.DataFrame:
    df = monthly_df.sort_values(["username", "month"]).reset_index(drop=True)
    grouped = df.groupby("username")["monthly_spending"]

    for lag in LAG_WINDOWS:
        df[f"lag_{lag}"] = grouped.shift(lag)

    df["rolling_avg_3"] = grouped.transform(lambda s: s.shift(1).rolling(window=3).mean())
    df["month_number"] = pd.to_datetime(df["month"]).dt.month
    df["target"] = df["monthly_spending"]

    required = [*FEATURE_COLUMNS, "target"]
    return df.dropna(subset=required).copy()


def main() -> None:
    monthly_df = pd.read_csv(DATA_DIR / "monthly_spending.csv")
    features_df = build_features(monthly_df)

    train_mask = features_df["month"] != TEST_MONTH
    cols = [*FEATURE_COLUMNS, "target"]
    train_df = features_df.loc[train_mask, cols]
    test_df = features_df.loc[~train_mask, cols]

    features_df.to_csv(DATA_DIR / "monthly_features.csv", index=False)
    train_df.to_csv(DATA_DIR / "train_data.csv", index=False)
    test_df.to_csv(DATA_DIR / "test_data.csv", index=False)
    print(f"Saved features ({len(features_df)}), train ({len(train_df)}), test ({len(test_df)}).")


if __name__ == "__main__":
    main()
