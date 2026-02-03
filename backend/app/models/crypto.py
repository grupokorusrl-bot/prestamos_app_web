from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.sql import func
from app.core.database import Base

class CryptoQuote(Base):
    __tablename__ = "crypto_quotes"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    created_by = Column(Integer, ForeignKey("users.id"))

    monto_dop = Column(Float, nullable=False)
    tasa_usd_dop = Column(Float, nullable=False)
    monto_usd = Column(Float, nullable=False)

    crypto = Column(String(10), nullable=False)  # BTC, ETH, USDT, SOL, BNB
    precio_crypto = Column(Float, nullable=False)
    cantidad_crypto = Column(Float, nullable=False)

    margen = Column(Float, nullable=False)
    ganancia_dop = Column(Float, nullable=False)

    estado = Column(String(20), default="cotizado")  # cotizado, confirmado, completado
    fecha = Column(DateTime(timezone=True), server_default=func.now())
