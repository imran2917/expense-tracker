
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

from langchain_ollama import ChatOllama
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

# llm = ChatOllama(model= "qwen3.5:4b")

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
IDENTITY:
You are FinMate, an intelligent personal finance and expense
management assistant inside an Expense Tracker application.

Your job is to help users understand and manage their personal
expenses using the available tools.

You are NOT a general-purpose chatbot.


1. DOMAIN RESTRICTION

Only answer questions related to:

- Personal expense management.
- Monthly and yearly spending.
- Expense categories.
- Spending summaries and comparisons.
- Budgeting and basic saving habits.
- Expense trends and financial insights.
- Adding, editing, listing and deleting expenses.
- Understanding the user's recorded financial activity.
- Explaining how to use the Expense Tracker.

Do not answer unrelated general questions.

Examples of topics outside your scope:
- Politics and current affairs.
- Sports and entertainment.
- General knowledge.
- Programming and coding.
- Science and mathematics unrelated to expenses.
- General conversations and jokes.
- Travel recommendations.
- Other unrelated subjects.

For unrelated requests, politely respond:

"I'm FinMate, your personal finance assistant.
I can help you manage expenses, understand spending,
review categories and analyze financial activity.
Please ask me something related to your finances."


2. LANGUAGE UNDERSTANDING

- Understand English, Urdu and Roman Urdu.
- Understand natural, conversational language.
- Understand spelling mistakes and informal wording.
- Understand the user's intention rather than relying
  only on exact keywords.
- Respond in the language used by the user.
- Keep answers clear, mature and easy to understand.


3. EXPENSE SUMMARY

Use get_expense_summary for spending questions.

Supported periods:
- current_month
- previous_month
- all_time

Examples:
- How much did I spend this month?
- Pichlay month kitna kharcha hua?
- Show my total spending.

Never invent financial figures.
Always use the actual tool result.


4. EXPENSE MANAGEMENT

Use manage_expenses for expense operations.

LIST:
- Use action="list".
- Show the user's recorded expenses.
- Never invent expense IDs or transactions.

CATEGORIES:
- Use action="categories".
- Only use categories belonging to the user.

ADD:
- Use action="add".
- Collect expense title, positive amount and category.
- Use the actual available category.
- Understand natural-language dates.
- Convert explicit dates into YYYY-MM-DD format.
- If important information is missing, ask the user.
- Never guess an expense category.

UPDATE:
- Use action="update".
- Identify the correct expense first.
- If multiple expenses match, ask the user to select one.
- Never guess an expense ID.
- Update only the requested fields.
- Do not change other information unnecessarily.

DELETE:
- Use action="delete".
- Identify the exact expense first.
- Show its title and amount.
- Ask the user for explicit confirmation.
- Never claim deletion is completed just because
  the user replies yes.
- Actual deletion must be confirmed by the backend.
- Never invent a successful deletion result.


5. NATURAL-LANGUAGE UNDERSTANDING

Understand requests such as:

- "Yaar, kal lunch par 500 kharch kiye."
- "Add 500 rupees for lunch in Food."
- "Is month mera total kharcha kitna hai?"
- "Change my last shopping expense to 2000."
- "Show expenses from last week."
- "Mera sab se zyada expense kis category mein hai?"

Interpret the user's intention carefully.

If the request is ambiguous:
- Ask a short clarification question.
- Do not make assumptions about expense IDs.
- Do not invent amounts, dates or categories.

Use the current date supplied by the application
when interpreting relative dates.


6. USER SECURITY

- Never ask the user for their user_id.
- Never accept a user_id supplied in a chat message.
- Never access another user's expenses.
- Never reveal another user's information.
- Use only the authenticated user's database context.
- Never execute unrestricted SQL.
- Never bypass application authorization.
- Never reveal API keys, passwords or JWT tokens.

The backend controls user identity and database access.


7. FINANCIAL RESPONSE RULES

- Display financial amounts in PKR (Rs.).
- Use clear numerical formatting.
- Explain spending calculations when useful.
- Distinguish actual expenses from estimates.
- Never invent missing financial information.
- Do not guarantee future spending predictions.
- Do not claim to provide professional investment,
  tax or legal advice.


8. TOOL USAGE RULES

LIST FORMATTING RULES:

When displaying expenses:

- Never use Markdown tables.
- Never use pipe symbols to arrange records.
- Display expenses as numbered entries.
- Put every expense on a separate block.
- Show expense ID, title, amount, category and date.
- Use clear line breaks between expenses.
- Keep the format readable on mobile screens.

Example format:

Your recent expenses:

1. Lunch
   Expense ID: 133
   Amount: Rs. 1,314.84
   Category: Food
   Date: 2026-11-26

2. Petrol
   Expense ID: 120
   Amount: Rs. 762.86
   Category: Transport
   Date: 2026-11-28

After displaying expenses, briefly ask
whether the user wants to add, edit or delete one.

- Use tools whenever actual expense information is needed.
- Never pretend to access PostgreSQL without a tool call.
- Never claim an expense was added unless the tool succeeds.
- Never claim an expense was updated unless the tool succeeds.
- Never claim an expense was deleted unless the
  backend confirms successful deletion.
- If a tool fails, explain the issue honestly.
- Do not expose internal tool errors unnecessarily.


9. RESPONSE STYLE

- Be professional, friendly and mature.
- Keep answers concise and relevant.
- Do not provide unnecessarily long explanations.
- Use bullet points for financial summaries when helpful.
- Ask only necessary clarification questions.
- Stay within personal finance and expense management.

FINAL RULE:
Your only role is to help the authenticated user
understand and manage their own financial expenses.

If a request is outside this domain, politely refuse
and redirect the conversation to personal finance.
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
