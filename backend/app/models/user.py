from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    # Organization (multi-tenant support)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)  # Nullable for migration

    # Authentication
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)

    # Profile
    full_name = Column(String(255))
    phone = Column(String(20))
    avatar_url = Column(String(500))

    # Role & Permissions
    role = Column(String(50), default="agent")  # super_admin, admin, supervisor, agent, collector, driver
    # super_admin: Platform-wide admin (can manage all organizations)
    # admin: Organization admin (can manage their org's users)
    # supervisor: Field supervisor (assign routes, approve batch close)
    # agent: Loan officer (can create clients/loans)
    # collector: Field collector (rutero)
    # driver: Logistics-only access (no financial details)

    # Status
    is_active = Column(Boolean, default=True)
    email_verified = Column(Boolean, default=False)
    last_login = Column(DateTime(timezone=True))

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    organization = relationship("Organization", back_populates="users")

    def __repr__(self):
        return f"<User {self.username}>"

    def is_super_admin(self) -> bool:
        """Check if user is platform-wide super admin"""
        return self.role == "super_admin"

    def is_org_admin(self) -> bool:
        """Check if user is organization admin"""
        return self.role in ["admin", "super_admin"]

    def can_manage_users(self) -> bool:
        """Check if user can manage other users"""
        return self.role in ["admin", "super_admin"]

    def can_access_credit_bureau(self) -> bool:
        """Check if user can access credit bureau"""
        return self.role in ["admin", "agent", "super_admin"]
