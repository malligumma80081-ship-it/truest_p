from fastapi import APIRouter
from app.api.v1.api import api_router as v1_router
from app.api.v2.api import router as v2_router
from app.core.config import settings

api_router = APIRouter()

# Include versioned routers
api_router.include_router(v1_router, prefix=settings.API_V1_STR)
api_router.include_router(v2_router, prefix=settings.API_V2_STR)
