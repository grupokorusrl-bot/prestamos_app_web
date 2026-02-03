from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, Float
from sqlalchemy.sql import func
from app.core.database import Base


class AuditLog(Base):
    """
    Append-only audit log for security-sensitive actions.
    Stores who/what/when + optional GPS and reason.
    """
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    # Actor
    actor_user_id = Column(Integer, ForeignKey("users.id"), index=True)
    actor_role = Column(String(50))

    # Target
    entity_type = Column(String(50), index=True)  # payment, receipt, batch, client, etc.
    entity_id = Column(Integer, index=True)

    # Action metadata
    action = Column(String(100), nullable=False)  # e.g., payment.create, batch.close
    status = Column(String(20), default="success")  # success, failed
    reason = Column(String(255))
    # "metadata" is reserved on SQLAlchemy declarative models; map to column "metadata".
    metadata_json = Column("metadata", JSON, default=dict)

    # Context
    gps_lat = Column(Float)
    gps_lng = Column(Float)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
