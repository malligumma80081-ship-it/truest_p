from enum import Enum
from datetime import datetime
from typing import Optional, Any, Dict
from pydantic import BaseModel, ConfigDict, Field

class EntityType(str, Enum):
    COMPANY = "Company"
    PERSON = "Person"
    ASSET = "Asset"

class EntityStatus(str, Enum):
    DRAFT = "Draft"
    ACTIVE = "Active"
    ARCHIVED = "Archived"

class EntityBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    type: EntityType
    tax_id: Optional[str] = Field(None, min_length=3, max_length=50)
    metadata_info: Optional[Dict[str, Any]] = None
    status: Optional[EntityStatus] = EntityStatus.DRAFT

class EntityCreate(EntityBase):
    pass

class EntityUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    type: Optional[EntityType] = None
    tax_id: Optional[str] = Field(None, min_length=3, max_length=50)
    metadata_info: Optional[Dict[str, Any]] = None
    status: Optional[EntityStatus] = None

class EntityOut(EntityBase):
    id: int
    onboarded_by: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
