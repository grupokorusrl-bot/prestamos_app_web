from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class PaymentAllocation(Base):
    """
    Links a payment to specific schedule items for reversals/audit.
    """
    __tablename__ = "payment_allocations"

    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(Integer, ForeignKey("payments.id", ondelete="CASCADE"), index=True, nullable=False)
    schedule_id = Column(Integer, ForeignKey("payment_schedule.id", ondelete="CASCADE"), index=True, nullable=False)

    amount_total = Column(Float, nullable=False)
    amount_mora = Column(Float, default=0)

    applied_at = Column(DateTime(timezone=True), server_default=func.now())

    payment = relationship("Payment", back_populates="allocations")
    schedule = relationship("PaymentSchedule", back_populates="allocations")

