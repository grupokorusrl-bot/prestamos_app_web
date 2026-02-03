from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import date

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.loan import Loan, LoanConfig
from app.models.client import Client
from app.services.loan_service import LoanService
from app.services.mora_service import MoraService
from app.models.batch import RouteAssignment

router = APIRouter()


# ============== Schemas ==============

class LoanCalculateRequest(BaseModel):
    monto: float
    frecuencia: str  # diaria, semanal, quincenal, mensual
    periodos: Optional[int] = None  # Personalizable
    tasa: Optional[float] = None    # Personalizable (porcentaje, ej: 3 para 3%)


class LoanCreateRequest(BaseModel):
    client_id: int
    monto: float
    frecuencia: str
    tipo_prestamo: Optional[str] = "consumo"
    periodos: Optional[int] = None
    tasa: Optional[float] = None
    mora_tasa: Optional[float] = None
    mora_dias_gracia: Optional[int] = None
    fecha_inicio: Optional[date] = None
    notas: Optional[str] = None


class LoanConfigUpdate(BaseModel):
    tasa_diaria: Optional[float] = None
    tasa_semanal: Optional[float] = None
    tasa_quincenal: Optional[float] = None
    tasa_mensual: Optional[float] = None
    periodos_diarios: Optional[int] = None
    periodos_semanales: Optional[int] = None
    periodos_quincenales: Optional[int] = None
    periodos_mensuales: Optional[int] = None
    mora_tasa_default: Optional[float] = None
    mora_dias_gracia_default: Optional[int] = None
    monto_minimo: Optional[float] = None
    monto_maximo: Optional[float] = None


class LoanResponse(BaseModel):
    id: int
    client_id: int
    tipo_prestamo: Optional[str]
    monto: float
    tasa_interes: float
    frecuencia: str
    periodos: int
    cuota: float
    interes_total: float
    total_pagar: float
    fecha_inicio: date
    fecha_fin: date
    estado: str
    monto_pagado: float
    mora_acumulada: float
    mora_tasa: Optional[float]
    mora_dias_gracia: Optional[int]
    cuotas_pagadas: int
    cuotas_vencidas: int
    notas: Optional[str]

    class Config:
        from_attributes = True


# ============== Endpoints de Configuración ==============

@router.get("/config")
def get_loan_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene la configuración actual de préstamos"""
    config = LoanService.get_config(db)
    return {
        "tasas": {
            "diaria": config.tasa_diaria,
            "semanal": config.tasa_semanal,
            "quincenal": config.tasa_quincenal,
            "mensual": config.tasa_mensual
        },
        "periodos": {
            "diarios": config.periodos_diarios,
            "semanales": config.periodos_semanales,
            "quincenales": config.periodos_quincenales,
            "mensuales": config.periodos_mensuales
        },
        "mora": {
            "tasa_default": config.mora_tasa_default,
            "dias_gracia_default": config.mora_dias_gracia_default
        },
        "montos": {
            "minimo": config.monto_minimo,
            "maximo": config.monto_maximo
        }
    }


@router.put("/config")
def update_loan_config(
    data: LoanConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Actualiza la configuración de préstamos (admin)"""
    config = LoanService.update_config(
        db=db,
        user_id=current_user.id,
        **data.dict(exclude_unset=True)
    )
    return {"message": "Configuración actualizada", "config": get_loan_config(db, current_user)}


@router.get("/frequencies")
def get_frequencies(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene las frecuencias disponibles con sus configuraciones"""
    return LoanService.get_available_frequencies(db)


# ============== Endpoints de Préstamos ==============

@router.post("/calculate")
def calculate_loan(
    data: LoanCalculateRequest,
    db: Session = Depends(get_db)
):
    """
    Calcula los detalles de un préstamo sin crearlo.
    Permite personalizar tasa y períodos, o usar valores por defecto.
    """
    result = LoanService.calculate(
        db=db,
        monto=data.monto,
        frecuencia=data.frecuencia,
        periodos=data.periodos,
        tasa=data.tasa
    )
    if 'error' in result:
        raise HTTPException(status_code=400, detail=result['error'])
    return result


@router.post("/", response_model=dict)
def create_loan(
    data: LoanCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Crea un nuevo préstamo con opciones personalizables"""
    result = LoanService.create_loan(
        db=db,
        client_id=data.client_id,
        monto=data.monto,
        frecuencia=data.frecuencia,
        user_id=current_user.id,
        fecha_inicio=data.fecha_inicio,
        tipo_prestamo=data.tipo_prestamo,
        periodos=data.periodos,
        tasa=data.tasa,
        mora_tasa=data.mora_tasa,
        mora_dias_gracia=data.mora_dias_gracia,
        notas=data.notas
    )

    if not result.get('success'):
        raise HTTPException(status_code=400, detail=result.get('error'))

    return result


@router.get("/", response_model=List[LoanResponse])
def get_loans(
    estado: Optional[str] = None,
    client_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Lista préstamos con filtros opcionales"""
    query = db.query(Loan)

    if current_user.role == "collector":
        assigned = db.query(RouteAssignment.client_id).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.active == True
        ).subquery()
        query = query.filter(Loan.client_id.in_(assigned))

    if estado:
        query = query.filter(Loan.estado == estado)
    if client_id:
        query = query.filter(Loan.client_id == client_id)

    loans = query.order_by(Loan.created_at.desc()).offset(skip).limit(limit).all()
    return loans


@router.get("/active", response_model=List[LoanResponse])
def get_active_loans(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene préstamos activos"""
    query = db.query(Loan).filter(
        Loan.estado.in_(['activo', 'atrasado'])
    )
    if current_user.role == "collector":
        assigned = db.query(RouteAssignment.client_id).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.active == True
        ).subquery()
        query = query.filter(Loan.client_id.in_(assigned))
    loans = query.order_by(Loan.fecha_inicio.desc()).all()
    return loans


@router.get("/overdue", response_model=List[LoanResponse])
def get_overdue_loans(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene préstamos vencidos"""
    query = db.query(Loan).filter(
        Loan.estado.in_(['vencido', 'en_cobro'])
    )
    if current_user.role == "collector":
        assigned = db.query(RouteAssignment.client_id).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.active == True
        ).subquery()
        query = query.filter(Loan.client_id.in_(assigned))
    loans = query.order_by(Loan.cuotas_vencidas.desc()).all()
    return loans


@router.get("/collection")
def get_loans_for_collection(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene préstamos que requieren cobro"""
    result = LoanService.get_loans_for_collection(db)
    if current_user.role == "collector":
        # Filter by assigned clients
        assigned_ids = db.query(RouteAssignment.client_id).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.active == True
        ).all()
        allowed = {cid for (cid,) in assigned_ids}
        result = [r for r in result if r['client_id'] in allowed]
    return result


@router.get("/{loan_id}")
def get_loan(
    loan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene detalles de un préstamo"""
    summary = LoanService.get_loan_summary(db, loan_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")

    loan = summary['loan']
    if current_user.role == "collector":
        assigned = db.query(RouteAssignment).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.client_id == loan.client_id,
            RouteAssignment.active == True
        ).first()
        if not assigned:
            raise HTTPException(status_code=403, detail="No autorizado")

    return {
        "loan": {
            "id": loan.id,
            "client_id": loan.client_id,
            "client_name": f"{loan.client.nombre} {loan.client.apellido}",
            "client_phone": loan.client.telefono,
            "tipo_prestamo": loan.tipo_prestamo,
            "monto": loan.monto,
            "tasa_interes": loan.tasa_interes,
            "frecuencia": loan.frecuencia,
            "periodos": loan.periodos,
            "cuota": loan.cuota,
            "interes_total": loan.interes_total,
            "total_pagar": loan.total_pagar,
            "fecha_inicio": loan.fecha_inicio,
            "fecha_fin": loan.fecha_fin,
            "estado": loan.estado,
            "monto_pagado": loan.monto_pagado,
            "mora_acumulada": loan.mora_acumulada,
            "mora_tasa": loan.mora_tasa,
            "mora_dias_gracia": loan.mora_dias_gracia,
            "notas": loan.notas
        },
        "summary": {
            "total_cuotas": summary['total_cuotas'],
            "cuotas_pagadas": summary['cuotas_pagadas'],
            "cuotas_vencidas": summary['cuotas_vencidas'],
            "cuotas_pendientes": summary['cuotas_pendientes'],
            "monto_vencido": summary['monto_vencido'],
            "monto_pendiente": summary['monto_pendiente'],
            "mora_total": summary['mora_total'],
            "deuda_total": summary['deuda_total']
        },
        "schedule": [{
            "numero": s.numero_cuota,
            "fecha_vencimiento": s.fecha_vencimiento,
            "monto": s.monto,
            "monto_mora": s.monto_mora or 0,
            "pagado": s.pagado,
            "fecha_pago": s.fecha_pago
        } for s in summary['schedule']]
    }


@router.get("/{loan_id}/mora")
def get_loan_mora(
    loan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene información de mora de un préstamo"""
    if current_user.role == "collector":
        loan = db.query(Loan).filter(Loan.id == loan_id).first()
        if not loan:
            raise HTTPException(status_code=404, detail="Préstamo no encontrado")
        assigned = db.query(RouteAssignment).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.client_id == loan.client_id,
            RouteAssignment.active == True
        ).first()
        if not assigned:
            raise HTTPException(status_code=403, detail="No autorizado")
    result = MoraService.calculate_mora_for_loan(db, loan_id)
    if 'error' in result:
        raise HTTPException(status_code=404, detail=result['error'])
    return result


@router.post("/{loan_id}/apply-mora")
def apply_mora(
    loan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Aplica mora a un préstamo"""
    result = MoraService.apply_mora(db, loan_id)
    if 'error' in result:
        raise HTTPException(status_code=400, detail=result['error'])
    return result


@router.put("/{loan_id}/status")
def update_loan_status(
    loan_id: int,
    status: str = Query(..., description="Nuevo estado del préstamo"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Actualiza el estado de un préstamo manualmente"""
    loan = db.query(Loan).filter(Loan.id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")

    valid_states = ['pendiente', 'aprobado', 'activo', 'atrasado', 'vencido', 'en_cobro', 'pagado', 'cancelado']
    if status not in valid_states:
        raise HTTPException(status_code=400, detail=f"Estado inválido. Use: {', '.join(valid_states)}")

    loan.estado = status
    db.commit()

    return {"message": f"Estado actualizado a '{status}'", "loan_id": loan_id}
