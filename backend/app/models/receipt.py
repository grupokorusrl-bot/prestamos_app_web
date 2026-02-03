from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Receipt(Base):
    __tablename__ = "receipts"

    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(Integer, ForeignKey("payments.id", ondelete="CASCADE"), nullable=False, unique=True)

    number = Column(String(30), nullable=False, unique=True, index=True)
    verification_hash = Column(String(128), nullable=False, unique=True, index=True)

    status = Column(String(20), default="issued")  # issued, voided
    issued_at = Column(DateTime(timezone=True), server_default=func.now())

    voided_at = Column(DateTime(timezone=True))
    voided_by = Column(Integer, ForeignKey("users.id"))
    void_reason = Column(String(255))

    replaced_by_receipt_id = Column(Integer, ForeignKey("receipts.id"))

    payment = relationship("Payment", back_populates="receipt")

    __table_args__ = (
        UniqueConstraint("payment_id", name="uq_receipt_payment"),
    )

