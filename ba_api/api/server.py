"""
FastAPI server application - UPDATED FOR P2.5
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from api.config import get_settings
from api.routes import router
from api.middleware import setup_middleware
from api.ba_wrapper import get_ba_wrapper

# P2.5: Database imports
try:
    from database.connection import init_database, migrate_legacy_key
    DB_AVAILABLE = True
except ImportError:
    DB_AVAILABLE = False
    init_database = None
    migrate_legacy_key = None


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager

    Args:
        app: FastAPI application instance
    """
    # Startup
    logger.info("Starting BA API server...")
    logger.info(f"API Version: {settings.API_VERSION}")
    logger.info(f"Debug Mode: {settings.DEBUG}")

    # P2.5: Initialize database
    if DB_AVAILABLE:
        try:
            logger.info("Initializing key management database...")
            init_database()
            
            # Migrate legacy API key if exists
            if hasattr(settings, 'BA_API_KEY') and settings.BA_API_KEY:
                migrated = migrate_legacy_key(settings.BA_API_KEY, "Legacy API Key")
                if migrated:
                    logger.info("Migrated legacy BA_API_KEY to database")
            
            logger.info("✅ Key management system initialized")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            logger.warning("Continuing without key management features")
    else:
        logger.warning("Database module not available - key management disabled")

    # Initialize BA
    ba = get_ba_wrapper()
    if ba.is_available():
        logger.info("BA system initialized successfully")
        logger.info(f"Available tools: {len(ba.get_available_tools())}")
    else:
        logger.warning("BA system not available - running in limited mode")

    yield

    # Shutdown
    logger.info("Shutting down BA API server...")


# Create FastAPI application
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description=settings.API_DESCRIPTION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


# Setup middleware
setup_middleware(app)


# Include API routes
app.include_router(router, prefix="/api")

# P2.5: Include new key management routes (FIXED)
if DB_AVAILABLE:
    try:
        from api.key_routes import router as key_router
        from api.usage_routes import router as usage_router
        app.include_router(key_router, prefix="/api")
        app.include_router(usage_router, prefix="/api")
        logger.info("✅ Key management routes loaded")
    except ImportError as e:
        logger.warning(f"Could not load key management routes: {e}")


# Custom exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handle request validation errors

    Args:
        request: Request object
        exc: Validation exception

    Returns:
        JSON error response
    """
    logger.warning(f"Validation error: {exc}")

    return JSONResponse(
        status_code=422,
        content={
            "error": "ValidationError",
            "message": "Request validation failed",
            "details": exc.errors()
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Handle uncaught exceptions

    Args:
        request: Request object
        exc: Exception

    Returns:
        JSON error response
    """
    logger.exception(f"Unhandled exception: {exc}")

    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "message": "An unexpected error occurred",
            "details": {"type": type(exc).__name__} if settings.DEBUG else None
        }
    )


# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """
    Root endpoint with API information

    Returns:
        API information
    """
    return {
        "name": settings.API_TITLE,
        "version": settings.API_VERSION,
        "description": settings.API_DESCRIPTION,
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/api/health"
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.server:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
