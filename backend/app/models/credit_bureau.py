from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class SharedCedulaRegistry(Base):
    """
    Central registry of all cedulas across all organizations.
    This is the core of the credit bureau - tracks every cedula in the network.
    """
    __tablename__ = "shared_cedula_registry"

    id = Column(Integer, primary_key=True, index=True)
    cedula = Column(String(13), unique=True, index=True, nullable=False)

    # DGII verification data (shared across network)
    nombre_dgii = Column(String(255))
    estado_dgii = Column(String(50))  # ACTIVO, INACTIVO
    dgii_verified = Column(Boolean, default=False)
    dgii_verified_at = Column(DateTime(timezone=True))

    # Network-wide aggregated scores
    network_score = Column(Integer, default=500)  # 300-850
    network_risk_level = Column(String(20), default="medio")  # bajo, medio, alto
    score_last_calculated = Column(DateTime(timezone=True))

    # Aggregated statistics from all lenders
    total_organizations = Column(Integer, default=0)  # How many lenders have this client
    total_active_loans = Column(Integer, default=0)
    total_completed_loans = Column(Integer, default=0)
    total_defaulted_loans = Column(Integer, default=0)
    total_payments_made = Column(Integer, default=0)
    total_payments_on_time = Column(Integer, default=0)
    total_payments_late = Column(Integer, default=0)
    on_time_payment_rate = Column(Float, default=0)  # Percentage 0-100

    # Aggregate amounts (ranges for privacy)
    total_borrowed_lifetime = Column(Float, default=0)  # Total amount ever borrowed
    total_repaid_lifetime = Column(Float, default=0)    # Total amount repaid
    current_total_debt = Column(Float, default=0)       # Current outstanding debt

    # Activity tracking
    first_seen = Column(DateTime(timezone=True), server_default=func.now())
    last_loan_date = Column(DateTime(timezone=True))
    last_payment_date = Column(DateTime(timezone=True))
    last_activity = Column(DateTime(timezone=True))

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    credit_history = relationship("NetworkCreditHistory", back_populates="registry")

    def __repr__(self):
        return f"<CedulaRegistry {self.cedula}>"

    def get_amount_range(self, amount: float) -> str:
        """Convert exact amount to privacy-preserving range"""
        if amount < 5000:
            return "0-5K"
        elif amount < 15000:
            return "5K-15K"
        elif amount < 30000:
            return "15K-30K"
        elif amount < 50000:
            return "30K-50K"
        elif amount < 100000:
            return "50K-100K"
        else:
            return "100K+"


class NetworkCreditHistory(Base):
    """
    Anonymized loan records for credit bureau queries.
    Each record represents one loan from one organization, but without
    identifying which organization it belongs to in queries.
    """
    __tablename__ = "network_credit_history"

    id = Column(Integer, primary_key=True, index=True)
    registry_id = Column(Integer, ForeignKey("shared_cedula_registry.id"), nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)  # Hidden in queries
    loan_id = Column(Integer, ForeignKey("loans.id"), index=True)  # Reference to actual loan

    # Anonymized loan data
    loan_amount_range = Column(String(20))  # "5K-15K", "15K-30K", etc.
    loan_status = Column(String(20))  # active, completed, defaulted
    payment_behavior = Column(String(20))  # excellent, good, regular, poor, very_poor
    frecuencia = Column(String(20))  # diaria, semanal, quincenal, mensual

    # Payment statistics for this loan
    total_payments = Column(Integer, default=0)
    on_time_payments = Column(Integer, default=0)
    late_payments = Column(Integer, default=0)
    missed_payments = Column(Integer, default=0)
    on_time_rate = Column(Float, default=0)  # Percentage for this loan

    # Max days late (worst case)
    max_days_late = Column(Integer, default=0)
    current_days_late = Column(Integer, default=0)

    # Dates (month/year only for privacy)
    start_month = Column(String(7))  # "2024-01"
    end_month = Column(String(7))    # "2024-06" or null if active
    last_payment_month = Column(String(7))

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    registry = relationship("SharedCedulaRegistry", back_populates="credit_history")

    def __repr__(self):
        return f"<NetworkCreditHistory loan_range={self.loan_amount_range} status={self.loan_status}>"

    @staticmethod
    def calculate_behavior(on_time_rate: float) -> str:
        """Calculate payment behavior category from on-time rate"""
        if on_time_rate >= 95:
            return "excellent"
        elif on_time_rate >= 85:
            return "good"
        elif on_time_rate >= 70:
            return "regular"
        elif on_time_rate >= 50:
            return "poor"
        else:
            return "very_poor"


class CreditBureauQuery(Base):
    """
    Audit log for credit bureau queries.
    Tracks who queried what cedula and when.
    """
    __tablename__ = "credit_bureau_queries"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    cedula = Column(String(13), nullable=False, index=True)
    registry_id = Column(Integer, ForeignKey("shared_cedula_registry.id"))

    # Query details
    query_type = Column(String(50))  # lookup, pre_approval, full_report
    source = Column(String(50))  # web, api, whatsapp_bot

    # Result summary
    found_in_network = Column(Boolean, default=False)
    network_score_at_query = Column(Integer)
    risk_level_at_query = Column(String(20))

    # Timestamps
    queried_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<CreditBureauQuery org={self.organization_id} cedula={self.cedula}>"
