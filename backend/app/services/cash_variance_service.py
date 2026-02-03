from datetime import date, datetime
from typing import Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.config import settings
from app.models.cash_variance import CashVariance
from app.models.batch import DailyBatch


class CashVarianceService:
    @staticmethod
    def evaluate_variance(expected: float, counted: float) -> Dict:
        variance = counted - expected
        variance_abs = abs(variance)
        variance_percent = (variance_abs / expected * 100) if expected > 0 else 0

        variance_type = "over" if variance > 0 else "short"
        return {
            "variance_amount": variance,
            "variance_percent": variance_percent,
            "variance_type": variance_type,
            "exceeds_amount": variance_abs > settings.CASH_VARIANCE_AMOUNT_THRESHOLD,
            "exceeds_percent": variance_percent > settings.CASH_VARIANCE_PERCENT_THRESHOLD
        }

    @staticmethod
    def create_variance(
        db: Session,
        batch_date: date,
        expected_amount: float,
        counted_amount: float,
        rutero_id: Optional[int],
        driver_id: Optional[int],
        note: str,
        created_by: int
    ) -> CashVariance:
        eval_result = CashVarianceService.evaluate_variance(expected_amount, counted_amount)
        variance = CashVariance(
            batch_date=batch_date,
            expected_amount=expected_amount,
            counted_amount=counted_amount,
            variance_amount=eval_result["variance_amount"],
            variance_percent=eval_result["variance_percent"],
            variance_type=eval_result["variance_type"],
            rutero_id=rutero_id,
            driver_id=driver_id,
            note=note,
            created_by=created_by
        )
        db.add(variance)
        db.commit()
        db.refresh(variance)
        return variance

