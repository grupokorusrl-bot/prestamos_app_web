from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class DailyBatch(Base):
    __tablename__ = "daily_batches"

    id = Column(Integer, primary_key=True, index=True)
    rutero_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    driver_id = Column(Integer, ForeignKey("users.id"), index=True)

    batch_date = Column(Date, nullable=False, index=True)
    status = Column(String(20), default="open")  # open, submitted, approved, handed_off, closed

    route_name = Column(String(100))  # Barrio / ruta del día (e.g. Samana, Nagua)

    total_collected = Column(Float, default=0)
    total_payments = Column(Integer, default=0)
    cash_limit = Column(Float, default=0)  # Limite diario permitido para jugadas/efectivo
    cash_used = Column(Float, default=0)   # Uso acumulado del limite diario

    submitted_at = Column(DateTime(timezone=True))
    approved_at = Column(DateTime(timezone=True))
    approved_by = Column(Integer, ForeignKey("users.id"))
    closed_at = Column(DateTime(timezone=True))
    closed_by = Column(Integer, ForeignKey("users.id"))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    handoff = relationship("BatchHandoff", back_populates="batch", uselist=False)


class BatchHandoff(Base):
    __tablename__ = "batch_handoffs"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("daily_batches.id", ondelete="CASCADE"), nullable=False, unique=True)

    rutero_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    driver_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    rutero_lat = Column(Float)
    rutero_lng = Column(Float)
    driver_lat = Column(Float)
    driver_lng = Column(Float)

    rutero_confirmed_at = Column(DateTime(timezone=True))
    driver_confirmed_at = Column(DateTime(timezone=True))

    status = Column(String(20), default="pending")  # pending, confirmed, blocked, overridden
    blocked_reason = Column(String(255))

    override_by = Column(Integer, ForeignKey("users.id"))
    override_reason = Column(String(255))
    override_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    batch = relationship("DailyBatch", back_populates="handoff")


class OfficeClose(Base):
    __tablename__ = "office_closes"

    id = Column(Integer, primary_key=True, index=True)
    close_date = Column(Date, nullable=False, unique=True, index=True)

    total_batches = Column(Integer, default=0)
    total_amount = Column(Float, default=0)

    closed_by = Column(Integer, ForeignKey("users.id"))
    closed_at = Column(DateTime(timezone=True), server_default=func.now())


class RouteAssignment(Base):
    __tablename__ = "route_assignments"

    id = Column(Integer, primary_key=True, index=True)
    rutero_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)

    active = Column(Boolean, default=True)
    assigned_by = Column(Integer, ForeignKey("users.id"))
    assigned_at = Column(DateTime(timezone=True), server_default=func.now())
    unassigned_at = Column(DateTime(timezone=True))
    reason = Column(String(255))


class ClientContactLog(Base):
    __tablename__ = "client_contact_logs"

    id = Column(Integer, primary_key=True, index=True)
    rutero_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)

    contact_date = Column(Date, nullable=False, index=True)
    outcome = Column(String(50), nullable=False)  # answered, no_answer, wrong_number, visited_no_pay, etc.
    note = Column(String(255))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
