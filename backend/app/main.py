"""
Application principale de l'API de télémétrie.

Ce module initialise et configure l'application FastAPI pour le système
de gestion des événements de télémétrie. Il gère l'initialisation de la
base de données, la configuration du logging structuré et l'enregistrement
des middlewares et routeurs d'API.
"""

import logging
import logging.config
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import events, stats

# Configuration du système de logging structuré pour toute l'application
LOGGING_CONFIG = {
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
            "level": "INFO",
            "propagate": False,
        },
        "uvicorn": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "uvicorn.error": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "uvicorn.access": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gestionnaire du cycle de vie de l'application.
    
    Gère l'initialisation des ressources au démarrage et leur libération
    à l'arrêt. Cela inclut la configuration du logging et l'initialisation
    de la base de données.
    
    Args:
        app: Instance de l'application FastAPI
    """
    # Configuration du système de logging structuré de l'application
    logging.config.dictConfig(LOGGING_CONFIG)

    # Récupération du logger métier de l'application
    logger = logging.getLogger("telemetry.main")
    
    # Phase d'initialisation au démarrage
    logger.info("Initialisation de la base de données en cours...")

    # Initialisation de la connexion à la base de données
    await init_db()

    logger.info("Application démarrée avec succès et prête à traiter les requêtes")
    yield

    # Phase d'arrêt et de libération des ressources
    logger.info("Arrêt de l'application et libération des ressources")


# Création de l'instance principale de l'application FastAPI
app = FastAPI(
    title="API de Télémétrie",
    description="Service d'API pour la recherche et l'analyse des événements de télémétrie de drones",
    version="1.0.0",
    # Intégration du gestionnaire de cycle de vie pour initialisation/arrêt gracieux
    lifespan=lifespan,
)

# Configuration du middleware CORS pour la gestion des requêtes cross-origin
app.add_middleware(
    CORSMiddleware,
    # Origines autorisées (interface frontend locale en développement)
    allow_origins=["http://localhost:5173"],
    # Activation des credentials pour les requêtes authentifiées
    allow_credentials=True,
    # Limitation aux requêtes GET pour les statistiques et recherches
    allow_methods=["GET"],
    # Autorisation de tous les en-têtes de requête
    allow_headers=["*"],
    # Exposition de l'en-tête de temps de réponse au client
    expose_headers=["X-Response-Time"],
)

# Enregistrement des routeurs métier pour les événements et statistiques
app.include_router(events.router)
app.include_router(stats.router)