from fastapi import APIRouter
from app.schemas.common import ResponseBase

router = APIRouter()

@router.get("/status", response_model=ResponseBase[dict])
async def get_v2_status():
    """
    **Diagnostic endpoint for API v2.**
    
    Verifies that the v2 routing logic is active.
    """
    return ResponseBase(
        message="API v2 is operational",
        data={
            "version": "2.0.0-beta",
            "features": ["Advanced Audit (Planned)", "Real-time Notifications (Planned)"]
        }
    )
