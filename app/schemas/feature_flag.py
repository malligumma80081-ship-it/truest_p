from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class FeatureFlagBase(BaseModel):
    name: str
    is_enabled: str = "False"
    description: Optional[str] = None

class FeatureFlagCreate(FeatureFlagBase):
    pass

class FeatureFlagUpdate(BaseModel):
    is_enabled: Optional[str] = None
    description: Optional[str] = None

class FeatureFlagOut(FeatureFlagBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
