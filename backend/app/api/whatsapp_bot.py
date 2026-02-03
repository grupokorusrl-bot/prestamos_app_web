import os
import hmac
import hashlib
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.organization import Organization
from app.models.whatsapp_bot import WhatsAppBotSession, OCRResult, BotMessage
from app.services.whatsapp_bot_service import WhatsAppBotService

router = APIRouter()


# ============ Webhook Verification ============

@router.get("/webhook/{org_id}")
async def verify_webhook(
    org_id: int,
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    db: Session = Depends(get_db)
):
    """
    Meta webhook verification endpoint.
    Called by Meta to verify the webhook URL.
    """
    # Get organization
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Verify token
    expected_token = org.whatsapp_webhook_secret or os.getenv("WHATSAPP_WEBHOOK_SECRET", "")

    if hub_mode == "subscribe" and hub_verify_token == expected_token:
        return PlainTextResponse(content=hub_challenge)

    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook/{org_id}")
async def receive_webhook(
    org_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Receive incoming WhatsApp messages from Meta webhook.
    Processes messages and triggers bot responses.
    """
    # Get organization
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    if not org.bot_enabled:
        return {"status": "bot_disabled"}

    # Verify webhook signature (optional but recommended)
    signature = request.headers.get("X-Hub-Signature-256", "")
    body = await request.body()

    if org.whatsapp_webhook_secret and signature:
        expected = "sha256=" + hmac.new(
            org.whatsapp_webhook_secret.encode(),
            body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(signature, expected):
            raise HTTPException(status_code=403, detail="Invalid signature")

    # Parse payload
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    # Process with bot service
    bot_service = WhatsAppBotService(db)
    responses = await bot_service.handle_webhook(payload, org_id)

    # Send responses
    for resp in responses:
        await bot_service.send_message(
            resp['to'],
            resp['message'],
            org_id
        )

    return {"status": "ok", "responses_sent": len(responses)}


# ============ Bot Management Endpoints ============

@router.get("/sessions")
def get_bot_sessions(
    status: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get bot sessions for the organization.
    """
    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(status_code=400, detail="Usuario no asociado a una organizacion")

    query = db.query(WhatsAppBotSession).filter(
        WhatsAppBotSession.organization_id == organization_id
    )

    if status:
        query = query.filter(WhatsAppBotSession.state == status)

    sessions = query.order_by(
        WhatsAppBotSession.updated_at.desc()
    ).limit(limit).all()

    return [
        {
            "id": s.id,
            "phone_number": s.phone_number,
            "state": s.state,
            "extracted_cedula": s.extracted_cedula,
            "loan_created": s.loan_created,
            "loan_id": s.loan_id,
            "started_at": s.started_at.isoformat() if s.started_at else None,
            "completed_at": s.completed_at.isoformat() if s.completed_at else None,
            "updated_at": s.updated_at.isoformat() if s.updated_at else None
        }
        for s in sessions
    ]


@router.get("/sessions/{session_id}")
def get_session_detail(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get detailed information about a bot session.
    """
    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(status_code=400, detail="Usuario no asociado a una organizacion")

    session = db.query(WhatsAppBotSession).filter(
        WhatsAppBotSession.id == session_id,
        WhatsAppBotSession.organization_id == organization_id
    ).first()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Get OCR results
    ocr_results = db.query(OCRResult).filter(
        OCRResult.session_id == session_id
    ).all()

    # Get messages
    messages = db.query(BotMessage).filter(
        BotMessage.session_id == session_id
    ).order_by(BotMessage.sent_at).all()

    return {
        "session": {
            "id": session.id,
            "phone_number": session.phone_number,
            "state": session.state,
            "extracted_cedula": session.extracted_cedula,
            "context": session.context,
            "loan_created": session.loan_created,
            "loan_id": session.loan_id,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "completed_at": session.completed_at.isoformat() if session.completed_at else None
        },
        "ocr_results": [
            {
                "id": o.id,
                "extracted_cedula": o.extracted_cedula,
                "confidence_score": o.confidence_score,
                "ocr_provider": o.ocr_provider,
                "success": o.success,
                "error_message": o.error_message,
                "processed_at": o.processed_at.isoformat() if o.processed_at else None
            }
            for o in ocr_results
        ],
        "messages": [
            {
                "id": m.id,
                "direction": m.direction,
                "message_type": m.message_type,
                "content": m.content,
                "sent_at": m.sent_at.isoformat() if m.sent_at else None
            }
            for m in messages
        ]
    }


@router.get("/ocr-results")
def get_ocr_results(
    success_only: bool = False,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get OCR processing results for the organization.
    """
    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(status_code=400, detail="Usuario no asociado a una organizacion")

    query = db.query(OCRResult).filter(
        OCRResult.organization_id == organization_id
    )

    if success_only:
        query = query.filter(OCRResult.success == True)

    results = query.order_by(
        OCRResult.processed_at.desc()
    ).limit(limit).all()

    return [
        {
            "id": r.id,
            "session_id": r.session_id,
            "extracted_cedula": r.extracted_cedula,
            "extracted_name": r.extracted_name,
            "confidence_score": r.confidence_score,
            "ocr_provider": r.ocr_provider,
            "success": r.success,
            "error_message": r.error_message,
            "processed_at": r.processed_at.isoformat() if r.processed_at else None
        }
        for r in results
    ]


@router.get("/stats")
def get_bot_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get bot usage statistics for the organization.
    """
    from sqlalchemy import func
    from datetime import date, timedelta

    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(status_code=400, detail="Usuario no asociado a una organizacion")

    today = date.today()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)

    # Total sessions
    total_sessions = db.query(func.count(WhatsAppBotSession.id)).filter(
        WhatsAppBotSession.organization_id == organization_id
    ).scalar()

    # Sessions this week
    week_sessions = db.query(func.count(WhatsAppBotSession.id)).filter(
        WhatsAppBotSession.organization_id == organization_id,
        func.date(WhatsAppBotSession.started_at) >= week_ago
    ).scalar()

    # Completed sessions (loans created)
    completed_sessions = db.query(func.count(WhatsAppBotSession.id)).filter(
        WhatsAppBotSession.organization_id == organization_id,
        WhatsAppBotSession.loan_created == True
    ).scalar()

    # Conversion rate
    conversion_rate = (completed_sessions / total_sessions * 100) if total_sessions > 0 else 0

    # OCR success rate
    total_ocr = db.query(func.count(OCRResult.id)).filter(
        OCRResult.organization_id == organization_id
    ).scalar()

    successful_ocr = db.query(func.count(OCRResult.id)).filter(
        OCRResult.organization_id == organization_id,
        OCRResult.success == True
    ).scalar()

    ocr_success_rate = (successful_ocr / total_ocr * 100) if total_ocr > 0 else 0

    # Sessions by state
    state_distribution = db.query(
        WhatsAppBotSession.state,
        func.count(WhatsAppBotSession.id)
    ).filter(
        WhatsAppBotSession.organization_id == organization_id
    ).group_by(
        WhatsAppBotSession.state
    ).all()

    return {
        "total_sessions": total_sessions,
        "sessions_this_week": week_sessions,
        "completed_sessions": completed_sessions,
        "conversion_rate": round(conversion_rate, 1),
        "total_ocr_attempts": total_ocr,
        "successful_ocr": successful_ocr,
        "ocr_success_rate": round(ocr_success_rate, 1),
        "state_distribution": {state: count for state, count in state_distribution}
    }


# ============ Bot Configuration ============

class BotConfigUpdate(BaseModel):
    bot_enabled: Optional[bool] = None
    whatsapp_phone_id: Optional[str] = None
    whatsapp_token: Optional[str] = None
    whatsapp_webhook_secret: Optional[str] = None
    auto_approval_enabled: Optional[bool] = None
    auto_approval_max_amount: Optional[float] = None


@router.get("/config")
def get_bot_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get bot configuration for the organization.
    """
    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(status_code=400, detail="Usuario no asociado a una organizacion")

    org = db.query(Organization).filter(Organization.id == organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    return {
        "bot_enabled": org.bot_enabled,
        "whatsapp_phone_id": org.whatsapp_phone_id,
        "whatsapp_token": "***" if org.whatsapp_token else None,  # Don't expose full token
        "whatsapp_webhook_secret": "***" if org.whatsapp_webhook_secret else None,
        "webhook_url": f"/api/whatsapp-bot/webhook/{organization_id}",
        "auto_approval_enabled": org.auto_approval_enabled,
        "auto_approval_max_amount": org.auto_approval_max_amount
    }


@router.put("/config")
def update_bot_config(
    config: BotConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update bot configuration for the organization.
    Requires admin role.
    """
    if current_user.role not in ['admin', 'super_admin']:
        raise HTTPException(status_code=403, detail="Requires admin role")

    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(status_code=400, detail="Usuario no asociado a una organizacion")

    org = db.query(Organization).filter(Organization.id == organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Update fields if provided
    if config.bot_enabled is not None:
        org.bot_enabled = config.bot_enabled

    if config.whatsapp_phone_id is not None:
        org.whatsapp_phone_id = config.whatsapp_phone_id

    if config.whatsapp_token is not None:
        org.whatsapp_token = config.whatsapp_token

    if config.whatsapp_webhook_secret is not None:
        org.whatsapp_webhook_secret = config.whatsapp_webhook_secret

    if config.auto_approval_enabled is not None:
        org.auto_approval_enabled = config.auto_approval_enabled

    if config.auto_approval_max_amount is not None:
        org.auto_approval_max_amount = config.auto_approval_max_amount

    db.commit()

    return {"message": "Configuration updated successfully"}


@router.post("/test-message")
async def send_test_message(
    phone: str,
    message: str = "Este es un mensaje de prueba del bot de prestamos.",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Send a test message to verify WhatsApp configuration.
    """
    if current_user.role not in ['admin', 'super_admin']:
        raise HTTPException(status_code=403, detail="Requires admin role")

    organization_id = current_user.organization_id
    if not organization_id:
        raise HTTPException(status_code=400, detail="Usuario no asociado a una organizacion")

    bot_service = WhatsAppBotService(db)
    success = await bot_service.send_message(
        phone,
        {"type": "text", "text": {"body": message}},
        organization_id
    )

    if success:
        return {"message": "Test message sent successfully"}
    else:
        raise HTTPException(status_code=500, detail="Failed to send test message")
