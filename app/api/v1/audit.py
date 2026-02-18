from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import AuditLog, User
from app.schemas.audit import AuditLogOut
from app.schemas.common import ResponseBase
from app.api import deps

router = APIRouter()

@router.get("/", response_model=ResponseBase[List[AuditLogOut]])
async def get_audit_logs(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    user_id: int = None,
    action: str = None,
    current_user: User = Depends(deps.get_current_active_admin),
) -> Any:
    """
    List all audit logs (Admin only).
    """
    query = db.query(AuditLog)
    
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    if action:
        query = query.filter(AuditLog.action == action)
        
    logs = query.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
    return ResponseBase(data=logs)

@router.get("/me", response_model=ResponseBase[List[AuditLogOut]])
async def get_my_audit_logs(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Get audit logs for the current user.
    """
    logs = db.query(AuditLog).filter(
        AuditLog.user_id == current_user.id
    ).order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
    
    return ResponseBase(data=logs)
