"""Category CRUD routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.db import get_db
from core.dependencies import get_current_user
from models.user import User
from schemas.api_response import ApiResponse
from schemas.category import CategoryRequestDto
from services.category_service import CategoryService

category_router = APIRouter(prefix="/categories", tags=["Categories"])


@category_router.post("/", response_model=ApiResponse)
def create_category(
    dto: CategoryRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    category = CategoryService(db).create_category(current_user.id, dto)
    return ApiResponse.ok("Category created successfully", {"category": category})


@category_router.get("/", response_model=ApiResponse)
def get_all_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    categories = CategoryService(db).list_categories(current_user.id)
    return ApiResponse.ok("Categories retrieved successfully", {"categories": categories})


@category_router.put("/{category_id}", response_model=ApiResponse)
def update_category(
    category_id: int,
    dto: CategoryRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    category = CategoryService(db).update_category(current_user.id, category_id, dto)
    return ApiResponse.ok("Category updated successfully", {"category": category})


@category_router.delete("/{category_id}", response_model=ApiResponse)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deleted_id = CategoryService(db).delete_category(current_user.id, category_id)
    return ApiResponse.ok("Category deleted successfully", {"id": deleted_id})
