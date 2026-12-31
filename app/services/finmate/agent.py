"""Facade orchestrating FinMate AI agent calls and confirmed deletions."""

from datetime import datetime
from functools import lru_cache
from typing import Any

from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy.orm import Session

from core.config import get_settings
from core.exceptions import BadRequestError, NotFoundError, ServiceUnavailableError
from services.expense_service import ExpenseService
from services.finmate.pending_store import PendingDeletionStore
from services.finmate.prompts import FINMATE_SYSTEM_PROMPT
from services.finmate.tools import FINMATE_TOOLS, FinMateContext

_memory = InMemorySaver()
_pending_store = PendingDeletionStore(
    ttl_minutes=get_settings().pending_delete_ttl_minutes
)


@lru_cache
def _get_agent():
    settings = get_settings()
    if not settings.groq_api_key:
        raise ServiceUnavailableError("GROQ_API_KEY is not configured")
    llm = ChatGroq(
        model=settings.groq_model,
        temperature=0,
        api_key=settings.groq_api_key,
    )
    return create_agent(
        model=llm,
        tools=FINMATE_TOOLS,
        system_prompt=FINMATE_SYSTEM_PROMPT,
        context_schema=FinMateContext,
        checkpointer=_memory,
    )


class FinMateService:
    def __init__(self, db: Session, store: PendingDeletionStore | None = None) -> None:
        self.db = db
        self.store = store or _pending_store
        self.settings = get_settings()

    def chat(self, user_id: int, message: str) -> dict[str, Any]:
        cleaned = message.strip()
        if not cleaned:
            raise BadRequestError("Message cannot be empty")

        now = datetime.now(self.settings.timezone)
        # Drop expired deletion before starting the turn
        self.store.get(user_id, now)

        prompt = f"Current date in Pakistan: {now:%Y-%m-%d}\nUser message: {cleaned}"
        agent = _get_agent()
        result = agent.invoke(
            {"messages": [{"role": "user", "content": prompt}]},
            config={"configurable": {"thread_id": f"user-{user_id}"}},
            context=FinMateContext(
                user_id=user_id, db=self.db, pending_store=self.store
            ),
        )

        pending = self.store.get(user_id, datetime.now(self.settings.timezone))
        return {
            "status": "success",
            "reply": result["messages"][-1].content,
            "pending_deletion": pending.to_dict() if pending else None,
        }

    def confirm_delete(self, user_id: int, confirmed: bool) -> dict[str, Any]:
        now = datetime.now(self.settings.timezone)
        pending, expired = self.store.pop(user_id, now)

        if expired:
            raise BadRequestError("Confirmation expired. Please request deletion again.")
        if not pending:
            raise NotFoundError("No pending deletion found.")
        if not confirmed:
            return {"status": "success", "message": "Deletion cancelled."}

        ExpenseService(self.db).delete_expense(user_id, pending.expense_id)
        return {
            "status": "success",
            "message": "Expense deleted successfully.",
            "expense_id": pending.expense_id,
        }
