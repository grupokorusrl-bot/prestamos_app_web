from datetime import date, datetime, timedelta
from math import radians, sin, cos, sqrt, atan2
from typing import Optional, Dict, List
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.models.batch import DailyBatch, BatchHandoff, OfficeClose, RouteAssignment, ClientContactLog
from app.models.payment import Payment
from app.models.payment_void import PaymentVoid


class BatchService:
    HANDOFF_MAX_DISTANCE_M = 50
    HANDOFF_WINDOW_MIN = 2

    @staticmethod
    def _distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        r = 6371000
        dlat = radians(lat2 - lat1)
        dlng = radians(lng2 - lng1)
        a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        return r * c

    @staticmethod
    def get_or_create_batch(
        db: Session,
        rutero_id: int,
        batch_date: date,
        driver_id: Optional[int] = None,
        route_name: Optional[str] = None
    ) -> DailyBatch:
        batch = db.query(DailyBatch).filter(
            DailyBatch.rutero_id == rutero_id,
            DailyBatch.batch_date == batch_date
        ).first()

        if not batch:
            batch = DailyBatch(
                rutero_id=rutero_id,
                batch_date=batch_date,
                driver_id=driver_id,
                route_name=route_name
            )
            db.add(batch)
            db.commit()
            db.refresh(batch)
        else:
            updated = False
            if (driver_id or route_name) and batch.status != "open":
                raise ValueError("No se puede reasignar ruta/driver después de cerrar o enviar la ruta")
            if driver_id and driver_id != batch.driver_id:
                batch.driver_id = driver_id
                updated = True
            if route_name and route_name != batch.route_name:
                batch.route_name = route_name
                updated = True
            if updated:
                db.commit()
        return batch

    @staticmethod
    def compute_totals(db: Session, rutero_id: int, batch_date: date) -> Dict:
        voided_ids = db.query(PaymentVoid.payment_id).subquery()
        payments = db.query(Payment).filter(
            Payment.received_by == rutero_id,
            func.date(Payment.fecha_pago) == batch_date,
            ~Payment.id.in_(voided_ids)
        ).all()
        total = sum(p.monto for p in payments)
        return {"total_collected": total, "total_payments": len(payments)}

    @staticmethod
    def validate_contacts(db: Session, rutero_id: int, batch_date: date) -> Dict:
        assignments = db.query(RouteAssignment).filter(
            RouteAssignment.rutero_id == rutero_id,
            RouteAssignment.active == True
        ).all()

        assigned_client_ids = [a.client_id for a in assignments]
        if not assigned_client_ids:
            return {"ok": True, "missing": []}

        logs = db.query(ClientContactLog).filter(
            ClientContactLog.rutero_id == rutero_id,
            ClientContactLog.contact_date == batch_date,
            ClientContactLog.client_id.in_(assigned_client_ids)
        ).all()
        logged_ids = {l.client_id for l in logs}
        missing = [cid for cid in assigned_client_ids if cid not in logged_ids]

        return {"ok": len(missing) == 0, "missing": missing}

    @staticmethod
    def submit_close(db: Session, rutero_id: int, batch_date: date) -> DailyBatch:
        batch = BatchService.get_or_create_batch(db, rutero_id, batch_date)
        if batch.status not in ["open"]:
            return batch

        contacts = BatchService.validate_contacts(db, rutero_id, batch_date)
        if not contacts["ok"]:
            raise ValueError("Faltan contactos de clientes para cerrar la ruta")

        totals = BatchService.compute_totals(db, rutero_id, batch_date)
        batch.total_collected = totals["total_collected"]
        batch.total_payments = totals["total_payments"]
        batch.status = "submitted"
        batch.submitted_at = datetime.utcnow()

        db.commit()
        db.refresh(batch)
        return batch

    @staticmethod
    def approve_close(db: Session, batch_id: int, supervisor_id: int) -> DailyBatch:
        batch = db.query(DailyBatch).filter(DailyBatch.id == batch_id).first()
        if not batch:
            raise ValueError("Batch no encontrado")
        if batch.status not in ["submitted"]:
            return batch

        batch.status = "approved"
        batch.approved_at = datetime.utcnow()
        batch.approved_by = supervisor_id
        db.commit()
        db.refresh(batch)
        return batch

    @staticmethod
    def confirm_handoff(
        db: Session,
        batch_id: int,
        actor_id: int,
        actor_role: str,
        lat: float,
        lng: float
    ) -> BatchHandoff:
        batch = db.query(DailyBatch).filter(DailyBatch.id == batch_id).first()
        if not batch:
            raise ValueError("Batch no encontrado")
        if batch.status not in ["approved", "handed_off"]:
            raise ValueError("Batch no está aprobado para entrega")

        handoff = db.query(BatchHandoff).filter(BatchHandoff.batch_id == batch_id).first()
        if not handoff:
            handoff = BatchHandoff(
                batch_id=batch_id,
                rutero_id=batch.rutero_id,
                driver_id=batch.driver_id
            )
            db.add(handoff)
            db.commit()
            db.refresh(handoff)

        now = datetime.utcnow()

        if actor_role == "collector":
            if actor_id != batch.rutero_id:
                raise ValueError("Rutero no coincide con batch")
            handoff.rutero_lat = lat
            handoff.rutero_lng = lng
            handoff.rutero_confirmed_at = now
        elif actor_role == "driver":
            if not batch.driver_id:
                raise ValueError("Batch sin driver asignado")
            if actor_id != batch.driver_id:
                raise ValueError("Driver no coincide con batch")
            handoff.driver_lat = lat
            handoff.driver_lng = lng
            handoff.driver_confirmed_at = now
        else:
            raise ValueError("Rol inválido para handoff")

        # If both confirmed, validate window and distance
        if handoff.rutero_confirmed_at and handoff.driver_confirmed_at:
            first = min(handoff.rutero_confirmed_at, handoff.driver_confirmed_at)
            window_ok = now <= first + timedelta(minutes=BatchService.HANDOFF_WINDOW_MIN)

            if handoff.rutero_lat is None or handoff.driver_lat is None:
                distance_ok = False
            else:
                distance = BatchService._distance_m(
                    handoff.rutero_lat, handoff.rutero_lng,
                    handoff.driver_lat, handoff.driver_lng
                )
                distance_ok = distance <= BatchService.HANDOFF_MAX_DISTANCE_M

            if not window_ok or not distance_ok:
                handoff.status = "blocked"
                handoff.blocked_reason = "GPS mismatch o ventana expirada"
            else:
                handoff.status = "confirmed"
                batch.status = "handed_off"

        db.commit()
        db.refresh(handoff)
        return handoff

    @staticmethod
    def supervisor_override(db: Session, batch_id: int, supervisor_id: int, reason: str) -> BatchHandoff:
        handoff = db.query(BatchHandoff).filter(BatchHandoff.batch_id == batch_id).first()
        if not handoff:
            raise ValueError("Handoff no encontrado")

        handoff.status = "overridden"
        handoff.override_by = supervisor_id
        handoff.override_reason = reason
        handoff.override_at = datetime.utcnow()

        batch = db.query(DailyBatch).filter(DailyBatch.id == batch_id).first()
        if batch:
            batch.status = "handed_off"

        db.commit()
        db.refresh(handoff)
        return handoff

    @staticmethod
    def office_close(db: Session, close_date: date, admin_id: int) -> OfficeClose:
        existing = db.query(OfficeClose).filter(OfficeClose.close_date == close_date).first()
        if existing:
            return existing

        batches = db.query(DailyBatch).filter(
            DailyBatch.batch_date == close_date
        ).all()

        total_amount = sum(b.total_collected for b in batches)
        total_batches = len(batches)

        close = OfficeClose(
            close_date=close_date,
            total_batches=total_batches,
            total_amount=total_amount,
            closed_by=admin_id
        )
        db.add(close)
        db.commit()
        db.refresh(close)
        return close
