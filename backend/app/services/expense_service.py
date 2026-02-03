from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.expense import RouteExpense


class ExpenseService:
    VALID_TYPES = ["desayuno", "almuerzo", "cena", "gasolina", "avance_emergencia"]

    @staticmethod
    def create_expense(
        db: Session,
        rutero_id: int,
        expense_type: str,
        amount: float,
        note: Optional[str] = None,
        batch_id: Optional[int] = None,
        receipt_url: Optional[str] = None
    ) -> RouteExpense:
        expense = RouteExpense(
            rutero_id=rutero_id,
            expense_type=expense_type,
            amount=amount,
            note=note,
            batch_id=batch_id,
            receipt_url=receipt_url
        )
        db.add(expense)
        db.commit()
        db.refresh(expense)
        return expense

    @staticmethod
    def approve_expense(db: Session, expense_id: int, approver_id: int) -> RouteExpense:
        expense = db.query(RouteExpense).filter(RouteExpense.id == expense_id).first()
        if not expense:
            return None
        expense.status = "approved"
        expense.approved_by = approver_id
        expense.approved_at = datetime.utcnow()
        db.commit()
        db.refresh(expense)
        return expense

    @staticmethod
    def reject_expense(db: Session, expense_id: int, approver_id: int, note: Optional[str]) -> RouteExpense:
        expense = db.query(RouteExpense).filter(RouteExpense.id == expense_id).first()
        if not expense:
            return None
        expense.status = "rejected"
        expense.approved_by = approver_id
        expense.approved_at = datetime.utcnow()
        if note:
            expense.note = (expense.note or "") + f"\nRechazo: {note}"
        db.commit()
        db.refresh(expense)
        return expense

