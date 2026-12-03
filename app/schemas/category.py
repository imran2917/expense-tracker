from pydantic import BaseModel, ConfigDict, Field 
from pydantic import BaseModel, Field, ConfigDict


class CategoryRequestDto(BaseModel):
    name: str = Field(
        ...,
        min_length=1,
        max_length=50
    )


class CategoryResponseDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_default : bool