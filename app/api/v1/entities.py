from typing import List, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import Entity, User
from app.schemas.entity import EntityCreate, EntityOut, EntityUpdate
from app.schemas.common import ResponseBase
from app.api import deps
from app.services.scoring_service import ScoringService
from app.services.audit_service import audit_service

router = APIRouter()

@router.post("/", response_model=ResponseBase[EntityOut], status_code=status.HTTP_201_CREATED)
async def create_entity(
    *,
    db: Session = Depends(get_db),
    entity_in: EntityCreate,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Onboard a new entity (Company or Person).
    """
    # Check if tax_id already exists if provided (and not deleted)
    if entity_in.tax_id:
        existing_entity = db.query(Entity).filter(
            Entity.tax_id == entity_in.tax_id,
            Entity.is_deleted == "False"
        ).first()
        if existing_entity:
            raise HTTPException(
                status_code=400,
                detail="Entity with this Tax ID already exists.",
            )
    
    db_obj = Entity(
        **entity_in.model_dump(),
        onboarded_by=current_user.id
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    
    # Audit logging
    audit_service.log_action(
        db,
        user_id=current_user.id,
        action="CREATE_ENTITY",
        target_id=db_obj.id,
        target_type="Entity",
        details=f"Onboarded entity: {db_obj.name} ({db_obj.type})"
    )
    
    return ResponseBase(message="Entity onboarded successfully", data=db_obj)

@router.get("/", response_model=ResponseBase[List[EntityOut]])
async def get_entities(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    name: Optional[str] = None,
    type: Optional[str] = None,
    tax_id: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    List all onboarded entities with optional filtering.
    """
    query = db.query(Entity).filter(Entity.is_deleted == "False")
    
    # Role-based filtering: Clients only see their own entities
    if current_user.role == "Client":
        query = query.filter(Entity.onboarded_by == current_user.id)
    
    if name:
        query = query.filter(Entity.name.ilike(f"%{name}%"))
    if type:
        query = query.filter(Entity.type == type)
    if tax_id:
        query = query.filter(Entity.tax_id == tax_id)
    if status:
        query = query.filter(Entity.status == status)
        
    entities = query.offset(skip).limit(limit).all()
    return ResponseBase(data=entities)

@router.get("/{entity_id}", response_model=ResponseBase[EntityOut])
async def get_entity(
    *,
    db: Session = Depends(get_db),
    entity_id: int,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Get detailed information about a specific entity.
    """
    query = db.query(Entity).filter(Entity.id == entity_id, Entity.is_deleted == "False")
    
    # Role-based filtering: Clients only see their own entities
    if current_user.role == "Client":
        query = query.filter(Entity.onboarded_by == current_user.id)
        
    entity = query.first()
    if not entity:
        raise HTTPException(
            status_code=404,
            detail="Entity not found or access denied",
        )
    return ResponseBase(data=entity)

@router.put("/{entity_id}", response_model=ResponseBase[EntityOut])
async def update_entity(
    *,
    db: Session = Depends(get_db),
    entity_id: int,
    entity_in: EntityUpdate,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Update an existing entity.
    """
    query = db.query(Entity).filter(Entity.id == entity_id, Entity.is_deleted == "False")
    
    # Role-based filtering: Clients can only update their own entities
    if current_user.role == "Client":
        query = query.filter(Entity.onboarded_by == current_user.id)
        
    entity = query.first()
    if not entity:
        raise HTTPException(
            status_code=404,
            detail="Entity not found or access denied",
        )
    
    # Check Tax ID uniqueness if it's being updated
    if entity_in.tax_id and entity_in.tax_id != entity.tax_id:
        existing_entity = db.query(Entity).filter(
            Entity.tax_id == entity_in.tax_id,
            Entity.is_deleted == "False"
        ).first()
        if existing_entity:
            raise HTTPException(
                status_code=400,
                detail="Another entity with this Tax ID already exists.",
            )

    update_data = entity_in.model_dump(exclude_unset=True)
    for field in update_data:
        setattr(entity, field, update_data[field])

    db.add(entity)
    db.commit()
    db.refresh(entity)

    # Automatically re-calculate score if metadata changed
    if entity_in.metadata_info:
        from app.services.cache_service import cache_service
        # Invalidate cache before recalculation
        cache_service.invalidate_score(entity.id)
        
        scoring_service = ScoringService(db)
        await scoring_service.calculate_entity_score(entity.id)

    # Audit logging
    audit_service.log_action(
        db,
        user_id=current_user.id,
        action="UPDATE_ENTITY",
        target_id=entity.id,
        target_type="Entity",
        details=f"Updated entity: {entity.name}. Changes: {update_data}"
    )

    return ResponseBase(message="Entity updated successfully", data=entity)

@router.delete("/{entity_id}", response_model=ResponseBase[EntityOut])
async def delete_entity(
    *,
    db: Session = Depends(get_db),
    entity_id: int,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Soft delete an entity.
    """
    query = db.query(Entity).filter(Entity.id == entity_id, Entity.is_deleted == "False")
    
    # Role-based protection: Analysts cannot delete. Clients can only delete their own.
    if current_user.role == "Analyst":
         raise HTTPException(status_code=403, detail="Analysts cannot delete entities.")
         
    if current_user.role == "Client":
        query = query.filter(Entity.onboarded_by == current_user.id)
        
    entity = query.first()
    if not entity:
        raise HTTPException(
            status_code=404,
            detail="Entity not found or access denied",
        )
    
    entity.is_deleted = "True"
    db.add(entity)
    db.commit()
    db.refresh(entity)
    
    # Audit logging
    audit_service.log_action(
        db,
        user_id=current_user.id,
        action="DELETE_ENTITY",
        target_id=entity.id,
        target_type="Entity",
        details=f"Soft-deleted entity: {entity.name}"
    )
    
    return ResponseBase(message="Entity soft-deleted successfully", data=entity)
