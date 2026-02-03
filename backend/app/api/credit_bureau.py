from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.credit_bureau import SharedCedulaRegistry, CreditBureauQuery
from app.services.credit_bureau_service import CreditBureauService
from app.services.approval_engine_service import ApprovalEngineService

router = APIRouter()


# ============ Schemas ============

class CedulaLookupRequest(BaseModel):
    cedula: str = Field(..., min_length=11, max_length=13)


class PreApprovalRequest(BaseModel):
    cedula: str = Field(..., min_length=11, max_length=13)
    requested_amount: float = Field(..., gt=0)
    income: Optional[float] = None
    frecuencia: Optional[str] = None


class NetworkProfileResponse(BaseModel):
    cedula: str
    nombre: Optional[str]
    dgii_verified: bool
    estado_dgii: Optional[str]
    in_network: bool
    network_score: Optional[int]
    risk_level: Optional[str]
    total_lenders: int
    active_loans: int
    completed_loans: int
    defaulted_loans: int
    on_time_rate: float
    first_seen: Optional[str]
    last_activity: Optional[str]
    history_summary: List[Dict]
    recommendation: Optional[Dict]
    message: Optional[str] = None


class PreQualificationResponse(BaseModel):
    qualified: bool
    max_amount: float
    risk_tier: Optional[str] = None
    network_score: Optional[int] = None
    message: str


class ApprovalResponse(BaseModel):
    approved: bool
    requested_amount: float
    approved_amount: float
    reason: str
    risk_tier: str
    network_score: Optional[int]
    on_time_rate: Optional[float]
    active_loans_in_network: int
    total_lenders: int
    requires_manual_review: bool
    suggested_terms: List[Dict]
    conditions: List[str]


class QueryHistoryResponse(BaseModel):
    id: int
    cedula: str
    query_type: str
    found_in_network: bool
    network_score_at_query: Optional[int]
    risk_level_at_query: Optional[str]
    queried_at: datetime

    class Config:
        from_attributes = True


# ============ Endpoints ============

@router.post("/lookup", response_model=NetworkProfileResponse)
def lookup_cedula(
    request: CedulaLookupRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Look up a cedula in the network credit bureau.
    Returns anonymized credit profile from all lenders.
    """
    # Normalize cedula
    cedula = request.cedula.replace("-", "").strip()
    if len(cedula) == 11:
        cedula = f"{cedula[:3]}-{cedula[3:10]}-{cedula[10]}"

    # Get organization from user
    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    # Get network profile
    profile = CreditBureauService.get_network_profile(
        db, cedula, organization_id, log_query=True
    )

    # Update query log with user
    query = db.query(CreditBureauQuery).filter(
        CreditBureauQuery.cedula == cedula,
        CreditBureauQuery.organization_id == organization_id
    ).order_by(CreditBureauQuery.queried_at.desc()).first()

    if query:
        query.user_id = current_user.id
        db.commit()

    return profile


@router.post("/pre-qualify", response_model=PreQualificationResponse)
def pre_qualify(
    request: CedulaLookupRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Quick pre-qualification check.
    Returns max amount a client could be approved for without full application.
    """
    cedula = request.cedula.replace("-", "").strip()
    if len(cedula) == 11:
        cedula = f"{cedula[:3]}-{cedula[3:10]}-{cedula[10]}"

    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    result = ApprovalEngineService.pre_qualify(db, cedula, organization_id)
    return result


@router.post("/calculate-approval", response_model=ApprovalResponse)
def calculate_approval(
    request: PreApprovalRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Calculate full loan approval decision.
    Returns approved amount, terms, and conditions.
    """
    cedula = request.cedula.replace("-", "").strip()
    if len(cedula) == 11:
        cedula = f"{cedula[:3]}-{cedula[3:10]}-{cedula[10]}"

    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    result = ApprovalEngineService.calculate_approval(
        db=db,
        cedula=cedula,
        requested_amount=request.requested_amount,
        organization_id=organization_id,
        income=request.income,
        frecuencia=request.frecuencia
    )

    return result


@router.get("/query-history", response_model=List[QueryHistoryResponse])
def get_query_history(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get history of credit bureau queries for the organization.
    """
    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    queries = db.query(CreditBureauQuery).filter(
        CreditBureauQuery.organization_id == organization_id
    ).order_by(
        CreditBureauQuery.queried_at.desc()
    ).limit(limit).all()

    return queries


@router.get("/stats")
def get_bureau_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get credit bureau usage statistics for the organization.
    """
    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    from sqlalchemy import func
    from datetime import date, timedelta

    today = date.today()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)

    # Total queries
    total_queries = db.query(func.count(CreditBureauQuery.id)).filter(
        CreditBureauQuery.organization_id == organization_id
    ).scalar()

    # Queries this week
    week_queries = db.query(func.count(CreditBureauQuery.id)).filter(
        CreditBureauQuery.organization_id == organization_id,
        func.date(CreditBureauQuery.queried_at) >= week_ago
    ).scalar()

    # Queries this month
    month_queries = db.query(func.count(CreditBureauQuery.id)).filter(
        CreditBureauQuery.organization_id == organization_id,
        func.date(CreditBureauQuery.queried_at) >= month_ago
    ).scalar()

    # Found in network rate
    found_in_network = db.query(func.count(CreditBureauQuery.id)).filter(
        CreditBureauQuery.organization_id == organization_id,
        CreditBureauQuery.found_in_network == True
    ).scalar()

    found_rate = (found_in_network / total_queries * 100) if total_queries > 0 else 0

    # Network totals
    total_cedulas = db.query(func.count(SharedCedulaRegistry.id)).scalar()

    return {
        "total_queries": total_queries,
        "queries_this_week": week_queries,
        "queries_this_month": month_queries,
        "found_in_network_rate": round(found_rate, 1),
        "network_total_cedulas": total_cedulas
    }


@router.get("/risk-distribution")
def get_risk_distribution(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get distribution of risk levels in the network.
    """
    from sqlalchemy import func

    distribution = db.query(
        SharedCedulaRegistry.network_risk_level,
        func.count(SharedCedulaRegistry.id)
    ).group_by(
        SharedCedulaRegistry.network_risk_level
    ).all()

    result = {
        "bajo": 0,
        "medio": 0,
        "alto": 0
    }

    for level, count in distribution:
        if level in result:
            result[level] = count

    total = sum(result.values())

    return {
        "distribution": result,
        "total": total,
        "percentages": {
            k: round(v / total * 100, 1) if total > 0 else 0
            for k, v in result.items()
        }
    }
