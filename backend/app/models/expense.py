from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from app.core.database import Base


class RouteExpense(Base):
    __tablename__ = "route_expenses"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("daily_batches.id"), index=True, nullable=True)
    rutero_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)

    expense_type = Column(String(30), nullable=False)  # desayuno, almuerzo, cena, gasolina, avance_emergencia
    amount = Column(Float, nullable=False)
    note = Column(Text)
    receipt_url = Column(String(500))

    status = Column(String(20), default="pending")  # pending, approved, rejected
    approved_by = Column(Integer, ForeignKey("users.id"))
    approved_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

