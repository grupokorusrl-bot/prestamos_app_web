import hashlib
import hmac
from datetime import datetime
from typing import Dict
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.receipt import Receipt


class ReceiptService:
    @staticmethod
    def generate_number(payment_id: int) -> str:
        date_part = datetime.now().strftime("%Y%m%d")
        return f"RC-{date_part}-{payment_id:06d}"

    @staticmethod
    def generate_hash(number: str, amount: float, issued_at: str) -> str:
        secret = settings.RECEIPT_HASH_SECRET
        raw = f"{number}|{amount:.2f}|{issued_at}"
        return hmac.new(secret.encode(), raw.encode(), hashlib.sha256).hexdigest()

    @staticmethod
    def issue_receipt(db: Session, payment_id: int, amount: float) -> Receipt:
        number = ReceiptService.generate_number(payment_id)
        issued_at_dt = datetime.utcnow()
        issued_at = issued_at_dt.isoformat()
        verification_hash = ReceiptService.generate_hash(number, amount, issued_at)

        receipt = Receipt(
            payment_id=payment_id,
            number=number,
            verification_hash=verification_hash,
            issued_at=issued_at_dt
        )
        db.add(receipt)
        db.commit()
        db.refresh(receipt)
        return receipt

    @staticmethod
    def verify_receipt(db: Session, number: str, verification_hash: str) -> Dict:
        receipt = db.query(Receipt).filter(Receipt.number == number).first()
        if not receipt:
            return {"valid": False, "error": "Recibo no encontrado"}

        if receipt.verification_hash != verification_hash:
            return {"valid": False, "error": "Hash inválido"}

        return {"valid": True, "receipt": receipt}
