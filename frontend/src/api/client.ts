/**
 * Module client API pour la communication avec le serveur de télémétrie.
 *
 * Fournit une couche d'abstraction pour les requêtes HTTP vers le serveur backend,
 * avec gestion des erreurs, des timeouts et des paramètres de requête. Inclut
 * des fonctions spécialisées pour récupérer les événements et les statistiques.
 */

import type { EventListResponse, FiltersState, StatsResponse } from "../types";

// URL de base du serveur API (configurable via variable d'environnement Vite)
const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

// Délai maximal d'attente pour les requêtes (en millisecondes)
const TIMEOUT_MS = 10_000;

/**
 * Classe d'erreur personnalisée pour les erreurs API HTTP.
 *
 * Encapsule les détails d'une erreur réseau ou serveur en étendant la classe
 * Error native, permettant une gestion différenciée des erreurs API.
 *
 * @property status - Code HTTP de l'erreur (200-599)
 */
class ApiError extends Error {
  status: number;

  /**
   * Initialise une nouvelle erreur API.
   *
   * @param status - Code HTTP de la réponse d'erreur
   * @param message - Message descriptif de l'erreur
   */
  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/**
 * Effectue une requête HTTP GET générique avec gestion des erreurs et timeouts.
 *
 * Fonction utilitaire de bas niveau qui gère la construction des URLs, la
 * sérialisation des paramètres, et l'application automatique des timeouts.
 * Les réponses non-OK (statut >= 400) lèvent une exception ApiError.
 *
 * @template T - Type générique de la réponse JSON attendue
 * @param path - Chemin de l'endpoint relatif à BASE
 * @param params - Paramètres de requête à ajouter à l'URL (filtrage optionnel des undefined)
 * @param signal - Signal d'annulation (AbortSignal) optionnel pour les requêtes
 * @returns Promesse resolue avec les données JSON typées de la réponse
 * @throws ApiError Si la réponse HTTP indique une erreur (statut >= 400)
 */
async function apiFetch<T>(
  path: string,
  params?: Record<string, string | number | undefined>,
  signal?: AbortSignal
): Promise<T> {
  // Création d'un contrôleur d'annulation si aucun signal n'est fourni
  const controller = signal ? null : new AbortController();
  const effectiveSignal = signal ?? controller!.signal;

  // Configuration du timeout automatique pour les requêtes sans signal externe
  const timeoutId = controller
    ? setTimeout(() => controller.abort(), TIMEOUT_MS)
    : null;

  // Construction de l'URL avec paramètres de requête
  const url = new URL(path, BASE);

  // Ajout des paramètres de filtrage à la query string
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      // Filtrage des valeurs vides ou undefined pour éviter les paramètres inutiles
      if (value !== undefined && value !== "") {
        url.searchParams.set(key, String(value));
      }
    }
  }

  try {
    // Exécution de la requête HTTP GET avec le signal d'annulation
    const res = await fetch(url.toString(), { signal: effectiveSignal });

    // Vérification du statut HTTP et levée d'exception en cas d'erreur
    if (!res.ok) {
      throw new ApiError(res.status, `HTTP ${res.status}: ${res.statusText}`);
    }

    // Désérialisation et typage de la réponse JSON
    return (await res.json()) as T;
  } finally {
    // Nettoyage du timeout pour éviter les fuites mémoire
    if (timeoutId) clearTimeout(timeoutId);
  }
}

/**
 * Récupère la liste paginée des événements avec filtrage et tri.
 *
 * Effectue une requête au endpoint /events en appliquant les filtres fournis
 * et la pagination. Les résultats sont triés selon l'ordre spécifié.
 *
 * @param filters - Critères de filtrage (dispositif, statut)
 * @param limit - Nombre maximal d'événements par page
 * @param offset - Décalage pour la pagination (index de démarrage)
 * @param sort - Ordre de tri chronologique ("asc" ou "desc")
 * @param signal - Signal d'annulation optionnel pour les requêtes
 * @returns Promesse resolue avec la liste paginée des événements
 * @throws ApiError Si la requête API échoue
 */
export async function getEvents(
  filters: FiltersState,
  limit: number,
  offset: number,
  sort: "asc" | "desc",
  signal?: AbortSignal
): Promise<EventListResponse> {
  return apiFetch<EventListResponse>(
    "/events",
    {
      device: filters.device,
      status: filters.status,
      limit,
      offset,
      sort,
    },
    signal
  );
}

/**
 * Récupère les statistiques agrégées du système de télémétrie.
 *
 * Effectue une requête au endpoint /stats pour obtenir les métriques
 * globales incluant le nombre total d'événements et les distributions de statut.
 *
 * @param signal - Signal d'annulation optionnel pour les requêtes
 * @returns Promesse resolue avec les statistiques agrégées
 * @throws ApiError Si la requête API échoue
 */
export async function getStats(signal?: AbortSignal): Promise<StatsResponse> {
  return apiFetch<StatsResponse>("/stats", undefined, signal);
}