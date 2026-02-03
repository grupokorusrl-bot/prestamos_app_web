from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from app.core.database import Base

class WhatsAppLog(Base):
    __tablename__ = "whatsapp_logs"

    id = Column(Integer, primary_key=True, index=True)

    phone = Column(String(15), nullable=False)
    message = Column(Text, nullable=False)
    sender_type = Column(String(20), nullable=False)  # bot, human
    direction = Column(String(10), nullable=False)    # in, out

    status = Column(String(20), default="sent")  # sent, delivered, read, failed
    error_message = Column(String(255))

    timestamp = Column(DateTime(timezone=True), server_default=func.now())
