
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from core.db import get_db
from core.dependencies import get_current_user

from models.expense import Expense
from models.user import User
from models.category import Category

from schemas.expense import ExpenseRequestDto, ExpenseResponseDto
from schemas.api_response import ApiResponse

from pathlib import Path
from zoneinfo import ZoneInfo
from calendar import monthrange

import joblib
import pandas as pd

from sqlalchemy import func

# --------------------------------------------------
# LOAD CURRENT MONTH PREDICTION MODEL
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    PROJECT_ROOT / "ml" / "models" / "current_month_model.pkl"
)

PAKISTAN_TIMEZONE = ZoneInfo("Asia/Karachi")

current_month_model = joblib.load(MODEL_PATH)

print("Current month prediction model loaded!")

expense_router = APIRouter(
    prefix="/expenses",
    tags=["Expenses"]
)


# CREATE EXPENSE
@expense_router.post("/", response_model=ApiResponse)
def create_expense(
    expense_request_dto: ExpenseRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Verify that the category belongs to the logged-in user
    category = db.query(Category).filter(
        Category.id == expense_request_dto.category_id,
        Category.user_id == current_user.id
    ).first()

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    new_expense = Expense(
        title=expense_request_dto.title,
        description=expense_request_dto.description,
        amount=expense_request_dto.amount,
        user_id=current_user.id,
        category_id=expense_request_dto.category_id,
        show=expense_request_dto.show
    )

    db.add(new_expense)
    db.commit()
    db.refresh(new_expense)

    expense_response = ExpenseResponseDto.model_validate(new_expense)

    return ApiResponse(
        status="Success",
        message="Expense Created Successfully",
        data={
            "expense": expense_response.model_dump()
        }
    )


# GET ALL EXPENSES
@expense_router.get("/", response_model=ApiResponse)
def get_all_expenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_expenses = db.query(Expense).filter(
        Expense.user_id == current_user.id
    ).all()

    expense_list = []

    for exp in db_expenses:
        validated_items = ExpenseResponseDto.model_validate(exp).model_dump()
        expense_list.append(validated_items)

    return ApiResponse(
        status="Success",
        message="Expenses retrieved successfully",
        data={
            "expenses": expense_list
        }
    )

# --------------------------------------------------
# CURRENT MONTH PREDICTION
# --------------------------------------------------

@expense_router.get("/predictions/current-month", response_model=ApiResponse)
def predict_current_month_spending(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Get current date in Pakistan timezone

    now = datetime.now(PAKISTAN_TIMEZONE)

    month_start = now.replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    previous_month_start = (
        month_start - timedelta(days=1)
    ).replace(
        day=1,
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )


    # Get current month spending and transaction count

    current_month_data = db.query(
        func.coalesce(func.sum(Expense.amount), 0),
        func.count(Expense.id)
    ).filter(
        Expense.user_id == current_user.id,
        Expense.created_at >= month_start,
        Expense.created_at <= now
    ).first()


    # Get previous month spending and transaction count

    previous_month_data = db.query(
        func.coalesce(func.sum(Expense.amount), 0),
        func.count(Expense.id)
    ).filter(
        Expense.user_id == current_user.id,
        Expense.created_at >= previous_month_start,
        Expense.created_at < month_start
    ).first()


    # Check previous month history

    if previous_month_data[1] == 0:
        raise HTTPException(
            status_code=400,
            detail="Previous month expense history is required"
        )


    current_spending = float(current_month_data[0] or 0)

    transaction_count = int(current_month_data[1])

    previous_month_spending = float(previous_month_data[0] or 0)


    # Calculate remaining days

    days_in_month = monthrange(
        now.year,
        now.month
    )[1]

    days_remaining = days_in_month - now.day

    average_daily_spending = current_spending / now.day


    # Prepare model input

    input_data = pd.DataFrame([{
        "current_spending": current_spending,
        "day_of_month": now.day,
        "days_remaining": days_remaining,
        "transaction_count": transaction_count,
        "average_daily_spending": average_daily_spending,
        "previous_month_spending": previous_month_spending
    }])


    # Generate prediction

    prediction = current_month_model.predict(input_data)[0]

    prediction = max(0, float(prediction))


    # Return prediction

    return ApiResponse(
        status="Success",
        message="Current month prediction generated successfully",
        data={
            "month": now.strftime("%Y-%m"),
            "current_spending": round(current_spending, 2),
            "previous_month_spending": round(previous_month_spending, 2),
            "predicted_month_end_spending": round(prediction, 2),
            "transaction_count": transaction_count,
            "days_remaining": days_remaining
        }
    )

# GET EXPENSE BY ID
@expense_router.get("/{expense_id}", response_model=ApiResponse)
def get_expense_by_id(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.user_id == current_user.id
    ).first()

    if expense is None:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    expense_response = ExpenseResponseDto.model_validate(expense)

    return ApiResponse(
        status="Success",
        message="Expense Retrieved Successfully",
        data={
            "expense": expense_response.model_dump()
        }
    )


# UPDATE EXPENSE BY ID
@expense_router.put("/{expense_id}", response_model=ApiResponse)
def update_expense(
    expense_id: int,
    expense_request_dto: ExpenseRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.user_id == current_user.id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    # Verify that the selected category belongs to the logged-in user
    category = db.query(Category).filter(
        Category.id == expense_request_dto.category_id,
        Category.user_id == current_user.id
    ).first()

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    expense.title = expense_request_dto.title
    expense.amount = expense_request_dto.amount
    expense.description = expense_request_dto.description
    expense.show = expense_request_dto.show
    expense.category_id = expense_request_dto.category_id
    expense.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(expense)

    expense_response = ExpenseResponseDto.model_validate(expense)

    return ApiResponse(
        status="Success",
        message="Expense Updated Successfully",
        data={
            "expense": expense_response.model_dump()
        }
    )


# DELETE EXPENSE BY ID
@expense_router.delete("/{expense_id}", response_model=ApiResponse)
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.user_id == current_user.id
    ).first()

    if not expense:
        raise HTTPException(
            status_code=404,
            detail="Expense not found"
        )

    db.delete(expense)
    db.commit()

    return ApiResponse(
        status="Success",
        message="Expense deleted successfully",
        data={"id": expense_id}
    )
