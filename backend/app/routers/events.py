"""
Module de gestion des événements de télémétrie.

Ce module expose les endpoints de récupération et de filtrage des événements
enregistrés par le système de télémétrie, avec support pour la pagination,
le tri et le filtrage avancé.
"""

import json
import logging
import time
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, HTTPException, Query, Response

from app.models.event import EventListResponse
from app.services import event_service

# Configuration du logger pour le module
logger = logging.getLogger("telemetry.events")

# Configuration du routeur FastAPI
router = APIRouter(prefix="/api", tags=["events"])

# Constantes de pagination et de validation
MIN_LIMIT = 1
MAX_LIMIT = 100
DEFAULT_LIMIT = 20
DEFAULT_OFFSET = 0
DEFAULT_SORT = "desc"


@router.get("/events", response_model=EventListResponse, status_code=200)
async def search_events(
    response: Response,
    device: Annotated[
        Optional[str], Query(description="Identifiant ou nom du dispositif pour filtrer les résultats")
    ] = None,
    status: Annotated[
        Optional[str], Query(description="Statut de l'événement pour le filtrage")
    ] = None,
    limit: Annotated[
        int, Query(ge=MIN_LIMIT, le=MAX_LIMIT, description="Nombre maximal de résultats par page")
    ] = DEFAULT_LIMIT,
    offset: Annotated[
        int, Query(ge=0, description="Décalage pour la pagination des résultats")
    ] = DEFAULT_OFFSET,
    sort: Annotated[
        Literal["asc", "desc"], Query(description="Ordre de tri par horodatage")
    ] = DEFAULT_SORT,
) -> EventListResponse:
    """
    Endpoint de recherche et récupération des événements de télémétrie.
    
    Permet la récupération des événements avec support complet de la pagination,
    du filtrage par dispositif et statut, ainsi que du tri chronologique.
    
    Args:
        response: Objet de réponse FastAPI pour ajouter les en-têtes personnalisés
        device: Filtre optionnel par identifiant de dispositif
        status: Filtre optionnel par statut de l'événement
        limit: Nombre maximal de résultats (entre {MIN_LIMIT} et {MAX_LIMIT})
        offset: Décalage pour la pagination (défaut: {DEFAULT_OFFSET})
        sort: Ordre de tri chronologique ascendant ou descendant
        
    Returns:
        EventListResponse: Liste paginée des événements correspondant aux critères
        
    Raises:
        HTTPException: En cas d'erreur lors du traitement de la requête
    """
    try:
        # Enregistrement du temps de démarrage pour le calcul de performance
        start_time = time.perf_counter()
        
        # Récupération des événements via le service métier
        result = await event_service.search_events(
            device=device,
            status=status,
            limit=limit,
            offset=offset,
            sort=sort,
        )
        
        # Calcul du temps écoulé en millisecondes
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        response.headers["X-Response-Time"] = f"{elapsed_ms}ms"
        
        # Enregistrement structuré des métriques de la requête
        logger.info(
            json.dumps(
                {
                    "action": "search_events",
                    "endpoint": "GET /api/events",
                    "parameters": {
                        "device_filter": device,
                        "status_filter": status,
                        "page_size": limit,
                        "page_offset": offset,
                        "sort_order": sort,
                    },
                    "results": {
                        "total_count": result.total,
                        "returned_count": len(result.items),
                        "anomaly_count": result.anomaly_count,
                    },
                    "performance": {
                        "execution_time_ms": elapsed_ms,
                    },
                }
            )
        )
        
        return result
        
    except Exception as e:
        # Enregistrement détaillé de l'erreur avec contexte complet
        logger.error(
            f"Erreur lors de la recherche d'événements avec les paramètres "
            f"device={device}, status={status}, limit={limit}, offset={offset}: {e}",
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Impossible de traiter la requête de recherche d'événements"
        )
