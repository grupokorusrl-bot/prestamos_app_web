from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Organization(Base):
    """
    Organization/Lender entity for multi-tenant support.
    Each organization can have multiple users, clients, and loans.
    """
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)

    # Basic info
    name = Column(String(255), nullable=False)
    rnc = Column(String(20), unique=True, index=True)  # RNC Dominicano
    phone = Column(String(20))
    email = Column(String(255))
    address = Column(Text)
    logo_url = Column(String(500))

    # WhatsApp Bot Configuration
    whatsapp_phone_id = Column(String(50))  # Meta Cloud API phone number ID
    whatsapp_token = Column(String(500))     # Encrypted access token
    whatsapp_verify_token = Column(String(100))  # Webhook verification token
    whatsapp_business_id = Column(String(50))  # Business Account ID
    bot_enabled = Column(Boolean, default=False)
    bot_welcome_message = Column(Text, default="Bienvenido! Envie una foto de la cedula del cliente para comenzar.")

    # Subscription & Limits
    plan = Column(String(50), default="basic")  # basic, pro, enterprise
    max_users = Column(Integer, default=5)
    max_clients_per_month = Column(Integer, default=100)
    max_loans_per_month = Column(Integer, default=200)
    credit_bureau_access = Column(Boolean, default=True)
    api_access = Column(Boolean, default=False)

    # Usage tracking
    clients_this_month = Column(Integer, default=0)
    loans_this_month = Column(Integer, default=0)
    credit_queries_this_month = Column(Integer, default=0)
    last_usage_reset = Column(DateTime(timezone=True), server_default=func.now())

    # Loan configuration (organization-specific rates)
    default_tasa_diaria = Column(Float, default=3.0)
    default_tasa_semanal = Column(Float, default=5.0)
    default_tasa_quincenal = Column(Float, default=8.0)
    default_tasa_mensual = Column(Float, default=10.0)
    default_mora_tasa = Column(Float, default=10.0)
    default_mora_dias_gracia = Column(Integer, default=2)

    # Status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    verified_at = Column(DateTime(timezone=True))
    suspended = Column(Boolean, default=False)
    suspension_reason = Column(String(255))

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    users = relationship("User", back_populates="organization")
    clients = relationship("Client", back_populates="organization")
    loans = relationship("Loan", back_populates="organization")
    bot_sessions = relationship("WhatsAppBotSession", back_populates="organization")

    def __repr__(self):
        return f"<Organization {self.name}>"

    def can_add_client(self) -> bool:
        """Check if organization can add more clients this month"""
        return self.clients_this_month < self.max_clients_per_month

    def can_create_loan(self) -> bool:
        """Check if organization can create more loans this month"""
        return self.loans_this_month < self.max_loans_per_month
