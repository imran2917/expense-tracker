"""Database queries for Expense entities."""

from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from models.expense import Expense


class ExpenseRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_user(self, user_id: int, limit: int | None = None) -> list[Expense]:
        query = (
            self.db.query(Expense)
            .options(joinedload(Expense.category))
            .filter(Expense.user_id == user_id)
            .order_by(Expense.created_at.desc())
        )
        if limit is not None:
            query = query.limit(limit)
        return query.all()

    def get_by_id(self, expense_id: int, user_id: int) -> Expense | None:
        return (
            self.db.query(Expense)
            .filter(Expense.id == expense_id, Expense.user_id == user_id)
            .first()
        )

    def aggregate_period(
        self,
        user_id: int,
        start: datetime | None = None,
        end: datetime | None = None,
        end_inclusive: bool = False,
    ) -> tuple[float, int]:
        query = self.db.query(
            func.coalesce(func.sum(Expense.amount), 0),
            func.count(Expense.id),
        ).filter(Expense.user_id == user_id)

        if start is not None:
            query = query.filter(Expense.created_at >= start)
        if end is not None:
            query = query.filter(
                Expense.created_at <= end if end_inclusive else Expense.created_at < end
            )

        total, count = query.one()
        return float(total or 0), int(count)

    def add(self, expense: Expense) -> Expense:
        self.db.add(expense)
        return expense

    def delete(self, expense: Expense) -> None:
        self.db.delete(expense)
