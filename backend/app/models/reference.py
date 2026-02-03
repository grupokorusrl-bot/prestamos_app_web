from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class Reference(Base):
    __tablename__ = "references"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)

    nombre = Column(String(255), nullable=False)
    telefono = Column(String(15), nullable=False)
    relacion = Column(String(50), nullable=False)  # familiar, amigo, vecino, trabajo
    parentesco = Column(String(50))  # madre, padre, hermano, etc.

    # Contacto
    veces_contactado = Column(Integer, default=0)
    ultimo_contacto = Column(DateTime(timezone=True))
    respondio = Column(Boolean)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relaciones
    client = relationship("Client", back_populates="references")
