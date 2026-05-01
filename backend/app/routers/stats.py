"""
Statistics router module.

Handles HTTP endpoints for retrieving aggregated statistics
about events, including battery metrics and status distributions.
"""

import json
import logging
import time

from fastapi import APIRouter, HTTPException, Response

from app.models.event import StatsOut
from app.services import event_service

# Module logger
logger = logging.getLogger("telemetry.stats")

# Router setup
router = APIRouter(prefix="/api", tags=["statistics"])


@router.get("/stats", response_model=StatsOut, status_code=200)
async def get_stats(response: Response) -> StatsOut:
    """
    Retrieve aggregated statistics for all events.
    
    Computes and returns metrics such as total event count,
    average battery level, and status distributions.
    
    Args:
        response: Response object to set headers
        
    Returns:
        StatsOut containing aggregated event statistics
        
    Raises:
        HTTPException: If service encounters an error during computation
    """
    try:
        start_time = time.perf_counter()
        
        # Retrieve statistics from service
        result = await event_service.get_stats()
        
        # Calculate elapsed time
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        response.headers["X-Response-Time"] = f"{elapsed_ms}ms"
        
        # Log request with structured metrics
        logger.info(
            json.dumps(
                {
                    "endpoint": "GET /stats",
                    "metrics": {
                        "total_events": result.total,
                        "avg_battery": result.avg_battery,
                        "status_count": len(result.by_status),
                        "elapsed_ms": elapsed_ms,
                    },
                }
            )
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error computing statistics: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to compute statistics"
        )