from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user, get_password_hash
from app.models.user import User
from app.models.organization import Organization
from app.models.client import Client
from app.models.loan import Loan

router = APIRouter()


# ============ Schemas ============

class OrganizationCreate(BaseModel):
    name: str
    rnc: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    plan: str = "basic"


class OrganizationUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    logo_url: Optional[str] = None
    default_tasa_diaria: Optional[float] = None
    default_tasa_semanal: Optional[float] = None
    default_tasa_quincenal: Optional[float] = None
    default_tasa_mensual: Optional[float] = None


class OrganizationResponse(BaseModel):
    id: int
    name: str
    rnc: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    address: Optional[str]
    logo_url: Optional[str]
    plan: str
    is_active: bool
    credit_bureau_access: bool
    bot_enabled: bool
    max_users: int
    max_clients: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


class UserInvite(BaseModel):
    email: EmailStr
    username: str
    password: str
    full_name: Optional[str] = None
    role: str = "agent"


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    full_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ============ Organization Endpoints ============

@router.get("/current", response_model=OrganizationResponse)
def get_current_organization(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get the current user's organization.
    """
    if not current_user.organization_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    org = db.query(Organization).filter(
        Organization.id == current_user.organization_id
    ).first()

    if not org:
        raise HTTPException(status_code=404, detail="Organizacion no encontrada")

    return org


@router.put("/current", response_model=OrganizationResponse)
def update_current_organization(
    data: OrganizationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update the current user's organization.
    Requires admin role.
    """
    if current_user.role not in ['admin', 'super_admin']:
        raise HTTPException(status_code=403, detail="Requires admin role")

    if not current_user.organization_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    org = db.query(Organization).filter(
        Organization.id == current_user.organization_id
    ).first()

    if not org:
        raise HTTPException(status_code=404, detail="Organizacion no encontrada")

    # Update fields
    update_data = data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(org, field, value)

    db.commit()
    db.refresh(org)

    return org


@router.get("/stats")
def get_organization_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get statistics for the current organization.
    """
    from sqlalchemy import func

    org_id = current_user.organization_id
    if not org_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    # Count users
    total_users = db.query(func.count(User.id)).filter(
        User.organization_id == org_id
    ).scalar()

    # Count clients
    total_clients = db.query(func.count(Client.id)).filter(
        Client.organization_id == org_id
    ).scalar()

    # Count loans by status
    loan_stats = db.query(
        Loan.estado,
        func.count(Loan.id),
        func.sum(Loan.monto)
    ).filter(
        Loan.organization_id == org_id
    ).group_by(Loan.estado).all()

    loans_by_status = {}
    total_loans = 0
    total_amount = 0

    for status, count, amount in loan_stats:
        loans_by_status[status] = {
            "count": count,
            "amount": float(amount or 0)
        }
        total_loans += count
        total_amount += float(amount or 0)

    # Active loans summary
    active_loans = db.query(
        func.count(Loan.id),
        func.sum(Loan.monto),
        func.sum(Loan.monto_pagado)
    ).filter(
        Loan.organization_id == org_id,
        Loan.estado.in_(['activo', 'atrasado'])
    ).first()

    return {
        "total_users": total_users,
        "total_clients": total_clients,
        "total_loans": total_loans,
        "total_loan_amount": total_amount,
        "loans_by_status": loans_by_status,
        "active_loans": {
            "count": active_loans[0] or 0,
            "total_amount": float(active_loans[1] or 0),
            "amount_paid": float(active_loans[2] or 0)
        }
    }


# ============ User Management ============

@router.get("/users", response_model=List[UserResponse])
def get_organization_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all users in the organization.
    Requires admin or supervisor role.
    """
    if current_user.role not in ['admin', 'super_admin', 'supervisor']:
        raise HTTPException(status_code=403, detail="Requires admin role")

    org_id = current_user.organization_id
    if not org_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    users = db.query(User).filter(
        User.organization_id == org_id
    ).order_by(User.created_at.desc()).all()

    return users


@router.post("/users", response_model=UserResponse)
def invite_user(
    data: UserInvite,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Invite a new user to the organization.
    Requires admin role.
    """
    if current_user.role not in ['admin', 'super_admin']:
        raise HTTPException(status_code=403, detail="Requires admin role")

    org_id = current_user.organization_id
    if not org_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    # Check organization limits
    org = db.query(Organization).filter(Organization.id == org_id).first()
    current_users = db.query(User).filter(User.organization_id == org_id).count()

    if org.max_users and current_users >= org.max_users:
        raise HTTPException(
            status_code=400,
            detail=f"Limite de usuarios alcanzado ({org.max_users})"
        )

    # Check if email/username exists
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email ya registrado")

    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=400, detail="Username ya existe")

    # Validate role
    valid_roles = ['agent', 'collector', 'admin', 'supervisor', 'driver']
    if current_user.role != 'super_admin':
        valid_roles.remove('admin')

    if data.role not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Rol invalido. Usar: {valid_roles}")

    # Create user
    user = User(
        organization_id=org_id,
        email=data.email,
        username=data.username,
        hashed_password=get_password_hash(data.password),
        full_name=data.full_name,
        role=data.role
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update a user in the organization.
    Requires admin role.
    """
    if current_user.role not in ['admin', 'super_admin']:
        raise HTTPException(status_code=403, detail="Requires admin role")

    org_id = current_user.organization_id
    if not org_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    user = db.query(User).filter(
        User.id == user_id,
        User.organization_id == org_id
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    # Can't modify yourself
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="No puede modificarse a si mismo")

    # Update fields
    if role is not None:
        valid_roles = ['agent', 'collector', 'admin', 'supervisor', 'driver']
        if role not in valid_roles:
            raise HTTPException(status_code=400, detail=f"Rol invalido. Usar: {valid_roles}")
        user.role = role

    if is_active is not None:
        user.is_active = is_active

    db.commit()
    db.refresh(user)

    return {"message": "Usuario actualizado", "user": user}


@router.delete("/users/{user_id}")
def remove_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Remove a user from the organization.
    Requires admin role.
    """
    if current_user.role not in ['admin', 'super_admin']:
        raise HTTPException(status_code=403, detail="Requires admin role")

    org_id = current_user.organization_id
    if not org_id:
        raise HTTPException(
            status_code=400,
            detail="Usuario no asociado a una organizacion"
        )

    user = db.query(User).filter(
        User.id == user_id,
        User.organization_id == org_id
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="No puede eliminarse a si mismo")

    # Soft delete - just deactivate
    user.is_active = False
    db.commit()

    return {"message": "Usuario eliminado"}


# ============ Super Admin Only ============

@router.post("/", response_model=OrganizationResponse)
def create_organization(
    data: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new organization.
    Super admin only.
    """
    if current_user.role != 'super_admin':
        raise HTTPException(status_code=403, detail="Requires super_admin role")

    # Check RNC uniqueness
    if data.rnc:
        if db.query(Organization).filter(Organization.rnc == data.rnc).first():
            raise HTTPException(status_code=400, detail="RNC ya registrado")

    org = Organization(
        name=data.name,
        rnc=data.rnc,
        phone=data.phone,
        email=data.email,
        address=data.address,
        plan=data.plan
    )

    db.add(org)
    db.commit()
    db.refresh(org)

    return org


@router.get("/all", response_model=List[OrganizationResponse])
def list_all_organizations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all organizations.
    Super admin only.
    """
    if current_user.role != 'super_admin':
        raise HTTPException(status_code=403, detail="Requires super_admin role")

    orgs = db.query(Organization).order_by(Organization.created_at.desc()).all()
    return orgs


@router.put("/{org_id}/plan")
def update_organization_plan(
    org_id: int,
    plan: str,
    max_users: Optional[int] = None,
    max_clients: Optional[int] = None,
    credit_bureau_access: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update organization plan and limits.
    Super admin only.
    """
    if current_user.role != 'super_admin':
        raise HTTPException(status_code=403, detail="Requires super_admin role")

    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organizacion no encontrada")

    org.plan = plan

    if max_users is not None:
        org.max_users = max_users

    if max_clients is not None:
        org.max_clients = max_clients

    if credit_bureau_access is not None:
        org.credit_bureau_access = credit_bureau_access

    db.commit()

    return {"message": "Plan actualizado", "organization": org}
