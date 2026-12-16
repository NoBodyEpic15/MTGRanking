import { useId, useMemo, useState } from "react";

import { type IntelligenceLink, formatChannelLabel, getChannelArchetype } from "../lib/intelligence";
import type { SynergyIndex, SynergyNodeSummary } from "../lib/synergy";

interface SynergyGraphCanvasProps {
  links: IntelligenceLink[];
  index: SynergyIndex;
  selectedCard: string | null;
  selectedLink: IntelligenceLink | null;
  onSelectCard: (cardName: string | null) => void;
  onSelectLink: (link: IntelligenceLink) => void;
}

const MAX_EGO_SIDE_NODES = 12;
const MAX_OVERVIEW_NODES = 32;

function norm(name: string): string {
  return name.trim().toLowerCase();
}

function truncateLabel(name: string, maxLen = 20): string {
  if (name.length <= maxLen) return name;
  return `${name.slice(0, maxLen - 1)}…`;
}

function sameLink(a: IntelligenceLink | null, b: IntelligenceLink): boolean {
  if (!a) return false;
  return (
    norm(a.source) === norm(b.source) &&
    norm(a.target) === norm(b.target) &&
    a.channel === b.channel
  );
}

interface PositionedNode {
  name: string;
  x: number;
  y: number;
  summary: SynergyNodeSummary | undefined;
}

export function SynergyGraphCanvas({
  links,
  index,
  selectedCard,
  selectedLink,
  onSelectCard,
  onSelectLink,
}: SynergyGraphCanvasProps) {
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);
  const [hoveredLinkKey, setHoveredLinkKey] = useState<string | null>(null);
  const rawId = useId();
  const markerPrefix = rawId.replace(/:/g, "");

  const egoData = useMemo(() => {
    if (!selectedCard) return null;
    const focusLower = norm(selectedCard);
    const matchedNode = index.nodeByLowerName.get(focusLower);
    const centerName = matchedNode?.name ?? selectedCard;

    const incoming = links.filter((l) => norm(l.target) === focusLower);
    const outgoing = links.filter((l) => norm(l.source) === focusLower);

    const uniqueSources = Array.from(new Set(incoming.map((l) => l.source)));
    const uniqueTargets = Array.from(new Set(outgoing.map((l) => l.target)));

    const visibleSources = uniqueSources.slice(0, MAX_EGO_SIDE_NODES);
    const visibleTargets = uniqueTargets.slice(0, MAX_EGO_SIDE_NODES);

    const visibleSourceSet = new Set(visibleSources.map(norm));
    const visibleTargetSet = new Set(visibleTargets.map(norm));

    const sourcePositions = new Map<string, PositionedNode>();
    visibleSources.forEach((srcName, idx) => {
      const count = visibleSources.length;
      const y = count === 1 ? 225 : 64 + (idx / (count - 1)) * 322;
      sourcePositions.set(norm(srcName), {
        name: srcName,
        x: 112,
        y,
        summary: index.nodeByLowerName.get(norm(srcName)),
      });
    });

    const targetPositions = new Map<string, PositionedNode>();
    visibleTargets.forEach((tgtName, idx) => {
      const count = visibleTargets.length;
      const y = count === 1 ? 225 : 64 + (idx / (count - 1)) * 322;
      targetPositions.set(norm(tgtName), {
        name: tgtName,
        x: 648,
        y,
        summary: index.nodeByLowerName.get(norm(tgtName)),
      });
    });

    const visibleInEdges = incoming.filter((l) => visibleSourceSet.has(norm(l.source)));
    const visibleOutEdges = outgoing.filter((l) => visibleTargetSet.has(norm(l.target)));

    return {
      centerName,
      centerSummary: matchedNode,
      incomingCount: incoming.length,
      outgoingCount: outgoing.length,
      totalSources: uniqueSources.length,
      totalTargets: uniqueTargets.length,
      visibleSources: Array.from(sourcePositions.values()),
      visibleTargets: Array.from(targetPositions.values()),
      sourcePositions,
      targetPositions,
      visibleInEdges,
      visibleOutEdges,
    };
  }, [index.nodeByLowerName, links, selectedCard]);

  const overviewData = useMemo(() => {
    if (selectedCard) return null;

    const degreeMap = new Map<string, number>();
    const canonicalName = new Map<string, string>();
    const primaryArchMap = new Map<string, string>();

    for (const link of links) {
      const sKey = norm(link.source);
      const tKey = norm(link.target);
      canonicalName.set(sKey, index.nodeByLowerName.get(sKey)?.name ?? link.source);
      canonicalName.set(tKey, index.nodeByLowerName.get(tKey)?.name ?? link.target);
      degreeMap.set(sKey, (degreeMap.get(sKey) ?? 0) + 1);
      degreeMap.set(tKey, (degreeMap.get(tKey) ?? 0) + 1);
      if (!primaryArchMap.has(sKey)) primaryArchMap.set(sKey, getChannelArchetype(link.channel));
      if (!primaryArchMap.has(tKey)) primaryArchMap.set(tKey, getChannelArchetype(link.channel));
    }

    const allKeys = Array.from(degreeMap.keys());
    const commanders = allKeys.filter((k) => index.nodeByLowerName.get(k)?.isCommander);
    const nonCommanders = allKeys
      .filter((k) => !index.nodeByLowerName.get(k)?.isCommander)
      .sort((a, b) => {
        const degDiff = (degreeMap.get(b) ?? 0) - (degreeMap.get(a) ?? 0);
        if (degDiff !== 0) return degDiff;
        return a.localeCompare(b);
      });

    const maxOther = Math.max(0, MAX_OVERVIEW_NODES - commanders.length);
    const chosenOthers = nonCommanders.slice(0, maxOther).sort((a, b) => {
      const archDiff = (primaryArchMap.get(a) ?? "").localeCompare(primaryArchMap.get(b) ?? "");
      if (archDiff !== 0) return archDiff;
      return a.localeCompare(b);
    });

    const nodePositions = new Map<string, PositionedNode>();
    const commanderCount = commanders.length;
    commanders.forEach((k, idx) => {
      let x = 380;
      let y = 225;
      if (commanderCount > 1) {
        const angle = (idx / commanderCount) * Math.PI * 2 - Math.PI / 2;
        x = 380 + Math.cos(angle) * 72;
        y = 225 + Math.sin(angle) * 52;
      }
      nodePositions.set(k, {
        name: canonicalName.get(k) ?? k,
        x,
        y,
        summary: index.nodeByLowerName.get(k),
      });
    });

    const otherCount = chosenOthers.length;
    chosenOthers.forEach((k, idx) => {
      const angle = (idx / Math.max(1, otherCount)) * Math.PI * 2 - Math.PI / 2;
      const x = 380 + Math.cos(angle) * 278;
      const y = 225 + Math.sin(angle) * 168;
      nodePositions.set(k, {
        name: canonicalName.get(k) ?? k,
        x,
        y,
        summary: index.nodeByLowerName.get(k),
      });
    });

    const visibleEdges = links.filter(
      (l) => nodePositions.has(norm(l.source)) && nodePositions.has(norm(l.target)),
    );

    return {
      totalConnectedNodes: allKeys.length,
      visibleNodes: Array.from(nodePositions.values()),
      nodePositions,
      visibleEdges,
    };
  }, [index.nodeByLowerName, links, selectedCard]);

  if (links.length === 0) {
    return (
      <div className="flex h-80 items-center justify-center rounded-xl border border-dashed border-slate-800 bg-[#0b1019] p-6 text-center text-xs text-slate-400">
        No directed mechanical links match the active filters. Try clearing filters or switching to
        Limited Support view.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {egoData &&
        (egoData.totalSources > MAX_EGO_SIDE_NODES ||
          egoData.totalTargets > MAX_EGO_SIDE_NODES) && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-[11px] text-amber-200">
            Showing up to {MAX_EGO_SIDE_NODES} incoming providers (of {egoData.totalSources}) and{" "}
            {MAX_EGO_SIDE_NODES} outgoing recipients (of {egoData.totalTargets}) in the graph canvas.
            Switch to <strong>Accessible List View</strong> for every edge.
          </div>
        )}

      {overviewData && overviewData.totalConnectedNodes > MAX_OVERVIEW_NODES && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-[11px] text-amber-200">
          Overview canvas displays the top {overviewData.visibleNodes.length} of{" "}
          {overviewData.totalConnectedNodes} linked cards by degree. Click any card node to center
          its Ego-Graph, or use <strong>Accessible List View</strong> to inspect all cards.
        </div>
      )}

      <div className="overflow-hidden rounded-xl border border-slate-800 bg-[#080c12]">
        <svg
          viewBox="0 0 760 450"
          className="h-auto w-full select-none"
          role="img"
          aria-label={
            egoData
              ? `Mechanical synergy ego-graph for ${egoData.centerName}`
              : "Mechanical synergy network overview"
          }
        >
          <defs>
            <marker
              id={`${markerPrefix}-arrow-in`}
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" />
            </marker>
            <marker
              id={`${markerPrefix}-arrow-out`}
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#34d399" />
            </marker>
            <marker
              id={`${markerPrefix}-arrow-active`}
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="7"
              markerHeight="7"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#f59e0b" />
            </marker>
            <marker
              id={`${markerPrefix}-arrow-dim`}
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="5"
              markerHeight="5"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569" />
            </marker>
          </defs>

          {egoData ? (
            <>
              <text
                x="112"
                y="24"
                textAnchor="middle"
                className="fill-sky-400 font-mono text-[10px] uppercase tracking-wider"
              >
                Enabled By ({egoData.incomingCount})
              </text>
              <text
                x="380"
                y="24"
                textAnchor="middle"
                className="fill-amber-400 font-mono text-[10px] uppercase tracking-wider"
              >
                Selected Card
              </text>
              <text
                x="648"
                y="24"
                textAnchor="middle"
                className="fill-emerald-400 font-mono text-[10px] uppercase tracking-wider"
              >
                Supports ({egoData.outgoingCount})
              </text>

              {/* Incoming Edges */}
              {egoData.visibleInEdges.map((edge, idx) => {
                const pos = egoData.sourcePositions.get(norm(edge.source));
                if (!pos) return null;
                const edgeKey = `in-${edge.source}-${edge.channel}-${idx}`;
                const isSelected = sameLink(selectedLink, edge);
                const isHovered =
                  hoveredLinkKey === edgeKey ||
                  (hoveredNode !== null && norm(hoveredNode) === norm(edge.source));
                const active = isSelected || isHovered;
                const curveOffset = (idx % 3 - 1) * 14;
                const pathD = `M ${pos.x + 86} ${pos.y} C ${pos.x + 155} ${pos.y + curveOffset}, ${270} ${225 + curveOffset}, 306 225`;
                return (
                  <g
                    key={edgeKey}
                    className="cursor-pointer"
                    onClick={() => onSelectLink(edge)}
                    onMouseEnter={() => setHoveredLinkKey(edgeKey)}
                    onMouseLeave={() => setHoveredLinkKey(null)}
                  >
                    <title>{`${edge.source} -> ${edge.target} (${formatChannelLabel(edge.channel)})`}</title>
                    <path d={pathD} fill="none" stroke="transparent" strokeWidth={12} />
                    <path
                      d={pathD}
                      fill="none"
                      stroke={active ? "#f59e0b" : "#38bdf8"}
                      strokeOpacity={active ? 0.95 : 0.45}
                      strokeWidth={active ? 2.4 : 1.4}
                      markerEnd={`url(#${markerPrefix}-arrow-${active ? "active" : "in"})`}
                    />
                  </g>
                );
              })}

              {/* Outgoing Edges */}
              {egoData.visibleOutEdges.map((edge, idx) => {
                const pos = egoData.targetPositions.get(norm(edge.target));
                if (!pos) return null;
                const edgeKey = `out-${edge.target}-${edge.channel}-${idx}`;
                const isSelected = sameLink(selectedLink, edge);
                const isHovered =
                  hoveredLinkKey === edgeKey ||
                  (hoveredNode !== null && norm(hoveredNode) === norm(edge.target));
                const active = isSelected || isHovered;
                const curveOffset = (idx % 3 - 1) * 14;
                const pathD = `M 454 225 C 490 ${225 + curveOffset}, ${pos.x - 155} ${pos.y + curveOffset}, ${pos.x - 86} ${pos.y}`;
                return (
                  <g
                    key={edgeKey}
                    className="cursor-pointer"
                    onClick={() => onSelectLink(edge)}
                    onMouseEnter={() => setHoveredLinkKey(edgeKey)}
                    onMouseLeave={() => setHoveredLinkKey(null)}
                  >
                    <title>{`${edge.source} -> ${edge.target} (${formatChannelLabel(edge.channel)})`}</title>
                    <path d={pathD} fill="none" stroke="transparent" strokeWidth={12} />
                    <path
                      d={pathD}
                      fill="none"
                      stroke={active ? "#f59e0b" : "#34d399"}
                      strokeOpacity={active ? 0.95 : 0.45}
                      strokeWidth={active ? 2.4 : 1.4}
                      markerEnd={`url(#${markerPrefix}-arrow-${active ? "active" : "out"})`}
                    />
                  </g>
                );
              })}

              {/* Left Source Nodes */}
              {egoData.visibleSources.map((node) => {
                const isCmd = node.summary?.isCommander;
                const isCombo = node.summary?.inConfirmedCombo;
                const isAnti = node.summary?.lensRole === "anti_synergy";
                return (
                  <g
                    key={`src-${node.name}`}
                    role="button"
                    tabIndex={0}
                    aria-label={`Focus on ${node.name}`}
                    onClick={() => onSelectCard(node.name)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        onSelectCard(node.name);
                      }
                    }}
                    onMouseEnter={() => setHoveredNode(node.name)}
                    onMouseLeave={() => setHoveredNode(null)}
                    className="cursor-pointer focus:outline-none"
                  >
                    <title>{node.name}</title>
                    <rect
                      x={node.x - 86}
                      y={node.y - 13}
                      width={172}
                      height={26}
                      rx={6}
                      fill="#0f1520"
                      stroke={
                        isCmd
                          ? "#f59e0b"
                          : isAnti
                            ? "#fb7185"
                            : isCombo
                              ? "#38bdf8"
                              : "#334155"
                      }
                      strokeWidth={isCmd || isCombo ? 1.7 : 1.1}
                    />
                    <text
                      x={node.x}
                      y={node.y + 4}
                      textAnchor="middle"
                      className="fill-slate-100 text-[10.5px] font-medium"
                    >
                      {truncateLabel(node.name, 24)}
                    </text>
                  </g>
                );
              })}

              {/* Center Selected Node */}
              <g>
                <rect
                  x={306}
                  y={195}
                  width={148}
                  height={60}
                  rx={10}
                  fill="#151d2b"
                  stroke={egoData.centerSummary?.isCommander ? "#f59e0b" : "#38bdf8"}
                  strokeWidth={2.4}
                />
                <text
                  x={380}
                  y={218}
                  textAnchor="middle"
                  className="fill-white text-[11.5px] font-semibold"
                >
                  {truncateLabel(egoData.centerName, 20)}
                </text>
                <text
                  x={380}
                  y={235}
                  textAnchor="middle"
                  className="fill-slate-400 font-mono text-[9.5px]"
                >
                  {egoData.centerSummary?.isCommander ? "COMMANDER · " : ""}
                  {egoData.incomingCount} in / {egoData.outgoingCount} out
                </text>
                <text
                  x={380}
                  y={248}
                  textAnchor="middle"
                  className="fill-amber-300 font-mono text-[9px]"
                >
                  Click edge for evidence
                </text>
              </g>

              {/* Right Target Nodes */}
              {egoData.visibleTargets.map((node) => {
                const isCmd = node.summary?.isCommander;
                const isCombo = node.summary?.inConfirmedCombo;
                const isAnti = node.summary?.lensRole === "anti_synergy";
                return (
                  <g
                    key={`tgt-${node.name}`}
                    role="button"
                    tabIndex={0}
                    aria-label={`Focus on ${node.name}`}
                    onClick={() => onSelectCard(node.name)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        onSelectCard(node.name);
                      }
                    }}
                    onMouseEnter={() => setHoveredNode(node.name)}
                    onMouseLeave={() => setHoveredNode(null)}
                    className="cursor-pointer focus:outline-none"
                  >
                    <title>{node.name}</title>
                    <rect
                      x={node.x - 86}
                      y={node.y - 13}
                      width={172}
                      height={26}
                      rx={6}
                      fill="#0f1520"
                      stroke={
                        isCmd
                          ? "#f59e0b"
                          : isAnti
                            ? "#fb7185"
                            : isCombo
                              ? "#38bdf8"
                              : "#334155"
                      }
                      strokeWidth={isCmd || isCombo ? 1.7 : 1.1}
                    />
                    <text
                      x={node.x}
                      y={node.y + 4}
                      textAnchor="middle"
                      className="fill-slate-100 text-[10.5px] font-medium"
                    >
                      {truncateLabel(node.name, 24)}
                    </text>
                  </g>
                );
              })}
            </>
          ) : (
            overviewData && (
              <>
                <text
                  x="380"
                  y="20"
                  textAnchor="middle"
                  className="fill-slate-400 font-mono text-[10px]"
                >
                  Deck Synergy Network ({overviewData.visibleNodes.length} nodes ·{" "}
                  {overviewData.visibleEdges.length} visible links) — Click node to focus
                </text>

                {overviewData.visibleEdges.map((edge, idx) => {
                  const sPos = overviewData.nodePositions.get(norm(edge.source));
                  const tPos = overviewData.nodePositions.get(norm(edge.target));
                  if (!sPos || !tPos) return null;
                  const edgeKey = `ov-${edge.source}-${edge.target}-${edge.channel}-${idx}`;
                  const isSelected = sameLink(selectedLink, edge);
                  const matchesHover =
                    hoveredNode !== null &&
                    (norm(hoveredNode) === norm(edge.source) ||
                      norm(hoveredNode) === norm(edge.target));
                  const dimmed = hoveredNode !== null && !matchesHover && !isSelected;
                  const active = isSelected || matchesHover || hoveredLinkKey === edgeKey;

                  const dx = tPos.x - sPos.x;
                  const dy = tPos.y - sPos.y;
                  const dist = Math.hypot(dx, dy) || 1;
                  const pad = 16;
                  const x1 = sPos.x + (dx / dist) * pad;
                  const y1 = sPos.y + (dy / dist) * pad;
                  const x2 = tPos.x - (dx / dist) * pad;
                  const y2 = tPos.y - (dy / dist) * pad;

                  return (
                    <g
                      key={edgeKey}
                      className="cursor-pointer"
                      onClick={() => onSelectLink(edge)}
                      onMouseEnter={() => setHoveredLinkKey(edgeKey)}
                      onMouseLeave={() => setHoveredLinkKey(null)}
                    >
                      <title>{`${edge.source} -> ${edge.target} (${formatChannelLabel(edge.channel)})`}</title>
                      <line
                        x1={x1}
                        y1={y1}
                        x2={x2}
                        y2={y2}
                        stroke="transparent"
                        strokeWidth={9}
                      />
                      <line
                        x1={x1}
                        y1={y1}
                        x2={x2}
                        y2={y2}
                        stroke={active ? "#f59e0b" : "#38bdf8"}
                        strokeOpacity={dimmed ? 0.08 : active ? 0.92 : 0.28}
                        strokeWidth={active ? 2 : 1.1}
                        markerEnd={`url(#${markerPrefix}-arrow-${
                          active ? "active" : dimmed ? "dim" : "in"
                        })`}
                      />
                    </g>
                  );
                })}

                {overviewData.visibleNodes.map((node) => {
                  const isCmd = node.summary?.isCommander;
                  const isCombo = node.summary?.inConfirmedCombo;
                  const isAnti = node.summary?.lensRole === "anti_synergy";
                  const isHovered = hoveredNode !== null && norm(hoveredNode) === norm(node.name);
                  const r = isCmd ? 15 : 9;

                  return (
                    <g
                      key={`ov-node-${node.name}`}
                      role="button"
                      tabIndex={0}
                      aria-label={`Focus on ${node.name} (${node.summary?.totalPreviewLinks ?? 0} preview links)`}
                      onClick={() => onSelectCard(node.name)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          onSelectCard(node.name);
                        }
                      }}
                      onMouseEnter={() => setHoveredNode(node.name)}
                      onMouseLeave={() => setHoveredNode(null)}
                      className="cursor-pointer focus:outline-none"
                    >
                      <title>
                        {`${node.name} (${node.summary?.totalPreviewLinks ?? 0} preview links)`}
                      </title>
                      <circle
                        cx={node.x}
                        cy={node.y}
                        r={r}
                        fill={isCmd ? "#451a03" : "#0f172a"}
                        stroke={
                          isHovered
                            ? "#ffffff"
                            : isCmd
                              ? "#f59e0b"
                              : isAnti
                                ? "#fb7185"
                                : isCombo
                                  ? "#38bdf8"
                                  : "#64748b"
                        }
                        strokeWidth={isCmd || isHovered ? 2.2 : 1.4}
                      />
                      <text
                        x={node.x}
                        y={node.y + (node.y < 225 ? -r - 4 : r + 11)}
                        textAnchor="middle"
                        className={`text-[9.5px] ${
                          isCmd
                            ? "fill-amber-300 font-semibold"
                            : isHovered
                              ? "fill-white font-semibold"
                              : "fill-slate-300"
                        }`}
                      >
                        {truncateLabel(node.name, isCmd ? 22 : 17)}
                      </text>
                    </g>
                  );
                })}
              </>
            )
          )}
        </svg>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap items-center gap-4 text-[11px] text-slate-400">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full border border-amber-400 bg-amber-950" />
          Commander
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full border border-sky-400 bg-slate-900" />
          Confirmed Combo Piece
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full border border-rose-400 bg-slate-900" />
          Lens Anti-Synergy
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-0.5 w-4 bg-sky-400" />
          Provides → Uses
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-0.5 w-4 bg-emerald-400" />
          Outgoing Support (Ego-Graph)
        </span>
      </div>
    </div>
  );
}
