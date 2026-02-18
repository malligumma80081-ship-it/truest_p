from sqlalchemy.orm import Session
from app.db.models import AuditLog
from app.schemas.audit import AuditLogCreate
from app.utils.logger import logger

class AuditService:
    @staticmethod
    def log_action(
        db: Session,
        user_id: int,
        action: str,
        target_id: int = None,
        target_type: str = None,
        details: str = None
    ):
        """
        Record an action in the audit log.
        """
        try:
            db_obj = AuditLog(
                user_id=user_id,
                action=action,
                target_id=target_id,
                target_type=target_type,
                details=details
            )
            db.add(db_obj)
            db.commit()
            db.refresh(db_obj)
            logger.info(f"Audit log created: {action} by user {user_id} on {target_type} {target_id}")
            return db_obj
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create audit log: {str(e)}")
            return None

audit_service = AuditService()
