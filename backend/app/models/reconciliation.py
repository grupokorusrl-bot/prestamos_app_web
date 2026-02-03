from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey, Float
from sqlalchemy.sql import func
from app.core.database import Base


class GeneralReconciliation(Base):
    __tablename__ = "general_reconciliations"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)

    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)

    expected_total = Column(Float, default=0)
    actual_total = Column(Float, default=0)
    variance_total = Column(Float, default=0)

    expected_cash = Column(Float, default=0)
    actual_cash = Column(Float, default=0)
    variance_cash = Column(Float, default=0)

    expected_bank = Column(Float, default=0)
    actual_bank = Column(Float, default=0)
    variance_bank = Column(Float, default=0)

    status = Column(String(20), default="open")  # open, closed
    note = Column(String(255))

    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
