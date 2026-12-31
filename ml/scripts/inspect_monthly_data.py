"""Quick inspection summary for processed expense CSV datasets."""

from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "ml" / "data" / "processed"


def main() -> None:
    raw_df = pd.read_csv(DATA_DIR / "raw_expenses.csv")
    monthly_df = pd.read_csv(DATA_DIR / "monthly_spending.csv").sort_values(["username", "month"])

    print(f"Raw expenses: {raw_df.shape} | Columns: {raw_df.columns.tolist()}")
    print(f"Monthly rows: {monthly_df.shape} | Columns: {monthly_df.columns.tolist()}")
    print("\nMonthly summary:\n", monthly_df.to_string(index=False))
    print("\nMonths per user:\n", monthly_df.groupby("username").size().to_string())


if __name__ == "__main__":
    main()
