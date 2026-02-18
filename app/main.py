import time
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.api.api import api_router as root_api_router
from app.core.config import settings
from app.core.exceptions import AppException
from app.schemas.common import ErrorResponse, ResponseBase
from app.utils.logger import setup_logging
from app.middleware.logging_middleware import LoggingMiddleware

# Initialize Logger
logger = setup_logging()

# Initialize Rate Limiter
limiter = Limiter(key_func=get_remote_address, default_limits=["100/minute"])

tags_metadata = [
    {
        "name": "auth",
        "description": "Operations with authentication, registration and access tokens.",
    },
    {
        "name": "users",
        "description": "User management and profile operations.",
    },
    {
        "name": "entities",
        "description": "Onboarding and management of companies/people to be scored.",
    },
    {
        "name": "scoring",
        "description": "Core engine operations for trust and risk calculations.",
    },
]

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="""
    ## AI-Powered Backend for Entity Trust and Risk Scoring.
    
    This API allows you to:
    * **Manage Users** and Roles (RBAC).
    * **Onboard Entities** (Companies, People).
    * **Calculate Scores** using a rule-based engine.
    * **AI Insights** (Next levels) for deep risk reasoning.
    """,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    openapi_tags=tags_metadata,
    license_info={
        "name": "Apache 2.0",
        "url": "https://www.apache.org/licenses/LICENSE-2.0.html",
    },
)

# Register rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add performance logging middleware
app.add_middleware(LoggingMiddleware)


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    logger.warning(f"AppException: {exc.message} | Details: {exc.details}")
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            status="error",
            message=exc.message,
            details=exc.details if isinstance(exc.details, list) else ([str(exc.details)] if exc.details else None)
        ).model_dump()
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [f"{error['loc']}: {error['msg']}" for error in exc.errors()]
    logger.error(f"Validation Error: {details}")
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            status="error",
            message="Validation error",
            details=details
        ).model_dump()
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled Exception occurred")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            status="error",
            message="Internal server error",
            details=[str(exc)]
        ).model_dump()
    )

# Set up CORS
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(root_api_router)

@app.get("/", tags=["health"], response_model=ResponseBase[dict])
async def root():
    return ResponseBase(
        message=f"Welcome to the {settings.PROJECT_NAME} API",
        data={
            "docs": "/docs",
            "status": "online"
        }
    )

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
