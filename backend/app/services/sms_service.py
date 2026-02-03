from typing import Optional


class SmsService:
    """
    Placeholder SMS service.
    Replace with real provider (Twilio, etc.).
    """
    @staticmethod
    def send_sms(phone: str, message: str) -> bool:
        # For now, simulate success if phone exists
        if not phone:
            return False
        # Implement provider integration later
        return True

