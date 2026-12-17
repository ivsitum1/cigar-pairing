import type { Drink } from "../types";

const HEURISTIC_SOURCE = /drinx ingest heuristika|heuristika — nije lab|procjena \(nije lab/i;

const TRUSTED_COMMUNITY_VOTES = 25;

/** RumRatings (or blended community tier) with enough votes — not a bare price heuristic. */
export function hasTrustedExternalRating(d: Drink): boolean {
  if (d.qualitySource === "community" || d.qualitySource === "blended") {
    return true;
  }
  const votes = d.reviewCount ?? 0;
  if (d.externalRating != null && votes >= TRUSTED_COMMUNITY_VOTES) {
    return true;
  }
  return false;
}

export function isHeuristicQualitySource(d: Drink): boolean {
  if (d.qualitySource && d.qualitySource !== "heuristic") {
    return false;
  }
  if (hasTrustedExternalRating(d)) {
    return false;
  }
  const src = (d.additiveSource ?? "").trim();
  // Whisky Drinx ingest carries editorial scores — cap only profileEstimated rows.
  if (d.category === "whisky") {
    if (d.profileEstimated && !/excel master/i.test(src)) {
      return true;
    }
    return d.qualitySource === "heuristic";
  }
  if (HEURISTIC_SOURCE.test(src)) return true;
  if (d.profileEstimated && !/excel master|systembolaget|fat rum pirate|alko lab/i.test(src)) {
    return true;
  }
  return d.qualitySource === "heuristic";
}

export function qualityConfidenceRank(d: Drink): number {
  switch (d.qualitySource) {
    case "community":
      return 50;
    case "blended":
      return 45;
    case "youtube-curated":
      return 42;
    case "curated":
      return 35;
    case "heuristic":
      return 10;
    default:
      return isHeuristicQualitySource(d) ? 10 : 30;
  }
}

/** Bod za poredak „Kvaliteta ↓” u Katalogu. */
export function catalogSortScore(d: Drink): number {
  const raw = d.catalogQualityScore ?? d.qualityScore ?? 0;
  if (isHeuristicQualitySource(d)) {
    // Heuristika ne smije nadmašiti provjerene/curated ocjene samo cijenom.
    const cap = 7.8;
    return Math.min(raw, cap);
  }
  return raw;
}

export function compareCatalogQuality(a: Drink, b: Drink): number {
  const sa = catalogSortScore(a);
  const sb = catalogSortScore(b);
  if (sb !== sa) return sb - sa;

  const ca = qualityConfidenceRank(a);
  const cb = qualityConfidenceRank(b);
  if (cb !== ca) return cb - ca;

  const ra = a.reviewCount ?? 0;
  const rb = b.reviewCount ?? 0;
  if (rb !== ra) return rb - ra;

  return a.name.localeCompare(b.name, undefined, { sensitivity: "base" });
}

export interface CatalogRankInfo {
  rank: number;
  tied: boolean;
}

/** Standardno natjecateljsko rangiranje (#1, #1, #4) — veze po prikazanom catalog bodu. */
export function catalogCompetitionRanks(drinks: Drink[]): Map<string, CatalogRankInfo> {
  const sorted = [...drinks].sort(compareCatalogQuality);
  const out = new Map<string, CatalogRankInfo>();
  let i = 0;
  while (i < sorted.length) {
    const band = catalogSortScore(sorted[i]);
    let j = i + 1;
    while (j < sorted.length && catalogSortScore(sorted[j]) === band) j++;
    const rank = i + 1;
    const tied = j - i > 1;
    for (let k = i; k < j; k++) {
      out.set(sorted[k].id, { rank, tied });
    }
    i = j;
  }
  return out;
}

/** Bod prikazan u Katalogu (kalibrirani poredak). */
export function catalogDisplayQualityValue(d: Drink): number | null {
  if (d.qualityScore == null && d.catalogQualityScore == null) return null;
  return catalogSortScore(d);
}

export function formatCatalogQualityScore(
  d: Drink,
  opts?: { catalog?: boolean },
): string | null {
  const n = opts?.catalog ? catalogDisplayQualityValue(d) : d.qualityScore;
  if (n == null) return null;
  const approx = isHeuristicQualitySource(d);
  return approx ? `≈${n}` : `${n}`;
}