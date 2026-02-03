from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class WhatsAppBotSession(Base):
    """
    Tracks WhatsApp bot conversation state for loan applications.
    Each session represents a loan application flow via WhatsApp.
    """
    __tablename__ = "whatsapp_bot_sessions"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    phone_number = Column(String(20), nullable=False, index=True)  # User's WhatsApp number

    # Conversation state machine
    # States: idle, awaiting_cedula, awaiting_cedula_image, processing_ocr,
    #         showing_profile, awaiting_amount, showing_terms, confirming_loan,
    #         completed, error, cancelled, timeout
    state = Column(String(50), default="idle")
    previous_state = Column(String(50))

    # Context data stored as JSON
    # Contains: cedula, client_id, registry_id, network_score, proposed_amount,
    #           approved_amount, selected_terms, etc.
    context = Column(JSON, default={})

    # Extracted data
    extracted_cedula = Column(String(13))
    client_id = Column(Integer, ForeignKey("clients.id"))
    registry_id = Column(Integer, ForeignKey("shared_cedula_registry.id"))

    # Loan application data
    requested_amount = Column(Float)
    approved_amount = Column(Float)
    selected_frecuencia = Column(String(20))
    network_score_at_session = Column(Integer)
    risk_level_at_session = Column(String(20))

    # Result
    loan_created = Column(Boolean, default=False)
    loan_id = Column(Integer, ForeignKey("loans.id"))
    rejection_reason = Column(String(255))

    # Session tracking
    message_count = Column(Integer, default=0)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    last_activity = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
    expires_at = Column(DateTime(timezone=True))  # Session timeout

    # Error tracking
    error_count = Column(Integer, default=0)
    last_error = Column(Text)

    # Relationships
    organization = relationship("Organization", back_populates="bot_sessions")
    ocr_results = relationship("OCRResult", back_populates="session")

    def __repr__(self):
        return f"<BotSession phone={self.phone_number} state={self.state}>"

    def update_context(self, key: str, value):
        """Update a single key in context"""
        if self.context is None:
            self.context = {}
        self.context[key] = value

    def get_context(self, key: str, default=None):
        """Get a value from context"""
        if self.context is None:
            return default
        return self.context.get(key, default)


class OCRResult(Base):
    """
    Stores OCR processing results for cedula images.
    Keeps track of all OCR attempts for debugging and improvement.
    """
    __tablename__ = "ocr_results"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("whatsapp_bot_sessions.id"), index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)

    # Image data
    whatsapp_media_id = Column(String(100))  # WhatsApp media ID
    image_url = Column(String(500))  # Stored image URL or path
    image_hash = Column(String(64))  # SHA256 for deduplication
    image_type = Column(String(20))  # image/jpeg, image/png

    # OCR results
    extracted_cedula = Column(String(13))
    cedula_valid = Column(Boolean, default=False)  # Passed Luhn validation
    confidence_score = Column(Float)  # 0-1 confidence
    raw_ocr_text = Column(Text)  # Full OCR output

    # Detected regions (for debugging)
    detected_regions = Column(JSON)  # Bounding boxes of detected text

    # Processing details
    ocr_provider = Column(String(50))  # google_vision, aws_textract, tesseract
    processing_time_ms = Column(Integer)
    success = Column(Boolean, default=False)
    error_message = Column(String(255))
    retry_count = Column(Integer, default=0)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    session = relationship("WhatsAppBotSession", back_populates="ocr_results")

    def __repr__(self):
        return f"<OCRResult cedula={self.extracted_cedula} success={self.success}>"


class BotMessage(Base):
    """
    Log of all messages sent/received by the WhatsApp bot.
    For debugging, analytics, and conversation history.
    """
    __tablename__ = "bot_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("whatsapp_bot_sessions.id"), index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)

    # Message details
    direction = Column(String(10), nullable=False)  # inbound, outbound
    message_type = Column(String(20), nullable=False)  # text, image, button, template
    content = Column(Text)  # Text content or media description

    # WhatsApp IDs
    whatsapp_message_id = Column(String(100))
    whatsapp_media_id = Column(String(100))

    # State at message time
    state_at_message = Column(String(50))

    # Delivery status (for outbound)
    status = Column(String(20), default="sent")  # sent, delivered, read, failed
    status_updated_at = Column(DateTime(timezone=True))

    # Timestamps
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<BotMessage {self.direction} type={self.message_type}>"
