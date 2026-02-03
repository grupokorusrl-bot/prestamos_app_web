from datetime import datetime, timedelta
from typing import Optional, Dict
from sqlalchemy.orm import Session

from app.models.payment import Payment, PaymentSchedule
from app.models.payment_void import PaymentVoid
from app.models.payment_allocation import PaymentAllocation
from app.models.receipt import Receipt
from app.services.loan_service import LoanService


class PaymentVoidService:
    @staticmethod
    def can_void(payment: Payment) -> bool:
        if not payment:
            return False
        return True

    @staticmethod
    def void_payment(
        db: Session,
        payment_id: int,
        voided_by: int,
        reason: str,
        replacement_payment_id: Optional[int] = None
    ) -> Dict:
        payment = db.query(Payment).filter(Payment.id == payment_id).first()
        if not payment:
            return {"success": False, "error": "Pago no encontrado"}

        existing_void = db.query(PaymentVoid).filter(PaymentVoid.payment_id == payment_id).first()
        if existing_void:
            return {"success": False, "error": "Pago ya fue anulado"}

        allocations = db.query(PaymentAllocation).filter(
            PaymentAllocation.payment_id == payment_id
        ).all()

        # Revert schedule items
        for alloc in allocations:
            schedule = db.query(PaymentSchedule).filter(PaymentSchedule.id == alloc.schedule_id).first()
            if schedule:
                schedule.pagado = False
                schedule.fecha_pago = None
                schedule.monto_pagado = 0

        # Adjust loan totals
        loan = payment.loan
        if loan:
            loan.monto_pagado = max(0, loan.monto_pagado - payment.monto)
            loan.cuotas_pagadas = max(0, loan.cuotas_pagadas - len(allocations))
            loan.mora_pagada = max(0, loan.mora_pagada - payment.monto_mora)
            LoanService.update_loan_status(db, loan)

        # Mark receipt voided
        receipt = db.query(Receipt).filter(Receipt.payment_id == payment_id).first()
        if receipt:
            receipt.status = "voided"
            receipt.voided_at = datetime.utcnow()
            receipt.voided_by = voided_by
            receipt.void_reason = reason

        void_entry = PaymentVoid(
            payment_id=payment_id,
            voided_by=voided_by,
            void_reason=reason,
            replacement_payment_id=replacement_payment_id
        )
        db.add(void_entry)
        db.commit()

        return {"success": True, "payment_id": payment_id}

