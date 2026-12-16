import type {
  DeckAnalyzeRequest,
  DeckAnalyzeResponse,
  HealthResponse,
  ImportErrorDetail,
  IntelligenceLinkQueryRequest,
  IntelligenceLinkQueryResponse,
  SampleDeckListResponse,
} from "../types/api";
import { getCachedAnalysis, setCachedAnalysis } from "./analysisCache.ts";
import { isTransientColdStartError } from "./backendHealth.ts";

export interface CachedAnalyzeResult {
  data: DeckAnalyzeResponse;
  fromCache: boolean;
  elapsedMs: number;
}

export class ApiRequestError extends Error {
  status: number;
  detail: ImportErrorDetail | null;

  constructor(status: number, message: string, detail: ImportErrorDetail | null = null) {
    super(message);
    this.name = "ApiRequestError";
    this.status = status;
    this.detail = detail;
  }
}

export function getApiUrl(path: string): string {
  const apiBase = import.meta.env.VITE_API_BASE_URL || "";
  const cleanPath = path.startsWith("/") ? path : `/${path}`;
  return apiBase ? `${apiBase.replace(/\/$/, "")}${cleanPath}` : cleanPath;
}

async function parseErrorDetail(res: Response): Promise<ImportErrorDetail | null> {
  try {
    const payload = (await res.json()) as { detail?: unknown };
    if (payload && typeof payload.detail === "object" && payload.detail !== null) {
      const candidate = payload.detail as Partial<ImportErrorDetail>;
      if (typeof candidate.code === "string" && typeof candidate.message === "string") {
        return {
          code: candidate.code,
          message: candidate.message,
          fallback_action: candidate.fallback_action ?? null,
          source: candidate.source ?? null,
        };
      }
    }
    if (payload && typeof payload.detail === "string") {
      return {
        code: `HTTP_${res.status}`,
        message: payload.detail,
        fallback_action: null,
        source: null,
      };
    }
  } catch {
    // Response was not JSON.
  }
  return null;
}

export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const res = await fetch(getApiUrl("/api/health"), { signal });
  if (!res.ok) {
    throw new ApiRequestError(res.status, `Health check failed (HTTP ${res.status})`);
  }
  return (await res.json()) as HealthResponse;
}

export async function fetchSamples(signal?: AbortSignal): Promise<SampleDeckListResponse> {
  const res = await fetch(getApiUrl("/api/v1/samples"), { signal });
  if (!res.ok) {
    const detail = await parseErrorDetail(res);
    throw new ApiRequestError(
      res.status,
      detail?.message ?? `Failed to load sample decks (HTTP ${res.status})`,
      detail,
    );
  }
  return (await res.json()) as SampleDeckListResponse;
}

export async function analyzeDeck(payload: DeckAnalyzeRequest): Promise<DeckAnalyzeResponse> {
  const res = await fetch(getApiUrl("/api/v1/analyze"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const detail = await parseErrorDetail(res);
    throw new ApiRequestError(
      res.status,
      detail?.message ?? `Deck analysis failed (HTTP ${res.status})`,
      detail,
    );
  }
  return (await res.json()) as DeckAnalyzeResponse;
}

export async function analyzeDeckCached(
  payload: DeckAnalyzeRequest,
  options?: { forceRefresh?: boolean; onColdStartRetry?: () => void },
): Promise<CachedAnalyzeResult> {
  const now = () =>
    typeof performance !== "undefined" ? performance.now() : Date.now();
  const t0 = now();

  if (!options?.forceRefresh && !payload.bypass_combo_cache) {
    const cached = getCachedAnalysis(payload);
    if (cached) {
      return {
        data: cached,
        fromCache: true,
        elapsedMs: Math.max(0, Math.round(now() - t0)),
      };
    }
  }

  const effectivePayload = options?.forceRefresh
    ? { ...payload, bypass_combo_cache: true }
    : payload;

  let data: DeckAnalyzeResponse;
  try {
    data = await analyzeDeck(effectivePayload);
  } catch (err) {
    if (!isTransientColdStartError(err)) {
      throw err;
    }
    options?.onColdStartRetry?.();
    await new Promise((resolve) => setTimeout(resolve, 3500));
    data = await analyzeDeck(effectivePayload);
  }
  setCachedAnalysis(payload, data);

  return {
    data,
    fromCache: false,
    elapsedMs: Math.max(1, Math.round(now() - t0)),
  };
}

export async function queryIntelligenceLinks(
  payload: IntelligenceLinkQueryRequest,
  signal?: AbortSignal,
): Promise<IntelligenceLinkQueryResponse> {
  const res = await fetch(getApiUrl("/api/v1/intelligence/links"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!res.ok) {
    const detail = await parseErrorDetail(res);
    throw new ApiRequestError(
      res.status,
      detail?.message ?? `Failed to query mechanical links (HTTP ${res.status})`,
      detail,
    );
  }
  return (await res.json()) as IntelligenceLinkQueryResponse;
}
