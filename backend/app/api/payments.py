from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.loan import Loan
from app.models.payment import Payment, PaymentSchedule
from app.services.loan_service import LoanService


def _distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    from math import radians, sin, cos, sqrt, atan2
    r = 6371000
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return r * c

router = APIRouter()


class PaymentCreate(BaseModel):
    loan_id: int
    monto: float
    metodo: str = "efectivo"  # efectivo, transferencia, deposito
    referencia: Optional[str] = None
    notas: Optional[str] = None
    gps_lat: Optional[float] = None
    gps_lng: Optional[float] = None
    gps_accuracy: Optional[float] = None
    gps_note: Optional[str] = None
    source: Optional[str] = "online"


class PaymentResponse(BaseModel):
    id: int
    loan_id: int
    monto: float
    monto_mora: float
    metodo: str
    referencia: Optional[str]
    fecha_pago: datetime

    class Config:
        from_attributes = True


@router.post("/", response_model=dict)
def register_payment(
    data: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Registra un pago para un préstamo"""
    if current_user.role not in ["collector", "admin", "super_admin", "supervisor"]:
        raise HTTPException(status_code=403, detail="No autorizado para registrar pagos")
    # Block if rutero is on hold
    from app.models.dispute import RuteroHold
    if current_user.role == "collector":
        hold = db.query(RuteroHold).filter(
            RuteroHold.rutero_id == current_user.id,
            RuteroHold.status == "active"
        ).first()
        if hold:
            raise HTTPException(status_code=403, detail="Rutero en investigacion - pagos bloqueados")
    # Prevent payments after office close
    from app.models.batch import OfficeClose
    from datetime import date as dt_date
    office_closed = db.query(OfficeClose).filter(
        OfficeClose.close_date == dt_date.today()
    ).first()
    if office_closed and current_user.role not in ["admin", "super_admin"]:
        raise HTTPException(status_code=403, detail="Día cerrado por oficina")

    # GPS validation for rutero (flag + note required when off-gps or missing)
    if current_user.role == "collector":
        loan = db.query(Loan).filter(Loan.id == data.loan_id).first()
        if not loan:
            raise HTTPException(status_code=404, detail="Préstamo no encontrado")
        client = loan.client

        gps_missing = data.gps_lat is None or data.gps_lng is None
        if gps_missing:
            if not data.gps_note:
                raise HTTPException(status_code=400, detail="Nota requerida sin GPS")
        elif client and client.gps_lat is not None and client.gps_lng is not None:
            distance = _distance_m(client.gps_lat, client.gps_lng, data.gps_lat, data.gps_lng)
            if distance > 150 and not data.gps_note:
                raise HTTPException(status_code=400, detail="Nota requerida por pago fuera de GPS")
        else:
            if not data.gps_note:
                raise HTTPException(status_code=400, detail="Nota requerida sin ubicación del cliente")
    result = LoanService.register_payment(
        db=db,
        loan_id=data.loan_id,
        monto=data.monto,
        metodo=data.metodo,
        user_id=current_user.id,
        referencia=data.referencia,
        gps_lat=data.gps_lat,
        gps_lng=data.gps_lng,
        gps_accuracy=data.gps_accuracy,
        gps_note=data.gps_note,
        source=data.source or "online",
        notas=data.notas
    )

    if not result['success']:
        raise HTTPException(status_code=400, detail=result['error'])

    # Emit receipt
    from app.services.receipt_service import ReceiptService
    receipt = ReceiptService.issue_receipt(db, result["payment_id"], data.monto)

    # Deliver receipt (WhatsApp -> SMS fallback)
    try:
        from app.services.receipt_delivery_service import ReceiptDeliveryService
        loan = db.query(Loan).filter(Loan.id == data.loan_id).first()
        if loan and loan.client:
            ReceiptDeliveryService.deliver_receipt(db, receipt, loan.client, data.monto)
    except Exception:
        pass

    from app.services.audit_service import AuditService
    AuditService.safe_log(
        db=db,
        action="payment.create",
        entity_type="payment",
        entity_id=result["payment_id"],
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        gps_lat=data.gps_lat,
        gps_lng=data.gps_lng,
        metadata={
            "amount": data.monto,
            "method": data.metodo
        }
    )

    return {
        **result,
        "receipt": {
            "number": receipt.number,
            "verification_hash": receipt.verification_hash
        }
    }


@router.get("/loan/{loan_id}", response_model=List[PaymentResponse])
def get_payments_by_loan(
    loan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene pagos de un préstamo"""
    loan = db.query(Loan).filter(Loan.id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")
    if current_user.role == "collector":
        from app.models.batch import RouteAssignment
        assigned = db.query(RouteAssignment).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.client_id == loan.client_id,
            RouteAssignment.active == True
        ).first()
        if not assigned:
            raise HTTPException(status_code=403, detail="No autorizado")

    from app.models.payment_void import PaymentVoid
    voided = db.query(PaymentVoid.payment_id).subquery()
    payments = db.query(Payment).filter(
        Payment.loan_id == loan_id,
        ~Payment.id.in_(voided)
    ).order_by(Payment.fecha_pago.desc()).all()

    return payments


@router.get("/schedule/{loan_id}")
def get_payment_schedule(
    loan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene calendario de pagos de un préstamo"""
    loan = db.query(Loan).filter(Loan.id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")
    if current_user.role == "collector":
        from app.models.batch import RouteAssignment
        assigned = db.query(RouteAssignment).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.client_id == loan.client_id,
            RouteAssignment.active == True
        ).first()
        if not assigned:
            raise HTTPException(status_code=403, detail="No autorizado")

    schedule = db.query(PaymentSchedule).filter(
        PaymentSchedule.loan_id == loan_id
    ).order_by(PaymentSchedule.numero_cuota).all()

    today = date.today()
    result = []

    for s in schedule:
        dias_atraso = 0
        estado = 'pendiente'

        if s.pagado:
            estado = 'pagado'
        elif s.fecha_vencimiento < today:
            dias_atraso = (today - s.fecha_vencimiento).days
            estado = 'vencido'

        result.append({
            'id': s.id,
            'numero_cuota': s.numero_cuota,
            'fecha_vencimiento': s.fecha_vencimiento.isoformat(),
            'monto': s.monto,
            'pagado': s.pagado,
            'fecha_pago': s.fecha_pago.isoformat() if s.fecha_pago else None,
            'mora_aplicada': s.mora_aplicada,
            'monto_mora': s.monto_mora or 0,
            'dias_atraso': dias_atraso,
            'estado': estado,
            'total': s.monto + (s.monto_mora or 0)
        })

    return {
        'loan_id': loan_id,
        'frecuencia': loan.frecuencia,
        'cuota_base': loan.cuota,
        'total_cuotas': len(schedule),
        'pagadas': len([s for s in schedule if s.pagado]),
        'pendientes': len([s for s in schedule if not s.pagado]),
        'schedule': result
    }


@router.get("/today")
def get_payments_today(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene pagos registrados hoy"""
    today = date.today()

    from app.models.payment_void import PaymentVoid
    voided = db.query(PaymentVoid.payment_id).subquery()
    query = db.query(Payment).filter(
        Payment.fecha_pago >= datetime.combine(today, datetime.min.time()),
        ~Payment.id.in_(voided)
    )
    if current_user.role == "collector":
        query = query.filter(Payment.received_by == current_user.id)
    payments = query.order_by(Payment.fecha_pago.desc()).all()

    total = sum(p.monto for p in payments)
    total_mora = sum(p.monto_mora for p in payments)

    return {
        'fecha': today.isoformat(),
        'cantidad': len(payments),
        'total_recaudado': total,
        'total_mora': total_mora,
        'pagos': [{
            'id': p.id,
            'loan_id': p.loan_id,
            'monto': p.monto,
            'monto_mora': p.monto_mora,
            'metodo': p.metodo,
            'hora': p.fecha_pago.strftime('%H:%M')
        } for p in payments]
    }


@router.get("/due-today")
def get_due_today(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene cuotas que vencen hoy"""
    today = date.today()

    due_query = db.query(PaymentSchedule).filter(
        PaymentSchedule.fecha_vencimiento == today,
        PaymentSchedule.pagado == False
    )
    if current_user.role == "collector":
        from app.models.batch import RouteAssignment
        assigned = db.query(RouteAssignment.client_id).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.active == True
        ).subquery()
        due_query = due_query.join(Loan).filter(Loan.client_id.in_(assigned))
    due = due_query.all()

    result = []
    for d in due:
        loan = db.query(Loan).filter(Loan.id == d.loan_id).first()
        if loan:
            result.append({
                'schedule_id': d.id,
                'loan_id': d.loan_id,
                'cliente_id': loan.client_id,
                'cliente_nombre': f"{loan.client.nombre} {loan.client.apellido}",
                'telefono': loan.client.telefono,
                'cuota': d.numero_cuota,
                'monto': d.monto
            })

    return {
        'fecha': today.isoformat(),
        'cantidad': len(result),
        'total': sum(r['monto'] for r in result),
        'cuotas': result
    }


@router.get("/overdue")
def get_overdue_payments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene cuotas vencidas no pagadas"""
    today = date.today()

    overdue_query = db.query(PaymentSchedule).filter(
        PaymentSchedule.fecha_vencimiento < today,
        PaymentSchedule.pagado == False
    )
    if current_user.role == "collector":
        from app.models.batch import RouteAssignment
        assigned = db.query(RouteAssignment.client_id).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.active == True
        ).subquery()
        overdue_query = overdue_query.join(Loan).filter(Loan.client_id.in_(assigned))
    overdue = overdue_query.order_by(PaymentSchedule.fecha_vencimiento).all()

    result = []
    for d in overdue:
        loan = db.query(Loan).filter(Loan.id == d.loan_id).first()
        if loan:
            dias_atraso = (today - d.fecha_vencimiento).days
            result.append({
                'schedule_id': d.id,
                'loan_id': d.loan_id,
                'cliente_id': loan.client_id,
                'cliente_nombre': f"{loan.client.nombre} {loan.client.apellido}",
                'telefono': loan.client.telefono,
                'cuota': d.numero_cuota,
                'monto': d.monto,
                'mora': d.monto_mora or 0,
                'dias_atraso': dias_atraso,
                'fecha_vencimiento': d.fecha_vencimiento.isoformat()
            })

    return {
        'total_vencidas': len(result),
        'monto_total': sum(r['monto'] for r in result),
        'mora_total': sum(r['mora'] for r in result),
        'cuotas': result
    }
