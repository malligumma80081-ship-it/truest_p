from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from enum import Enum

class RuleCategory(str, Enum):
    FINANCIAL = "Financial"
    COMPLIANCE = "Compliance"
    BEHAVIORAL = "Behavioral"
    IDENTITY = "Identity"

class ScoringRuleBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    code: str = Field(..., min_length=2, max_length=50)
    description: Optional[str] = None
    weight: float = Field(1.0, ge=0.0, le=10.0)
    category: Optional[RuleCategory] = None
    is_active: Optional[bool] = True

class ScoringRuleCreate(ScoringRuleBase):
    pass

class ScoringRuleUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = None
    weight: Optional[float] = Field(None, ge=0.0, le=10.0)
    category: Optional[RuleCategory] = None
    is_active: Optional[bool] = None

class ScoringRuleOut(ScoringRuleBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
