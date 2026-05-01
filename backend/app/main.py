"""
Telemetry API - Main application module.

This module initializes and configures the FastAPI application with
middleware, logging, and route handlers for the telemetry service.
"""

import logging
import logging.config
import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import events, stats

# Constants for application configuration
APP_TITLE = "Telemetry API"
APP_DESCRIPTION = "Drone telemetry search and statistics API"
APP_VERSION = "1.0.0"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# CORS configuration constants
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
ALLOWED_METHODS = ["GET"]
ALLOWED_HEADERS = ["*"]
EXPOSE_HEADERS = ["X-Response-Time"]


def _create_logging_config(log_level: str = LOG_LEVEL) -> dict:
    """
    Create logging configuration dictionary.
    
    Args:
        log_level: Logging level (default: INFO)
        
    Returns:
        Dictionary containing logging configuration
    """
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "structured": {
                "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "structured",
            }
        },
        "loggers": {
            "telemetry": {
                "handlers": ["console"],
                "level": log_level,
                "propagate": False,
            },
            "uvicorn": {
                "handlers": ["console"],
                "level": log_level,
                "propagate": False,
            },
            "uvicorn.error": {
                "handlers": ["console"],
                "level": log_level,
                "propagate": False,
            },
            "uvicorn.access": {
                "handlers": ["console"],
                "level": log_level,
                "propagate": False,
            },
        },
        "root": {
            "handlers": ["console"],
            "level": log_level,
        },
    }


LOGGING_CONFIG = _create_logging_config()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifespan events (startup and shutdown).
    
    Args:
        app: FastAPI application instance
        
    Yields:
        None
    """
    # Startup
    logging.config.dictConfig(LOGGING_CONFIG)
    
    logger = logging.getLogger("telemetry.main")
    logger.info("Initializing database...")
    
    try:
        await init_db()
        logger.info("Application started successfully")
    except Exception as e:
        logger.error(f"Failed to initialize application: {e}", exc_info=True)
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")


def _create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        Configured FastAPI instance
    """
    app = FastAPI(
        title=APP_TITLE,
        description=APP_DESCRIPTION,
        version=APP_VERSION,
        lifespan=lifespan,
    )
    
    # Configure CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=ALLOWED_METHODS,
        allow_headers=ALLOWED_HEADERS,
        expose_headers=EXPOSE_HEADERS,
    )
    
    # Include routers
    app.include_router(events.router, tags=["Events"])
    app.include_router(stats.router, tags=["Statistics"])
    
    return app


app = _create_app()