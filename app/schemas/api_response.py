"""Standard API response envelope."""

from typing import Any, Optional

from pydantic import BaseModel


class ApiResponse(BaseModel):
    status: str = "Success"
    message: str
    data: Optional[dict[str, Any]] = None

    @classmethod
    def ok(cls, message: str, data: dict[str, Any] | None = None) -> "ApiResponse":
        return cls(status="Success", message=message, data=data)
