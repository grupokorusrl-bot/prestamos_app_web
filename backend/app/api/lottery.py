from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import date

from app.core.database import get_db
from app.core.security import require_roles
from app.models.lottery import LotterySale

router = APIRouter()


class LotterySaleCreate(BaseModel):
    lottery_name: str
    bet_type: str
    numbers: str
    amount: float
    commission: Optional[float] = 0
    draw_date: Optional[date] = None
    note: Optional[str] = None


class LotteryVoidRequest(BaseModel):
    reason: Optional[str] = None


@router.post("")
def create_sale(
    data: LotterySaleCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "agent"))
):
    if data.amount <= 0:
        raise HTTPException(status_code=400, detail="Monto inválido")
    sale = LotterySale(
        organization_id=current_user.organization_id,
        seller_id=current_user.id,
        lottery_name=data.lottery_name,
        bet_type=data.bet_type,
        numbers=data.numbers,
        amount=data.amount,
        commission=data.commission or 0,
        draw_date=data.draw_date or date.today(),
        status="active",
        note=data.note
    )
    db.add(sale)
    db.commit()
    db.refresh(sale)
    return {"id": sale.id}


@router.get("")
def list_sales(
    on_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "agent"))
):
    q = db.query(LotterySale)
    if current_user.organization_id:
        q = q.filter(LotterySale.organization_id == current_user.organization_id)
    if on_date:
        q = q.filter(LotterySale.draw_date == on_date)
    sales = q.order_by(LotterySale.created_at.desc()).all()
    return [
        {
            "id": s.id,
            "lottery_name": s.lottery_name,
            "bet_type": s.bet_type,
            "numbers": s.numbers,
            "amount": s.amount,
            "commission": s.commission,
            "draw_date": s.draw_date,
            "status": s.status,
            "note": s.note,
            "created_at": s.created_at
        } for s in sales
    ]


@router.post("/{sale_id}/void")
def void_sale(
    sale_id: int,
    data: LotteryVoidRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor"))
):
    sale = db.query(LotterySale).filter(LotterySale.id == sale_id).first()
    if not sale:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    if current_user.organization_id and sale.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="No autorizado")
    sale.status = "void"
    sale.void_reason = data.reason
    db.commit()
    return {"message": "Venta anulada"}
