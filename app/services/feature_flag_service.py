from typing import List, Optional
from sqlalchemy.orm import Session
from app.db.models import FeatureFlag
from app.utils.logger import logger

class FeatureFlagService:
    @staticmethod
    def is_enabled(db: Session, flag_name: str, default: bool = False) -> bool:
        """
        Check if a feature flag is enabled.
        """
        try:
            flag = db.query(FeatureFlag).filter(FeatureFlag.name == flag_name).first()
            if not flag:
                return default
            return flag.is_enabled == "True"
        except Exception as e:
            logger.error(f"Error checking feature flag {flag_name}: {str(e)}")
            return default

    @staticmethod
    def get_all_flags(db: Session) -> List[FeatureFlag]:
        return db.query(FeatureFlag).all()

    @staticmethod
    def create_flag(db: Session, name: str, description: str = None, is_enabled: bool = False) -> FeatureFlag:
        enabled_str = "True" if is_enabled else "False"
        db_obj = FeatureFlag(name=name, description=description, is_enabled=enabled_str)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    @staticmethod
    def update_flag(db: Session, flag_id: int, is_enabled: bool = None, description: str = None) -> Optional[FeatureFlag]:
        flag = db.query(FeatureFlag).filter(FeatureFlag.id == flag_id).first()
        if not flag:
            return None
        
        if is_enabled is not None:
            flag.is_enabled = "True" if is_enabled else "False"
        if description is not None:
            flag.description = description
            
        db.add(flag)
        db.commit()
        db.refresh(flag)
        return flag

feature_flag_service = FeatureFlagService()
