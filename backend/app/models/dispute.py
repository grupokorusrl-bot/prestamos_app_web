from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from app.core.database import Base


class PaymentDispute(Base):
    __tablename__ = "payment_disputes"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    payment_id = Column(Integer, ForeignKey("payments.id"), nullable=True, index=True)
    rutero_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    status = Column(String(20), default="open")  # open, investigating, resolved, fraud
    reason = Column(String(255), nullable=False)
    details = Column(Text)

    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    resolved_by = Column(Integer, ForeignKey("users.id"))
    resolved_at = Column(DateTime(timezone=True))
    resolution = Column(String(50))  # confirmed, fraud
    resolution_notes = Column(Text)


class RuteroHold(Base):
    __tablename__ = "rutero_holds"

    id = Column(Integer, primary_key=True, index=True)
    rutero_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    dispute_id = Column(Integer, ForeignKey("payment_disputes.id"), nullable=False, index=True)

    status = Column(String(20), default="active")  # active, released
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    released_at = Column(DateTime(timezone=True))
    released_by = Column(Integer, ForeignKey("users.id"))
    release_reason = Column(String(255))

