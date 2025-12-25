"""Main FastAPI application."""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from ba_api.core.config import settings
from ba_api.database.models import init_db
from ba_api.database.crud import migrate_legacy_key
from ba_api.api.routes import key_management, usage_tracking
from ba_api.utils.logging import setup_logging, get_logger


# Setup logging
setup_logging()
logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Building Agent API",
    description="API Key Management & Enhanced Security",
    version="2.5.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    logger.info("Starting BA API v2.5...")

    # Initialize database
    init_db()
    logger.info("Database initialized")

    # Migrate legacy API key if exists
    if settings.BA_API_KEY:
        migrated = migrate_legacy_key(settings.BA_API_KEY, "Legacy Key from .env")
        if migrated:
            logger.info("Legacy API key migrated to database")
        else:
            logger.info("Legacy API key already exists in database")

    logger.info("BA API ready to accept requests")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down BA API...")


# Include routers
app.include_router(key_management.router)
app.include_router(usage_tracking.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Building Agent API v2.5",
        "status": "operational",
        "features": [
            "API Key Management",
            "Per-Key Rate Limiting",
            "Usage Tracking"
        ]
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "2.5.0"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error",
            "type": type(exc).__name__
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
        log_level=settings.LOG_LEVEL.lower()
    )