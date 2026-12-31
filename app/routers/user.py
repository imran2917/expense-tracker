"""User registration, profile, and password routes."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from core.db import get_db
from core.dependencies import get_current_user
from models.user import User
from schemas.api_response import ApiResponse
from schemas.user import (
    UserChangePasswordDto,
    UserCreateDto,
    UserLoginDto,
    UserResponseDto,
    UserUpdateDto,
)
from services.auth_service import AuthService

user_router = APIRouter(prefix="/user", tags=["user"])


@user_router.post(
    "/signup",
    response_model=ApiResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(user_request: UserCreateDto, db: Session = Depends(get_db)):
    user = AuthService(db).signup(user_request)
    return ApiResponse.ok("User Created Successfully", {"user": user.model_dump()})


@user_router.post("/login", response_model=ApiResponse, status_code=status.HTTP_200_OK)
def login_user(login_request: UserLoginDto, db: Session = Depends(get_db)):
    """Legacy login endpoint (prefer POST /auth/ for JWT authentication)."""
    user = AuthService(db).login_legacy(login_request)
    return ApiResponse.ok("Login Successful", {"user": user.model_dump()})


@user_router.get("/me", response_model=ApiResponse, status_code=status.HTTP_200_OK)
def get_my_profile(current_user: User = Depends(get_current_user)):
    user = UserResponseDto.model_validate(current_user)
    return ApiResponse.ok("Profile Retrieved Successfully", {"user": user.model_dump()})


@user_router.put("/me", response_model=ApiResponse, status_code=status.HTTP_200_OK)
def update_my_profile(
    user_request: UserUpdateDto,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = AuthService(db).update_profile(current_user, user_request)
    return ApiResponse.ok("Profile Updated Successfully", {"user": user.model_dump()})


@user_router.put(
    "/change-password", response_model=ApiResponse, status_code=status.HTTP_200_OK
)
def change_password(
    password_request: UserChangePasswordDto,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    AuthService(db).change_password(current_user, password_request)
    return ApiResponse.ok("Password Updated Successfully", {})
