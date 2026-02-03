from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class ClientLocation(Base):
    __tablename__ = "client_locations"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    captured_by = Column(Integer, ForeignKey("users.id"))

    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    accuracy = Column(Float)
    source = Column(String(30), default="create")  # create, update, payment

    captured_at = Column(DateTime(timezone=True), server_default=func.now())

    client = relationship("Client", back_populates="locations")

