from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from app.core.database import Base


class ReceiptDelivery(Base):
    __tablename__ = "receipt_deliveries"

    id = Column(Integer, primary_key=True, index=True)
    receipt_id = Column(Integer, ForeignKey("receipts.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)

    channel = Column(String(20), nullable=False)  # whatsapp, sms
    status = Column(String(20), default="pending")  # sent, failed, unconfirmed
    attempts = Column(Integer, default=0)
    last_error = Column(Text)

    last_attempt_at = Column(DateTime(timezone=True))
    delivered_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

