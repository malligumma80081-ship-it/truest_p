from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import User
from app.schemas.feature_flag import FeatureFlagCreate, FeatureFlagOut, FeatureFlagUpdate
from app.schemas.common import ResponseBase
from app.api import deps
from app.services.feature_flag_service import feature_flag_service
from app.services.audit_service import audit_service

router = APIRouter()

@router.get("/", response_model=ResponseBase[List[FeatureFlagOut]])
async def get_feature_flags(
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_analyst),
) -> Any:
    """
    List all available feature flags.
    """
    flags = feature_flag_service.get_all_flags(db)
    return ResponseBase(data=flags)

@router.post("/", response_model=ResponseBase[FeatureFlagOut], status_code=status.HTTP_201_CREATED)
async def create_feature_flag(
    *,
    db: Session = Depends(get_db),
    flag_in: FeatureFlagCreate,
    current_user: User = Depends(deps.get_current_active_admin),
) -> Any:
    """
    Create a new feature flag (Admin only).
    """
    db_obj = feature_flag_service.create_flag(
        db, 
        name=flag_in.name, 
        description=flag_in.description, 
        is_enabled=(flag_in.is_enabled == "True")
    )
    
    # Audit log
    audit_service.log_action(
        db,
        user_id=current_user.id,
        action="CREATE_FEATURE_FLAG",
        target_id=db_obj.id,
        target_type="FeatureFlag",
        details=f"Created flag: {db_obj.name}"
    )
    
    return ResponseBase(message="Feature flag created successfully", data=db_obj)

@router.patch("/{flag_id}", response_model=ResponseBase[FeatureFlagOut])
async def update_feature_flag(
    *,
    db: Session = Depends(get_db),
    flag_id: int,
    flag_in: FeatureFlagUpdate,
    current_user: User = Depends(deps.get_current_active_admin),
) -> Any:
    """
    Update a feature flag state (Admin only).
    """
    is_enabled_bool = None
    if flag_in.is_enabled is not None:
        is_enabled_bool = (flag_in.is_enabled == "True")
        
    db_obj = feature_flag_service.update_flag(
        db, 
        flag_id=flag_id, 
        is_enabled=is_enabled_bool, 
        description=flag_in.description
    )
    
    if not db_obj:
        raise HTTPException(status_code=404, detail="Feature flag not found")
        
    # Audit log
    audit_service.log_action(
        db,
        user_id=current_user.id,
        action="UPDATE_FEATURE_FLAG",
        target_id=db_obj.id,
        target_type="FeatureFlag",
        details=f"Updated flag: {db_obj.name}. Enabled: {db_obj.is_enabled}"
    )
    
    return ResponseBase(message="Feature flag updated successfully", data=db_obj)
