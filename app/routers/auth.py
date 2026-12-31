"""Authentication routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.db import get_db
from schemas.auth import LoginRequest, LoginResponse
from services.auth_service import AuthService

auth_router = APIRouter(prefix="/auth", tags=["Authentication"])


@auth_router.post("/", response_model=LoginResponse)
def login_user(login_request: LoginRequest, db: Session = Depends(get_db)):
    return AuthService(db).login_with_token(login_request)
