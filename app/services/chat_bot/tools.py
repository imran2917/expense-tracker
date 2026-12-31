"""Read-only LangChain tools delegating to core services and repositories."""

from langchain.tools import ToolRuntime, tool

from core.exceptions import BadRequestError
from repositories.category_repo import CategoryRepository
from repositories.expense_repo import ExpenseRepository
from services.expense_service import ExpenseService

from .config import PAKISTAN_TIMEZONE
from .state import ExpenseAgentContext


@tool
def get_expense_summary(period: str, runtime: ToolRuntime[ExpenseAgentContext]) -> str:
    """Get total spending and transaction count (current_month, previous_month, all_time)."""
    try:
        total, count = ExpenseService(runtime.context.db).summarize_period(
            runtime.context.user_id, period
        )
    except BadRequestError as exc:
        return exc.detail
    return (
        f"Period: {period}\n"
        f"Total spending: Rs. {total:.2f}\n"
        f"Transactions: {count}"
    )


@tool
def list_expenses(runtime: ToolRuntime[ExpenseAgentContext]) -> str:
    """List the user's 10 most recent expenses with ID, title, amount, category and date."""
    expenses = ExpenseRepository(runtime.context.db).list_by_user(
        runtime.context.user_id, limit=10
    )
    if not expenses:
        return "No expenses found."
    return "\n".join(
        f"ID: {item.id}, Title: {item.title}, Amount: Rs. {item.amount}, "
        f"Category: {item.category.name}, Date: {item.created_at.astimezone(PAKISTAN_TIMEZONE):%Y-%m-%d}"
        for item in expenses
    )


@tool
def list_categories(runtime: ToolRuntime[ExpenseAgentContext]) -> str:
    """List the names of the user's expense categories."""
    categories = CategoryRepository(runtime.context.db).list_by_user(
        runtime.context.user_id
    )
    if not categories:
        return "No categories found."
    return "Available categories: " + ", ".join(c.name for c in categories)


db_tools = [get_expense_summary, list_expenses, list_categories]
