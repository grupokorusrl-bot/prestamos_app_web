from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Date, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    loan_id = Column(Integer, ForeignKey("loans.id", ondelete="CASCADE"), nullable=False)
    received_by = Column(Integer, ForeignKey("users.id"))

    monto = Column(Float, nullable=False)
    monto_capital = Column(Float, default=0)
    monto_interes = Column(Float, default=0)
    monto_mora = Column(Float, default=0)

    metodo = Column(String(50), default="efectivo")  # efectivo, transferencia, deposito
    referencia = Column(String(100))  # Número de referencia si es transferencia

    # GPS proof
    gps_lat = Column(Float)
    gps_lng = Column(Float)
    gps_accuracy = Column(Float)
    gps_note = Column(String(255))

    # Source tracking
    source = Column(String(20), default="online")  # online, offline

    fecha_pago = Column(DateTime(timezone=True), server_default=func.now())
    notas = Column(String(255))

    # Relaciones
    loan = relationship("Loan", back_populates="payments")
    receipt = relationship("Receipt", back_populates="payment", uselist=False)
    allocations = relationship("PaymentAllocation", back_populates="payment", cascade="all, delete-orphan")


class PaymentSchedule(Base):
    __tablename__ = "payment_schedule"

    id = Column(Integer, primary_key=True, index=True)
    loan_id = Column(Integer, ForeignKey("loans.id", ondelete="CASCADE"), nullable=False)

    numero_cuota = Column(Integer, nullable=False)
    fecha_vencimiento = Column(Date, nullable=False)
    monto = Column(Float, nullable=False)

    pagado = Column(Boolean, default=False)
    fecha_pago = Column(Date)
    monto_pagado = Column(Float, default=0)

    dias_atraso = Column(Integer, default=0)
    mora_aplicada = Column(Boolean, default=False)
    monto_mora = Column(Float, default=0)

    # Relaciones
    loan = relationship("Loan", back_populates="schedule")
    allocations = relationship("PaymentAllocation", back_populates="schedule", cascade="all, delete-orphan")
