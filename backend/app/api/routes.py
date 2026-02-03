from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import date
from typing import Optional, List

from app.core.database import get_db
from app.core.security import require_roles, get_current_user
from app.models.batch import RouteAssignment, ClientContactLog
from app.models.client import Client
from app.services.audit_service import AuditService

router = APIRouter()


class AssignRequest(BaseModel):
    rutero_id: int
    client_id: int
    reason: Optional[str] = None


class ContactLogRequest(BaseModel):
    client_id: int
    outcome: str
    note: Optional[str] = None
    contact_date: Optional[date] = None


@router.post("/assign")
def assign_client(
    data: AssignRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    assignment = db.query(RouteAssignment).filter(
        RouteAssignment.rutero_id == data.rutero_id,
        RouteAssignment.client_id == data.client_id,
        RouteAssignment.active == True
    ).first()
    if assignment:
        return {"message": "Ya asignado"}

    assignment = RouteAssignment(
        rutero_id=data.rutero_id,
        client_id=data.client_id,
        assigned_by=current_user.id,
        reason=data.reason
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)

    AuditService.safe_log(
        db=db,
        action="route.assign",
        entity_type="route_assignment",
        entity_id=assignment.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        reason=data.reason
    )

    return {"message": "Asignado", "assignment_id": assignment.id}


@router.post("/unassign")
def unassign_client(
    data: AssignRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    assignment = db.query(RouteAssignment).filter(
        RouteAssignment.rutero_id == data.rutero_id,
        RouteAssignment.client_id == data.client_id,
        RouteAssignment.active == True
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Asignación no encontrada")

    assignment.active = False
    from datetime import datetime
    assignment.unassigned_at = datetime.utcnow()
    assignment.reason = data.reason or assignment.reason
    db.commit()

    AuditService.safe_log(
        db=db,
        action="route.unassign",
        entity_type="route_assignment",
        entity_id=assignment.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        reason=data.reason
    )

    return {"message": "Desasignado"}


@router.get("/my-clients", response_model=List[dict])
def my_clients(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector"))
):
    assignments = db.query(RouteAssignment).filter(
        RouteAssignment.rutero_id == current_user.id,
        RouteAssignment.active == True
    ).all()
    client_ids = [a.client_id for a in assignments]
    clients = db.query(Client).filter(Client.id.in_(client_ids)).all() if client_ids else []

    return [
        {
            "id": c.id,
            "nombre": f"{c.nombre} {c.apellido}",
            "direccion": c.direccion,
            "telefono": c.telefono,
            "cedula_last4": c.cedula[-4:] if c.cedula else None,
            "gps_lat": c.gps_lat,
            "gps_lng": c.gps_lng,
            "gps_accuracy": c.gps_accuracy
        } for c in clients
    ]


@router.post("/contact-log")
def log_contact(
    data: ContactLogRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector"))
):
    if data.outcome != "paid" and not data.note:
        raise HTTPException(status_code=400, detail="Nota requerida para clientes no pagados")
    log = ClientContactLog(
        rutero_id=current_user.id,
        client_id=data.client_id,
        contact_date=data.contact_date or date.today(),
        outcome=data.outcome,
        note=data.note
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    AuditService.safe_log(
        db=db,
        action="route.contact_log",
        entity_type="client_contact",
        entity_id=log.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role
    )

    return {"message": "Contacto registrado", "log_id": log.id}


@router.get("/contact-log/today", response_model=List[dict])
def get_today_logs(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector"))
):
    today = date.today()
    logs = db.query(ClientContactLog).filter(
        ClientContactLog.rutero_id == current_user.id,
        ClientContactLog.contact_date == today
    ).all()

    return [
        {
            "id": l.id,
            "client_id": l.client_id,
            "outcome": l.outcome,
            "note": l.note
        } for l in logs
    ]
