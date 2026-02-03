from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.receipt import Receipt
from app.models.receipt_delivery import ReceiptDelivery
from app.models.client import Client
from app.services.receipt_service import ReceiptService
from app.services.payment_void_service import PaymentVoidService
from app.services.audit_service import AuditService

router = APIRouter()


class VoidReceiptRequest(BaseModel):
    reason: str
    replacement_payment_id: Optional[int] = None


@router.get("/verify/{receipt_number}")
def verify_receipt(
    receipt_number: str,
    h: str = Query(..., description="Verification hash"),
    db: Session = Depends(get_db)
):
    """Public receipt verification."""
    result = ReceiptService.verify_receipt(db, receipt_number, h)
    if not result["valid"]:
        raise HTTPException(status_code=404, detail=result.get("error"))

    receipt = result["receipt"]
    payment = receipt.payment
    collector_name = None
    if payment and payment.received_by:
        from app.models.user import User
        u = db.query(User).filter(User.id == payment.received_by).first()
        if u and u.full_name:
            collector_name = u.full_name.split(" ")[0]
        elif u:
            collector_name = u.username

    return {
        "valid": True,
        "receipt": {
            "number": receipt.number,
            "status": receipt.status,
            "issued_at": receipt.issued_at.isoformat() if receipt.issued_at else None,
            "amount": payment.monto if payment else None,
            "collector": collector_name
        },
        "void_info": {
            "voided_at": receipt.voided_at.isoformat() if receipt.voided_at else None,
            "reason": receipt.void_reason
        } if receipt.status == "voided" else None
    }


@router.post("/{receipt_number}/void")
def void_receipt(
    receipt_number: str,
    data: VoidReceiptRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    """Void a receipt (supervisor/admin recommended)."""
    receipt = db.query(Receipt).filter(Receipt.number == receipt_number).first()
    if not receipt:
        raise HTTPException(status_code=404, detail="Recibo no encontrado")

    # Enforce 24h rule unless admin/super_admin
    if receipt.issued_at:
        from datetime import datetime, timedelta
        cutoff = receipt.issued_at + timedelta(hours=24)
        if datetime.utcnow() > cutoff and current_user.role not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Fuera de la ventana de 24 horas")

    result = PaymentVoidService.void_payment(
        db=db,
        payment_id=receipt.payment_id,
        voided_by=current_user.id,
        reason=data.reason,
        replacement_payment_id=data.replacement_payment_id
    )

    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])

    AuditService.safe_log(
        db=db,
        action="receipt.void",
        entity_type="receipt",
        entity_id=receipt.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        reason=data.reason
    )

    return {"message": "Recibo anulado correctamente"}


@router.get("/deliveries", response_model=List[dict])
def list_deliveries(
    status: Optional[str] = Query(None),
    on_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    query = db.query(ReceiptDelivery)
    if status:
        query = query.filter(ReceiptDelivery.status == status)
    if on_date:
        query = query.filter(
            ReceiptDelivery.created_at >= datetime.combine(on_date, datetime.min.time()),
            ReceiptDelivery.created_at < datetime.combine(on_date, datetime.max.time())
        )
    deliveries = query.order_by(ReceiptDelivery.created_at.desc()).limit(200).all()

    result = []
    for d in deliveries:
        receipt = db.query(Receipt).filter(Receipt.id == d.receipt_id).first()
        client = db.query(Client).filter(Client.id == d.client_id).first()
        result.append({
            "id": d.id,
            "receipt_number": receipt.number if receipt else None,
            "client_name": f"{client.nombre} {client.apellido}" if client else None,
            "client_phone": client.telefono if client else None,
            "status": d.status,
            "channel": d.channel,
            "attempts": d.attempts,
            "last_error": d.last_error,
            "created_at": d.created_at.isoformat() if d.created_at else None
        })
    return result
