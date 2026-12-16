export type BackendConnectionState = "connecting" | "waking" | "online" | "offline";

export interface WakeAttemptInfo {
  attempt: number;
  maxAttempts: number;
  delayMs: number;
}

export const DEFAULT_WAKE_DELAYS_MS = [2500, 4000, 6000, 8000, 10000] as const;

const TRANSIENT_HTTP_STATUSES = new Set([408, 502, 503, 504]);

interface ErrorWithStatusAndDetail {
  name?: unknown;
  status?: unknown;
  detail?: {
    code?: unknown;
  } | null;
}

export function isTransientColdStartError(err: unknown): boolean {
  if (!err || typeof err !== "object") {
    return true;
  }
  const candidate = err as ErrorWithStatusAndDetail;
  if (candidate.detail?.code === "MOXFIELD_CLOUDFLARE_BLOCKED") {
    return false;
  }
  if (typeof candidate.status === "number") {
    return TRANSIENT_HTTP_STATUSES.has(candidate.status);
  }
  if (err instanceof TypeError) {
    return true;
  }
  if (candidate.name === "AbortError") {
    return true;
  }
  return !(err instanceof RangeError || err instanceof SyntaxError);
}

function defaultSleep(ms: number, signal?: AbortSignal): Promise<void> {
  if (signal?.aborted) {
    return Promise.reject(new DOMException("Aborted", "AbortError"));
  }
  return new Promise<void>((resolve, reject) => {
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    const onAbort = () => {
      clearTimeout(timer);
      reject(new DOMException("Aborted", "AbortError"));
    };
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}

export async function wakeBackendWithRetry<T>(
  probe: () => Promise<T>,
  options?: {
    delaysMs?: readonly number[];
    sleep?: (ms: number) => Promise<void>;
    signal?: AbortSignal;
    onAttempt?: (info: WakeAttemptInfo) => void;
  },
): Promise<T> {
  const delaysMs = options?.delaysMs ?? DEFAULT_WAKE_DELAYS_MS;
  const maxAttempts = delaysMs.length + 1;
  const signal = options?.signal;
  const sleep =
    options?.sleep ?? ((ms: number) => defaultSleep(ms, signal));

  for (let index = 0; ; index += 1) {
    if (signal?.aborted) {
      throw new DOMException("Aborted", "AbortError");
    }
    try {
      return await probe();
    } catch (err) {
      if (signal?.aborted || index >= delaysMs.length || !isTransientColdStartError(err)) {
        throw err;
      }
      const delayMs = delaysMs[index];
      options?.onAttempt?.({
        attempt: index + 2,
        maxAttempts,
        delayMs,
      });
      await sleep(delayMs);
    }
  }
}
