from pydantic import BaseModel, Field
from schemas.user import UserResponseDto


class LoginRequest(BaseModel):
    email: str = Field(..., description="Enter the email")
    password: str = Field(..., description="Enter the password")


class LoginResponse(BaseModel):
    access_token: str
    user: UserResponseDto
