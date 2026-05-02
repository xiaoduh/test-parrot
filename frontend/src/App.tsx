/**
 * Composant racine de l'application de tableau de bord de télémétrie.
 *
 * Gère l'interface utilisateur principale pour le monitoring de la flotte de drones,
 * incluant l'affichage des statistiques agrégées, des graphiques de batterie et
 * la liste détaillée des événements avec filtrage et pagination. Intègre la gestion
 * du rafraîchissement automatique des données.
 */

import { useCallback, useEffect, useState } from "react";
import { BatteryChart } from "./components/BatteryChart";
import { EventFilters } from "./components/EventFilters";
import { EventList } from "./components/EventList";
import { StatsPanel } from "./components/StatsPanel";
import { useEvents } from "./hooks/useEvents";
import { useStats } from "./hooks/useStats";
import type { FiltersState } from "./types";

// Intervalle de rafraîchissement automatique des données (en millisecondes)
const AUTO_REFRESH_MS = 30_000;

/**
 * Composant principal du tableau de bord de télémétrie.
 *
 * Orchestration de l'ensemble de l'interface avec gestion centralisée de l'état
 * des filtres, de la pagination et du rafraîchissement. Coordonne les sous-composants
 * pour l'affichage des statistiques, des graphiques et de la liste des événements.
 *
 * @returns Element React représentant le tableau de bord complet
 */
export default function App() {
  // État des filtres appliqués à la liste des événements
  const [filters, setFilters] = useState<FiltersState>({ device: "", status: "" });
  
  // Clé de rafraîchissement pour forcer la refonte des hooks de données
  const [refreshKey, setRefreshKey] = useState(0);
  
  // Timestamp du dernier rafraîchissement pour affichage utilisateur
  const [lastRefresh, setLastRefresh] = useState(() => new Date());

  /**
   * Déclenche le rafraîchissement global des données.
   * Met à jour la clé de rafraîchissement et enregistre l'heure.
   */
  const triggerRefresh = useCallback(() => {
    setRefreshKey((k) => k + 1);
    setLastRefresh(new Date());
  }, []);

  /**
   * Configuration du rafraîchissement automatique périodique.
   * Déclenche un rafraîchissement toutes les AUTO_REFRESH_MS millisecondes
   * pour mantenir les données à jour en continu.
   */
  useEffect(() => {
    const interval = setInterval(triggerRefresh, AUTO_REFRESH_MS);
    return () => clearInterval(interval);
  }, [triggerRefresh]);

  // Récupération des données d'événements avec hooks métier
  const {
    data: eventsData,
    loading: eventsLoading,
    error: eventsError,
    page,
    sort,
    setPage,
    setSort,
    refresh: refreshEvents,
  } = useEvents(filters);

  // Récupération des statistiques agrégées et données de graphiques
  const {
    data: statsData,
    chartData,
    loading: statsLoading,
    error: statsError,
  } = useStats(refreshKey);

  /**
   * Synchronisation du rafraîchissement des événements avec le rafraîchissement global.
   * Assure que les événements sont mis à jour lorsque le trigger global est activé.
   */
  useEffect(() => {
    refreshEvents();
  }, [refreshKey, refreshEvents]);

  /**
   * Bascule de l'ordre de tri chronologique.
   * Alterne entre ascendant et descendant pour la liste des événements.
   */
  const handleSortToggle = useCallback(() => {
    setSort((prev) => (prev === "desc" ? "asc" : "desc"));
  }, [setSort]);

  return (
    <div className="app">
      {/* En-tête de l'application avec titre et bouton de rafraîchissement */}
      <header className="app-header">
        <div className="header-left">
          <h1>Telemetry Dashboard</h1>
          <span className="subtitle">Drone Fleet Monitor</span>
        </div>

        <div className="header-right">
          {/* Affichage de l'heure du dernier rafraîchissement */}
          <span className="last-refresh">
            Mis à jour : {lastRefresh.toLocaleTimeString("fr-FR")}
          </span>
          {/* Bouton de rafraîchissement manuel */}
          <button
            className="btn-refresh"
            onClick={triggerRefresh}
            title="Forcer le rafraîchissement immédiat des données"
          >
            ↺ Rafraîchir
          </button>
        </div>
      </header>

      <main className="app-main">
        {/* Section supérieure : statistiques globales et graphiques */}
        <section className="top-section">
          <StatsPanel
            data={statsData}
            loading={statsLoading}
            error={statsError}
          />
          <BatteryChart data={chartData} />
        </section>

        {/* Section de recherche : filtrage et liste paginée des événements */}
        <section className="search-section">
          <h2>Événements</h2>

          {/* Composant de filtrage avec réinitialisation de la pagination */}
          <EventFilters
            filters={filters}
            onChange={(next) => {
              setFilters(next);
              // Réinitialisation de la pagination pour une expérience utilisateur cohérente
              setPage(0);
            }}
          />

          {/* Affichage de la liste paginée des événements avec tri interactif */}
          <EventList
            data={eventsData}
            loading={eventsLoading}
            error={eventsError}
            page={page}
            sort={sort}
            onPageChange={setPage}
            onSortToggle={handleSortToggle}
          />
        </section>
      </main>
    </div>
  );
}