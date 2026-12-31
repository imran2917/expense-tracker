"""End-to-end API and unit tests using an isolated in-memory SQLite database."""

import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

# Ensure config loads cleanly in test environments without needing live PostgreSQL
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-unit-tests-only")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from core.db import BASE, get_db
from main import create_app
from services.expense_service import month_bounds
from services.finmate.pending_store import PendingDeletion, PendingDeletionStore


class ExpenseTrackerApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        BASE.metadata.create_all(bind=self.engine)
        self.TestingSession = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )

        app = create_app()

        def override_get_db():
            db = self.TestingSession()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

    def tearDown(self) -> None:
        BASE.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def _signup_and_login(self, username: str, email: str, password: str = "Strong@123"):
        res = self.client.post(
            "/user/signup",
            json={
                "name": f"User {username}",
                "username": username,
                "email": email,
                "password": password,
            },
        )
        self.assertEqual(res.status_code, 201, res.text)
        login = self.client.post("/auth/", json={"email": email, "password": password})
        self.assertEqual(login.status_code, 200, login.text)
        token = login.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def test_health_and_unauthenticated_access(self) -> None:
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

        unauth = self.client.get("/expenses/")
        self.assertEqual(unauth.status_code, 401)
        self.assertEqual(unauth.headers.get("www-authenticate"), "Bearer")

    def test_signup_default_categories_and_login_errors(self) -> None:
        headers = self._signup_and_login("alice", "alice@example.com")

        dup = self.client.post(
            "/user/signup",
            json={
                "name": "Alice Duplicate",
                "username": "alice2",
                "email": "ALICE@example.com",
                "password": "Strong@123",
            },
        )
        self.assertEqual(dup.status_code, 400)

        bad_login = self.client.post(
            "/auth/", json={"email": "alice@example.com", "password": "WrongPassword1!"}
        )
        self.assertEqual(bad_login.status_code, 401)
        self.assertEqual(bad_login.json()["detail"], "Invalid email or password")

        cats = self.client.get("/categories/", headers=headers)
        self.assertEqual(cats.status_code, 200)
        self.assertEqual(len(cats.json()["data"]["categories"]), 8)

    def test_category_rules_and_protection(self) -> None:
        headers = self._signup_and_login("bob", "bob@example.com")
        cats = self.client.get("/categories/", headers=headers).json()["data"]["categories"]
        default_cat = cats[0]

        # Default category cannot be edited or deleted
        self.assertEqual(
            self.client.put(
                f"/categories/{default_cat['id']}", json={"name": "Renamed"}, headers=headers
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.delete(f"/categories/{default_cat['id']}", headers=headers).status_code,
            403,
        )

        # Case-insensitive duplicate blocked
        self.assertEqual(
            self.client.post(
                "/categories/", json={"name": f"  {default_cat['name'].lower()}  "}, headers=headers
            ).status_code,
            409,
        )

        # Create, rename, and delete custom category
        created = self.client.post("/categories/", json={"name": "Pets"}, headers=headers)
        self.assertEqual(created.status_code, 200)
        cat_id = created.json()["data"]["category"]["id"]

        updated = self.client.put(
            f"/categories/{cat_id}", json={"name": "Animals"}, headers=headers
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["data"]["category"]["name"], "Animals")

        # Cannot delete category with assigned expenses
        exp = self.client.post(
            "/expenses/",
            json={
                "title": "Dog Food",
                "description": "Bag of kibble",
                "amount": 1500,
                "category_id": cat_id,
                "show": True,
            },
            headers=headers,
        )
        self.assertEqual(exp.status_code, 200)
        self.assertEqual(
            self.client.delete(f"/categories/{cat_id}", headers=headers).status_code, 409
        )

        # After deleting expense, category deletion succeeds
        self.client.delete(f"/expenses/{exp.json()['data']['expense']['id']}", headers=headers)
        self.assertEqual(
            self.client.delete(f"/categories/{cat_id}", headers=headers).status_code, 200
        )

    def test_expense_crud_and_user_isolation(self) -> None:
        alice = self._signup_and_login("alice1", "alice1@example.com")
        bob = self._signup_and_login("bob1", "bob1@example.com")

        alice_cat_id = self.client.get("/categories/", headers=alice).json()["data"]["categories"][0]["id"]
        bob_cat_id = self.client.get("/categories/", headers=bob).json()["data"]["categories"][0]["id"]

        created = self.client.post(
            "/expenses/",
            json={
                "title": "Lunch",
                "description": "Biryani",
                "amount": 450.5,
                "category_id": alice_cat_id,
                "show": True,
            },
            headers=alice,
        )
        self.assertEqual(created.status_code, 200)
        expense_id = created.json()["data"]["expense"]["id"]

        # Bob cannot read, update, or delete Alice's expense (IDOR protection)
        self.assertEqual(self.client.get(f"/expenses/{expense_id}", headers=bob).status_code, 404)
        self.assertEqual(
            self.client.put(
                f"/expenses/{expense_id}",
                json={
                    "title": "Hacked",
                    "description": "Nope",
                    "amount": 1,
                    "category_id": bob_cat_id,
                    "show": True,
                },
                headers=bob,
            ).status_code,
            404,
        )
        self.assertEqual(self.client.delete(f"/expenses/{expense_id}", headers=bob).status_code, 404)

        # Alice updates and deletes successfully
        upd = self.client.put(
            f"/expenses/{expense_id}",
            json={
                "title": "Dinner",
                "description": "Karahi",
                "amount": 1200,
                "category_id": alice_cat_id,
                "show": True,
            },
            headers=alice,
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["data"]["expense"]["title"], "Dinner")
        self.assertEqual(self.client.delete(f"/expenses/{expense_id}", headers=alice).status_code, 200)

    def test_pending_deletion_store_ttl_and_month_bounds(self) -> None:
        store = PendingDeletionStore(ttl_minutes=5)
        now = datetime(2026, 3, 15, 12, 0, tzinfo=timezone.utc)
        store.set(1, PendingDeletion(expense_id=10, title="Tea", amount=100.0, requested_at=now))

        self.assertIsNotNone(store.get(1, now + timedelta(minutes=4)))
        item, expired = store.pop(1, now + timedelta(minutes=6))
        self.assertIsNone(item)
        self.assertTrue(expired)

        cur_start, prev_start = month_bounds(now)
        self.assertEqual((cur_start.year, cur_start.month, cur_start.day), (2026, 3, 1))
        self.assertEqual((prev_start.year, prev_start.month, prev_start.day), (2026, 2, 1))


if __name__ == "__main__":
    unittest.main()
