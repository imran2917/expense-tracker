
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class ExpenseRequestDto(BaseModel):
    title: str = Field(
        ...,
        description="Enter the title of the expense",
        min_length=1,
        max_length=50
    )
    
    amount: float = Field(
        ...,
        description="Enter the expense amount",
        gt=0
    )

    description: str = Field(
        ...,
        description="Enter the expense description",
        min_length=1,
        max_length=500
    )
    category_id: int = Field(
    ...,
    description="Select a category for this expense",
    gt=0
)

    show: bool = True


class ExpenseResponseDto(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    amount: float
    category_id: int
    description: str
    show: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None
