from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import date
from typing import Optional

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.services.batch_service import BatchService
from app.services.audit_service import AuditService
from app.models.batch import DailyBatch

router = APIRouter()


class BatchCloseRequest(BaseModel):
    batch_date: Optional[date] = None
    driver_id: Optional[int] = None
    route_name: Optional[str] = None


class HandoffConfirmRequest(BaseModel):
    lat: float
    lng: float


class HandoffOverrideRequest(BaseModel):
    reason: str


class OfficeCloseRequest(BaseModel):
    close_date: Optional[date] = None
    counted_amount: Optional[float] = None
    note: Optional[str] = None


class AssignRouteRequest(BaseModel):
    rutero_id: int
    driver_id: Optional[int] = None
    batch_date: Optional[date] = None
    route_name: str


@router.post("/start")
def start_batch(
    data: BatchCloseRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector"))
):
    batch_date = data.batch_date or date.today()
    try:
        batch = BatchService.get_or_create_batch(
            db,
            current_user.id,
            batch_date,
            driver_id=data.driver_id,
            route_name=data.route_name
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"batch_id": batch.id, "status": batch.status}


@router.post("/assign-route")
def assign_route(
    data: AssignRouteRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    batch_date = data.batch_date or date.today()
    try:
        batch = BatchService.get_or_create_batch(
            db,
            data.rutero_id,
            batch_date,
            driver_id=data.driver_id,
            route_name=data.route_name
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    AuditService.safe_log(
        db=db,
        action="batch.assign_route",
        entity_type="batch",
        entity_id=batch.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        reason=data.route_name
    )
    return {"batch_id": batch.id, "status": batch.status, "route_name": batch.route_name}


@router.post("/close")
def close_batch(
    data: BatchCloseRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector"))
):
    batch_date = data.batch_date or date.today()
    try:
        batch = BatchService.submit_close(db, current_user.id, batch_date)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    AuditService.safe_log(
        db=db,
        action="batch.submit",
        entity_type="batch",
        entity_id=batch.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role
    )

    return {"batch_id": batch.id, "status": batch.status, "total": batch.total_collected}


@router.post("/{batch_id}/approve")
def approve_batch(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    try:
        batch = BatchService.approve_close(db, batch_id, current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    AuditService.safe_log(
        db=db,
        action="batch.approve",
        entity_type="batch",
        entity_id=batch.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role
    )

    return {"batch_id": batch.id, "status": batch.status}


@router.post("/{batch_id}/handoff/confirm")
def confirm_handoff(
    batch_id: int,
    data: HandoffConfirmRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector", "driver"))
):
    try:
        handoff = BatchService.confirm_handoff(
            db=db,
            batch_id=batch_id,
            actor_id=current_user.id,
            actor_role=current_user.role,
            lat=data.lat,
            lng=data.lng
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    AuditService.safe_log(
        db=db,
        action="batch.handoff_confirm",
        entity_type="handoff",
        entity_id=handoff.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        gps_lat=data.lat,
        gps_lng=data.lng
    )

    return {"handoff_id": handoff.id, "status": handoff.status}


@router.post("/{batch_id}/handoff/override")
def override_handoff(
    batch_id: int,
    data: HandoffOverrideRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    try:
        handoff = BatchService.supervisor_override(db, batch_id, current_user.id, data.reason)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    AuditService.safe_log(
        db=db,
        action="batch.handoff_override",
        entity_type="handoff",
        entity_id=handoff.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        reason=data.reason
    )

    return {"handoff_id": handoff.id, "status": handoff.status}


@router.post("/office-close")
def office_close(
    data: OfficeCloseRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin", "super_admin"))
):
    close_date = data.close_date or date.today()
    if data.counted_amount is None:
        raise HTTPException(status_code=400, detail="counted_amount requerido")
    close = BatchService.office_close(db, close_date, current_user.id)

    # If counted amount provided, evaluate variance
    from app.services.cash_variance_service import CashVarianceService
    expected = close.total_amount
    variance_eval = CashVarianceService.evaluate_variance(expected, data.counted_amount)
    if variance_eval["variance_amount"] != 0 and not data.note:
        raise HTTPException(status_code=400, detail="note requerida para variación de efectivo")
    if variance_eval["variance_amount"] != 0:
        CashVarianceService.create_variance(
            db=db,
            batch_date=close_date,
            expected_amount=expected,
            counted_amount=data.counted_amount,
            rutero_id=None,
            driver_id=None,
            note=data.note or "Variación detectada en cierre de oficina",
            created_by=current_user.id
        )

    AuditService.safe_log(
        db=db,
        action="office.close",
        entity_type="office_close",
        entity_id=close.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role
    )
    return {"close_id": close.id, "date": close.close_date, "total": close.total_amount}


@router.get("/driver-today")
def driver_today(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("driver"))
):
    today = date.today()
    batches = db.query(DailyBatch).filter(
        DailyBatch.driver_id == current_user.id,
        DailyBatch.batch_date == today
    ).all()

    result = []
    for b in batches:
        handoff = b.handoff
        result.append({
            "id": b.id,
            "rutero_id": b.rutero_id,
            "route_name": b.route_name,
            "status": b.status,
            "total_collected": b.total_collected,
            "total_payments": b.total_payments,
            "handoff_status": handoff.status if handoff else "pending"
        })
    return result


@router.get("/rutero-today")
def rutero_today(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("collector"))
):
    today = date.today()
    batches = db.query(DailyBatch).filter(
        DailyBatch.rutero_id == current_user.id,
        DailyBatch.batch_date == today
    ).all()
    return [
        {
            "id": b.id,
            "route_name": b.route_name,
            "status": b.status,
            "total_collected": b.total_collected,
            "total_payments": b.total_payments,
            "handoff_status": b.handoff.status if b.handoff else "pending"
        } for b in batches
    ]


@router.get("/day")
def batches_by_day(
    on_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("supervisor", "admin", "super_admin"))
):
    target_date = on_date or date.today()
    batches = db.query(DailyBatch).filter(DailyBatch.batch_date == target_date).all()
    return [
        {
            "id": b.id,
            "rutero_id": b.rutero_id,
            "driver_id": b.driver_id,
            "route_name": b.route_name,
            "status": b.status,
            "total_collected": b.total_collected,
            "total_payments": b.total_payments
        } for b in batches
    ]
