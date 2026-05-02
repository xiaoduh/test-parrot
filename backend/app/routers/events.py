"""
Events router module.

Handles all HTTP endpoints related to event search and filtering.
Provides comprehensive logging and performance metrics for API calls.
"""

import json
import logging
import time
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, HTTPException, Query, Response

from app.models.event import EventListResponse
from app.services import event_service

# Module logger
logger = logging.getLogger("telemetry.events")

# Router setup
router = APIRouter(prefix="/api", tags=["events"])

# Constants for pagination
MIN_LIMIT = 1
MAX_LIMIT = 100
DEFAULT_LIMIT = 20
DEFAULT_OFFSET = 0
DEFAULT_SORT = "desc"


@router.get("/events", response_model=EventListResponse, status_code=200)
async def search_events(
    response: Response,
    device: Annotated[
        Optional[str], Query(description="Filter by device name")
    ] = None,
    status: Annotated[
        Optional[str], Query(description="Filter by status")
    ] = None,
    limit: Annotated[
        int, Query(ge=MIN_LIMIT, le=MAX_LIMIT, description="Max results per page")
    ] = DEFAULT_LIMIT,
    offset: Annotated[
        int, Query(ge=0, description="Pagination offset")
    ] = DEFAULT_OFFSET,
    sort: Annotated[
        Literal["asc", "desc"], Query(description="Sort order by timestamp")
    ] = DEFAULT_SORT,
) -> EventListResponse:
    """
    Search for events with optional filtering and pagination.
    
    Args:
        response: Response object to set headers
        device: Optional device name filter
        status: Optional status filter
        limit: Number of results per page (1-100)
        offset: Number of results to skip
        sort: Sort order by timestamp (asc or desc)
        
    Returns:
        EventListResponse containing filtered events and metadata
        
    Raises:
        HTTPException: If service encounters an error
    """
    try:
        start_time = time.perf_counter()
        
        # Call service to retrieve events
        result = await event_service.search_events(
            device=device,
            status=status,
            limit=limit,
            offset=offset,
            sort=sort,
        )
        
        # Calculate elapsed time
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        response.headers["X-Response-Time"] = f"{elapsed_ms}ms"
        
        # Log the request with structured data
        logger.info(
            json.dumps(
                {
                    "endpoint": "GET /events",
                    "params": {
                        "device": device,
                        "status": status,
                        "limit": limit,
                        "offset": offset,
                        "sort": sort,
                    },
                    "results_count": result.total,
                    "page_count": len(result.items),
                    "anomaly_count": result.anomaly_count,
                    "elapsed_ms": elapsed_ms,
                }
            )
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error searching events: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to search events"
        )
