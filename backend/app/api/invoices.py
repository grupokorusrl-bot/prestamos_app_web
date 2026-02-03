from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import date
from uuid import uuid4

from app.core.database import get_db
from app.core.security import require_roles, get_current_user
from app.models.invoice import Invoice, InvoiceItem
from app.models.client import Client

router = APIRouter()


class InvoiceItemIn(BaseModel):
    description: str
    quantity: float = 1
    unit_price: float = 0


class InvoiceCreate(BaseModel):
    client_id: Optional[int] = None
    issued_date: Optional[date] = None
    due_date: Optional[date] = None
    tax: float = 0
    notes: Optional[str] = None
    items: List[InvoiceItemIn]


class InvoiceStatusUpdate(BaseModel):
    reason: Optional[str] = None


@router.post("")
def create_invoice(
    data: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "agent"))
):
    if not data.items:
        raise HTTPException(status_code=400, detail="Debe incluir al menos un item")

    issued = data.issued_date or date.today()
    subtotal = sum((i.quantity or 0) * (i.unit_price or 0) for i in data.items)
    total = subtotal + (data.tax or 0)

    invoice = Invoice(
        organization_id=current_user.organization_id,
        client_id=data.client_id,
        number=f"INV-{issued.strftime('%Y%m%d')}-{uuid4().hex[:6].upper()}",
        issued_date=issued,
        due_date=data.due_date,
        subtotal=subtotal,
        tax=data.tax or 0,
        total=total,
        notes=data.notes,
        created_by=current_user.id
    )
    invoice.items = [
        InvoiceItem(
            description=i.description,
            quantity=i.quantity or 0,
            unit_price=i.unit_price or 0,
            total=(i.quantity or 0) * (i.unit_price or 0)
        ) for i in data.items
    ]
    db.add(invoice)
    db.commit()
    db.refresh(invoice)

    return {"id": invoice.id, "number": invoice.number, "total": invoice.total}


@router.get("")
def list_invoices(
    status: Optional[str] = None,
    client_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "agent"))
):
    q = db.query(Invoice)
    if current_user.organization_id:
        q = q.filter(Invoice.organization_id == current_user.organization_id)
    if status:
        q = q.filter(Invoice.status == status)
    if client_id:
        q = q.filter(Invoice.client_id == client_id)
    invoices = q.order_by(Invoice.created_at.desc()).all()

    client_map = {}
    if invoices:
        ids = [i.client_id for i in invoices if i.client_id]
        if ids:
            clients = db.query(Client).filter(Client.id.in_(ids)).all()
            client_map = {c.id: f"{c.nombre} {c.apellido}" for c in clients}

    return [
        {
            "id": i.id,
            "number": i.number,
            "status": i.status,
            "issued_date": i.issued_date,
            "due_date": i.due_date,
            "subtotal": i.subtotal,
            "tax": i.tax,
            "total": i.total,
            "client_id": i.client_id,
            "client_name": client_map.get(i.client_id)
        } for i in invoices
    ]


@router.get("/{invoice_id}")
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "agent"))
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    if current_user.organization_id and invoice.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="No autorizado")

    items = db.query(InvoiceItem).filter(InvoiceItem.invoice_id == invoice.id).all()
    return {
        "id": invoice.id,
        "number": invoice.number,
        "status": invoice.status,
        "issued_date": invoice.issued_date,
        "due_date": invoice.due_date,
        "subtotal": invoice.subtotal,
        "tax": invoice.tax,
        "total": invoice.total,
        "notes": invoice.notes,
        "client_id": invoice.client_id,
        "items": [
            {
                "id": it.id,
                "description": it.description,
                "quantity": it.quantity,
                "unit_price": it.unit_price,
                "total": it.total
            } for it in items
        ]
    }


@router.post("/{invoice_id}/mark-paid")
def mark_invoice_paid(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor", "agent"))
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    if current_user.organization_id and invoice.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="No autorizado")

    invoice.status = "paid"
    db.commit()
    return {"message": "Factura marcada como pagada"}


@router.post("/{invoice_id}/void")
def void_invoice(
    invoice_id: int,
    data: InvoiceStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin", "supervisor"))
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    if current_user.organization_id and invoice.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="No autorizado")

    invoice.status = "void"
    invoice.void_reason = data.reason
    db.commit()
    return {"message": "Factura anulada"}
