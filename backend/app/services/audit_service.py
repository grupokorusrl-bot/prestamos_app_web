from typing import Optional, Dict
from sqlalchemy.orm import Session
from app.models.audit import AuditLog


class AuditService:
    @staticmethod
    def log(
        db: Session,
        action: str,
        entity_type: str,
        entity_id: Optional[int],
        actor_user_id: Optional[int],
        actor_role: Optional[str] = None,
        status: str = "success",
        reason: Optional[str] = None,
        metadata: Optional[Dict] = None,
        gps_lat: Optional[float] = None,
        gps_lng: Optional[float] = None
    ) -> None:
        entry = AuditLog(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            status=status,
            reason=reason,
            metadata_json=metadata or {},
            gps_lat=gps_lat,
            gps_lng=gps_lng
        )
        db.add(entry)
        db.commit()

    @staticmethod
    def safe_log(*args, **kwargs) -> None:
        """Best-effort log that never raises."""
        try:
            AuditService.log(*args, **kwargs)
        except Exception:
            pass
