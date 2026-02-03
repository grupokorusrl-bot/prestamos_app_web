from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from uuid import uuid4

from app.core.database import get_db
from app.core.security import require_roles, get_current_user
from app.core.config import settings
from app.models.loan_request import LoanRequest, LoanRequestLink

router = APIRouter()
public_router = APIRouter()


class LinkCreateRequest(BaseModel):
    rotate: Optional[bool] = False


class LoanRequestCreate(BaseModel):
    full_name: str
    cedula: Optional[str] = None
    phone: Optional[str] = None
    amount: Optional[float] = 0
    term: Optional[str] = None
    income: Optional[float] = 0
    address: Optional[str] = None


class LoanRequestStatusUpdate(BaseModel):
    status: str
    note: Optional[str] = None


@router.get("/link")
def get_or_create_link(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor"))
):
    org_id = current_user.organization_id
    link = db.query(LoanRequestLink).filter(
        LoanRequestLink.organization_id == org_id,
        LoanRequestLink.is_active == True
    ).first()
    if not link:
        link = LoanRequestLink(
            organization_id=org_id,
            token=uuid4().hex,
            is_active=True,
            created_by=current_user.id
        )
        db.add(link)
        db.commit()
        db.refresh(link)
    return {"token": link.token, "url": f"{settings.PUBLIC_APP_BASE_URL}/loan-request/{link.token}"}


@router.post("/link")
def create_link(
    data: LinkCreateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor"))
):
    org_id = current_user.organization_id
    if data.rotate:
        db.query(LoanRequestLink).filter(
            LoanRequestLink.organization_id == org_id,
            LoanRequestLink.is_active == True
        ).update({"is_active": False})
        db.commit()

    link = LoanRequestLink(
        organization_id=org_id,
        token=uuid4().hex,
        is_active=True,
        created_by=current_user.id
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return {"token": link.token, "url": f"{settings.PUBLIC_APP_BASE_URL}/loan-request/{link.token}"}


@router.get("")
def list_requests(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "agent"))
):
    q = db.query(LoanRequest)
    if current_user.organization_id:
        q = q.filter(LoanRequest.organization_id == current_user.organization_id)
    if status:
        q = q.filter(LoanRequest.status == status)
    reqs = q.order_by(LoanRequest.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "full_name": r.full_name,
            "cedula": r.cedula,
            "phone": r.phone,
            "amount": r.amount,
            "term": r.term,
            "income": r.income,
            "address": r.address,
            "status": r.status,
            "note": r.note,
            "created_at": r.created_at
        } for r in reqs
    ]


@router.put("/{request_id}/status")
def update_status(
    request_id: int,
    data: LoanRequestStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "agent"))
):
    req = db.query(LoanRequest).filter(LoanRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada")
    if current_user.organization_id and req.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="No autorizado")
    req.status = data.status
    req.note = data.note
    db.commit()
    return {"message": "Actualizado"}


@public_router.get("/loan-request/{token}")
def public_check(token: str, db: Session = Depends(get_db)):
    link = db.query(LoanRequestLink).filter(
        LoanRequestLink.token == token,
        LoanRequestLink.is_active == True
    ).first()
    if not link:
        raise HTTPException(status_code=404, detail="Link inválido")
    return {"active": True}


@public_router.post("/loan-request/{token}")
def public_submit(token: str, data: LoanRequestCreate, db: Session = Depends(get_db)):
    link = db.query(LoanRequestLink).filter(
        LoanRequestLink.token == token,
        LoanRequestLink.is_active == True
    ).first()
    if not link:
        raise HTTPException(status_code=404, detail="Link inválido")

    req = LoanRequest(
        organization_id=link.organization_id,
        link_id=link.id,
        full_name=data.full_name,
        cedula=data.cedula,
        phone=data.phone,
        amount=data.amount or 0,
        term=data.term,
        income=data.income or 0,
        address=data.address,
        status="pending"
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return {"message": "Solicitud enviada", "id": req.id}
