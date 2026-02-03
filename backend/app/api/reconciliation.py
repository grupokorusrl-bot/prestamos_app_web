from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import date

from app.core.database import get_db
from app.core.security import require_roles
from app.models.reconciliation import GeneralReconciliation

router = APIRouter()


class ReconciliationCreate(BaseModel):
    period_start: date
    period_end: date
    expected_total: Optional[float] = 0
    actual_total: Optional[float] = 0
    expected_cash: Optional[float] = 0
    actual_cash: Optional[float] = 0
    expected_bank: Optional[float] = 0
    actual_bank: Optional[float] = 0
    note: Optional[str] = None


@router.post("")
def create_reconciliation(
    data: ReconciliationCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor"))
):
    if data.period_end < data.period_start:
        raise HTTPException(status_code=400, detail="Rango de fechas inválido")

    variance_total = (data.actual_total or 0) - (data.expected_total or 0)
    variance_cash = (data.actual_cash or 0) - (data.expected_cash or 0)
    variance_bank = (data.actual_bank or 0) - (data.expected_bank or 0)

    rec = GeneralReconciliation(
        organization_id=current_user.organization_id,
        period_start=data.period_start,
        period_end=data.period_end,
        expected_total=data.expected_total or 0,
        actual_total=data.actual_total or 0,
        variance_total=variance_total,
        expected_cash=data.expected_cash or 0,
        actual_cash=data.actual_cash or 0,
        variance_cash=variance_cash,
        expected_bank=data.expected_bank or 0,
        actual_bank=data.actual_bank or 0,
        variance_bank=variance_bank,
        note=data.note,
        created_by=current_user.id
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id}


@router.get("")
def list_reconciliations(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor"))
):
    q = db.query(GeneralReconciliation)
    if current_user.organization_id:
        q = q.filter(GeneralReconciliation.organization_id == current_user.organization_id)
    recs = q.order_by(GeneralReconciliation.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "period_start": r.period_start,
            "period_end": r.period_end,
            "expected_total": r.expected_total,
            "actual_total": r.actual_total,
            "variance_total": r.variance_total,
            "expected_cash": r.expected_cash,
            "actual_cash": r.actual_cash,
            "variance_cash": r.variance_cash,
            "expected_bank": r.expected_bank,
            "actual_bank": r.actual_bank,
            "variance_bank": r.variance_bank,
            "note": r.note,
            "status": r.status,
            "created_at": r.created_at
        } for r in recs
    ]


@router.put("/{rec_id}/close")
def close_reconciliation(
    rec_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor"))
):
    rec = db.query(GeneralReconciliation).filter(GeneralReconciliation.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    if current_user.organization_id and rec.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="No autorizado")
    rec.status = "closed"
    db.commit()
    return {"message": "Conciliación cerrada"}
