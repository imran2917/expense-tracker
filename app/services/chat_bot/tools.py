from datetime import datetime, timedelta

from langchain.tools import tool, ToolRuntime
from sqlalchemy import func

from models.expense import Expense
from models.category import Category

from .config import PAKISTAN_TIMEZONE
from .state import ExpenseAgentContext



@tool
def get_expense_summary(
    period: str,
    runtime: ToolRuntime[ExpenseAgentContext]
) -> str:
    """Get total spending and number of transactions.
    period must be one of: current_month, previous_month, all_time."""

    db = runtime.context.db
    user_id = runtime.context.user_id

    now = datetime.now(PAKISTAN_TIMEZONE)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    query = db.query(
        func.coalesce(func.sum(Expense.amount), 0),
        func.count(Expense.id)
    ).filter(Expense.user_id == user_id)

    if period == "current_month":
        query = query.filter(
            Expense.created_at >= month_start,
            Expense.created_at <= now
        )
    elif period == "previous_month":
        previous_start = (month_start - timedelta(days=1)).replace(day=1)
        query = query.filter(
            Expense.created_at >= previous_start,
            Expense.created_at < month_start
        )
    elif period != "all_time":
        return "Invalid period. Use current_month, previous_month or all_time."

    total, count = query.first()

    return (
        f"Period: {period}\n"
        f"Total spending: Rs. {float(total):.2f}\n"
        f"Transactions: {count}"
    )

@tool
def list_expenses(runtime: ToolRuntime[ExpenseAgentContext]) -> str:
    """List the user's 10 most recent expenses with ID, title, amount, category and date."""

    db = runtime.context.db
    user_id = runtime.context.user_id

    expenses = db.query(Expense).filter(
        Expense.user_id == user_id
    ).order_by(
        Expense.created_at.desc()
    ).limit(10).all()

    if not expenses:
        return "No expenses found."

    lines = []
    for item in expenses:
        date = item.created_at.astimezone(PAKISTAN_TIMEZONE).strftime("%Y-%m-%d")
        lines.append(
            f"ID: {item.id}, Title: {item.title}, Amount: Rs. {item.amount}, "
            f"Category: {item.category.name}, Date: {date}"
        )

    return "\n".join(lines)


@tool
def list_categories(runtime: ToolRuntime[ExpenseAgentContext]) -> str:
    """List the names of the user's expense categories."""

    db = runtime.context.db
    user_id = runtime.context.user_id

    categories = db.query(Category).filter(Category.user_id == user_id).all()

    if not categories:
        return "No categories found."

    return "Available categories: " + ", ".join(c.name for c in categories)


db_tools = [get_expense_summary, list_expenses, list_categories]