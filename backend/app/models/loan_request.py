from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.sql import func
from app.core.database import Base


class LoanRequestLink(Base):
    __tablename__ = "loan_request_links"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    token = Column(String(64), unique=True, index=True, nullable=False)
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LoanRequest(Base):
    __tablename__ = "loan_requests"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)
    link_id = Column(Integer, ForeignKey("loan_request_links.id"))

    full_name = Column(String(255), nullable=False)
    cedula = Column(String(13))
    phone = Column(String(20))
    amount = Column(Float, default=0)
    term = Column(String(50))  # e.g. 30 dias, 8 semanas
    income = Column(Float, default=0)
    address = Column(String(255))

    status = Column(String(20), default="pending")  # pending, approved, rejected
    note = Column(String(255))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
