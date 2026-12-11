
# --------------------------------------------------
# 1. Imports and Groq configuration
# --------------------------------------------------

import os

from pathlib import Path
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from sqlalchemy import func
from sqlalchemy.orm import Session

from langchain_groq import ChatGroq
from langchain.tools import tool, ToolRuntime
from langchain.agents import create_agent

from langgraph.checkpoint.memory import InMemorySaver

from core.db import get_db
from core.dependencies import get_current_user

from models.user import User
from models.expense import Expense
from models.category import Category


# Load environment variables

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY not found!")


# Create Groq model

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    api_key=GROQ_API_KEY
)

PAKISTAN_TIMEZONE = ZoneInfo("Asia/Karachi")


# --------------------------------------------------
# 2. User context and pending deletions
# --------------------------------------------------

@dataclass
class ExpenseAgentContext:
    user_id: int
    db: Session


# Temporary pending deletion storage

pending_deletions = {}


# Convert expense date to UTC

def get_expense_date(expense_date: str):

    if not expense_date:
        return datetime.now(timezone.utc)

    try:
        selected_date = datetime.strptime(
            expense_date, "%Y-%m-%d"
        )

        if selected_date.date() > datetime.now(PAKISTAN_TIMEZONE).date():
            return None

        return selected_date.replace(
            tzinfo=PAKISTAN_TIMEZONE
        ).astimezone(timezone.utc)

    except ValueError:
        return None


# --------------------------------------------------
# 3. Expense summary tool
# --------------------------------------------------

@tool
def get_expense_summary(
    period: str,
    runtime: ToolRuntime[ExpenseAgentContext]
) -> str:
    """Get current month, previous month or all-time spending summary."""

    db = runtime.context.db
    user_id = runtime.context.user_id

    now = datetime.now(PAKISTAN_TIMEZONE)

    month_start = now.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    query = db.query(
        func.coalesce(func.sum(Expense.amount), 0),
        func.count(Expense.id)
    ).filter(
        Expense.user_id == user_id
    )

    if period == "current_month":

        query = query.filter(
            Expense.created_at >= month_start,
            Expense.created_at <= now
        )

    elif period == "previous_month":

        previous_start = (
            month_start - timedelta(days=1)
        ).replace(day=1)

        query = query.filter(
            Expense.created_at >= previous_start,
            Expense.created_at < month_start
        )

    elif period != "all_time":

        return "Invalid period. Use current_month, previous_month or all_time."

    result = query.first()

    return (
        f"Period: {period}\n"
        f"Total spending: Rs. {float(result[0]):.2f}\n"
        f"Transactions: {result[1]}"
    )


# --------------------------------------------------
# 4. Expense management tool
# --------------------------------------------------

@tool
def manage_expenses(
    action: str,
    runtime: ToolRuntime[ExpenseAgentContext],
    expense_id: int = 0,
    title: str = "",
    amount: float = 0,
    category_name: str = "",
    description: str = "",
    expense_date: str = ""
) -> str:
    """
    List, add, update or prepare deletion of user expenses.
    Also retrieve the user's categories.
    """

    db = runtime.context.db
    user_id = runtime.context.user_id

    if action not in [
        "list", "categories", "add", "update", "delete"
    ]:
        return "Invalid expense action."

    # List expenses

    if action == "list":

        expenses = db.query(Expense).filter(
            Expense.user_id == user_id
        ).order_by(
            Expense.created_at.desc()
        ).limit(10).all()

        if not expenses:
            return "No expenses found."

        result = []

        for item in expenses:

            category = item.category.name

            date = item.created_at.astimezone(
                PAKISTAN_TIMEZONE
            ).strftime("%Y-%m-%d")

            result.append(
                f"ID: {item.id}, "
                f"Title: {item.title}, "
                f"Amount: Rs. {item.amount}, "
                f"Category: {category}, "
                f"Date: {date}"
            )

        return "\n".join(result)


    # List categories

    if action == "categories":

        categories = db.query(Category).filter(
            Category.user_id == user_id
        ).all()

        if not categories:
            return "No categories found."

        return "Available categories: " + ", ".join(
            category.name for category in categories
        )


    # Find expense for update or deletion

    expense = None

    if action in ["update", "delete"]:

        if expense_id <= 0:
            return "Please identify the expense first."

        expense = db.query(Expense).filter(
            Expense.id == expense_id,
            Expense.user_id == user_id
        ).first()

        if not expense:
            return "Expense not found."


    # Prepare deletion request

    if action == "delete":

        pending_deletions[user_id] = {
            "expense_id": expense.id,
            "title": expense.title,
            "amount": float(expense.amount),
            "requested_at": datetime.now(PAKISTAN_TIMEZONE)
        }

        return (
            f"Expense: {expense.title}\n"
            f"Amount: Rs. {expense.amount}\n"
            "Deletion requires user confirmation."
        )


    # Check category ownership

    category = None

    if category_name:

        category = db.query(Category).filter(
            Category.user_id == user_id,
            func.lower(Category.name) == category_name.strip().lower()
        ).first()

        if not category:
            return "Category not found. Please check the user's categories."


    # Add expense

    if action == "add":

        if not title.strip() or amount <= 0 or not category:
            return "Please provide a title, positive amount and valid category."

        created_at = get_expense_date(expense_date)

        if not created_at:
            return "Invalid expense date. Use YYYY-MM-DD and do not use a future date."

        new_expense = Expense(
            title=title.strip(),
            description=description or "",
            amount=amount,
            user_id=user_id,
            category_id=category.id,
            created_at=created_at,
            show=True
        )

        db.add(new_expense)
        db.commit()
        db.refresh(new_expense)

        return (
            f"Expense added successfully.\n"
            f"ID: {new_expense.id}\n"
            f"Title: {new_expense.title}\n"
            f"Amount: Rs. {new_expense.amount}"
        )


    # Update expense

    if action == "update":

        if not any([
            title,
            amount > 0,
            description,
            category_name,
            expense_date
        ]):
            return "Please tell me what you want to update."

        if title:
            expense.title = title.strip()

        if amount > 0:
            expense.amount = amount

        if description:
            expense.description = description

        if category:
            expense.category_id = category.id

        if expense_date:

            updated_date = get_expense_date(expense_date)

            if not updated_date:
                return "Invalid expense date. Use YYYY-MM-DD."

            expense.created_at = updated_date

        expense.updated_at = datetime.now(timezone.utc)

        db.commit()

        return (
            f"Expense updated successfully.\n"
            f"ID: {expense.id}\n"
            f"Title: {expense.title}\n"
            f"Amount: Rs. {expense.amount}"
        )


# --------------------------------------------------
# 5. Create FinMate agent
# --------------------------------------------------

tools = [
    get_expense_summary,
    manage_expenses
]

memory = InMemorySaver()

system_prompt = """
You are FinMate, a personal finance assistant.

LANGUAGE:
- Understand English, Urdu and Roman Urdu.
- Understand the meaning and intention of natural messages.
- Respond in the language used by the user.
- Be mature, helpful and concise.

EXPENSE RULES:
- Use get_expense_summary for spending summaries.
- Use manage_expenses with action=list to retrieve expenses.
- Use manage_expenses with action=categories to retrieve categories.
- Use manage_expenses with action=add to create expenses.
- Use manage_expenses with action=update to edit expenses.
- Use manage_expenses with action=delete to prepare deletion.

CREATE:
- Collect title, positive amount and valid category.
- If category is unknown, retrieve available categories.
- Use an ISO date (YYYY-MM-DD) for an explicit expense date.
- If necessary information is missing, ask the user.

UPDATE:
- Identify the correct expense before updating it.
- If multiple expenses match, ask the user to select one.
- Never modify another user's expense.

DELETE:
- First identify the expense.
- The delete tool only prepares a pending deletion.
- Show its title and amount and ask for confirmation.
- Never claim that deletion is complete.
- Actual deletion happens only through backend confirmation.

SECURITY:
- Never ask the user for their user_id.
- Never invent database records.
- Use tools for database operations.
- Never claim success without a successful tool result.
- Never reveal another user's information.

FINANCIAL RESPONSES:
- Display amounts in PKR.
- Explain calculations when useful.
- Keep responses clear and natural.
"""

agent = create_agent(
    model=llm,
    tools=tools,
    system_prompt=system_prompt,
    context_schema=ExpenseAgentContext,
    checkpointer=memory
)


# --------------------------------------------------
# 6. Chat API and deletion confirmation
# --------------------------------------------------

chat_router = APIRouter(
    prefix="/chat",
    tags=["AI Chat"]
)


class ChatRequest(BaseModel):
    message: str


class DeleteConfirmationRequest(BaseModel):
    confirmed: bool


# Chat endpoint

@chat_router.post("/")
def chat_with_agent(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if not request.message.strip():
        raise HTTPException(400, "Message cannot be empty")

    user_id = current_user.id

    # Expire old deletion requests

    pending = pending_deletions.get(user_id)

    if pending:

        age = (
            datetime.now(PAKISTAN_TIMEZONE)
            - pending["requested_at"]
        )

        if age > timedelta(minutes=5):
            pending_deletions.pop(user_id, None)

    # Give the model today's date for date understanding

    today = datetime.now(PAKISTAN_TIMEZONE).strftime("%Y-%m-%d")

    user_message = (
        f"Current date in Pakistan: {today}\n"
        f"User message: {request.message}"
    )

    result = agent.invoke(
        {
            "messages": [
                {"role": "user", "content": user_message}
            ]
        },
        config={
            "configurable": {
                "thread_id": f"user-{user_id}"
            }
        },
        context=ExpenseAgentContext(
            user_id=user_id,
            db=db
        )
    )

    reply = result["messages"][-1].content

    # Provide pending deletion details to frontend

    pending = pending_deletions.get(user_id)

    pending_info = None

    if pending:
        pending_info = {
            "expense_id": pending["expense_id"],
            "title": pending["title"],
            "amount": pending["amount"]
        }

    return {
        "status": "success",
        "reply": reply,
        "pending_deletion": pending_info
    }


# Confirm or cancel deletion

@chat_router.post("/confirm-delete")
def confirm_expense_deletion(
    request: DeleteConfirmationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    user_id = current_user.id

    pending = pending_deletions.get(user_id)

    if not pending:
        raise HTTPException(
            status_code=404,
            detail="No pending deletion found."
        )

    # Check confirmation expiry

    age = (
        datetime.now(PAKISTAN_TIMEZONE)
        - pending["requested_at"]
    )

    if age > timedelta(minutes=5):

        pending_deletions.pop(user_id, None)

        raise HTTPException(
            status_code=400,
            detail="Confirmation expired. Please request deletion again."
        )


    # Cancel deletion

    if not request.confirmed:

        pending_deletions.pop(user_id, None)

        return {
            "status": "success",
            "message": "Deletion cancelled."
        }


    # Verify expense ownership again

    expense = db.query(Expense).filter(
        Expense.id == pending["expense_id"],
        Expense.user_id == user_id
    ).first()

    if not expense:

        pending_deletions.pop(user_id, None)

        raise HTTPException(
            status_code=404,
            detail="Expense not found."
        )


    # Perform confirmed deletion

    db.delete(expense)
    db.commit()

    pending_deletions.pop(user_id, None)

    return {
        "status": "success",
        "message": "Expense deleted successfully.",
        "expense_id": pending["expense_id"]
    }


print("FinMate AI Agent created successfully!")
