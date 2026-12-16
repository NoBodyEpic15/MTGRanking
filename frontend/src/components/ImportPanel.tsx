import {
  AlertTriangle,
  ChevronUp,
  ClipboardPaste,
  FolderInput,
  Link2,
  Loader2,
  Play,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { MANA_COLOR_META, getBracketColors } from "../lib/cards";
import type { SampleDeckSummary } from "../types/api";

export interface RestoredDeckDraft {
  nonce: number;
  decklistText: string;
  deckName?: string;
  commanders: string[];
}

interface ImportPanelProps {
  samples: SampleDeckSummary[];
  samplesLoading: boolean;
  isAnalyzing: boolean;
  activeSampleId: string | null;
  errorBanner: {
    code: string;
    message: string;
    isMoxfieldBlock: boolean;
  } | null;
  onClearError: () => void;
  onAnalyzeText: (params: {
    decklistText: string;
    deckName?: string;
    commanderOverrides: string[];
  }) => void;
  onAnalyzeUrl: (params: {
    url: string;
    deckName?: string;
    commanderOverrides: string[];
  }) => void;
  onAnalyzeSample: (sampleId: string) => void;
  forcePasteTrigger: number;
  restoredDraft?: RestoredDeckDraft | null;
  collapsed?: boolean;
  hasActiveDeck?: boolean;
  activeDeckTitle?: string | null;
  onExpand?: () => void;
  onCollapse?: () => void;
}

export function ImportPanel({
  samples,
  samplesLoading,
  isAnalyzing,
  activeSampleId,
  errorBanner,
  onClearError,
  onAnalyzeText,
  onAnalyzeUrl,
  onAnalyzeSample,
  forcePasteTrigger,
  restoredDraft,
  collapsed = false,
  hasActiveDeck = false,
  activeDeckTitle = null,
  onExpand,
  onCollapse,
}: ImportPanelProps) {
  const [mode, setMode] = useState<"url" | "text">("url");
  const [urlInput, setUrlInput] = useState("");
  const [textInput, setTextInput] = useState("");
  const [commanderInput, setCommanderInput] = useState("");
  const [deckNameInput, setDeckNameInput] = useState("");
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  useEffect(() => {
    if (forcePasteTrigger <= 0) return;
    setMode("text");
    const timer = window.setTimeout(() => {
      textareaRef.current?.focus();
    }, 50);
    return () => window.clearTimeout(timer);
  }, [forcePasteTrigger]);

  useEffect(() => {
    if (!restoredDraft) return;
    onClearError();
    setMode("text");
    setTextInput(restoredDraft.decklistText);
    setDeckNameInput(restoredDraft.deckName ?? "");
    setCommanderInput(restoredDraft.commanders.join(", "));
    const timer = window.setTimeout(() => {
      textareaRef.current?.focus();
      textareaRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 50);
    return () => window.clearTimeout(timer);
  }, [restoredDraft]);

  const parsedCommanders = commanderInput
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    onClearError();
    if (mode === "url") {
      const cleaned = urlInput.trim();
      if (!cleaned) return;
      onAnalyzeUrl({
        url: cleaned,
        deckName: deckNameInput.trim() || undefined,
        commanderOverrides: parsedCommanders,
      });
    } else {
      const cleaned = textInput.trim();
      if (!cleaned) return;
      if (cleaned.toLowerCase().startsWith("http://") || cleaned.toLowerCase().startsWith("https://")) {
        if (!cleaned.includes("\n")) {
          onAnalyzeUrl({
            url: cleaned,
            deckName: deckNameInput.trim() || undefined,
            commanderOverrides: parsedCommanders,
          });
          return;
        }
      }
      onAnalyzeText({
        decklistText: textInput,
        deckName: deckNameInput.trim() || undefined,
        commanderOverrides: parsedCommanders,
      });
    }
  }

  function loadSampleIntoEditor(sample: SampleDeckSummary) {
    onClearError();
    setMode("text");
    setTextInput(sample.decklist_text);
    setDeckNameInput(sample.title);
    setCommanderInput(sample.commanders.join(", "));
    setTimeout(() => textareaRef.current?.focus(), 40);
  }

  if (collapsed && !errorBanner) {
    return (
      <section className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800/90 bg-[#0f1520] px-4 py-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="shrink-0 rounded border border-amber-500/35 bg-amber-500/10 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-amber-300">
            Active Deck
          </span>
          <span className="truncate text-sm font-medium text-slate-100">
            {activeDeckTitle || "Current Commander Deck"}
          </span>
        </div>
        <button
          type="button"
          onClick={onExpand}
          disabled={isAnalyzing}
          className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700 bg-[#151d2b] px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-amber-500/50 hover:text-amber-200 disabled:opacity-50"
        >
          <FolderInput className="h-3.5 w-3.5 text-amber-400" />
          Analyze Another Deck
        </button>
      </section>
    );
  }

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0f1520] p-5 sm:p-6">
      <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
        <div className="max-w-2xl">
          <p className="font-mono text-xs uppercase tracking-[0.16em] text-amber-400">
            Deck Import
          </p>
          <h2 className="mt-1.5 text-xl font-semibold tracking-tight text-white sm:text-2xl">
            Analyze any Commander deck
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            Paste an Archidekt or Moxfield link, drop in a decklist, or try a sample deck below.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 self-start">
          <div className="inline-flex max-w-full flex-wrap rounded-lg border border-slate-800 bg-[#080c12] p-1">
            <button
              type="button"
              onClick={() => {
                onClearError();
                setMode("url");
              }}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                mode === "url"
                  ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Link2 className="h-3.5 w-3.5" />
              Archidekt / Moxfield URL
            </button>
            <button
              type="button"
              onClick={() => {
                onClearError();
                setMode("text");
              }}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                mode === "text"
                  ? "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/35"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <ClipboardPaste className="h-3.5 w-3.5" />
              Paste Decklist
            </button>
          </div>
          {hasActiveDeck && onCollapse && (
            <button
              type="button"
              onClick={onCollapse}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-[#151d2b] px-2.5 py-2 text-xs font-medium text-slate-300 transition hover:border-slate-500 hover:text-white"
            >
              <ChevronUp className="h-3.5 w-3.5" />
              Hide
            </button>
          )}
        </div>
      </div>

      {errorBanner && (
        <div
          role="alert"
          className={`mt-4 flex items-start gap-3 rounded-lg border px-4 py-3 text-sm ${
            errorBanner.isMoxfieldBlock
              ? "border-amber-500/40 bg-amber-500/10 text-amber-200"
              : "border-rose-500/40 bg-rose-500/10 text-rose-200"
          }`}
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-xs font-semibold uppercase tracking-wider">
                {errorBanner.code}
              </span>
              {errorBanner.isMoxfieldBlock && (
                <span className="rounded border border-amber-400/30 bg-amber-400/10 px-2 py-0.5 text-xs text-amber-300">
                  Switched to Paste Mode
                </span>
              )}
            </div>
            <p className="mt-1 text-xs leading-relaxed opacity-95 sm:text-sm">
              {errorBanner.message}
            </p>
            {errorBanner.isMoxfieldBlock && (
              <p className="mt-1.5 text-xs text-amber-300/90">
                Quick tip: On Moxfield click <span className="font-semibold">More -&gt; Export -&gt; Copy for MTGO/Text</span> and paste your list directly below.
              </p>
            )}
          </div>
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-4 space-y-3">
        {mode === "url" ? (
          <div className="flex flex-col gap-2.5 sm:flex-row">
            <input
              type="url"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              placeholder="https://archidekt.com/decks/... or https://www.moxfield.com/decks/..."
              className="flex-1 rounded-lg border border-slate-700/80 bg-[#080c12] px-3.5 py-2.5 text-sm text-slate-100 placeholder:text-slate-500 focus:border-amber-500/60 focus:outline-none"
            />
            <button
              type="submit"
              disabled={isAnalyzing || !urlInput.trim()}
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-amber-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-amber-400 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {isAnalyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Analyzing...
                </>
              ) : (
                <>
                  <Play className="h-4 w-4" />
                  Analyze URL
                </>
              )}
            </button>
          </div>
        ) : (
          <div className="space-y-2.5">
            <textarea
              ref={textareaRef}
              rows={7}
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
              placeholder={`COMMANDER:\n1 Jace, Multiverse Architect\n\nDeck\n1 Sol Ring\n1 Polymorph\n1 Hullbreaker Horror\n1x Brainstorm (2XM) 44\n...`}
              className="w-full rounded-lg border border-slate-700/80 bg-[#080c12] px-3.5 py-2.5 font-mono text-xs leading-relaxed text-slate-100 placeholder:text-slate-600 focus:border-amber-500/60 focus:outline-none"
            />
            <div className="flex flex-col justify-between gap-2.5 sm:flex-row sm:items-center">
              <span className="text-xs text-slate-400">
                Supports Moxfield, Archidekt, and MTGO formats (`1 Sol Ring`, `1x Card (SET) 123 *F*`).
              </span>
              <button
                type="submit"
                disabled={isAnalyzing || !textInput.trim()}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-amber-500 px-5 py-2 text-sm font-semibold text-slate-950 transition hover:bg-amber-400 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {isAnalyzing ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Analyzing...
                  </>
                ) : (
                  <>
                    <Play className="h-4 w-4" />
                    Analyze List
                  </>
                )}
              </button>
            </div>
          </div>
        )}

        <div className="grid min-w-0 gap-2.5 pt-1 sm:grid-cols-2">
          <label className="flex min-w-0 items-center gap-2 rounded-lg border border-slate-800/90 bg-[#080c12]/80 px-3 py-2 text-xs text-slate-300">
            <UserCheck className="h-3.5 w-3.5 shrink-0 text-slate-400" />
            <span className="shrink-0 text-slate-400">Commander override:</span>
            <input
              type="text"
              value={commanderInput}
              onChange={(e) => setCommanderInput(e.target.value)}
              placeholder="Optional (comma-separated partners)"
              className="min-w-0 flex-1 bg-transparent text-xs text-slate-100 placeholder:text-slate-600 focus:outline-none"
            />
          </label>
          <label className="flex min-w-0 items-center gap-2 rounded-lg border border-slate-800/90 bg-[#080c12]/80 px-3 py-2 text-xs text-slate-300">
            <Sparkles className="h-3.5 w-3.5 shrink-0 text-slate-400" />
            <span className="shrink-0 text-slate-400">Deck name:</span>
            <input
              type="text"
              value={deckNameInput}
              onChange={(e) => setDeckNameInput(e.target.value)}
              placeholder="Optional custom label"
              className="min-w-0 flex-1 bg-transparent text-xs text-slate-100 placeholder:text-slate-600 focus:outline-none"
            />
          </label>
        </div>
      </form>

      <div className="mt-5 border-t border-slate-800/80 pt-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-slate-400">
            Try a Sample Deck (Works Offline)
          </span>
          {samplesLoading && (
            <span className="text-xs text-slate-500">Loading sample decks...</span>
          )}
        </div>

        <div className="grid min-w-0 gap-3 md:grid-cols-3">
          {samples.map((sample) => {
            const bracketStyle = getBracketColors(sample.target_bracket);
            const isActive = activeSampleId === sample.id;
            return (
              <div
                key={sample.id}
                className={`group flex min-w-0 flex-col justify-between overflow-hidden rounded-lg border p-3.5 transition ${
                  isActive
                    ? "border-amber-500/50 bg-[#151d2b]"
                    : "border-slate-800/90 bg-[#0b1019] hover:border-slate-700 hover:bg-[#131a27]"
                }`}
              >
                <div className="min-w-0">
                  <div className="flex min-w-0 items-start gap-3">
                    {sample.preview_image_uri && (
                      <img
                        src={sample.preview_image_uri}
                        alt={sample.commanders.join(" & ")}
                        loading="lazy"
                        className="h-12 w-16 shrink-0 rounded border border-slate-700/70 object-cover"
                      />
                    )}
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span
                          className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold ${bracketStyle.badge}`}
                        >
                          B{sample.target_bracket}
                        </span>
                        <div className="flex items-center gap-1">
                          {sample.color_identity.map((pip) => (
                            <span
                              key={pip}
                              className={`inline-flex h-4 w-4 items-center justify-center rounded-full border font-mono text-[9px] font-bold ${
                                MANA_COLOR_META[pip]?.badgeClass ?? MANA_COLOR_META.C.badgeClass
                              }`}
                            >
                              {pip}
                            </span>
                          ))}
                        </div>
                      </div>
                      <h3 className="mt-1 truncate text-sm font-semibold text-slate-100">
                        {sample.title}
                      </h3>
                      <p className="truncate text-[11px] text-slate-400">{sample.subtitle}</p>
                    </div>
                  </div>
                  <p className="mt-2.5 line-clamp-2 text-xs leading-relaxed text-slate-400">
                    {sample.highlight}
                  </p>
                </div>

                <div className="mt-3 flex items-center justify-between gap-2 border-t border-slate-800/70 pt-2.5">
                  <button
                    type="button"
                    onClick={() => loadSampleIntoEditor(sample)}
                    disabled={isAnalyzing}
                    className="text-xs text-slate-400 transition hover:text-slate-200 disabled:opacity-50"
                  >
                    Edit text
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      onClearError();
                      onAnalyzeSample(sample.id);
                    }}
                    disabled={isAnalyzing}
                    className="inline-flex items-center gap-1.5 rounded-md border border-amber-500/35 bg-amber-500/10 px-2.5 py-1 text-xs font-medium text-amber-300 transition hover:bg-amber-500/20 disabled:opacity-50"
                  >
                    <Play className="h-3 w-3" />
                    {isActive && isAnalyzing ? "Running..." : "Analyze"}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
