from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from core.db import get_db
from core.dependencies import get_current_user
from models.user import User

from app.services.chat_bot.graph import build_chat_graph
from app.services.chat_bot.state import ExpenseAgentContext

chat_router = APIRouter(
    prefix="/chat",
    tags=["AI Chat"]
)

# Graph ek baar banta hai (server start par)
chat_graph = build_chat_graph()


class ChatRequest(BaseModel):
    message: str


@chat_router.post("/")
def chat_with_agent(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    message = request.message.strip()

    if not message:
        raise HTTPException(400, "Message cannot be empty")

    try:
        result = chat_graph.invoke(
            {"question": message},
            context=ExpenseAgentContext(user_id=current_user.id, db=db),
        )
    except Exception as error:
        print("Chat graph error:", error)
        raise HTTPException(500, "Something went wrong. Please try again.")

    return {
        "status": "success",
        "reply": result["answer"],
        "pending_deletion": None,   
    }