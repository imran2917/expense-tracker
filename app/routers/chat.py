"""FinMate AI chat routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from core.db import get_db
from core.dependencies import get_current_user
from models.user import User
from services.finmate import FinMateService

chat_router = APIRouter(prefix="/chat", tags=["AI Chat"])


class ChatRequest(BaseModel):
    message: str


class DeleteConfirmationRequest(BaseModel):
    confirmed: bool


@chat_router.post("/")
def chat_with_agent(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return FinMateService(db).chat(current_user.id, request.message)


@chat_router.post("/confirm-delete")
def confirm_expense_deletion(
    request: DeleteConfirmationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return FinMateService(db).confirm_delete(current_user.id, request.confirmed)
