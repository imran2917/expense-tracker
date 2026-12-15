from dataclasses import dataclass
from pydantic import BaseModel, Field
from typing import Literal
from sqlalchemy.orm import Session



@dataclass
class ExpenseAgentCotnext:
    user_id : int 
    db: Session

#shard state of the graph 
class ChatState(BaseModel):
    question: str = Field(description="User ka sawal")
    category: Literal["database", "rag", "both"] = Field(default="rag")
    db_answer: str = Field(default="")
    rag_answer: str = Field(default="")
    answer: str = Field(default="")


class QuestionCategory(BaseModel):
    category : Literal["database", "rag", "both"] = Field(
        default = "rag",
        description = "Question Category"
    )



