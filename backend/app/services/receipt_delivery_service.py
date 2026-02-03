from datetime import datetime
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.receipt_delivery import ReceiptDelivery
from app.models.client import Client
from app.models.receipt import Receipt
from app.services.whatsapp_service import WhatsAppService
from app.services.sms_service import SmsService


class ReceiptDeliveryService:
    @staticmethod
    def _build_message(receipt: Receipt, amount: float) -> str:
        verify_url = f"{settings.RECEIPT_VERIFY_BASE_URL}/{receipt.number}?h={receipt.verification_hash}"
        return (
            f"Recibo #{receipt.number}\n"
            f"Monto: RD${amount:,.2f}\n"
            f"Verificar: {verify_url}"
        )

    @staticmethod
    def deliver_receipt(db: Session, receipt: Receipt, client: Client, amount: float) -> ReceiptDelivery:
        message = ReceiptDeliveryService._build_message(receipt, amount)
        now = datetime.utcnow()

        delivery = ReceiptDelivery(
            receipt_id=receipt.id,
            client_id=client.id,
            channel="whatsapp",
            status="pending",
            attempts=0,
            last_attempt_at=now
        )
        db.add(delivery)
        db.commit()
        db.refresh(delivery)

        # Attempt WhatsApp
        wa_result = WhatsAppService.send_message(
            db=db,
            phone=client.telefono,
            message=message,
            sender_type="bot"
        )
        delivery.attempts += 1
        delivery.last_attempt_at = now

        if wa_result.get("success"):
            delivery.status = "sent"
            delivery.delivered_at = now
            db.commit()
            return delivery

        # Fallback to SMS
        sms_success = SmsService.send_sms(client.telefono, message)
        delivery.channel = "sms"
        delivery.attempts += 1
        delivery.last_attempt_at = datetime.utcnow()

        if sms_success:
            delivery.status = "unconfirmed"
            delivery.delivered_at = datetime.utcnow()
        else:
            delivery.status = "failed"
            delivery.last_error = "WhatsApp y SMS fallaron"
            client.phone_delivery_failures += 1
            if client.phone_delivery_failures >= 3:
                client.phone_update_required = True

        db.commit()
        return delivery
