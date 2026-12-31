"""Expense CRUD and ML forecast routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.db import get_db
from core.dependencies import get_current_user
from models.user import User
from schemas.api_response import ApiResponse
from schemas.expense import ExpenseRequestDto
from services.expense_service import ExpenseService
from services.prediction_service import PredictionService

expense_router = APIRouter(prefix="/expenses", tags=["Expenses"])


@expense_router.post("/", response_model=ApiResponse)
def create_expense(
    dto: ExpenseRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    expense = ExpenseService(db).create_expense(current_user.id, dto)
    return ApiResponse.ok("Expense Created Successfully", {"expense": expense})


@expense_router.get("/", response_model=ApiResponse)
def get_all_expenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    expenses = ExpenseService(db).list_expenses(current_user.id)
    return ApiResponse.ok("Expenses retrieved successfully", {"expenses": expenses})


@expense_router.get("/predictions/current-month", response_model=ApiResponse)
def predict_current_month_spending(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    prediction = PredictionService(db).predict_current_month(current_user.id)
    return ApiResponse.ok("Current month prediction generated successfully", prediction)


@expense_router.get("/{expense_id}", response_model=ApiResponse)
def get_expense_by_id(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    expense = ExpenseService(db).get_expense(current_user.id, expense_id)
    return ApiResponse.ok("Expense Retrieved Successfully", {"expense": expense})


@expense_router.put("/{expense_id}", response_model=ApiResponse)
def update_expense(
    expense_id: int,
    dto: ExpenseRequestDto,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    expense = ExpenseService(db).update_expense(current_user.id, expense_id, dto)
    return ApiResponse.ok("Expense Updated Successfully", {"expense": expense})


@expense_router.delete("/{expense_id}", response_model=ApiResponse)
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    deleted_id = ExpenseService(db).delete_expense(current_user.id, expense_id)
    return ApiResponse.ok("Expense deleted successfully", {"id": deleted_id})
