from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field

class ScoreRecordBase(BaseModel):
    entity_id: int
    overall_score: float = Field(..., ge=0, le=100)
    risk_level: Optional[str] = Field(None, max_length=20)  # Low, Medium, High
    breakdown: Optional[Dict[str, Any]] = None
    version: Optional[str] = Field(None, max_length=20)
    ai_reasoning: Optional[str] = None
    ai_insight: Optional[str] = Field(None, max_length=255)

class ScoreRecordCreate(ScoreRecordBase):
    pass

class ScoreRecordOut(ScoreRecordBase):
    id: int
    calculated_at: datetime

    model_config = ConfigDict(from_attributes=True)
