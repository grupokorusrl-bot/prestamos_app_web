from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.exchange import ExchangeTransaction
from app.services.exchange_service import ExchangeService

router = APIRouter()


# ============== Schemas ==============

class CalculateRequest(BaseModel):
    tipo: str  # "compra" o "venta"
    monto: float
    moneda_origen: str = "DOP"  # "DOP" o "USD"


class SaveTransactionRequest(BaseModel):
    tipo: str
    monto_usd: float
    monto_dop: float
    tasa_mercado: float
    tasa_operacion: float
    ganancia_dop: float
    cliente_nombre: Optional[str] = None
    cliente_telefono: Optional[str] = None
    client_id: Optional[int] = None
    notas: Optional[str] = None


class UpdateConfigRequest(BaseModel):
    margen_compra: Optional[float] = None
    margen_venta: Optional[float] = None
    tasa_compra_manual: Optional[float] = None
    tasa_venta_manual: Optional[float] = None
    usar_tasas_manuales: Optional[bool] = None


class TransactionResponse(BaseModel):
    id: int
    tipo: str
    cliente_nombre: Optional[str]
    cliente_telefono: Optional[str]
    monto_usd: float
    monto_dop: float
    tasa_mercado: float
    tasa_operacion: float
    ganancia_dop: float
    notas: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ============== Endpoints ==============

@router.get("/rates")
async def get_rates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Obtiene las tasas de cambio actuales

    Returns:
        - tasa_mercado: Tasa oficial del mercado
        - tasa_compra: A cuánto compramos USD (menor que mercado)
        - tasa_venta: A cuánto vendemos USD (mayor que mercado)
        - spread: Diferencia entre compra y venta
    """
    return await ExchangeService.get_rates(db)


@router.post("/calculate")
async def calculate_exchange(
    data: CalculateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Calcula una operación de cambio

    - tipo: "compra" (compramos USD del cliente) o "venta" (vendemos USD)
    - monto: Cantidad a cambiar
    - moneda_origen: "DOP" o "USD" (qué moneda da el cliente)

    Ejemplo compra:
        Cliente da $100 USD, nosotros damos RD$5,762 (a tasa 57.62)

    Ejemplo venta:
        Cliente da RD$5,967, nosotros damos $100 USD (a tasa 59.67)
    """
    if data.tipo not in ["compra", "venta"]:
        raise HTTPException(400, "Tipo debe ser 'compra' o 'venta'")

    if data.moneda_origen not in ["DOP", "USD"]:
        raise HTTPException(400, "Moneda origen debe ser 'DOP' o 'USD'")

    if data.monto <= 0:
        raise HTTPException(400, "Monto debe ser mayor a 0")

    return await ExchangeService.calculate_exchange(
        db=db,
        tipo=data.tipo,
        monto=data.monto,
        moneda_origen=data.moneda_origen
    )


@router.post("/transaction", response_model=TransactionResponse)
async def save_transaction(
    data: SaveTransactionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Guarda una transacción de cambio completada"""

    transaction = ExchangeService.save_transaction(
        db=db,
        tipo=data.tipo,
        monto_usd=data.monto_usd,
        monto_dop=data.monto_dop,
        tasa_mercado=data.tasa_mercado,
        tasa_operacion=data.tasa_operacion,
        ganancia_dop=data.ganancia_dop,
        cliente_nombre=data.cliente_nombre,
        cliente_telefono=data.cliente_telefono,
        client_id=data.client_id,
        notas=data.notas,
        user_id=current_user.id
    )

    return transaction


@router.get("/today")
async def get_today_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene resumen de operaciones del día"""
    return ExchangeService.get_today_summary(db)


@router.get("/history", response_model=List[TransactionResponse])
async def get_history(
    limit: int = 20,
    tipo: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene historial de transacciones"""
    return ExchangeService.get_history(db, limit=limit, tipo=tipo)


@router.get("/weekly-stats")
async def get_weekly_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Estadísticas de la última semana"""
    return ExchangeService.get_weekly_stats(db)


@router.get("/config")
async def get_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene configuración actual de márgenes"""
    config = ExchangeService.get_config(db)
    return {
        "margen_compra": config.margen_compra,
        "margen_venta": config.margen_venta,
        "tasa_compra_manual": config.tasa_compra_manual,
        "tasa_venta_manual": config.tasa_venta_manual,
        "usar_tasas_manuales": bool(config.usar_tasas_manuales)
    }


@router.put("/config")
async def update_config(
    data: UpdateConfigRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Actualiza configuración de márgenes

    - margen_compra: % menos que mercado para comprar USD
    - margen_venta: % más que mercado para vender USD
    - usar_tasas_manuales: true para usar tasas fijas
    """
    config = ExchangeService.update_config(
        db=db,
        margen_compra=data.margen_compra,
        margen_venta=data.margen_venta,
        tasa_compra_manual=data.tasa_compra_manual,
        tasa_venta_manual=data.tasa_venta_manual,
        usar_tasas_manuales=data.usar_tasas_manuales,
        user_id=current_user.id
    )

    return {
        "message": "Configuración actualizada",
        "config": {
            "margen_compra": config.margen_compra,
            "margen_venta": config.margen_venta,
            "usar_tasas_manuales": bool(config.usar_tasas_manuales)
        }
    }


@router.get("/profit-calculator")
async def profit_calculator(
    volumen_diario_usd: float = 1000,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Calculadora de ganancias potenciales

    Muestra cuánto podrías ganar con un volumen de operaciones diario
    """
    rates = await ExchangeService.get_rates(db)

    # Asumiendo 50% compras y 50% ventas
    ganancia_por_compra = (rates["tasa_mercado"] - rates["tasa_compra"]) * (volumen_diario_usd / 2)
    ganancia_por_venta = (rates["tasa_venta"] - rates["tasa_mercado"]) * (volumen_diario_usd / 2)

    ganancia_diaria = ganancia_por_compra + ganancia_por_venta

    return {
        "volumen_diario_usd": volumen_diario_usd,
        "tasas": {
            "mercado": rates["tasa_mercado"],
            "compra": rates["tasa_compra"],
            "venta": rates["tasa_venta"],
            "spread": rates["spread"]
        },
        "proyeccion": {
            "ganancia_diaria_dop": round(ganancia_diaria, 2),
            "ganancia_semanal_dop": round(ganancia_diaria * 7, 2),
            "ganancia_mensual_dop": round(ganancia_diaria * 30, 2),
            "ganancia_diaria_usd": round(ganancia_diaria / rates["tasa_mercado"], 2),
            "margen_promedio": round((rates["margen_compra"] + rates["margen_venta"]) / 2, 2)
        }
    }
