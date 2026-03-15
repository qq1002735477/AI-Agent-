"""Main application entry point."""

import sys
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import get_config
from src.database import get_db_manager
from src.utils import setup_logging, StructuredLogger
from src.api import (
    agents_router,
    sessions_router,
    memories_router,
    workflows_router,
    plugins_router,
    templates_router,
    planning_router,
    code_router,
    websocket_router,
)
from src.api.middleware import setup_exception_handlers

# Initialize configuration
config = get_config()

# Setup logging
setup_logging()
logger = StructuredLogger("Main")

# Get application configuration
app_config = config.get_app_config()

# Create FastAPI application
app = FastAPI(
    title=app_config.get("title", "AI Agent Learning Platform"),
    version=app_config.get("version", "0.1.0"),
    description=app_config.get("description", "A platform for learning and practicing LLM application development"),
    debug=app_config.get("debug", False)
)

# Configure CORS
cors_origins = app_config.get("cors_origins", ["http://localhost:3000"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup exception handlers
setup_exception_handlers(app)

# Include API routers
app.include_router(agents_router)
app.include_router(sessions_router)
app.include_router(memories_router)
app.include_router(workflows_router)
app.include_router(plugins_router)
app.include_router(templates_router)
app.include_router(planning_router)
app.include_router(code_router)
app.include_router(websocket_router)


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    logger.info("Starting AI Agent Learning Platform")

    # Initialize database
    db_manager = get_db_manager()
    if db_manager.test_connection():
        logger.info("Database connection established")
    else:
        logger.error("Failed to establish database connection")
        raise RuntimeError("Database connection failed")

    # Create data directories
    Path("data").mkdir(exist_ok=True)
    Path("data/chroma").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
    Path("plugins").mkdir(exist_ok=True)

    logger.info("Application startup complete")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown."""
    logger.info("Shutting down AI Agent Learning Platform")

    # Close database connections
    db_manager = get_db_manager()
    db_manager.close()

    logger.info("Application shutdown complete")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "AI Agent Learning Platform API",
        "version": app_config.get("version", "0.1.0"),
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    db_manager = get_db_manager()
    db_healthy = db_manager.test_connection()

    return {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected"
    }


if __name__ == "__main__":
    import uvicorn

    host = app_config.get("host", "0.0.0.0")
    port = app_config.get("port", 8000)

    logger.info(f"Starting server on {host}:{port}")

    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=app_config.get("debug", False)
    )
