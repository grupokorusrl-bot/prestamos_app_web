from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Date, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Loan(Base):
    __tablename__ = "loans"

    id = Column(Integer, primary_key=True, index=True)

    # Organization (multi-tenant support)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, index=True)

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"))

    # Tipo de prestamo
    tipo_prestamo = Column(String(50), default="consumo")
    # consumo, vehicular, hipotecario, negocio, personal

    # Datos del prestamo
    monto = Column(Float, nullable=False)
    tasa_interes = Column(Float, nullable=False)  # Porcentaje (ej: 3 = 3%)
    frecuencia = Column(String(20), nullable=False)
    # diaria, semanal, quincenal, mensual
    periodos = Column(Integer, nullable=False)
    cuota = Column(Float, nullable=False)
    interes_total = Column(Float, nullable=False)
    total_pagar = Column(Float, nullable=False)

    # Configuracion de mora personalizada por prestamo
    mora_tasa = Column(Float, default=10.0)  # Porcentaje de mora (default 10%)
    mora_dias_gracia = Column(Integer, default=2)  # Dias de gracia antes de aplicar mora
    mora_tipo = Column(String(20), default="porcentaje")  # porcentaje, fija
    mora_fija = Column(Float, default=0)  # Monto fijo de mora si mora_tipo='fija'

    # Fechas
    fecha_solicitud = Column(DateTime(timezone=True), server_default=func.now())
    fecha_aprobacion = Column(DateTime(timezone=True))
    fecha_desembolso = Column(Date)
    fecha_inicio = Column(Date, nullable=False)
    fecha_fin = Column(Date, nullable=False)
    fecha_ultimo_pago = Column(Date)

    # Estado
    estado = Column(String(20), default="pendiente")
    # pendiente, aprobado, activo, atrasado, vencido, en_cobro, pagado, cancelado

    # Pagos
    monto_pagado = Column(Float, default=0)
    mora_acumulada = Column(Float, default=0)
    mora_pagada = Column(Float, default=0)
    cuotas_pagadas = Column(Integer, default=0)
    cuotas_vencidas = Column(Integer, default=0)
    dias_mora = Column(Integer, default=0)

    # Source tracking (how was this loan created)
    created_via = Column(String(50), default="web")  # web, whatsapp_bot, api
    bot_session_id = Column(Integer, ForeignKey("whatsapp_bot_sessions.id"))

    # Approval tracking
    auto_approved = Column(Boolean, default=False)  # Was this auto-approved by the system
    approval_score = Column(Integer)  # Network score at time of approval
    approval_risk_level = Column(String(20))  # Risk level at approval

    # Notas
    notas = Column(String(500))

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relaciones
    organization = relationship("Organization", back_populates="loans")
    client = relationship("Client", back_populates="loans")
    payments = relationship("Payment", back_populates="loan", cascade="all, delete-orphan")
    schedule = relationship("PaymentSchedule", back_populates="loan", cascade="all, delete-orphan")
    moras = relationship("Mora", back_populates="loan", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Loan #{self.id} {self.monto} {self.estado}>"


class LoanConfig(Base):
    """Configuracion global de prestamos - puede ser por organizacion"""
    __tablename__ = "loan_config"

    id = Column(Integer, primary_key=True, index=True)

    # Organization (if null, this is the global default)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)

    # Tasas por defecto segun frecuencia
    tasa_diaria = Column(Float, default=3.0)      # 3%
    tasa_semanal = Column(Float, default=5.0)     # 5%
    tasa_quincenal = Column(Float, default=8.0)   # 8%
    tasa_mensual = Column(Float, default=10.0)    # 10%

    # Periodos por defecto segun frecuencia
    periodos_diarios = Column(Integer, default=60)      # 60 dias
    periodos_semanales = Column(Integer, default=8)     # 8 semanas
    periodos_quincenales = Column(Integer, default=6)   # 6 quincenas (3 meses)
    periodos_mensuales = Column(Integer, default=12)    # 12 meses

    # Mora por defecto
    mora_tasa_default = Column(Float, default=10.0)  # 10%
    mora_dias_gracia_default = Column(Integer, default=2)

    # Montos
    monto_minimo = Column(Float, default=1000)
    monto_maximo = Column(Float, default=500000)

    # Activo
    activo = Column(Boolean, default=True)

    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    updated_by = Column(Integer, ForeignKey("users.id"))
