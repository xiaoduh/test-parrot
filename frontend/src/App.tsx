import { useCallback, useEffect, useState } from "react";
import { BatteryChart } from "./components/BatteryChart";
import { EventFilters } from "./components/EventFilters";
import { EventList } from "./components/EventList";
import { StatsPanel } from "./components/StatsPanel";
import { useEvents } from "./hooks/useEvents";
import { useStats } from "./hooks/useStats";
import type { FiltersState } from "./types";

const AUTO_REFRESH_MS = 30_000;

export default function App() {
  const [filters, setFilters] = useState<FiltersState>({ device: "", status: "" });
  const [refreshKey, setRefreshKey] = useState(0);
  const [lastRefresh, setLastRefresh] = useState(() => new Date());

  const triggerRefresh = useCallback(() => {
    setRefreshKey((k) => k + 1);
    setLastRefresh(new Date());
  }, []);

  // Auto-refresh simplifié (sans ref inutile)
  useEffect(() => {
    const interval = setInterval(triggerRefresh, AUTO_REFRESH_MS);
    return () => clearInterval(interval);
  }, [triggerRefresh]);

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

  const {
    data: statsData,
    chartData,
    loading: statsLoading,
    error: statsError,
  } = useStats(refreshKey);

  // Sync refresh events avec le refresh global
  useEffect(() => {
    refreshEvents();
  }, [refreshKey, refreshEvents]);

  const handleSortToggle = useCallback(() => {
    setSort((prev) => (prev === "desc" ? "asc" : "desc"));
  }, [setSort]);

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-left">
          <h1>Telemetry Dashboard</h1>
          <span className="subtitle">Drone Fleet Monitor</span>
        </div>

        <div className="header-right">
          <span className="last-refresh">
            Mis à jour : {lastRefresh.toLocaleTimeString("fr-FR")}
          </span>
          <button
            className="btn-refresh"
            onClick={triggerRefresh}
            title="Forcer le rafraîchissement"
          >
            ↺ Rafraîchir
          </button>
        </div>
      </header>

      <main className="app-main">
        <section className="top-section">
          <StatsPanel
            data={statsData}
            loading={statsLoading}
            error={statsError}
          />
          <BatteryChart data={chartData} />
        </section>

        <section className="search-section">
          <h2>Événements</h2>

          <EventFilters
            filters={filters}
            onChange={(next) => {
              setFilters(next);
              setPage(0); // reset pagination quand filtre change (UX propre)
            }}
          />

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