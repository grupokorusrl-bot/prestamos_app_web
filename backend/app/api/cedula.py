from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.cedula_service import CedulaService

router = APIRouter()


class CedulaValidateRequest(BaseModel):
    cedula: str


class CedulaValidateResponse(BaseModel):
    valid: bool
    formatted: Optional[str] = None
    error: Optional[str] = None
    special: Optional[bool] = None


class CedulaConsultaResponse(BaseModel):
    success: bool
    cedula: Optional[str] = None
    nombre: Optional[str] = None
    estado: Optional[str] = None
    fuente: Optional[str] = None
    fecha_consulta: Optional[str] = None
    error: Optional[str] = None


class CedulaInfoResponse(BaseModel):
    codigo_municipio: str
    municipio_emision: str
    secuencia: str
    digito_verificador: str


@router.post("/validate", response_model=CedulaValidateResponse)
def validate_cedula(data: CedulaValidateRequest):
    """
    Valida una cédula dominicana usando el algoritmo de Luhn.
    No requiere conexión externa.
    """
    result = CedulaService.validate(data.cedula)
    return result


@router.post("/consultar", response_model=CedulaConsultaResponse)
async def consultar_cedula(
    data: CedulaValidateRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Consulta los datos de una cédula en la DGII.
    Requiere autenticación.
    Retorna nombre y estado del ciudadano.
    """
    # Primero validar
    validation = CedulaService.validate(data.cedula)
    if not validation.get('valid'):
        return {
            "success": False,
            "error": validation.get('error', 'Cédula inválida')
        }

    # Consultar DGII
    result = await CedulaService.consultar_dgii(data.cedula)
    return result


@router.get("/info/{cedula}", response_model=CedulaInfoResponse)
def get_cedula_info(cedula: str):
    """
    Obtiene información básica de la estructura de la cédula.
    Los primeros 3 dígitos indican el municipio de emisión.
    """
    # Validar primero
    validation = CedulaService.validate(cedula)
    if not validation.get('valid'):
        raise HTTPException(
            status_code=400,
            detail=validation.get('error', 'Cédula inválida')
        )

    info = CedulaService.get_info_from_cedula(cedula)
    if not info:
        raise HTTPException(status_code=400, detail="No se pudo obtener información")

    return info


@router.get("/format/{cedula}")
def format_cedula(cedula: str):
    """Formatea una cédula al formato XXX-XXXXXXX-X"""
    formatted = CedulaService.format_cedula(cedula)
    digits = CedulaService.clean_cedula(cedula)

    if len(digits) != 11:
        raise HTTPException(
            status_code=400,
            detail="La cédula debe tener 11 dígitos"
        )

    return {
        "original": cedula,
        "formatted": formatted,
        "digits_only": digits
    }
