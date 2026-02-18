from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
import time

from app.db.session import get_db
from app.schemas.common import ResponseBase
from app.services.cache_service import cache_service
from app.utils.logger import logger

router = APIRouter()

@router.get("/health", response_model=ResponseBase[dict])
async def health_check(
    db: Session = Depends(get_db)
) -> Any:
    """
    **System Health Check.**
    
    Verifies connectivity to the database and Redis cache.
    """
    health_status = {
        "status": "healthy",
        "timestamp": time.time(),
        "services": {
            "database": "unknown",
            "cache": "unknown"
        }
    }
    
    # Check Database
    try:
        db.execute(text("SELECT 1"))
        health_status["services"]["database"] = "online"
    except Exception as e:
        logger.error(f"Health Check: Database offline - {str(e)}")
        health_status["services"]["database"] = "offline"
        health_status["status"] = "unhealthy"
        
    # Check Cache
    try:
        # Simple ping-pong or set-get
        if cache_service.redis.ping():
            health_status["services"]["cache"] = "online"
        else:
            health_status["services"]["cache"] = "offline"
            health_status["status"] = "unhealthy"
    except Exception as e:
        logger.error(f"Health Check: Redis offline - {str(e)}")
        health_status["services"]["cache"] = "offline"
        health_status["status"] = "unhealthy"
        
    return ResponseBase(
        message="System health report",
        data=health_status
    )
