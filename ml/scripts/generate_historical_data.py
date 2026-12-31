"""Seed synthetic historical expenses for test accounts (June–Nov 2026)."""

import random
import sys
from calendar import monthrange
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "app"))

from core.db import LocalSession
from models.category import Category
from models.expense import Expense
from models.user import User

TEST_USERNAMES = ["testuser3", "testuser4", "testuser5", "testuser6", "testuser7", "testuser8"]
MONTHS = [6, 7, 8, 9, 10, 11]

MONTHLY_BUDGETS = {
    "testuser3": [20000, 21000, 20500, 22000, 21500, 22500],
    "testuser4": [40000, 42000, 39000, 43000, 41000, 42000],
    "testuser5": [80000, 85000, 78000, 90000, 87000, 88000],
    "testuser6": [25000, 30000, 35000, 40000, 45000, 50000],
    "testuser7": [65000, 60000, 55000, 50000, 45000, 40000],
    "testuser8": [30000, 70000, 35000, 75000, 32000, 68000],
}

CATEGORY_CONFIG = {
    "Food": {"weight": 35, "titles": ["Groceries", "Restaurant", "Lunch", "Dinner"], "range": (500, 5000)},
    "Transport": {"weight": 15, "titles": ["Petrol", "Bus Fare", "Taxi", "Ride Booking"], "range": (300, 3000)},
    "Shopping": {"weight": 12, "titles": ["Clothing", "Shoes", "Household Items"], "range": (500, 8000)},
    "Bills": {"weight": 12, "titles": ["Electricity Bill", "Gas Bill", "Internet Bill"], "range": (1000, 12000)},
    "Health": {"weight": 7, "titles": ["Medicine", "Doctor Visit", "Medical Test"], "range": (300, 7000)},
    "Education": {"weight": 6, "titles": ["Books", "Course Fee", "Stationery"], "range": (500, 8000)},
    "Entertainment": {"weight": 8, "titles": ["Movie", "Gaming", "Outing"], "range": (300, 5000)},
    "Other": {"weight": 5, "titles": ["Personal Expense", "Miscellaneous"], "range": (200, 5000)},
}


def generate_expenses(seed: int = 42) -> None:
    rng = random.Random(seed)
    db = LocalSession()
    try:
        users = db.query(User).filter(User.username.in_(TEST_USERNAMES)).all()
        by_name = {u.username: u for u in users}
        missing_users = set(TEST_USERNAMES) - set(by_name)
        if missing_users:
            raise ValueError(f"Missing users: {sorted(missing_users)}")

        user_ids = [u.id for u in users]
        category_lookup: dict[int, dict[str, int]] = {}
        for cat in db.query(Category).filter(Category.user_id.in_(user_ids)).all():
            category_lookup.setdefault(cat.user_id, {})[cat.name] = cat.id

        required = set(CATEGORY_CONFIG)
        for user in users:
            missing_cats = required - set(category_lookup.get(user.id, {}))
            if missing_cats:
                raise ValueError(f"{user.username} is missing categories: {sorted(missing_cats)}")

        start = datetime(2026, 6, 1, tzinfo=timezone.utc)
        end = datetime(2026, 12, 1, tzinfo=timezone.utc)
        existing = db.query(Expense).filter(
            Expense.user_id.in_(user_ids), Expense.created_at >= start, Expense.created_at < end
        ).count()
        if existing > 0:
            raise RuntimeError(f"Found {existing} existing expenses in target period. Aborting.")

        cat_names = list(CATEGORY_CONFIG)
        cat_weights = [CATEGORY_CONFIG[name]["weight"] for name in cat_names]
        batch: list[Expense] = []

        for username in TEST_USERNAMES:
            user = by_name[username]
            for idx, month in enumerate(MONTHS):
                target = MONTHLY_BUDGETS[username][idx] * rng.uniform(0.94, 1.06)
                chosen = rng.choices(cat_names, weights=cat_weights, k=rng.randint(15, 25))
                raw = [rng.uniform(*CATEGORY_CONFIG[c]["range"]) for c in chosen]
                scale = target / sum(raw)

                for cat_name, raw_amt in zip(chosen, raw):
                    cfg = CATEGORY_CONFIG[cat_name]
                    batch.append(
                        Expense(
                            title=rng.choice(cfg["titles"]),
                            description=f"Synthetic historical {cat_name.lower()} expense",
                            amount=round(raw_amt * scale, 2),
                            show=True,
                            created_at=datetime(
                                2026,
                                month,
                                rng.randint(1, monthrange(2026, month)[1]),
                                rng.randint(8, 21),
                                rng.randint(0, 59),
                                tzinfo=timezone.utc,
                            ),
                            updated_at=None,
                            user_id=user.id,
                            category_id=category_lookup[user.id][cat_name],
                        )
                    )

        db.add_all(batch)
        db.commit()
        print(f"Inserted {len(batch)} historical transactions for {len(users)} users.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    generate_expenses()
