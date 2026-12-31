"""Business logic for expense CRUD and period aggregations."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from core.config import get_settings
from core.exceptions import BadRequestError, NotFoundError
from models.category import Category
from models.expense import Expense
from repositories.category_repo import CategoryRepository
from repositories.expense_repo import ExpenseRepository
from schemas.expense import ExpenseRequestDto, ExpenseResponseDto


def month_bounds(reference: datetime) -> tuple[datetime, datetime]:
    """Return (current_month_start, previous_month_start) in the same timezone."""
    current_start = reference.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    previous_start = (current_start - timedelta(days=1)).replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )
    return current_start, previous_start


class ExpenseService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.expenses = ExpenseRepository(db)
        self.categories = CategoryRepository(db)

    def _require_category(self, category_id: int, user_id: int) -> Category:
        category = self.categories.get_by_id(category_id, user_id)
        if not category:
            raise NotFoundError("Category not found")
        return category

    def _require_expense(self, expense_id: int, user_id: int) -> Expense:
        expense = self.expenses.get_by_id(expense_id, user_id)
        if not expense:
            raise NotFoundError("Expense not found")
        return expense

    def list_expenses(self, user_id: int) -> list[dict]:
        return [
            ExpenseResponseDto.model_validate(item).model_dump()
            for item in self.expenses.list_by_user(user_id)
        ]

    def get_expense(self, user_id: int, expense_id: int) -> dict:
        expense = self._require_expense(expense_id, user_id)
        return ExpenseResponseDto.model_validate(expense).model_dump()

    def create_expense(
        self,
        user_id: int,
        dto: ExpenseRequestDto,
        created_at: datetime | None = None,
    ) -> dict:
        self._require_category(dto.category_id, user_id)
        expense = Expense(
            title=dto.title.strip(),
            description=dto.description.strip(),
            amount=dto.amount,
            user_id=user_id,
            category_id=dto.category_id,
            show=dto.show,
            created_at=created_at or datetime.now(timezone.utc),
        )
        self.expenses.add(expense)
        self.db.commit()
        self.db.refresh(expense)
        return ExpenseResponseDto.model_validate(expense).model_dump()

    def update_expense(
        self, user_id: int, expense_id: int, dto: ExpenseRequestDto
    ) -> dict:
        expense = self._require_expense(expense_id, user_id)
        self._require_category(dto.category_id, user_id)

        expense.title = dto.title.strip()
        expense.description = dto.description.strip()
        expense.amount = dto.amount
        expense.category_id = dto.category_id
        expense.show = dto.show
        expense.updated_at = datetime.now(timezone.utc)

        self.db.commit()
        self.db.refresh(expense)
        return ExpenseResponseDto.model_validate(expense).model_dump()

    def delete_expense(self, user_id: int, expense_id: int) -> int:
        expense = self._require_expense(expense_id, user_id)
        self.expenses.delete(expense)
        self.db.commit()
        return expense_id

    def summarize_period(self, user_id: int, period: str) -> tuple[float, int]:
        now = datetime.now(get_settings().timezone)
        current_start, previous_start = month_bounds(now)

        if period == "current_month":
            return self.expenses.aggregate_period(
                user_id, start=current_start, end=now, end_inclusive=True
            )
        if period == "previous_month":
            return self.expenses.aggregate_period(
                user_id, start=previous_start, end=current_start
            )
        if period == "all_time":
            return self.expenses.aggregate_period(user_id)
        raise BadRequestError(
            "Invalid period. Use current_month, previous_month or all_time."
        )
