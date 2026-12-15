import type { CardScoreBreakdown, ResolvedDeckCard } from "../types/api";

export const MANA_COLOR_META: Record<
  string,
  { name: string; badgeClass: string; barColor: string }
> = {
  W: {
    name: "White",
    badgeClass: "border-amber-200/40 bg-amber-100/15 text-amber-100",
    barColor: "#fef3c7",
  },
  U: {
    name: "Blue",
    badgeClass: "border-sky-400/40 bg-sky-500/15 text-sky-300",
    barColor: "#38bdf8",
  },
  B: {
    name: "Black",
    badgeClass: "border-zinc-500/45 bg-zinc-800/80 text-zinc-200",
    barColor: "#a1a1aa",
  },
  R: {
    name: "Red",
    badgeClass: "border-rose-400/40 bg-rose-500/15 text-rose-300",
    barColor: "#fb7185",
  },
  G: {
    name: "Green",
    badgeClass: "border-emerald-400/40 bg-emerald-500/15 text-emerald-300",
    barColor: "#34d399",
  },
  C: {
    name: "Colorless",
    badgeClass: "border-slate-500/40 bg-slate-700/40 text-slate-300",
    barColor: "#94a3b8",
  },
};

export function hasDoubleFacedImages(card: ResolvedDeckCard): boolean {
  const hasBackTop = Boolean(card.image_uris.back?.normal || card.image_uris.back?.small);
  const hasTwoFaces =
    card.card_faces.length >= 2 &&
    Boolean(card.card_faces[1]?.image_uris?.normal || card.card_faces[1]?.image_uris?.small);
  return hasBackTop || hasTwoFaces;
}

export function getCardImageUrl(
  card: ResolvedDeckCard,
  faceIndex = 0,
  preferredSize: "normal" | "small" | "art_crop" = "normal",
): string | null {
  if (faceIndex === 1) {
    const back =
      card.image_uris.back?.[preferredSize] ??
      card.image_uris.back?.normal ??
      card.image_uris.back?.small ??
      card.card_faces[1]?.image_uris?.[preferredSize] ??
      card.card_faces[1]?.image_uris?.normal ??
      card.card_faces[1]?.image_uris?.small;
    if (back) return back;
  }

  const front =
    card.image_uris[preferredSize] ??
    card.image_uris.front?.[preferredSize] ??
    card.image_uris.normal ??
    card.image_uris.front?.normal ??
    card.card_faces[0]?.image_uris?.[preferredSize] ??
    card.card_faces[0]?.image_uris?.normal ??
    card.image_uris.small ??
    card.image_uris.front?.small;

  return front ?? null;
}

export function getBracketColors(bracket: number): {
  badge: string;
  ring: string;
  label: string;
} {
  switch (bracket) {
    case 1:
      return {
        badge: "border-slate-600/60 bg-slate-800/70 text-slate-200",
        ring: "text-slate-300",
        label: "Exhibition",
      };
    case 2:
      return {
        badge: "border-emerald-500/40 bg-emerald-500/12 text-emerald-300",
        ring: "text-emerald-400",
        label: "Battlecruiser",
      };
    case 3:
      return {
        badge: "border-sky-500/40 bg-sky-500/12 text-sky-300",
        ring: "text-sky-400",
        label: "Clash",
      };
    case 4:
      return {
        badge: "border-amber-500/45 bg-amber-500/15 text-amber-300",
        ring: "text-amber-400",
        label: "High-Power",
      };
    default:
      return {
        badge: "border-rose-500/45 bg-rose-500/15 text-rose-300",
        ring: "text-rose-400",
        label: "Unlimited (cEDH)",
      };
  }
}

export type DeckRoleGroupKey =
  | "Commander"
  | "Ramp & Fast Mana"
  | "Card Draw & Tutors"
  | "Interaction & Protection"
  | "Synergy & Payoffs"
  | "Combos"
  | "Spells & Utilities"
  | "Lands";

export function classifyDecklistGroup(
  card: ResolvedDeckCard,
  breakdown?: CardScoreBreakdown,
  isComboPiece = false,
): DeckRoleGroupKey {
  if (card.section === "commander") return "Commander";
  if (isComboPiece) return "Combos";
  const roles = new Set(breakdown?.roles ?? []);
  const typeLower = card.type_line.toLowerCase();
  const isLand = roles.has("land") || (typeLower.includes("land") && !typeLower.includes("//"));
  if (isLand && !card.card_faces[0]?.type_line?.toLowerCase().includes("instant") && !card.card_faces[0]?.type_line?.toLowerCase().includes("sorcery") && !card.card_faces[0]?.type_line?.toLowerCase().includes("creature")) {
    return "Lands";
  }
  if (roles.has("fast_mana") || roles.has("ramp")) return "Ramp & Fast Mana";
  if (roles.has("interaction") || roles.has("counterspell") || roles.has("removal") || roles.has("sweeper") || roles.has("protection")) {
    return "Interaction & Protection";
  }
  if (roles.has("draw") || roles.has("tutor") || roles.has("self_mill")) {
    return "Card Draw & Tutors";
  }
  if (
    breakdown &&
    (breakdown.lens_role === "enabler" ||
      breakdown.lens_role === "payoff" ||
      breakdown.lens_role === "multiplier" ||
      breakdown.lens_role === "anti_synergy")
  ) {
    return "Synergy & Payoffs";
  }
  if (roles.has("land")) return "Lands";
  return "Spells & Utilities";
}
