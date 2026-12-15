import { Activity, Database, Gauge, Layers, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";

interface HealthStatus {
  status: string;
  version: string;
  database: string;
}

const CORE_QUESTIONS = [
  {
    title: "How strong is my deck?",
    metric: "Power 0.0 – 10.0 & Brackets 1–5",
    description:
      "Evaluates table power, goldfish velocity, combo lethality, and disruption against the December 2026 WotC Commander Brackets.",
    icon: Gauge,
  },
  {
    title: "How well is my deck built?",
    metric: "Deckbuilding Score 0% – 100%",
    description:
      "Applies Commander Lenses so high-CMC polymorph hits, graveyard engines, and discount commanders are judged in context.",
    icon: Layers,
  },
  {
    title: "How can my deck improve?",
    metric: "Actionable Insights & Cuts",
    description:
      "Surfaces concrete anti-synergy flags, mana-base pip bottlenecks, missing interaction, and bracket-compliance swaps.",
    icon: Sparkles,
  },
];

export default function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const apiBase = import.meta.env.VITE_API_BASE_URL || "";
    const endpoint = apiBase ? `${apiBase.replace(/\/$/, "")}/api/health` : "/api/health";

    fetch(endpoint)
      .then(async (res) => {
        if (!res.ok) {
          throw new Error(`HTTP ${res.status}`);
        }
        return (await res.json()) as HealthStatus;
      })
      .then((data) => {
        setHealth(data);
        setError(null);
      })
      .catch((err: Error) => {
        setError(err.message);
      });
  }, []);

  return (
    <div className="min-h-screen bg-[#090d16] text-slate-100">
      <header className="border-b border-slate-800/80 bg-[#0d1322]/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-500/20 text-indigo-400 ring-1 ring-indigo-500/40">
              <Layers className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-semibold tracking-tight text-white">MTGRanking</h1>
              <p className="text-xs text-slate-400">
                Context-Aware MTG Commander (EDH) Analyzer
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 rounded-full border border-slate-800 bg-slate-900/70 px-3.5 py-1.5 text-xs">
            <Activity className="h-3.5 w-3.5 text-indigo-400" />
            {health ? (
              <span className="flex items-center gap-2 text-slate-200">
                <span className="h-2 w-2 rounded-full bg-emerald-400" />
                Engine v{health.version}
                <span className="text-slate-600">|</span>
                <Database className="h-3.5 w-3.5 text-slate-400" />
                DB: <span className="font-medium text-emerald-300">{health.database}</span>
              </span>
            ) : error ? (
              <span className="flex items-center gap-2 text-amber-300">
                <span className="h-2 w-2 rounded-full bg-amber-400" />
                Engine offline ({error})
              </span>
            ) : (
              <span className="text-slate-400">Connecting to engine...</span>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-12">
        <section className="rounded-2xl border border-slate-800/90 bg-gradient-to-br from-slate-900/90 via-[#0e1526] to-indigo-950/30 p-8 shadow-xl">
          <span className="inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-3 py-1 text-xs font-medium text-indigo-300">
            Step 1 Foundation Ready
          </span>
          <h2 className="mt-4 text-3xl font-bold tracking-tight text-white">
            Deterministic Commander Analysis, Grounded in Real Scryfall Data
          </h2>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-slate-300">
            The monorepo scaffold, PostgreSQL card catalog schema, and streaming Scryfall bulk
            synchronizer are ready. Upcoming slices add Archidekt/Moxfield deck importers,
            Commander Spellbook combos, the Commander Lens &amp; Goldfish Monte Carlo engine, and
            interactive analytics charts.
          </p>
        </section>

        <section className="mt-8 grid gap-5 md:grid-cols-3">
          {CORE_QUESTIONS.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.title}
                className="rounded-xl border border-slate-800/80 bg-[#0d1322] p-6 transition hover:border-indigo-500/40"
              >
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-500/15 text-indigo-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-semibold text-white">{item.title}</h3>
                <p className="mt-1 text-xs font-medium text-indigo-300">{item.metric}</p>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">{item.description}</p>
              </div>
            );
          })}
        </section>
      </main>
    </div>
  );
}
