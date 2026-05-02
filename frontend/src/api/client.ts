import type { EventListResponse, FiltersState, StatsResponse } from "../types";

const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const TIMEOUT_MS = 10_000;

class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function apiFetch<T>(
  path: string,
  params?: Record<string, string | number | undefined>,
  signal?: AbortSignal
): Promise<T> {
  const controller = signal ? null : new AbortController();
  const effectiveSignal = signal ?? controller!.signal;

  const timeoutId = controller
    ? setTimeout(() => controller.abort(), TIMEOUT_MS)
    : null;

  const url = new URL(path, BASE);

  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== "") {
        url.searchParams.set(key, String(value));
      }
    }
  }

  try {
    const res = await fetch(url.toString(), { signal: effectiveSignal });

    if (!res.ok) {
      throw new ApiError(res.status, `HTTP ${res.status}: ${res.statusText}`);
    }

    return (await res.json()) as T;
  } finally {
    if (timeoutId) clearTimeout(timeoutId);
  }
}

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

export async function getStats(signal?: AbortSignal): Promise<StatsResponse> {
  return apiFetch<StatsResponse>("/stats", undefined, signal);
}