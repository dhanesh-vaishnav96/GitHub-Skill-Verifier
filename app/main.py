"""
VeriSkill AI - Main Application Entry Point

FastAPI application with:
- API routes for analysis
- Frontend dashboard pages
- Static file serving
- CORS middleware
- Startup events
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.database import create_all_tables
from app.routers import analysis, dashboard
from fastapi.staticfiles import StaticFiles

# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.DEBUG else logging.WARNING,
    format="%(asctime)s | %(name)-30s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("veriskill")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("=" * 60)
    logger.info(f"  🚀 {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"  📊 Developer Intelligence & Verification System")
    logger.info(f"  🔧 Debug: {settings.DEBUG}")
    logger.info(f"  🤖 LLM: {settings.LLM_PROVIDER} ({settings.LLM_MODEL})")
    logger.info("=" * 60)

    # Create database tables
    try:
        create_all_tables()
        logger.info("✅ Database tables ready")
    except Exception as e:
        logger.warning(f"⚠️  Database not available: {e}")
        logger.info("   App will still run — DB features disabled until connection is established")

    yield

    logger.info("Shutting down VeriSkill AI...")


# Create FastAPI app
app = FastAPI(
    title="VeriSkill AI - Advanced Developer Intelligence",
    version=settings.APP_VERSION,
    description="Analyze GitHub repositories to get objective, data-driven evaluations of developer skills, code quality, and work patterns.",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Register routers
app.include_router(dashboard.router)
app.include_router(analysis.router, prefix="/api")


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }
