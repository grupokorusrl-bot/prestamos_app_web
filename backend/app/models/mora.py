from sqlalchemy import Column, Integer, Float, ForeignKey, DateTime, Date, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Mora(Base):
    __tablename__ = "moras"

    id = Column(Integer, primary_key=True, index=True)
    loan_id = Column(Integer, ForeignKey("loans.id", ondelete="CASCADE"), nullable=False)
    schedule_id = Column(Integer, ForeignKey("payment_schedule.id"))

    cuota_numero = Column(Integer, nullable=False)
    monto_cuota = Column(Float, nullable=False)
    porcentaje_mora = Column(Float, default=0.10)
    monto_mora = Column(Float, nullable=False)

    fecha_aplicada = Column(DateTime(timezone=True), server_default=func.now())
    dias_atraso = Column(Integer, nullable=False)

    pagada = Column(Boolean, default=False)
    fecha_pago = Column(Date)

    # Relaciones
    loan = relationship("Loan", back_populates="moras")
