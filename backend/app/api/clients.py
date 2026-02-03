from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
import os
import uuid
import shutil
import json

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.client import Client
from app.models.reference import Reference
from app.models.batch import RouteAssignment
from app.models.client_location import ClientLocation
from app.services.cedula_service import CedulaService
from app.services.scoring_service import ScoringService

router = APIRouter()

# Directorio para guardar fotos de cédulas
UPLOAD_DIR = "uploads/cedulas"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def _dgii_is_down_error(error: Optional[str]) -> bool:
    if not error:
        return False
    lowered = error.lower()
    return any(
        token in lowered
        for token in [
            "tiempo de espera",
            "no se pudo conectar",
            "error de conexión",
            "estructura de página",
            "no se pudo conectar con dgii"
        ]
    )

# Schemas
class ReferenceCreate(BaseModel):
    nombre: str
    telefono: str
    relacion: str  # familiar, amigo, vecino, trabajo
    parentesco: Optional[str] = None

class ReferenceResponse(BaseModel):
    id: int
    nombre: str
    telefono: str
    relacion: str
    parentesco: Optional[str]

    class Config:
        from_attributes = True

class ClientCreate(BaseModel):
    cedula: str
    nombre: str
    apellido: str
    telefono: str
    telefono_alt: Optional[str] = None
    email: Optional[EmailStr] = None
    direccion: str
    direccion_trabajo: Optional[str] = None
    ocupacion: Optional[str] = None
    ingreso_mensual: Optional[float] = 0
    references: Optional[List[ReferenceCreate]] = []
    gps_lat: Optional[float] = None
    gps_lng: Optional[float] = None
    gps_accuracy: Optional[float] = None

class ClientUpdate(BaseModel):
    nombre: Optional[str] = None
    apellido: Optional[str] = None
    telefono: Optional[str] = None
    telefono_alt: Optional[str] = None
    email: Optional[EmailStr] = None
    direccion: Optional[str] = None
    direccion_trabajo: Optional[str] = None
    ocupacion: Optional[str] = None
    ingreso_mensual: Optional[float] = None

class ClientResponse(BaseModel):
    id: int
    cedula: str
    nombre: str
    apellido: str
    telefono: str
    telefono_alt: Optional[str]
    email: Optional[str]
    direccion: str
    direccion_trabajo: Optional[str]
    ocupacion: Optional[str]
    ingreso_mensual: float
    cedula_verificada: bool
    cedula_verification_status: Optional[str] = None
    cedula_nombre_dgii: Optional[str]
    cedula_foto_frente: Optional[str]
    cedula_foto_reverso: Optional[str]
    gps_lat: Optional[float]
    gps_lng: Optional[float]
    gps_accuracy: Optional[float]
    score_interno: int
    nivel_riesgo: str
    total_prestamos: int
    prestamos_pagados: int
    activo: bool
    bloqueado: bool
    fecha_registro: datetime
    references: List[ReferenceResponse]

    class Config:
        from_attributes = True


# Respuesta de búsqueda con paginación
class ClientSearchResponse(BaseModel):
    total: int
    page: int
    per_page: int
    pages: int
    clients: List[ClientResponse]


@router.post("/", response_model=ClientResponse)
async def create_client(
    client_data: ClientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Crea un nuevo cliente"""
    if current_user.role == "collector":
        raise HTTPException(
            status_code=400,
            detail="Para ruteros use /clients/with-photos"
        )
    if current_user.role not in ["collector", "admin", "super_admin"]:
        raise HTTPException(status_code=403, detail="No autorizado para crear clientes")
    # Validar cédula
    cedula_validation = CedulaService.validate(client_data.cedula)
    if not cedula_validation.get('valid'):
        raise HTTPException(
            status_code=400,
            detail=f"Cédula inválida: {cedula_validation.get('error')}"
        )

    formatted_cedula = cedula_validation['formatted']

    # Verificar si cédula ya existe
    existing = db.query(Client).filter(Client.cedula == formatted_cedula).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Ya existe un cliente con esta cédula"
        )

    # Verificar mínimo 2 referencias
    if len(client_data.references) < 2:
        raise HTTPException(
            status_code=400,
            detail="Se requieren mínimo 2 referencias"
        )

    # Consultar DGII para verificar
    dgii_data = await CedulaService.consultar_dgii(formatted_cedula)
    dgii_success = dgii_data.get('success', False)
    if not dgii_success and not _dgii_is_down_error(dgii_data.get("error")):
        raise HTTPException(status_code=400, detail="DGII no pudo verificar la cédula")
    verification_status = "verified" if dgii_success else "pending"

    # Crear cliente
    client = Client(
        cedula=formatted_cedula,
        nombre=client_data.nombre,
        apellido=client_data.apellido,
        telefono=client_data.telefono,
        telefono_alt=client_data.telefono_alt,
        email=client_data.email,
        direccion=client_data.direccion,
        direccion_trabajo=client_data.direccion_trabajo,
        ocupacion=client_data.ocupacion,
        ingreso_mensual=client_data.ingreso_mensual or 0,
        cedula_verificada=dgii_success,
        cedula_verification_status=verification_status,
        cedula_verification_error=None if dgii_success else dgii_data.get('error'),
        cedula_nombre_dgii=dgii_data.get('nombre'),
        cedula_estado=dgii_data.get('estado'),
        cedula_fecha_verificacion=datetime.now() if dgii_success else None,
        gps_lat=client_data.gps_lat,
        gps_lng=client_data.gps_lng,
        gps_accuracy=client_data.gps_accuracy,
        gps_captured_at=datetime.now() if client_data.gps_lat and client_data.gps_lng else None
    )

    db.add(client)
    db.flush()

    # Agregar referencias
    for ref_data in client_data.references:
        ref = Reference(
            client_id=client.id,
            nombre=ref_data.nombre,
            telefono=ref_data.telefono,
            relacion=ref_data.relacion,
            parentesco=ref_data.parentesco
        )
        db.add(ref)

    db.commit()
    db.refresh(client)

    from app.services.audit_service import AuditService
    AuditService.safe_log(
        db=db,
        action="client.create",
        entity_type="client",
        entity_id=client.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role
    )

    # Auto-assign to rutero route
    if current_user.role == "collector":
        assignment = RouteAssignment(
            rutero_id=current_user.id,
            client_id=client.id,
            assigned_by=current_user.id,
            reason="Creado por rutero"
        )
        db.add(assignment)
        db.commit()

    # Store location history if provided
    if client_data.gps_lat is not None and client_data.gps_lng is not None:
        loc = ClientLocation(
            client_id=client.id,
            captured_by=current_user.id,
            lat=client_data.gps_lat,
            lng=client_data.gps_lng,
            accuracy=client_data.gps_accuracy,
            source="create"
        )
        db.add(loc)
        db.commit()

    return client


@router.post("/with-photos", response_model=ClientResponse)
async def create_client_with_photos(
    cedula: str = Form(...),
    nombre: str = Form(...),
    apellido: str = Form(...),
    telefono: str = Form(...),
    direccion: str = Form(...),
    telefono_alt: Optional[str] = Form(None),
    email: Optional[EmailStr] = Form(None),
    direccion_trabajo: Optional[str] = Form(None),
    ocupacion: Optional[str] = Form(None),
    ingreso_mensual: Optional[float] = Form(0),
    references_json: str = Form("[]"),
    gps_lat: Optional[float] = Form(None),
    gps_lng: Optional[float] = Form(None),
    gps_accuracy: Optional[float] = Form(None),
    cedula_frente: UploadFile = File(...),
    cedula_reverso: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Crea un cliente con fotos de cédula (ruteros)"""
    if current_user.role not in ["collector", "admin", "super_admin"]:
        raise HTTPException(status_code=403, detail="No autorizado")

    if current_user.role == "collector":
        if gps_lat is None or gps_lng is None:
            raise HTTPException(status_code=400, detail="GPS requerido para crear cliente")

    # Parse references
    try:
        references = json.loads(references_json)
    except Exception:
        raise HTTPException(status_code=400, detail="references_json inválido")

    if len(references) < 2:
        raise HTTPException(status_code=400, detail="Se requieren mínimo 2 referencias")

    # Validar cédula
    cedula_validation = CedulaService.validate(cedula)
    if not cedula_validation.get('valid'):
        raise HTTPException(
            status_code=400,
            detail=f"Cédula inválida: {cedula_validation.get('error')}"
        )

    formatted_cedula = cedula_validation['formatted']

    existing = db.query(Client).filter(Client.cedula == formatted_cedula).first()
    if existing:
        raise HTTPException(status_code=400, detail="Ya existe un cliente con esta cédula")

    # Consultar DGII
    dgii_data = await CedulaService.consultar_dgii(formatted_cedula)
    dgii_success = dgii_data.get('success', False)
    if not dgii_success and not _dgii_is_down_error(dgii_data.get("error")):
        raise HTTPException(status_code=400, detail="DGII no pudo verificar la cédula")
    verification_status = "verified" if dgii_success else "pending"

    # Guardar fotos
    async def _save_photo(file: UploadFile, side: str) -> str:
        allowed_types = ["image/jpeg", "image/png", "image/webp"]
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="Tipo de archivo no permitido")
        contents = await file.read()
        if len(contents) > 5 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="El archivo es muy grande. Máximo 5MB")
        ext = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
        filename = f"new_{side}_{uuid.uuid4().hex[:8]}.{ext}"
        filepath = os.path.join(UPLOAD_DIR, filename)
        with open(filepath, "wb") as f:
            f.write(contents)
        return filepath

    frente_path = await _save_photo(cedula_frente, "frente")
    reverso_path = await _save_photo(cedula_reverso, "reverso")

    client = Client(
        cedula=formatted_cedula,
        nombre=nombre,
        apellido=apellido,
        telefono=telefono,
        telefono_alt=telefono_alt,
        email=email,
        direccion=direccion,
        direccion_trabajo=direccion_trabajo,
        ocupacion=ocupacion,
        ingreso_mensual=ingreso_mensual or 0,
        cedula_verificada=dgii_success,
        cedula_verification_status=verification_status,
        cedula_verification_error=None if dgii_success else dgii_data.get('error'),
        cedula_nombre_dgii=dgii_data.get('nombre'),
        cedula_estado=dgii_data.get('estado'),
        cedula_fecha_verificacion=datetime.now() if dgii_success else None,
        cedula_foto_frente=frente_path,
        cedula_foto_reverso=reverso_path,
        gps_lat=gps_lat,
        gps_lng=gps_lng,
        gps_accuracy=gps_accuracy,
        gps_captured_at=datetime.now() if gps_lat and gps_lng else None,
        created_via="web"
    )

    db.add(client)
    db.flush()

    for ref_data in references:
        ref = Reference(
            client_id=client.id,
            nombre=ref_data.get("nombre"),
            telefono=ref_data.get("telefono"),
            relacion=ref_data.get("relacion"),
            parentesco=ref_data.get("parentesco")
        )
        db.add(ref)

    db.commit()
    db.refresh(client)

    # Store location history
    if gps_lat is not None and gps_lng is not None:
        loc = ClientLocation(
            client_id=client.id,
            captured_by=current_user.id,
            lat=gps_lat,
            lng=gps_lng,
            accuracy=gps_accuracy,
            source="create"
        )
        db.add(loc)
        db.commit()

    from app.services.audit_service import AuditService
    AuditService.safe_log(
        db=db,
        action="client.create",
        entity_type="client",
        entity_id=client.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role
    )

    if current_user.role == "collector":
        assignment = RouteAssignment(
            rutero_id=current_user.id,
            client_id=client.id,
            assigned_by=current_user.id,
            reason="Creado por rutero"
        )
        db.add(assignment)
        db.commit()

    return client


@router.get("/search", response_model=ClientSearchResponse)
def search_clients(
    q: str = Query("", description="Buscar por nombre, apellido, cédula o teléfono"),
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(20, ge=1, le=100, description="Resultados por página"),
    active_only: bool = Query(True, description="Solo clientes activos"),
    order_by: str = Query("nombre", description="Ordenar por: nombre, fecha_registro, score_interno"),
    order_dir: str = Query("asc", description="Dirección: asc, desc"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Búsqueda avanzada de clientes con paginación"""
    query = db.query(Client)

    # Restringir rutero a clientes asignados
    if current_user.role == "collector":
        assigned = db.query(RouteAssignment.client_id).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.active == True
        ).subquery()
        query = query.filter(Client.id.in_(assigned))

    if active_only:
        query = query.filter(Client.activo == True)

    # Búsqueda por texto
    if q:
        search_term = f"%{q}%"
        query = query.filter(
            or_(
                Client.nombre.ilike(search_term),
                Client.apellido.ilike(search_term),
                func.concat(Client.nombre, ' ', Client.apellido).ilike(search_term),
                Client.cedula.ilike(search_term),
                Client.telefono.ilike(search_term)
            )
        )

    # Contar total
    total = query.count()

    # Ordenamiento
    order_column = getattr(Client, order_by, Client.nombre)
    if order_dir == "desc":
        order_column = order_column.desc()
    query = query.order_by(order_column)

    # Paginación
    offset = (page - 1) * per_page
    clients = query.offset(offset).limit(per_page).all()

    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page,
        "clients": clients
    }


@router.get("/", response_model=List[ClientResponse])
def get_clients(
    skip: int = 0,
    limit: int = 50,
    search: Optional[str] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Lista todos los clientes"""
    query = db.query(Client)

    if current_user.role == "collector":
        assigned = db.query(RouteAssignment.client_id).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.active == True
        ).subquery()
        query = query.filter(Client.id.in_(assigned))

    if active_only:
        query = query.filter(Client.activo == True)

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Client.nombre.ilike(search_term),
                Client.apellido.ilike(search_term),
                func.concat(Client.nombre, ' ', Client.apellido).ilike(search_term),
                Client.cedula.ilike(search_term),
                Client.telefono.ilike(search_term)
            )
        )

    clients = query.order_by(Client.nombre).offset(skip).limit(limit).all()
    return clients


@router.get("/{client_id}", response_model=ClientResponse)
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene un cliente por ID"""
    client_query = db.query(Client).filter(Client.id == client_id)
    if current_user.role == "collector":
        assigned = db.query(RouteAssignment.client_id).filter(
            RouteAssignment.rutero_id == current_user.id,
            RouteAssignment.active == True
        ).subquery()
        client_query = client_query.filter(Client.id.in_(assigned))
    client = client_query.first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return client


@router.put("/{client_id}", response_model=ClientResponse)
def update_client(
    client_id: int,
    client_data: ClientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Actualiza un cliente"""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    for field, value in client_data.dict(exclude_unset=True).items():
        setattr(client, field, value)

    db.commit()
    db.refresh(client)
    return client


@router.delete("/{client_id}")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Desactiva un cliente"""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    client.activo = False
    db.commit()

    return {"message": "Cliente desactivado"}


# ===== ENDPOINTS DE FOTOS DE CÉDULA =====

@router.post("/{client_id}/cedula-foto/{side}")
async def upload_cedula_photo(
    client_id: int,
    side: str,  # "frente" o "reverso"
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Sube una foto de la cédula (frente o reverso)"""
    if side not in ["frente", "reverso"]:
        raise HTTPException(status_code=400, detail="Side debe ser 'frente' o 'reverso'")

    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    # Validar tipo de archivo
    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Tipo de archivo no permitido. Use JPG, PNG o WEBP"
        )

    # Validar tamaño (máx 5MB)
    file_size = 0
    contents = await file.read()
    file_size = len(contents)
    if file_size > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="El archivo es muy grande. Máximo 5MB")

    # Generar nombre único
    ext = file.filename.split('.')[-1] if '.' in file.filename else 'jpg'
    filename = f"{client_id}_{side}_{uuid.uuid4().hex[:8]}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    # Eliminar foto anterior si existe
    old_photo = client.cedula_foto_frente if side == "frente" else client.cedula_foto_reverso
    if old_photo and os.path.exists(old_photo):
        try:
            os.remove(old_photo)
        except:
            pass

    # Guardar archivo
    with open(filepath, "wb") as f:
        f.write(contents)

    # Actualizar cliente
    if side == "frente":
        client.cedula_foto_frente = filepath
    else:
        client.cedula_foto_reverso = filepath

    db.commit()

    return {
        "message": f"Foto de cédula ({side}) subida correctamente",
        "filepath": filepath
    }


@router.get("/{client_id}/cedula-foto/{side}")
def get_cedula_photo(
    client_id: int,
    side: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene la foto de la cédula"""
    if side not in ["frente", "reverso"]:
        raise HTTPException(status_code=400, detail="Side debe ser 'frente' o 'reverso'")

    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    filepath = client.cedula_foto_frente if side == "frente" else client.cedula_foto_reverso

    if not filepath or not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Foto no encontrada")

    return FileResponse(filepath)


@router.delete("/{client_id}/cedula-foto/{side}")
def delete_cedula_photo(
    client_id: int,
    side: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Elimina la foto de la cédula"""
    if side not in ["frente", "reverso"]:
        raise HTTPException(status_code=400, detail="Side debe ser 'frente' o 'reverso'")

    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    filepath = client.cedula_foto_frente if side == "frente" else client.cedula_foto_reverso

    if filepath and os.path.exists(filepath):
        os.remove(filepath)

    if side == "frente":
        client.cedula_foto_frente = None
    else:
        client.cedula_foto_reverso = None

    db.commit()

    return {"message": f"Foto de cédula ({side}) eliminada"}


# ===== OTROS ENDPOINTS =====

@router.post("/{client_id}/references", response_model=ReferenceResponse)
def add_reference(
    client_id: int,
    ref_data: ReferenceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Agrega una referencia a un cliente"""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    ref = Reference(
        client_id=client_id,
        nombre=ref_data.nombre,
        telefono=ref_data.telefono,
        relacion=ref_data.relacion,
        parentesco=ref_data.parentesco
    )
    db.add(ref)
    db.commit()
    db.refresh(ref)

    return ref


@router.get("/{client_id}/score")
def get_client_score(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene el score crediticio interno del cliente"""
    result = ScoringService.calculate_score(db, client_id)
    if 'error' in result:
        raise HTTPException(status_code=404, detail=result['error'])
    return result


@router.post("/{client_id}/block")
def block_client(
    client_id: int,
    motivo: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Bloquea un cliente"""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    client.bloqueado = True
    client.motivo_bloqueo = motivo
    db.commit()

    return {"message": f"Cliente bloqueado: {motivo}"}


@router.post("/{client_id}/unblock")
def unblock_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Desbloquea un cliente"""
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    client.bloqueado = False
    client.motivo_bloqueo = None
    db.commit()

    return {"message": "Cliente desbloqueado"}
