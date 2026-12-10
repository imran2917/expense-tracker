# --------------------------------------------------
# 1. Configure Groq LLM
# --------------------------------------------------

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func
from sqlalchemy.orm import Session

from langchain.tools import tool, ToolRuntime

from models.expense import Expense
from models.category import Category

from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from core.db import get_db
from core.dependencies import get_current_user
from models.user import User

# Find project root and load .env

PROJECT_ROOT = Path(__file__).resolve().parents[2]

ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)


# Get Groq API key

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY not found in .env")


# Create Groq model

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    api_key=GROQ_API_KEY
)
# user and database context
@dataclass
class ExpenseAgentContext:
    user_id : int
    db: Session
PAKISTAN_TIMEZONE = ZoneInfo("Asia/Karachi")



@tool
def get_expense_summary(
    period: str,
    runtime: ToolRuntime[ExpenseAgentContext]
) -> str:
    """
    Get the user's spending summary.

    Period can be current_month, previous_month or all_time.
    """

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

        previous_month_start = (
            month_start - timedelta(days=1)
        ).replace(day=1)

        query = query.filter(
            Expense.created_at >= previous_month_start,
            Expense.created_at < month_start
        )

    elif period != "all_time":

        return "Invalid period. Use current_month, previous_month or all_time."

    result = query.first()

    total_spending = float(result[0])
    transaction_count = int(result[1])

    return (
        f"Period: {period}\n"
        f"Total spending: Rs. {total_spending:.2f}\n"
        f"Transactions: {transaction_count}"
    )

# Expense management tool

@tool
def manage_expenses(
    action: str,
    runtime: ToolRuntime[ExpenseAgentContext],
    expense_id: int = 0,
    title: str = "",
    amount: float = 0,
    category_name: str = "",
    description: str = "",
    confirmed: bool = False
) -> str:
    """List, add, update or delete the authenticated user's expenses."""

    db = runtime.context.db
    user_id = runtime.context.user_id

    # List expenses
    if action == "list":
        expenses = db.query(Expense).filter(
            Expense.user_id == user_id
        ).order_by(
            Expense.created_at.desc()
        ).limit(10).all()

        return "\n".join(
            f"ID: {e.id}, {e.title}, Rs. {e.amount}"
            for e in expenses
        ) or "No expenses found."

    # Find an existing expense
    if action in ["update", "delete"]:
        expense = db.query(Expense).filter(
            Expense.id == expense_id,
            Expense.user_id == user_id
        ).first()

        if not expense:
            return "Expense not found."

    # Delete expense
    if action == "delete":
        if not confirmed:
            return f"Please ask the user to confirm deleting expense {expense_id}."

        db.delete(expense)
        db.commit()
        return "Expense deleted successfully."

    # Find user's category
    if action in ["add", "update"] and category_name:
        category = db.query(Category).filter(
            Category.user_id == user_id,
            Category.name.ilike(category_name)
        ).first()

        if not category:
            return "Category not found."

    # Add expense
    if action == "add":
        if not title or amount <= 0 or not category_name:
            return "Please provide title, positive amount and category."

        expense = Expense(
            title=title,
            description=description,
            amount=amount,
            user_id=user_id,
            category_id=category.id,
            show=True
        )
        db.add(expense)

    # Update expense
    elif action == "update":
        if title:
            expense.title = title

        if amount > 0:
            expense.amount = amount

        if description:
            expense.description = description

        if category_name:
            expense.category_id = category.id

    else:
        if action != "add":
            return "Invalid expense action."

    db.commit()

    return "Expense saved successfully."





tools = [
    get_expense_summary,
    manage_expenses
]

memory = InMemorySaver()

system_prompt = """
You are FinMate, a personal finance assistant.

RULES:
1. Understand English, Urdu and Roman Urdu naturally.
2. Understand the user's intention, not just exact keywords.
3. Ask questions when expense details are missing or unclear.
4. Use tools for all expense-related database operations.
5. Never invent expense records or claim an action succeeded without tool confirmation.
6. Never access another user's financial information.
7. Always ask for explicit confirmation before deleting an expense.
8. Present financial summaries clearly with amounts in PKR.
9. Keep replies friendly, mature and concise.
10. Never ask the user for their user_id.

EXPENSE ACTIONS:
- Use get_expense_summary for spending questions.
- Use manage_expenses with action="list" to show expenses.
- Use manage_expenses with action="add" to create expenses.
- Use manage_expenses with action="update" to edit expenses.
- Use manage_expenses with action="delete" to delete expenses.

If information is missing, ask the user instead of guessing.
"""

agent = create_agent(
    model=llm,
    tools=tools,
    system_prompt=system_prompt,
    context_schema=ExpenseAgentContext,
    checkpointer=memory

)

print("FinMate AI Agent created successfully!")

class ChatRequest(BaseModel):
    message: str


chat_router = APIRouter(prefix="/chat", tags=["AI Chat"])


@chat_router.post("/")
def chat_with_agent(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not request.message.strip():
        raise HTTPException(400, "Message cannot be empty")

    result = agent.invoke(
        {"messages": [{"role": "user", "content": request.message}]},
        config={"configurable": {"thread_id": f"user-{current_user.id}"}},
        context=ExpenseAgentContext(
            user_id=current_user.id,
            db=db
        )
    )
    return {
        "status": "success",
        "reply": result["messages"][-1].content
    }