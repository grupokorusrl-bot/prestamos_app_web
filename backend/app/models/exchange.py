from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum


class TransactionType(str, enum.Enum):
    COMPRA = "compra"  # Cliente vende USD, nosotros compramos
    VENTA = "venta"    # Cliente compra USD, nosotros vendemos


class ExchangeTransaction(Base):
    """Transacciones de compra/venta de dólares"""
    __tablename__ = "exchange_transactions"

    id = Column(Integer, primary_key=True, index=True)

    # Tipo de transacción
    tipo = Column(String(20), nullable=False)  # compra / venta

    # Cliente (opcional - puede ser walk-in)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True)
    client = relationship("Client")

    # Nombre del cliente para walk-ins
    cliente_nombre = Column(String(255))
    cliente_telefono = Column(String(20))

    # Montos
    monto_dop = Column(Float, nullable=False)  # Pesos dominicanos
    monto_usd = Column(Float, nullable=False)  # Dólares

    # Tasas utilizadas
    tasa_mercado = Column(Float, nullable=False)  # Tasa del mercado
    tasa_operacion = Column(Float, nullable=False)  # Tasa que aplicamos

    # Ganancia
    ganancia_dop = Column(Float, default=0)

    # Metadata
    notas = Column(String(500))
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ExchangeRate(Base):
    """Historial de tasas de cambio"""
    __tablename__ = "exchange_rates"

    id = Column(Integer, primary_key=True, index=True)

    # Tasas
    tasa_compra = Column(Float, nullable=False)  # A cuánto compramos USD
    tasa_venta = Column(Float, nullable=False)   # A cuánto vendemos USD
    tasa_mercado = Column(Float, nullable=False) # Tasa oficial del mercado

    # Fuente
    source = Column(String(100), default="api")

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ExchangeConfig(Base):
    """Configuración de márgenes para cambio de divisas"""
    __tablename__ = "exchange_config"

    id = Column(Integer, primary_key=True, index=True)

    # Márgenes (porcentaje)
    margen_compra = Column(Float, default=1.5)  # 1.5% menos que mercado
    margen_venta = Column(Float, default=2.0)   # 2% más que mercado

    # Tasas manuales (si se quiere override)
    tasa_compra_manual = Column(Float, nullable=True)
    tasa_venta_manual = Column(Float, nullable=True)
    usar_tasas_manuales = Column(Integer, default=0)  # 0 = auto, 1 = manual

    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    updated_by = Column(Integer, ForeignKey("users.id"))
