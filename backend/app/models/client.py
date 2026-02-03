from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)

    # Organization (multi-tenant support)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)

    # Link to shared credit bureau registry
    registry_id = Column(Integer, ForeignKey("shared_cedula_registry.id"), index=True)

    # Datos personales
    cedula = Column(String(13), index=True, nullable=False)  # XXX-XXXXXXX-X
    # Note: cedula is no longer unique - same cedula can exist in multiple organizations
    nombre = Column(String(255), nullable=False)
    apellido = Column(String(255), nullable=False)
    telefono = Column(String(15), nullable=False)  # 809-XXX-XXXX
    telefono_alt = Column(String(15))
    email = Column(String(255))
    direccion = Column(Text, nullable=False)
    direccion_trabajo = Column(Text)
    ocupacion = Column(String(100))
    ingreso_mensual = Column(Float, default=0)

    # Delivery tracking
    phone_delivery_failures = Column(Integer, default=0)
    phone_update_required = Column(Boolean, default=False)

    # Datos de la cedula (desde DGII/JCE)
    cedula_nombre_dgii = Column(String(255))  # Nombre segun DGII
    cedula_estado = Column(String(50))        # ACTIVO, INACTIVO
    cedula_verificada = Column(Boolean, default=False)
    cedula_fecha_verificacion = Column(DateTime(timezone=True))
    cedula_verification_status = Column(String(20), default="pending")  # verified, pending, failed
    cedula_verification_error = Column(String(255))

    # Foto de la cedula
    cedula_foto_frente = Column(String(500))  # Ruta a la foto del frente
    cedula_foto_reverso = Column(String(500))  # Ruta a la foto del reverso

    # GPS de captura inicial
    gps_lat = Column(Float)
    gps_lng = Column(Float)
    gps_accuracy = Column(Float)
    gps_captured_at = Column(DateTime(timezone=True))

    # Scoring interno (organization-specific score)
    score_interno = Column(Integer, default=500)  # 300-850
    nivel_riesgo = Column(String(20), default="medio")  # bajo, medio, alto
    total_prestamos = Column(Integer, default=0)
    prestamos_pagados = Column(Integer, default=0)
    prestamos_mora = Column(Integer, default=0)
    dias_mora_acumulados = Column(Integer, default=0)

    # Estado
    activo = Column(Boolean, default=True)
    bloqueado = Column(Boolean, default=False)
    motivo_bloqueo = Column(String(255))

    # Source tracking
    created_via = Column(String(50), default="web")  # web, whatsapp_bot, api, import
    created_by = Column(Integer, ForeignKey("users.id"))

    # Timestamps
    fecha_registro = Column(DateTime(timezone=True), server_default=func.now())
    ultima_actividad = Column(DateTime(timezone=True))
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relaciones
    organization = relationship("Organization", back_populates="clients")
    registry = relationship("SharedCedulaRegistry")
    references = relationship("Reference", back_populates="client", cascade="all, delete-orphan")
    loans = relationship("Loan", back_populates="client")
    conversations = relationship("Conversation", back_populates="client")
    locations = relationship("ClientLocation", back_populates="client", cascade="all, delete-orphan")

    # Unique constraint: same cedula cannot exist twice in same organization
    __table_args__ = (
        # UniqueConstraint('organization_id', 'cedula', name='uq_org_cedula'),
    )

    def __repr__(self):
        return f"<Client {self.nombre} {self.apellido} ({self.cedula})>"
