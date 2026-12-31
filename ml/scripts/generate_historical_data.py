import random
import sys
from calendar import monthrange
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "app"))

from core.db import LocalSession
from models.user import User
from models.category import Category
from models.expense import Expense


# Six dedicated test accounts
TEST_USERNAMES = [
    "testuser3",
    "testuser4",
    "testuser5",
    "testuser6",
    "testuser7",
    "testuser8"
]

# June to November 2026
MONTHS = [6, 7, 8, 9, 10, 11]

# Monthly spending targets in PKR
MONTHLY_BUDGETS = {
    "testuser3": [20000, 21000, 20500, 22000, 21500, 22500],
    "testuser4": [40000, 42000, 39000, 43000, 41000, 42000],
    "testuser5": [80000, 85000, 78000, 90000, 87000, 88000],
    "testuser6": [25000, 30000, 35000, 40000, 45000, 50000],
    "testuser7": [65000, 60000, 55000, 50000, 45000, 40000],
    "testuser8": [30000, 70000, 35000, 75000, 32000, 68000]
}

# Category weights, titles and typical transaction amounts
CATEGORY_CONFIG = {
    "Food": {
        "weight": 35,
        "titles": ["Groceries", "Restaurant", "Lunch", "Dinner"],
        "range": (500, 5000)
    },
    "Transport": {
        "weight": 15,
        "titles": ["Petrol", "Bus Fare", "Taxi", "Ride Booking"],
        "range": (300, 3000)
    },
    "Shopping": {
        "weight": 12,
        "titles": ["Clothing", "Shoes", "Household Items"],
        "range": (500, 8000)
    },
    "Bills": {
        "weight": 12,
        "titles": ["Electricity Bill", "Gas Bill", "Internet Bill"],
        "range": (1000, 12000)
    },
    "Health": {
        "weight": 7,
        "titles": ["Medicine", "Doctor Visit", "Medical Test"],
        "range": (300, 7000)
    },
    "Education": {
        "weight": 6,
        "titles": ["Books", "Course Fee", "Stationery"],
        "range": (500, 8000)
    },
    "Entertainment": {
        "weight": 8,
        "titles": ["Movie", "Gaming", "Outing"],
        "range": (300, 5000)
    },
    "Other": {
        "weight": 5,
        "titles": ["Personal Expense", "Miscellaneous"],
        "range": (200, 5000)
    }
}


def generate_expenses():

    rng = random.Random(42)
    db = LocalSession()

    try:
        # 1. Retrieve the six test users
        users = db.query(User).filter(
            User.username.in_(TEST_USERNAMES)
        ).all()

        users_by_username = {
            user.username: user for user in users
        }

        missing_users = set(TEST_USERNAMES) - set(users_by_username)

        if missing_users:
            raise ValueError(f"Missing users: {missing_users}")

        user_ids = [user.id for user in users]

        # 2. Retrieve categories belonging to these users
        categories = db.query(Category).filter(
            Category.user_id.in_(user_ids)
        ).all()

        category_lookup = {}

        for category in categories:
            category_lookup.setdefault(
                category.user_id, {}
            )[category.name] = category.id

        # 3. Verify every user has all required categories
        required_categories = set(CATEGORY_CONFIG.keys())

        for user in users:
            available = set(
                category_lookup.get(user.id, {}).keys()
            )

            missing = required_categories - available

            if missing:
                raise ValueError(
                    f"{user.username} is missing categories: {missing}"
                )

        # 4. Prevent accidental duplicate generation
        start_date = datetime(2026, 6, 1, tzinfo=timezone.utc)
        end_date = datetime(2026, 12, 1, tzinfo=timezone.utc)

        existing_count = db.query(Expense).filter(
            Expense.user_id.in_(user_ids),
            Expense.created_at >= start_date,
            Expense.created_at < end_date
        ).count()

        if existing_count > 0:
            raise RuntimeError(
                f"Found {existing_count} existing expenses "
                "in the historical period. Insertion cancelled."
            )

        # 5. Generate historical transactions
        new_expenses = []

        category_names = list(CATEGORY_CONFIG.keys())

        category_weights = [
            CATEGORY_CONFIG[name]["weight"]
            for name in category_names
        ]

        for username in TEST_USERNAMES:

            user = users_by_username[username]

            for month_index, month in enumerate(MONTHS):

                base_budget = MONTHLY_BUDGETS[username][month_index]

                # Small variation around monthly target
                monthly_target = base_budget * rng.uniform(0.94, 1.06)

                transaction_count = rng.randint(15, 25)

                selected_categories = rng.choices(
                    category_names,
                    weights=category_weights,
                    k=transaction_count
                )

                # Generate raw amounts before distributing monthly budget
                raw_amounts = [
                    rng.uniform(
                        *CATEGORY_CONFIG[name]["range"]
                    )
                    for name in selected_categories
                ]

                raw_total = sum(raw_amounts)

                for category_name, raw_amount in zip(
                    selected_categories, raw_amounts
                ):

                    config = CATEGORY_CONFIG[category_name]

                    amount = round(
                        monthly_target * raw_amount / raw_total,
                        2
                    )

                    day = rng.randint(
                        1, monthrange(2026, month)[1]
                    )

                    hour = rng.randint(8, 21)
                    minute = rng.randint(0, 59)

                    expense_date = datetime(
                        2026,
                        month,
                        day,
                        hour,
                        minute,
                        tzinfo=timezone.utc
                    )

                    title = rng.choice(config["titles"])

                    expense = Expense(
                        title=title,
                        description=f"Synthetic historical {category_name.lower()} expense",
                        amount=amount,
                        show=True,
                        created_at=expense_date,
                        updated_at=None,
                        user_id=user.id,
                        category_id=category_lookup[user.id][category_name]
                    )

                    new_expenses.append(expense)

        # 6. Save all transactions
        db.add_all(new_expenses)
        db.commit()

        print("Historical data inserted successfully!")
        print(f"Total transactions: {len(new_expenses)}")

        for username in TEST_USERNAMES:
            user = users_by_username[username]

            count = sum(
                1 for expense in new_expenses
                if expense.user_id == user.id
            )

            print(f"{username}: {count} transactions")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    generate_expenses()