from sqlalchemy import Column, Integer, String, DateTime, Enum, Float, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.session import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="Client")  # Admin, Analyst, Client
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class Entity(Base):
    """
    Represents a Company or Person to be scored.
    """
    __tablename__ = "entities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    type = Column(String(50), nullable=False, index=True)  # Company, Person
    tax_id = Column(String(50), unique=True, index=True)
    metadata_info = Column(JSON)  # Industry, address, etc.
    status = Column(String(20), default="Draft", index=True)  # Draft, Active, Archived
    is_deleted = Column(Enum("True", "False", name="bool_enum"), default="False", index=True)
    onboarded_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    scores = relationship("ScoreRecord", back_populates="entity")

class ScoringRule(Base):
    """
    Predefined rules for scoring calculations.
    """
    __tablename__ = "scoring_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), unique=True, index=True, nullable=False)
    description = Column(Text)
    weight = Column(Float, default=1.0)
    category = Column(String(50), index=True)  # Financial, Compliance, Behavioral
    is_active = Column(Enum("True", "False", name="bool_enum"), default="True")

class ScoreRecord(Base):
    """
    Historical record of scores calculated for an entity.
    """
    __tablename__ = "score_records"

    id = Column(Integer, primary_key=True, index=True)
    entity_id = Column(Integer, ForeignKey("entities.id"), nullable=False, index=True)
    overall_score = Column(Float, nullable=False)
    breakdown = Column(JSON)  # detailed scores per rule
    calculated_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    risk_level = Column(String(20), index=True)  # Low, Medium, High
    version = Column(String(20))
    ai_reasoning = Column(Text)  # Detailed AI assessment
    ai_insight = Column(String(255))  # High-level summary/highlight

    entity = relationship("Entity", back_populates="scores")

class AuditLog(Base):
    """
    Tracks administrative and analytic actions (who did what).
    """
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    action = Column(String(100), nullable=False)  # e.g., "CALCULATE_SCORE", "UPDATE_RULE"
    target_id = Column(Integer, index=True)  # ID of the entity or rule affected
    target_type = Column(String(50))  # "Entity", "Rule", etc.
    details = Column(Text)  # JSON or descriptive text
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    user = relationship("User")

class FeatureFlag(Base):
    """
    Dynamic switches to enable/disable features without code changes.
    """
    __tablename__ = "feature_flags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, index=True, nullable=False) # e.g., "AI_REASONING"
    is_enabled = Column(Enum("True", "False", name="bool_enum"), default="False", index=True)
    description = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
