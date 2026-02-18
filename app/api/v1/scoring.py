from typing import List, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import ScoreRecord, Entity, User, ScoringRule
from app.schemas.scoring import ScoreRecordCreate, ScoreRecordOut
from app.schemas.rule import ScoringRuleCreate, ScoringRuleOut, ScoringRuleUpdate
from app.schemas.common import ResponseBase
from app.api import deps
from app.services.scoring_service import ScoringService
from app.services.cache_service import cache_service
from app.services.audit_service import audit_service

router = APIRouter()

# --- Scoring Rules Management (Admin Focus) ---

async def create_scoring_rule(
    *,
    db: Session = Depends(get_db),
    rule_in: ScoringRuleCreate,
    current_user: User = Depends(deps.get_current_active_admin)
) -> Any:
    """
    Create a new scoring rule (Admin only).
    """
    existing_rule = db.query(ScoringRule).filter(ScoringRule.code == rule_in.code).first()
    if existing_rule:
        raise HTTPException(status_code=400, detail="Rule with this code already exists.")
    
    db_obj = ScoringRule(**rule_in.model_dump())
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    
    # Invalidate all cached scores since a new rule affects all calculations
    cache_service.invalidate_all_scores()
    
    # Audit logging
    audit_service.log_action(
        db, 
        user_id=current_user.id,
        action="CREATE_RULE",
        target_id=db_obj.id,
        target_type="ScoringRule",
        details=f"Created rule: {db_obj.code}"
    )
    
    return ResponseBase(message="Scoring rule created successfully. All cached scores invalidated.", data=db_obj)

@router.get("/rules", response_model=ResponseBase[List[ScoringRuleOut]])
async def get_scoring_rules(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
) -> Any:
    """
    List all scoring rules.
    """
    rules = db.query(ScoringRule).offset(skip).limit(limit).all()
    return ResponseBase(data=rules)

@router.put("/rules/{rule_id}", response_model=ResponseBase[ScoringRuleOut], dependencies=[Depends(deps.get_current_active_admin)])
async def update_scoring_rule(
    *,
    db: Session = Depends(get_db),
    rule_id: int,
    rule_in: ScoringRuleUpdate,
    current_user: User = Depends(deps.get_current_active_admin)
) -> Any:
    """
    Update a scoring rule's weight, category, or status (Admin only).
    """
    rule = db.query(ScoringRule).filter(ScoringRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    update_data = rule_in.model_dump(exclude_unset=True)
    for field in update_data:
        setattr(rule, field, update_data[field])
    
    db.add(rule)
    db.commit()
    db.refresh(rule)
    
    # Invalidate all cached scores since rule logic changed
    cache_service.invalidate_all_scores()
    
    # Audit logging
    audit_service.log_action(
        db,
        user_id=current_user.id,
        action="UPDATE_RULE",
        target_id=rule.id,
        target_type="ScoringRule",
        details=f"Updated rule: {rule.code}. Changes: {update_data}"
    )
    
    return ResponseBase(message="Scoring rule updated successfully. All cached scores invalidated.", data=rule)

# --- Score History & Records ---

@router.post("/", response_model=ResponseBase[ScoreRecordOut], status_code=status.HTTP_201_CREATED)
async def create_score_record(
    *,
    db: Session = Depends(get_db),
    score_in: ScoreRecordCreate,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Record a new score calculation for an entity.
    """
    # Verify entity exists and is not deleted
    entity = db.query(Entity).filter(
        Entity.id == score_in.entity_id,
        Entity.is_deleted == "False"
    ).first()
    if not entity:
        raise HTTPException(
            status_code=404,
            detail="Entity not found or deleted",
        )
    
    db_obj = ScoreRecord(
        **score_in.model_dump()
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return ResponseBase(message="Score record created successfully", data=db_obj)

@router.get("/", response_model=ResponseBase[List[ScoreRecordOut]])
async def get_all_scores(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    entity_id: Optional[int] = None,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    List all trust/risk scores history with optional filtering.
    """
    query = db.query(ScoreRecord).join(Entity)
    
    # Role-based filtering: Clients only see scores for their own entities
    if current_user.role == "Client":
        query = query.filter(Entity.onboarded_by == current_user.id)
        
    if entity_id:
        query = query.filter(ScoreRecord.entity_id == entity_id)
        
    scores = query.order_by(ScoreRecord.calculated_at.desc()).offset(skip).limit(limit).all()
    return ResponseBase(data=scores)

@router.get("/entity/{entity_id}", response_model=ResponseBase[List[ScoreRecordOut]])
async def get_entity_score_history(
    *,
    db: Session = Depends(get_db),
    entity_id: int,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Get the full score history for a specific entity.
    """
    # Verify entity exists and access is allowed
    query = db.query(Entity).filter(Entity.id == entity_id, Entity.is_deleted == "False")
    
    if current_user.role == "Client":
        query = query.filter(Entity.onboarded_by == current_user.id)
        
    entity = query.first()
    if not entity:
        raise HTTPException(
            status_code=404,
            detail="Entity not found or access denied",
        )
    
    scores = db.query(ScoreRecord).filter(
        ScoreRecord.entity_id == entity_id
    ).order_by(ScoreRecord.calculated_at.desc()).offset(skip).limit(limit).all()
    
    return ResponseBase(data=scores)

@router.get("/{score_id}", response_model=ResponseBase[ScoreRecordOut])
async def get_score_record(
    *,
    db: Session = Depends(get_db),
    score_id: int,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Get detailed information about a specific score calculation record.
    """
    query = db.query(ScoreRecord).join(Entity).filter(ScoreRecord.id == score_id)
    
    if current_user.role == "Client":
        query = query.filter(Entity.onboarded_by == current_user.id)
        
    score = query.first()
    if not score:
        raise HTTPException(status_code=404, detail="Score record not found or access denied")
    return ResponseBase(data=score)

@router.post("/calculate/{entity_id}", response_model=ResponseBase[ScoreRecordOut])
async def calculate_score(
    request: Request,
    *,
    db: Session = Depends(get_db),
    entity_id: int,
    current_user: User = Depends(deps.get_current_user),
) -> Any:
    """
    Trigger a fresh trust/risk score calculation for a specific entity.
    Invalidates cache and recalculates from scratch.
    
    Rate limited to 10 requests per minute per IP to prevent AI cost abuse.
    """
    from slowapi import Limiter
    from slowapi.util import get_remote_address
    limiter = Limiter(key_func=get_remote_address)
    
    # Apply rate limit: 10 requests per minute for expensive AI operations
    limiter.limit("10/minute")(request)
    
    # Access check: verify entity and ownership
    entity_query = db.query(Entity).filter(Entity.id == entity_id, Entity.is_deleted == "False")
    if current_user.role == "Client":
        entity_query = entity_query.filter(Entity.onboarded_by == current_user.id)
        
    entity = entity_query.first()
    if not entity:
         raise HTTPException(status_code=404, detail="Entity not found or access denied")

    scoring_service = ScoringService(db)
    try:
        # Invalidate existing cache before recalculation
        cache_service.invalidate_score(entity_id)
        
        score_record = await scoring_service.calculate_entity_score(entity_id)
        
        # Cache the newly calculated score
        score_dict = {
            "id": score_record.id,
            "entity_id": score_record.entity_id,
            "overall_score": score_record.overall_score,
            "risk_level": score_record.risk_level,
            "breakdown": score_record.breakdown,
            "version": score_record.version,
            "calculated_at": score_record.calculated_at.isoformat() if score_record.calculated_at else None,
            "ai_reasoning": score_record.ai_reasoning,
            "ai_insight": score_record.ai_insight
        }
        cache_service.set_score(entity_id, score_dict)
        
        # Audit logging
        audit_service.log_action(
            db,
            user_id=current_user.id,
            action="CALCULATE_SCORE",
            target_id=entity_id,
            target_type="Entity",
            details=f"Calculated score: {score_record.overall_score} ({score_record.risk_level})"
        )
        
        return ResponseBase(message="Trust score calculated successfully", data=score_record)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scoring engine failure: {str(e)}")

@router.post("/reevaluate-all", response_model=ResponseBase[dict], dependencies=[Depends(deps.get_current_active_admin)])
async def reevaluate_all(
    *,
    db: Session = Depends(get_db),
    current_user: User = Depends(deps.get_current_active_admin)
) -> Any:
    """
    Forces a platform-wide re-calculation of trust scores for all active entities.
    Typically used after updating scoring rules or logic (Admin only).
    Invalidates all cached scores.
    """
    # Clear all cached scores before bulk recalculation
    cache_service.invalidate_all_scores()
    
    scoring_service = ScoringService(db)
    result = await scoring_service.reevaluate_all_entities()
    
    # Audit logging
    audit_service.log_action(
        db,
        user_id=current_user.id,
        action="REEVALUATE_ALL",
        details=f"Triggered platform-wide re-evaluation. Result: {result}"
    )
    
    return ResponseBase(message="Platform-wide re-evaluation completed", data=result)
