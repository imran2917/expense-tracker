"""Lazy-loaded ML forecasting service for current-month spending."""

from calendar import monthrange
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sqlalchemy.orm import Session

from core.config import get_settings
from core.exceptions import BadRequestError, ServiceUnavailableError
from repositories.expense_repo import ExpenseRepository
from services.expense_service import month_bounds


@lru_cache
def _load_model(model_path: Path) -> Any:
    if not model_path.exists():
        raise ServiceUnavailableError("Prediction model artifact is unavailable")
    try:
        return joblib.load(model_path)
    except Exception as exc:
        raise ServiceUnavailableError("Failed to load prediction model") from exc


class PredictionService:
    def __init__(self, db: Session) -> None:
        self.expenses = ExpenseRepository(db)
        self.settings = get_settings()

    def predict_current_month(self, user_id: int) -> dict[str, Any]:
        now = datetime.now(self.settings.timezone)
        current_start, previous_start = month_bounds(now)

        current_total, tx_count = self.expenses.aggregate_period(
            user_id, start=current_start, end=now, end_inclusive=True
        )
        previous_total, previous_count = self.expenses.aggregate_period(
            user_id, start=previous_start, end=current_start
        )

        if previous_count == 0:
            raise BadRequestError("Previous month expense history is required")

        days_in_month = monthrange(now.year, now.month)[1]
        days_remaining = days_in_month - now.day

        features = pd.DataFrame(
            [
                {
                    "current_spending": current_total,
                    "day_of_month": now.day,
                    "days_remaining": days_remaining,
                    "transaction_count": tx_count,
                    "average_daily_spending": current_total / now.day,
                    "previous_month_spending": previous_total,
                }
            ]
        )

        model = _load_model(self.settings.prediction_model_path)
        predicted = max(0.0, float(model.predict(features)[0]))

        return {
            "month": now.strftime("%Y-%m"),
            "current_spending": round(current_total, 2),
            "previous_month_spending": round(previous_total, 2),
            "predicted_month_end_spending": round(predicted, 2),
            "transaction_count": tx_count,
            "days_remaining": days_remaining,
        }
