"""Extract and validate historical expenses from PostgreSQL into processed CSVs."""

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "ml" / "data" / "processed"
sys.path.insert(0, str(PROJECT_ROOT / "app"))

from core.db import LocalSession
from models.expense import Expense
from models.user import User

TEST_USERNAMES = ["testuser3", "testuser4", "testuser5", "testuser6", "testuser7", "testuser8"]
START_DATE = datetime(2026, 6, 1, tzinfo=timezone.utc)
END_DATE = datetime(2026, 12, 1, tzinfo=timezone.utc)
REQUIRED_COLUMNS = ["user_id", "username", "expense_id", "title", "amount", "created_at", "category_id"]


def extract_expenses() -> pd.DataFrame:
    db = LocalSession()
    try:
        users = db.query(User).filter(User.username.in_(TEST_USERNAMES)).all()
        users_by_id = {u.id: u.username for u in users}
        missing = set(TEST_USERNAMES) - set(users_by_id.values())
        if missing:
            raise ValueError(f"Missing test users: {sorted(missing)}")

        expenses = (
            db.query(Expense)
            .filter(
                Expense.user_id.in_(users_by_id),
                Expense.created_at >= START_DATE,
                Expense.created_at < END_DATE,
            )
            .order_by(Expense.created_at.asc())
            .all()
        )
        return pd.DataFrame(
            [
                {
                    "user_id": e.user_id,
                    "username": users_by_id[e.user_id],
                    "expense_id": e.id,
                    "title": e.title,
                    "amount": e.amount,
                    "created_at": e.created_at,
                    "category_id": e.category_id,
                }
                for e in expenses
            ]
        )
    finally:
        db.close()


def validate_and_aggregate(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if df.empty:
        raise ValueError("Extracted dataset is empty.")
    missing_cols = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing_cols:
        raise ValueError(f"Missing columns: {sorted(missing_cols)}")

    cleaned = df.copy()
    cleaned["created_at"] = pd.to_datetime(cleaned["created_at"], utc=True, errors="coerce")

    if cleaned["expense_id"].duplicated().any():
        raise ValueError("Duplicate expense_id values found.")
    if (cleaned["amount"].isna() | (cleaned["amount"] <= 0)).any():
        raise ValueError("Invalid (null or non-positive) amounts found.")
    if (cleaned["created_at"].isna() | (cleaned["created_at"] < START_DATE) | (cleaned["created_at"] >= END_DATE)).any():
        raise ValueError("Transactions outside expected UTC date window found.")

    cleaned["month"] = cleaned["created_at"].dt.strftime("%Y-%m")
    monthly = (
        cleaned.groupby(["username", "month"], as_index=False)
        .agg(transaction_count=("expense_id", "count"), monthly_spending=("amount", "sum"))
        .sort_values(["username", "month"])
    )
    return cleaned, monthly


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    raw_df, monthly_df = validate_and_aggregate(extract_expenses())
    raw_df.to_csv(PROCESSED_DIR / "raw_expenses.csv", index=False)
    monthly_df.to_csv(PROCESSED_DIR / "monthly_spending.csv", index=False)
    print(f"Saved {len(raw_df)} transactions and {len(monthly_df)} monthly rows to {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
