from sqlalchemy import Column, Integer, Float, Date, DateTime, ForeignKey, String, Text
from sqlalchemy.sql import func
from app.core.database import Base


class CashVariance(Base):
    __tablename__ = "cash_variances"

    id = Column(Integer, primary_key=True, index=True)
    batch_date = Column(Date, nullable=False, index=True)

    expected_amount = Column(Float, nullable=False)
    counted_amount = Column(Float, nullable=False)
    variance_amount = Column(Float, nullable=False)
    variance_percent = Column(Float, nullable=False)
    variance_type = Column(String(20), nullable=False)  # short, over

    rutero_id = Column(Integer, ForeignKey("users.id"), index=True)
    driver_id = Column(Integer, ForeignKey("users.id"), index=True)

    note = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"))
    confirmed_by = Column(Integer, ForeignKey("users.id"))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    confirmed_at = Column(DateTime(timezone=True))

