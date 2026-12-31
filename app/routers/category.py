
from models.expense import Expense
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from core.db import get_db
from core.dependencies import get_current_user

from models.category import Category
from models.user import User

from schemas.category import CategoryRequestDto, CategoryResponseDto
from schemas.api_response import ApiResponse


category_router = APIRouter(
    prefix="/categories",
    tags=["Categories"]
)


@category_router.post("/", response_model=ApiResponse)
def create_category(
    category_request_dto: CategoryRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    name = category_request_dto.name.strip()
    if not name:
        raise HTTPException(
            status_code=400,
            detail="Category name cannot be empty"
        )

    existing_category = db.query(Category).filter(
        func.lower(Category.name) == name.lower(),
        Category.user_id == current_user.id
    ).first()

    if existing_category:
        raise HTTPException(
            status_code=409,
            detail="Category already exists"
        )

    new_category = Category(
        name=name,
        user_id=current_user.id
    )

    db.add(new_category)
    db.commit()
    db.refresh(new_category)

    category_response = CategoryResponseDto.model_validate(
        new_category
    )

    return ApiResponse(
        status="Success",
        message="Category created successfully",
        data={
            "category": category_response.model_dump()
        }
    )


@category_router.get("/", response_model=ApiResponse)
def get_all_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    categories = db.query(Category).filter(
        Category.user_id == current_user.id
    ).all()

    category_list = []

    for category in categories:
        category_response = CategoryResponseDto.model_validate(
            category
        ).model_dump()

        category_list.append(category_response)

    return ApiResponse(
        status="Success",
        message="Categories retrieved successfully",
        data={
            "categories": category_list
        }
    )


@category_router.put("/{category_id}", response_model=ApiResponse)
def update_category(
    category_id: int,
    category_request_dto: CategoryRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    category = db.query(Category).filter(
        Category.id == category_id,
        Category.user_id == current_user.id
    ).first()

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )
    if category.is_default:
        raise HTTPException(
            status_code = 403, 
            detail="Default Categories are not Allowed to Edit"
        )

    name = category_request_dto.name.strip()
    if not name:
        raise HTTPException(
            status_code=400,
            detail="Category name cannot be empty"
        )

    existing_category = db.query(Category).filter(
        func.lower(Category.name) == name.lower(),
        Category.user_id == current_user.id,
        Category.id != category_id
    ).first()

    if existing_category:
        raise HTTPException(
            status_code=409,
            detail="Category name already exists"
        )

    category.name = name

    db.commit()
    db.refresh(category)

    category_response = CategoryResponseDto.model_validate(category)

    return ApiResponse(
        status="Success",
        message="Category updated successfully",
        data={
            "category": category_response.model_dump()
        }
    )


@category_router.delete("/{category_id}", response_model=ApiResponse)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    category = db.query(Category).filter(
        Category.id == category_id,
        Category.user_id == current_user.id
    ).first()

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    if category.is_default:
        raise HTTPException(
            status_code=403,
            detail="Default categories cannot be deleted"
        )

    existing_expenses = db.query(Expense).filter(
        Expense.category_id == category_id,
        Expense.user_id == current_user.id
    ).first()

    if existing_expenses:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete category because expenses are assigned to it"
        )

    db.delete(category)
    db.commit()

    return ApiResponse(
        status="Success",
        message="Category deleted successfully",
        data={"id": category_id}
    )