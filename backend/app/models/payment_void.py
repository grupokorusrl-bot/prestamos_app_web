from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func
from app.core.database import Base


class PaymentVoid(Base):
    """Marks a payment as voided (append-only)."""
    __tablename__ = "payment_voids"

    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(Integer, ForeignKey("payments.id", ondelete="CASCADE"), nullable=False, unique=True)
    voided_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    void_reason = Column(String(255), nullable=False)
    voided_at = Column(DateTime(timezone=True), server_default=func.now())

    replacement_payment_id = Column(Integer, ForeignKey("payments.id"))

    __table_args__ = (
        UniqueConstraint("payment_id", name="uq_payment_void_payment"),
    )

