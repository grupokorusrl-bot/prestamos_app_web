from datetime import datetime
from sqlalchemy.orm import Session

from app.models.dispute import PaymentDispute, RuteroHold


class DisputeService:
    @staticmethod
    def open_dispute(
        db: Session,
        client_id: int,
        rutero_id: int,
        reason: str,
        created_by: int,
        payment_id: int = None,
        details: str = None
    ) -> PaymentDispute:
        dispute = PaymentDispute(
            client_id=client_id,
            payment_id=payment_id,
            rutero_id=rutero_id,
            reason=reason,
            details=details,
            created_by=created_by,
            status="open"
        )
        db.add(dispute)
        db.commit()
        db.refresh(dispute)

        hold = RuteroHold(
            rutero_id=rutero_id,
            dispute_id=dispute.id,
            status="active"
        )
        db.add(hold)
        db.commit()
        return dispute

    @staticmethod
    def resolve_dispute(
        db: Session,
        dispute_id: int,
        resolved_by: int,
        resolution: str,
        notes: str = None
    ) -> PaymentDispute:
        dispute = db.query(PaymentDispute).filter(PaymentDispute.id == dispute_id).first()
        if not dispute:
            return None

        dispute.status = "resolved" if resolution == "confirmed" else "fraud"
        dispute.resolution = resolution
        dispute.resolution_notes = notes
        dispute.resolved_by = resolved_by
        dispute.resolved_at = datetime.utcnow()

        hold = db.query(RuteroHold).filter(
            RuteroHold.dispute_id == dispute_id,
            RuteroHold.status == "active"
        ).first()
        if hold and resolution == "confirmed":
            hold.status = "released"
            hold.released_at = datetime.utcnow()
            hold.released_by = resolved_by
            hold.release_reason = "Disputa confirmada"

        db.commit()
        db.refresh(dispute)
        return dispute

