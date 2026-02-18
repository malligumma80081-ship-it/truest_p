from fastapi import APIRouter
from app.api.v1 import auth, users, entities, scoring, feature_flags, audit, monitoring

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(entities.router, prefix="/entities", tags=["entities"])
api_router.include_router(scoring.router, prefix="/scoring", tags=["scoring"])
api_router.include_router(feature_flags.router, prefix="/feature-flags", tags=["feature-flags"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])
api_router.include_router(monitoring.router, prefix="/monitoring", tags=["monitoring"])
