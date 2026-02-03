from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)

    status = Column(String(30), default="bot")  # bot, esperando_humano, con_humano, cerrada
    handled_by = Column(Integer, ForeignKey("users.id"))
    handler_name = Column(String(100))

    started_at = Column(DateTime(timezone=True), server_default=func.now())
    ended_at = Column(DateTime(timezone=True))

    # Relaciones
    client = relationship("Client", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)

    direction = Column(String(10), nullable=False)  # in, out
    sender_type = Column(String(20), nullable=False)  # bot, human, client
    content = Column(Text, nullable=False)

    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    # Relaciones
    conversation = relationship("Conversation", back_populates="messages")


class HumanQueue(Base):
    __tablename__ = "human_queue"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)

    reason = Column(String(100), nullable=False)
    priority = Column(Integer, default=1)  # 1=normal, 2=alta, 3=urgente

    status = Column(String(20), default="pending")  # pending, taken, closed
    taken_by = Column(Integer, ForeignKey("users.id"))
    taken_by_name = Column(String(100))

    requested_at = Column(DateTime(timezone=True), server_default=func.now())
    taken_at = Column(DateTime(timezone=True))
    closed_at = Column(DateTime(timezone=True))

    resolution = Column(String(255))
