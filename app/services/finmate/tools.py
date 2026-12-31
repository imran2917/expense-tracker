"""LangChain tools used by the FinMate agent, delegating to app services/repos."""

from dataclasses import dataclass
from datetime import datetime, timezone

from langchain.tools import ToolRuntime, tool
from sqlalchemy.orm import Session

from core.config import get_settings
from core.exceptions import BadRequestError
from models.expense import Expense
from repositories.category_repo import CategoryRepository
from repositories.expense_repo import ExpenseRepository
from services.expense_service import ExpenseService
from services.finmate.pending_store import PendingDeletion, PendingDeletionStore


@dataclass
class FinMateContext:
    user_id: int
    db: Session
    pending_store: PendingDeletionStore


def parse_expense_date(raw_date: str) -> datetime | None:
    """Parse YYYY-MM-DD in app timezone (rejecting future dates) and convert to UTC."""
    if not raw_date:
        return datetime.now(timezone.utc)
    tz = get_settings().timezone
    try:
        parsed = datetime.strptime(raw_date, "%Y-%m-%d")
    except ValueError:
        return None
    if parsed.date() > datetime.now(tz).date():
        return None
    return parsed.replace(tzinfo=tz).astimezone(timezone.utc)


def _format_expense_list(expenses: list[Expense]) -> str:
    if not expenses:
        return "No expenses found."
    tz = get_settings().timezone
    return "\n".join(
        f"ID: {item.id}, Title: {item.title}, Amount: Rs. {item.amount}, "
        f"Category: {item.category.name}, Date: {item.created_at.astimezone(tz):%Y-%m-%d}"
        for item in expenses
    )


@tool
def get_expense_summary(period: str, runtime: ToolRuntime[FinMateContext]) -> str:
    """Get spending total and transaction count for current_month, previous_month, or all_time."""
    service = ExpenseService(runtime.context.db)
    try:
        total, count = service.summarize_period(runtime.context.user_id, period)
    except BadRequestError as exc:
        return exc.detail
    return (
        f"Period: {period}\n"
        f"Total spending: Rs. {total:.2f}\n"
        f"Transactions: {count}"
    )


@tool
def manage_expenses(
    action: str,
    runtime: ToolRuntime[FinMateContext],
    expense_id: int = 0,
    title: str = "",
    amount: float = 0,
    category_name: str = "",
    description: str = "",
    expense_date: str = "",
) -> str:
    """List, add, update, or stage deletion of expenses; also list categories."""
    ctx = runtime.context
    expense_repo = ExpenseRepository(ctx.db)
    category_repo = CategoryRepository(ctx.db)

    if action == "list":
        return _format_expense_list(expense_repo.list_by_user(ctx.user_id, limit=10))

    if action == "categories":
        categories = category_repo.list_by_user(ctx.user_id)
        if not categories:
            return "No categories found."
        return "Available categories: " + ", ".join(c.name for c in categories)

    if action not in {"add", "update", "delete"}:
        return "Invalid expense action."

    category = None
    if category_name:
        category = category_repo.get_by_name(category_name, ctx.user_id)
        if not category:
            return "Category not found. Please check the user's categories."

    if action == "add":
        if not title.strip() or amount <= 0 or not category:
            return "Please provide a title, positive amount and valid category."
        created_at = parse_expense_date(expense_date)
        if not created_at:
            return "Invalid expense date. Use YYYY-MM-DD and do not use a future date."
        expense = Expense(
            title=title.strip(),
            description=description.strip(),
            amount=amount,
            user_id=ctx.user_id,
            category_id=category.id,
            created_at=created_at,
            show=True,
        )
        expense_repo.add(expense)
        ctx.db.commit()
        ctx.db.refresh(expense)
        return (
            f"Expense added successfully.\n"
            f"ID: {expense.id}\nTitle: {expense.title}\nAmount: Rs. {expense.amount}"
        )

    if expense_id <= 0:
        return "Please identify the expense first."
    expense = expense_repo.get_by_id(expense_id, ctx.user_id)
    if not expense:
        return "Expense not found."

    if action == "delete":
        ctx.pending_store.set(
            ctx.user_id,
            PendingDeletion(
                expense_id=expense.id,
                title=expense.title,
                amount=float(expense.amount),
                requested_at=datetime.now(get_settings().timezone),
            ),
        )
        return (
            f"Expense: {expense.title}\n"
            f"Amount: Rs. {expense.amount}\n"
            "Deletion requires user confirmation."
        )

    # action == "update"
    if not any([title.strip(), amount > 0, description.strip(), category, expense_date]):
        return "Please tell me what you want to update."
    if title.strip():
        expense.title = title.strip()
    if amount > 0:
        expense.amount = amount
    if description.strip():
        expense.description = description.strip()
    if category:
        expense.category_id = category.id
    if expense_date:
        updated_date = parse_expense_date(expense_date)
        if not updated_date:
            return "Invalid expense date. Use YYYY-MM-DD and do not use a future date."
        expense.created_at = updated_date

    expense.updated_at = datetime.now(timezone.utc)
    ctx.db.commit()
    return (
        f"Expense updated successfully.\n"
        f"ID: {expense.id}\nTitle: {expense.title}\nAmount: Rs. {expense.amount}"
    )


FINMATE_TOOLS = [get_expense_summary, manage_expenses]
