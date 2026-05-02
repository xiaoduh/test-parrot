"""
Module de gestion des statistiques de télémétrie.

Ce module expose les endpoints de récupération des statistiques agrégées
relatives aux événements collectés par le système de télémétrie, incluant
les métriques de batterie, les distributions de statut et les analyses
temporelles des données.
"""

import json
import logging
import time

from fastapi import APIRouter, HTTPException, Response

from app.models.event import StatsOut
from app.services import event_service

# Configuration du logger pour le module
logger = logging.getLogger("telemetry.stats")

# Configuration du routeur FastAPI
router = APIRouter(prefix="/api", tags=["statistics"])


@router.get("/stats", response_model=StatsOut, status_code=200)
async def get_stats(response: Response) -> StatsOut:
    """
    Endpoint de récupération des statistiques agrégées de télémétrie.
    
    Effectue le calcul et la compilation des métriques globales du système,
    incluant le nombre total d'événements, les niveaux moyens de batterie,
    les distributions de statut et d'autres indicateurs clés de performance.
    
    Args:
        response: Objet de réponse FastAPI pour ajouter les en-têtes personnalisés
        
    Returns:
        StatsOut: Objet contenant toutes les statistiques agrégées disponibles
        
    Raises:
        HTTPException: En cas d'erreur lors du calcul des statistiques
    """
    try:
        # Enregistrement du temps de démarrage pour le calcul de performance
        start_time = time.perf_counter()
        
        # Récupération des statistiques via le service métier
        result = await event_service.get_stats()
        
        # Calcul du temps écoulé en millisecondes
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        response.headers["X-Response-Time"] = f"{elapsed_ms}ms"
        
        # Enregistrement structuré des métriques de la requête
        logger.info(
            json.dumps(
                {
                    "action": "get_stats",
                    "endpoint": "GET /api/stats",
                    "metrics": {
                        "total_events_count": result.total,
                        "average_battery_level": result.avg_battery,
                        "status_distribution_count": len(result.by_status),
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
            f"Erreur lors du calcul des statistiques agrégées de télémétrie: {e}",
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Impossible de calculer les statistiques du système"
        )