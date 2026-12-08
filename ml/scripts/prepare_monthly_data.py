
import sys
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd


# --------------------------------------------------
# 1. Project paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

APP_PATH = PROJECT_ROOT / "app"


# --------------------------------------------------
# 2. Make backend modules accessible
# --------------------------------------------------

sys.path.insert(0, str(APP_PATH))


# --------------------------------------------------
# 3. Import database and models
# --------------------------------------------------

from core.db import LocalSession

from models.user import User
from models.expense import Expense
from models.category import Category


# --------------------------------------------------
# 4. Dataset configuration
# --------------------------------------------------

TEST_USERNAMES = [
    "testuser3",
    "testuser4",
    "testuser5",
    "testuser6",
    "testuser7",
    "testuser8",
]

PAKISTAN_TIMEZONE = ZoneInfo("Asia/Karachi")

START_DATE = datetime(2026, 6, 1, tzinfo=PAKISTAN_TIMEZONE)

END_DATE = datetime(2026, 12, 1, tzinfo=PAKISTAN_TIMEZONE)


# --------------------------------------------------
# 5. Dataset storage location
# --------------------------------------------------

PROCESSED_DATA_PATH = PROJECT_ROOT / "ml" / "data" / "processed"


# --------------------------------------------------
# 5. Extract transaction data
# --------------------------------------------------

def extract_expenses():

    db = LocalSession()

    try:

        # Retrieve test users
        users = db.query(User).filter(
            User.username.in_(TEST_USERNAMES)
        ).all()


        # Create user ID and username mapping
        users_by_id = {}

        for user in users:
            users_by_id[user.id] = user.username


        # Check missing users
        missing_users = (
            set(TEST_USERNAMES) - set(users_by_id.values())
        )

        if missing_users:
            raise ValueError(
                f"Missing test users: {sorted(missing_users)}"
            )


        print("Users retrieved successfully!")
        print(f"Total users: {len(users)}")


        # Retrieve expenses
        expenses = db.query(Expense).filter(
            Expense.user_id.in_(users_by_id.keys()),
            Expense.created_at >= START_DATE,
            Expense.created_at < END_DATE
        ).order_by(
            Expense.created_at.asc()
        ).all()


        # Convert expenses into dictionaries
        records = []

        for expense in expenses:

            record = {
                "user_id": expense.user_id,
                "username": users_by_id[expense.user_id],
                "expense_id": expense.id,
                "title": expense.title,
                "amount": expense.amount,
                "created_at": expense.created_at,
                "category_id": expense.category_id
            }

            records.append(record)


        print("\nExpense extraction completed!")
        print(f"Total transactions: {len(records)}")


        # Convert records into DataFrame
        df = pd.DataFrame(records)


        # Display dataset information
        print("\nDataset shape:")
        print(df.shape)

        print("\nDataset columns:")
        print(df.columns.tolist())

        print("\nDataset information:")
        df.info()

        print("\nDataset preview:")
        print(df.head())

        return df


    finally:
        db.close()


# --------------------------------------------------
# 6. Validate extracted dataset
# --------------------------------------------------

def validate_dataset(df):

    print("\n" + "=" * 40)
    print("DATASET VALIDATION")
    print("=" * 40)


    # Check whether dataset is empty
    if df.empty:
        raise ValueError("Dataset is empty!")


    # Check required columns
    required_columns = [
        "user_id",
        "username",
        "expense_id",
        "title",
        "amount",
        "created_at",
        "category_id"
    ]

    for column in required_columns:

        if column not in df.columns:
            raise ValueError(
                f"Missing column: {column}"
            )


    # Convert created_at into datetime
    df["created_at"] = pd.to_datetime(
        df["created_at"],
        errors="coerce"
    )


    # Check missing values
    print("\nMissing values:")

    print(df[required_columns].isnull().sum())


    # Check duplicate transaction IDs
    duplicate_count = df["expense_id"].duplicated().sum()

    print("\nDuplicate transaction IDs:")
    print(duplicate_count)


    # Check invalid expense amounts
    invalid_amounts = df[
        df["amount"].isna() | (df["amount"] <= 0)
    ]

    print("\nInvalid expense amounts:")
    print(len(invalid_amounts))


    # Check invalid transaction dates
    invalid_dates = df[
        df["created_at"].isna()
        | (df["created_at"] < START_DATE)
        | (df["created_at"] >= END_DATE)
    ]

    print("\nInvalid transaction dates:")
    print(len(invalid_dates))


    # --------------------------------------------------
    # 7. Create month column
    # --------------------------------------------------

    df["month"] = df["created_at"].dt.strftime("%Y-%m")


    # --------------------------------------------------
    # 8. Calculate monthly spending
    # --------------------------------------------------

    monthly_records = []

    # Get all usernames
    usernames = df["username"].unique()


    # Process each user
    for username in usernames:

        user_data = df[df["username"] == username]

        # Get months for this user
        months = user_data["month"].unique()

        for month in months:

            month_data = user_data[
                user_data["month"] == month
            ]

            transaction_count = len(month_data)

            monthly_spending = month_data["amount"].sum()


            # Create monthly record
            record = {
                "username": username,
                "month": month,
                "transaction_count": transaction_count,
                "monthly_spending": monthly_spending
            }

            monthly_records.append(record)


    # Convert monthly records into DataFrame
    monthly_df = pd.DataFrame(monthly_records)


    # Display monthly summary
    print("\nMonthly transaction summary:")

    print(monthly_df.to_string(index=False))


    # Display transactions per user
    print("\nTransactions per user:")

    for username in usernames:

        user_count = len(
            df[df["username"] == username]
        )

        print(username, ":", user_count)


    # Display available months
    print("\nMonths available in dataset:")

    print(sorted(df["month"].unique()))


    # --------------------------------------------------
    # 9. Final validation summary
    # --------------------------------------------------

    print("\nTotal records:", len(df))

    print("Total users:", df["user_id"].nunique())

    print("\nValidation checks completed!")

    return df, monthly_df


# --------------------------------------------------
# 10. Main execution
# --------------------------------------------------

if __name__ == "__main__":

    expense_df = extract_expenses()

    expense_df, monthly_df = validate_dataset(expense_df)

    print("\nData extraction and validation completed!")


    raw_file = PROCESSED_DATA_PATH / "raw_expenses.csv"
    monthly_file = PROCESSED_DATA_PATH / "monthly_spending.csv"

    expense_df.to_csv(raw_file, index=False)
    monthly_df.to_csv(monthly_file, index=False)

    print("\nCSV files saved successfully!")
    print("Raw expenses:", raw_file)
    print("Monthly spending:", monthly_file)
