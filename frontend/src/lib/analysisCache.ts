import type { DeckAnalyzeRequest, DeckAnalyzeResponse } from "../types/api.ts";

export const DEFAULT_ANALYSIS_CACHE_CAPACITY = 12;

export function normalizeAnalyzeCacheKey(req: DeckAnalyzeRequest): string {
  const sampleId = req.sample_deck_id?.trim() ?? "";
  const url = req.url?.trim() ?? "";
  const text = req.decklist_text?.trim() ?? "";
  const deckName = req.deck_name?.trim() ?? "";
  const commanders = [...(req.commander_overrides ?? [])]
    .map((c) => c.trim().toLowerCase())
    .filter(Boolean)
    .sort();

  return JSON.stringify({
    s: sampleId,
    u: url,
    t: text,
    n: deckName,
    c: commanders,
  });
}

export class AnalysisLruCache {
  private readonly capacity: number;
  private readonly store = new Map<string, DeckAnalyzeResponse>();

  constructor(capacity = DEFAULT_ANALYSIS_CACHE_CAPACITY) {
    this.capacity = Math.max(1, capacity);
  }

  get size(): number {
    return this.store.size;
  }

  get(req: DeckAnalyzeRequest): DeckAnalyzeResponse | null {
    if (req.bypass_combo_cache) return null;
    const key = normalizeAnalyzeCacheKey(req);
    const existing = this.store.get(key);
    if (!existing) return null;
    // Refresh recency in LRU order
    this.store.delete(key);
    this.store.set(key, existing);
    return existing;
  }

  set(req: DeckAnalyzeRequest, response: DeckAnalyzeResponse): void {
    const key = normalizeAnalyzeCacheKey(req);
    if (this.store.has(key)) {
      this.store.delete(key);
    } else if (this.store.size >= this.capacity) {
      const oldestKey = this.store.keys().next().value;
      if (oldestKey !== undefined) {
        this.store.delete(oldestKey);
      }
    }
    this.store.set(key, response);
  }

  clear(): void {
    this.store.clear();
  }
}

export const sharedAnalysisCache = new AnalysisLruCache(DEFAULT_ANALYSIS_CACHE_CAPACITY);

export function getCachedAnalysis(req: DeckAnalyzeRequest): DeckAnalyzeResponse | null {
  return sharedAnalysisCache.get(req);
}

export function setCachedAnalysis(req: DeckAnalyzeRequest, response: DeckAnalyzeResponse): void {
  sharedAnalysisCache.set(req, response);
}

export function clearAnalysisCache(): void {
  sharedAnalysisCache.clear();
}
