from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services.crypto_service import CryptoService

router = APIRouter()


class QuoteRequest(BaseModel):
    monto_dop: float
    crypto: str
    margin: Optional[float] = None
    client_id: Optional[int] = None


@router.get("/prices")
async def get_crypto_prices():
    """Obtiene precios actuales de cryptos desde CoinGecko"""
    return await CryptoService.get_prices()


@router.post("/quote")
async def calculate_quote(
    data: QuoteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Calcula cotización de crypto con precios reales de CoinGecko.
    SOLO INFORMATIVO - No realiza transacciones reales.
    """
    result = await CryptoService.calculate_quote(
        monto_dop=data.monto_dop,
        crypto=data.crypto,
        margin=data.margin
    )

    if 'error' in result:
        raise HTTPException(status_code=400, detail=result['error'])

    return result


@router.post("/quote/save")
async def save_quote(
    data: QuoteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Calcula y guarda una cotización"""
    result = await CryptoService.calculate_quote(
        monto_dop=data.monto_dop,
        crypto=data.crypto,
        margin=data.margin
    )

    if 'error' in result:
        raise HTTPException(status_code=400, detail=result['error'])

    quote = CryptoService.save_quote(
        db=db,
        quote=result,
        client_id=data.client_id,
        user_id=current_user.id
    )

    return {
        'quote_id': quote.id,
        'details': result
    }


@router.get("/history")
def get_quote_history(
    client_id: Optional[int] = None,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene historial de cotizaciones"""
    return CryptoService.get_quote_history(db, client_id, limit)


@router.get("/summary")
def get_daily_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Obtiene resumen del día"""
    return CryptoService.get_daily_summary(db)


@router.post("/confirm/{quote_id}")
def confirm_quote(
    quote_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Confirma una cotización"""
    if CryptoService.confirm_quote(db, quote_id):
        return {"message": "Cotización confirmada"}
    raise HTTPException(status_code=404, detail="Cotización no encontrada")
