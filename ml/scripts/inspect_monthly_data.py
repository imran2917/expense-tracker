import pandas as pd
from pathlib import Path



PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = PROJECT_ROOT / "ml" / "data" / "processed"



# -----------------------------------------
# 2. CSV file locations
# -----------------------------------------

RAW_FILE = DATA_PATH / "raw_expenses.csv"

MONTHLY_FILE = DATA_PATH / "monthly_spending.csv"



raw_df = pd.read_csv(RAW_FILE)

monthly_df = pd.read_csv(MONTHLY_FILE)

print("CSV files loaded successfully!")



# -----------------------------------------
# 4. Dataset structure
# -----------------------------------------

print("\nRAW EXPENSES DATASET")

print("Rows and columns:", raw_df.shape)
print("Column names:", raw_df.columns.tolist())

print("\nMONTHLY SPENDING DATASET")

print("Rows and columns:", monthly_df.shape)
print("Column names:", monthly_df.columns.tolist())




# -----------------------------------------
# 5. Inspect monthly records
# -----------------------------------------

print("\nALL MONTHLY RECORDS")

monthly_df = monthly_df.sort_values(
    by=["username", "month"]
)

print(monthly_df.to_string(index=False))

print("\nMONTHLY RECORDS PER USER")

user_month_counts = monthly_df.groupby("username").size()

print(user_month_counts)




# -----------------------------------------
# 6. Inspect December transactions
# -----------------------------------------

december_records = raw_df[
    raw_df["month"] == "2026-12"
]

print("\nDECEMBER TRANSACTIONS")

print(december_records.to_string(index=False))
