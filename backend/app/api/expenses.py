from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
import os
import uuid

from app.core.database import get_db
from app.core.security import require_roles, get_current_user
from app.services.expense_service import ExpenseService
from app.services.audit_service import AuditService
from app.models.expense import RouteExpense

router = APIRouter()

UPLOAD_DIR = "uploads/expenses"
os.makedirs(UPLOAD_DIR, exist_ok=True)


class ExpenseCreate(BaseModel):
    expense_type: str
    amount: float
    note: Optional[str] = None
    batch_id: Optional[int] = None
    receipt_url: Optional[str] = None


class ExpenseDecision(BaseModel):
    note: Optional[str] = None


@router.post("/", response_model=dict)
def create_expense(
    data: ExpenseCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector", "admin", "super_admin", "supervisor"))
):
    if data.expense_type not in ExpenseService.VALID_TYPES:
        raise HTTPException(status_code=400, detail="Tipo de gasto inválido")
    if data.amount <= 0:
        raise HTTPException(status_code=400, detail="Monto inválido")

    expense = ExpenseService.create_expense(
        db=db,
        rutero_id=current_user.id,
        expense_type=data.expense_type,
        amount=data.amount,
        note=data.note,
        batch_id=data.batch_id,
        receipt_url=data.receipt_url
    )

    AuditService.safe_log(
        db=db,
        action="expense.create",
        entity_type="expense",
        entity_id=expense.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role
    )

    return {"expense_id": expense.id, "status": expense.status}


@router.get("/mine", response_model=List[dict])
def list_my_expenses(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector", "admin", "super_admin", "supervisor"))
):
    expenses = db.query(RouteExpense).filter(
        RouteExpense.rutero_id == current_user.id
    ).order_by(RouteExpense.created_at.desc()).all()

    return [
        {
            "id": e.id,
            "type": e.expense_type,
            "amount": e.amount,
            "status": e.status,
            "created_at": e.created_at.isoformat() if e.created_at else None,
            "receipt_url": e.receipt_url,
            "receipt_view_url": f"/api/expenses/{e.id}/receipt" if e.receipt_url else None
        } for e in expenses
    ]


@router.get("/pending", response_model=List[dict])
def list_pending(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    expenses = db.query(RouteExpense).filter(
        RouteExpense.status == "pending"
    ).order_by(RouteExpense.created_at.desc()).all()

    return [
        {
            "id": e.id,
            "rutero_id": e.rutero_id,
            "type": e.expense_type,
            "amount": e.amount,
            "batch_id": e.batch_id,
            "note": e.note,
            "receipt_url": e.receipt_url,
            "receipt_view_url": f"/api/expenses/{e.id}/receipt" if e.receipt_url else None
        } for e in expenses
    ]


@router.post("/{expense_id}/approve")
def approve_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    expense = ExpenseService.approve_expense(db, expense_id, current_user.id)
    if not expense:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")

    AuditService.safe_log(
        db=db,
        action="expense.approve",
        entity_type="expense",
        entity_id=expense.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role
    )

    return {"expense_id": expense.id, "status": expense.status}


@router.post("/{expense_id}/reject")
def reject_expense(
    expense_id: int,
    data: ExpenseDecision,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    expense = ExpenseService.reject_expense(db, expense_id, current_user.id, data.note)
    if not expense:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")

    AuditService.safe_log(
        db=db,
        action="expense.reject",
        entity_type="expense",
        entity_id=expense.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        reason=data.note
    )

    return {"expense_id": expense.id, "status": expense.status}


@router.post("/{expense_id}/receipt")
def upload_expense_receipt(
    expense_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector", "supervisor", "admin", "super_admin"))
):
    expense = db.query(RouteExpense).filter(RouteExpense.id == expense_id).first()
    if not expense:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")

    # Only owner or supervisor/admin can upload
    if current_user.role == "collector" and expense.rutero_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")

    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Tipo de archivo no permitido")

    contents = file.file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="El archivo es muy grande. Máximo 5MB")

    ext = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
    filename = f"expense_{expense_id}_{uuid.uuid4().hex[:8]}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    with open(filepath, "wb") as f:
        f.write(contents)

    expense.receipt_url = filepath
    db.commit()

    AuditService.safe_log(
        db=db,
        action="expense.upload_receipt",
        entity_type="expense",
        entity_id=expense.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role
    )

    return {"message": "Recibo subido", "receipt_url": filepath}


@router.get("/{expense_id}/receipt")
def get_expense_receipt(
    expense_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector", "supervisor", "admin", "super_admin"))
):
    expense = db.query(RouteExpense).filter(RouteExpense.id == expense_id).first()
    if not expense:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")
    if current_user.role == "collector" and expense.rutero_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")
    if not expense.receipt_url or not os.path.exists(expense.receipt_url):
        raise HTTPException(status_code=404, detail="Recibo no encontrado")
    return FileResponse(expense.receipt_url)
