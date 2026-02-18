from typing import Dict, Any, List, Optional
import logging
import asyncio
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.models import Entity, ScoringRule, ScoreRecord
from app.services.ai_service import ai_service
from app.services.feature_flag_service import feature_flag_service
from app.utils.logger import logger

class ScoringService:
    """
    Core service for calculating trust and risk scores for entities.
    """

    def __init__(self, db: Session):
        self.db = db

    async def calculate_entity_score(self, entity_id: int, rules: Optional[List[ScoringRule]] = None, use_ai: bool = True) -> ScoreRecord:
        """
        Main entry point for calculating a score for a specific entity.
        Supports optional pre-fetched rules for performance and optional AI augmentation.
        """
        # Fetch Entity
        entity = self.db.query(Entity).filter(
            Entity.id == entity_id,
            Entity.is_deleted == "False"
        ).first()
        
        if not entity:
            logger.error(f"Scoring failed: Entity {entity_id} not found or deleted")
            raise ValueError("Entity not found or is deleted")

        # Fetch Active Rules if not provided
        if rules is None:
            rules = self.db.query(ScoringRule).filter(ScoringRule.is_active == "True").all()
        
        score_record = self._calculate_score_logic(entity, rules)
        
        # AI Augmentation with parallel execution (Day 36)
        # Day 43: Added Feature Flag check for AI Reasoning
        if use_ai and feature_flag_service.is_enabled(self.db, "AI_REASONING", default=True):
            try:
                # Execute both AI calls in parallel for better performance
                ai_reasoning, ai_insight = await asyncio.gather(
                    ai_service.get_risk_reasoning(entity.name, entity.metadata_info or {}),
                    ai_service.explain_score(score_record.overall_score, score_record.breakdown),
                    return_exceptions=True  # Continue even if one fails
                )
                
                # Handle potential exceptions from parallel execution
                if not isinstance(ai_reasoning, Exception):
                    score_record.ai_reasoning = ai_reasoning
                else:
                    logger.error(f"AI reasoning failed: {str(ai_reasoning)}")
                
                if not isinstance(ai_insight, Exception):
                    score_record.ai_insight = ai_insight
                else:
                    logger.error(f"AI insight failed: {str(ai_insight)}")
                    
            except Exception as e:
                logger.error(f"AI Augmentation failed for Entity {entity_id}: {str(e)}")
                # Continue without AI data to ensure core scoring still works
        
        self.db.add(score_record)
        self.db.commit()
        self.db.refresh(score_record)
        
        logger.info(f"Score calculated for Entity {entity_id}: {score_record.overall_score} ({score_record.risk_level} Risk)")
        return score_record

    def _calculate_score_logic(self, entity: Entity, rules: List[ScoringRule]) -> ScoreRecord:
        """
        Executes the mathematical scoring logic without database side-effects.
        Separating this allows for dry-runs, unit testing, and bulk optimization.

        Args:
            entity: The Entity database object to score.
            rules: A list of active ScoringRule objects to apply.

        Returns:
            A transient ScoreRecord object (not yet persisted).
        """
        if not rules:
            logger.warning(f"No active scoring rules found for entity {entity.id}. Defaulting score to 0.0")
        
        # Normalize metadata keys to lowercase for robust lookup
        raw_context = entity.metadata_info or {}
        evaluation_context = {str(k).lower(): v for k, v in raw_context.items()}
        
        breakdown = {}
        total_weighted_points = 0.0
        total_weight = 0.0

        for rule in rules:
            try:
                # Calculate raw score (0-100) based on rule logic
                score = self._evaluate_rule(rule, evaluation_context)
                
                # Apply administrator-configured weight
                weighted_score = score * rule.weight
                total_weighted_points += weighted_score
                total_weight += rule.weight
                
                # Capture detailed breakdown for auditability
                breakdown[rule.code] = {
                    "name": rule.name,
                    "raw_score": score,
                    "weight": rule.weight,
                    "weighted_score": weighted_score
                }
            except Exception as e:
                logger.error(f"Rule evaluation failure | Rule: {rule.code} | Entity: {entity.id} | Error: {str(e)}")
                # Skip failed rule but continue calculation to ensure system availability
                continue

        # Avoid division by zero if weights are not configured
        final_score = (total_weighted_points / total_weight) if total_weight > 0 else 0.0
        
        # Map numerical score to human-readable risk levels
        # Thresholds: 70+ = Low Risk, 40-69 = Medium Risk, <40 = High Risk
        if final_score >= 70:
            risk_level = "Low"
        elif final_score >= 40:
            risk_level = "Medium"
        else:
            risk_level = "High"

        return ScoreRecord(
            entity_id=entity.id,
            overall_score=round(final_score, 2),
            risk_level=risk_level,
            breakdown=breakdown,
            version=settings.SCORING_ENGINE_VERSION
        )

    def _evaluate_rule(self, rule: ScoringRule, context: Dict[str, Any]) -> float:
        """
        Dispatches rule evaluation to specific logic branches based on rule code.
        Each branch returns a score between 0.0 (High Risk) and 100.0 (High Trust).

        Args:
            rule: The specific ScoringRule to evaluate.
            context: Dictionary containing entity metadata (keys normalized to lowercase).
        """
        code = rule.code.upper()
        
        # 1. Identity & Compliance
        if code == "TAX_ID_VERIFIED":
            return 100.0 if context.get("tax_id_verified") is True else 0.0
        
        if code == "SANCTION_CHECK":
            # 100 means trust (not on list), 0 means danger (matches a list)
            return 0.0 if context.get("on_sanction_list") is True else 100.0

        # 2. Financial Stability
        if code == "ANNUAL_REVENUE":
            val = context.get("annual_revenue")
            if val is None: return 0.0
            try:
                # Strip commas and handle string/numeric inputs gracefully
                revenue = float(str(val).replace(",", "").strip())
                if revenue >= 1_000_000: return 100.0
                if revenue >= 500_000: return 80.0
                if revenue >= 100_000: return 50.0
                return 30.0
            except (ValueError, TypeError):
                logger.warning(f"Data conversion error in ANNUAL_REVENUE for entity context. Value: {val}")
                return 0.0

        # 3. Behavioral / Longevity
        if code == "YEARS_IN_BUSINESS":
            val = context.get("years_in_business")
            if val is None: return 0.0
            try:
                years = float(str(val).strip())
                if years >= 10: return 100.0
                if years >= 5: return 80.0
                if years >= 2: return 50.0
                return 20.0
            except (ValueError, TypeError):
                logger.warning(f"Data conversion error in YEARS_IN_BUSINESS for entity context. Value: {val}")
                return 0.0

        if code == "STRICT_DOCS_COMPLETE":
            # Penalty-based rule for profile missingness
            required = ["address", "industry", "contact_email"]
            score = 100.0
            for field in required:
                if not context.get(field):
                    score -= 30.0
            return max(0.0, score)

        return 50.0

    async def reevaluate_all_entities(self, use_ai: bool = False) -> Dict[str, Any]:
        """
        Optimized bulk re-evaluation using batch logic.
        
        Args:
            use_ai: Whether to include AI insights (Disabled by default for bulk to save credits/time).
        """
        # Load rules once to avoid redundant DB queries per entity
        active_rules = self.db.query(ScoringRule).filter(ScoringRule.is_active == "True").all()
        entities = self.db.query(Entity).filter(Entity.is_deleted == "False").all()
        
        records_to_save = []
        success_count = 0
        failure_count = 0
        
        for entity in entities:
            try:
                # Pure logic calculation (fast)
                score_record = self._calculate_score_logic(entity, active_rules)
                
                # AI Augmentation if requested (parallel execution)
                if use_ai:
                    try:
                        ai_reasoning, ai_insight = await asyncio.gather(
                            ai_service.get_risk_reasoning(entity.name, entity.metadata_info or {}),
                            ai_service.explain_score(score_record.overall_score, score_record.breakdown),
                            return_exceptions=True
                        )
                        
                        if not isinstance(ai_reasoning, Exception):
                            score_record.ai_reasoning = ai_reasoning
                        if not isinstance(ai_insight, Exception):
                            score_record.ai_insight = ai_insight
                    except Exception as e:
                        logger.error(f"AI bulk failure for Entity {entity.id}: {str(e)}")

                records_to_save.append(score_record)
                success_count += 1
            except Exception as e:
                logger.error(f"Bulk scoring failed for Entity {entity.id}: {str(e)}")
                failure_count += 1
        
        # Batch save
        if records_to_save:
            self.db.bulk_save_objects(records_to_save)
            self.db.commit()
            
        logger.info(f"Bulk re-evaluation complete: {success_count} success, {failure_count} failure")
        return {
            "total_processed": len(entities),
            "success": success_count,
            "failed": failure_count
        }
