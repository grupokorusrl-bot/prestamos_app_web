from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List

from app.core.database import get_db
from app.core.security import require_roles, get_current_user
from app.models.dispute import PaymentDispute, RuteroHold
from app.services.dispute_service import DisputeService
from app.services.audit_service import AuditService

router = APIRouter()


class DisputeCreate(BaseModel):
    client_id: int
    rutero_id: int
    reason: str
    payment_id: Optional[int] = None
    details: Optional[str] = None


class DisputeResolve(BaseModel):
    resolution: str  # confirmed, fraud
    notes: Optional[str] = None


@router.post("/", response_model=dict)
def create_dispute(
    data: DisputeCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    dispute = DisputeService.open_dispute(
        db=db,
        client_id=data.client_id,
        rutero_id=data.rutero_id,
        reason=data.reason,
        created_by=current_user.id,
        payment_id=data.payment_id,
        details=data.details
    )

    AuditService.safe_log(
        db=db,
        action="dispute.create",
        entity_type="dispute",
        entity_id=dispute.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        reason=data.reason
    )

    return {"dispute_id": dispute.id, "status": dispute.status}


@router.post("/{dispute_id}/resolve")
def resolve_dispute(
    dispute_id: int,
    data: DisputeResolve,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    if data.resolution not in ["confirmed", "fraud"]:
        raise HTTPException(status_code=400, detail="Resolución inválida")

    dispute = DisputeService.resolve_dispute(
        db=db,
        dispute_id=dispute_id,
        resolved_by=current_user.id,
        resolution=data.resolution,
        notes=data.notes
    )
    if not dispute:
        raise HTTPException(status_code=404, detail="Disputa no encontrada")

    AuditService.safe_log(
        db=db,
        action="dispute.resolve",
        entity_type="dispute",
        entity_id=dispute.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        reason=data.resolution
    )

    return {"dispute_id": dispute.id, "status": dispute.status}


@router.get("/open", response_model=List[dict])
def list_open_disputes(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    disputes = db.query(PaymentDispute).filter(
        PaymentDispute.status.in_(["open", "investigating"])
    ).order_by(PaymentDispute.created_at.desc()).all()

    return [
        {
            "id": d.id,
            "client_id": d.client_id,
            "rutero_id": d.rutero_id,
            "reason": d.reason,
            "status": d.status,
            "created_at": d.created_at.isoformat() if d.created_at else None
        } for d in disputes
    ]


@router.get("/holds", response_model=List[dict])
def list_holds(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    holds = db.query(RuteroHold).filter(RuteroHold.status == "active").all()
    return [
        {
            "id": h.id,
            "rutero_id": h.rutero_id,
            "dispute_id": h.dispute_id,
            "created_at": h.created_at.isoformat() if h.created_at else None
        } for h in holds
    ]

