// Gift ranking layer — standalone bottle gifts only; pairing keeps qualityScore.

import type { Drink } from "../types";
import { drinkBrand } from "../data";
import { drinkPackagingRank } from "./drinkName";
import { drinkMidPrice } from "./shoppingPicks";
import type { GiftDrinkPick, GiftIntensity, GiftRecipient } from "./giftFinder";
import { bottleLabel } from "./drinkName";

export const COGNAC_STYLE_PREFIX = "cognac-";

export function isCognacStyle(style: string): boolean {
  return style.startsWith(COGNAC_STYLE_PREFIX);
}

export function giftEffectiveBody(d: Drink): number {
  if (d.category !== "brandy" || !isCognacStyle(d.style)) return d.body;
  switch (d.style) {
    case "cognac-vs":
      return 2;
    case "cognac-vsop":
      return 3;
    case "cognac-xo":
      return 4;
    default:
      return d.body;
  }
}

export function drinkMatchesGiftIntensity(d: Drink, intensity: GiftIntensity): boolean {
  const body = giftEffectiveBody(d);
  const cognac = isCognacStyle(d.style);
  switch (intensity) {
    case "mild":
      return body <= (cognac ? 3 : 2);
    case "medium":
      return cognac ? body >= 2 && body <= 4 : body === 3;
    case "bold":
      return body >= 4;
    case "unknown":
      return body >= 2 && body <= 4;
    default: {
      const _exhaustive: never = intensity;
      return _exhaustive;
    }
  }
}

/** Ključ za razdvajanje duplikata (marka + jezgra imena bez poklon repa). */
export function drinkGiftCanonicalKey(d: Drink): string {
  const brand = drinkBrand(d.id) ?? "";
  const core = bottleLabel(d.name.replace(/u poklon kutij.*$/i, "").trim(), brand);
  const tier =
    d.style === "cognac-xo"
      ? "xo"
      : d.style === "cognac-vsop" || /vsop|1738/i.test(d.name)
        ? "vsop"
        : d.style === "cognac-vs" || /\bvs\b/i.test(d.name)
          ? "vs"
          : d.style;
  return `${d.category}:${brand.toLowerCase()}:${core.toLowerCase().replace(/\s+/g, " ")}:${tier}`;
}

export interface GiftScoreContext {
  recipient: GiftRecipient;
  intensity: GiftIntensity;
  pick: GiftDrinkPick;
}

function ratingConfidence(d: Drink): number {
  const src = (d.additiveSource ?? "").toLowerCase();
  if (d.profileEstimated) return 0.35;
  if (/lab|systembolaget|hidrometar|excel master/i.test(src)) return 1;
  if (/heuristika|drinx ingest|katalog/i.test(src)) return 0.55;
  return 0.75;
}

function isPolarizingRum(d: Drink): boolean {
  if (d.category !== "rum") return false;
  const n = d.name.toLowerCase();
  if (d.style === "jamaica" || d.style === "agricole" || d.style === "navy") return true;
  if (/smith\s*&\s*cross|rum fire|overproof|151\b|funky|white overproof/i.test(n)) return true;
  if ((d.abv ?? 0) >= 57) return true;
  if (d.flavorTags.includes("ester-funk")) return true;
  return false;
}

function wantsCrowdPleaser(ctx: GiftScoreContext): boolean {
  if (ctx.recipient === "beginner" || ctx.recipient === "unknown") return true;
  if (ctx.intensity === "mild" || ctx.intensity === "medium") return true;
  return false;
}

function prestigeNudge(d: Drink): number {
  let n = 0;
  if (d.hasGiftBox || drinkPackagingRank(d) > 0) n += 0.15;
  if (isCognacStyle(d.style)) {
    if (d.style === "cognac-xo") n += 0.45;
    else if (d.style === "cognac-vsop") n += 0.25;
    else n += 0.1;
  }
  const brand = (drinkBrand(d.id) ?? "").toLowerCase();
  if (
    /hennessy|remy|martell|courvoisier|zacapa|diplomatico|plantation|mount gay|bacardi|havana club/i.test(
      brand,
    )
  ) {
    n += 0.2;
  }
  if (d.style === "solera" && d.category === "rum") n += 0.15;
  return n;
}

export function giftScore(d: Drink, ctx: GiftScoreContext): number {
  const q = d.qualityScore ?? 0;
  const conf = ratingConfidence(d);
  let score = 4 + (q - 4) * conf;

  score += prestigeNudge(d);

  if (wantsCrowdPleaser(ctx) && isPolarizingRum(d)) score -= 2.2;
  if (ctx.intensity === "bold" && isPolarizingRum(d)) score += 0.4;

  if (isCognacStyle(d.style) && ctx.recipient !== "regular") score += 0.25;

  // Referentna boca prije poklon SKU-a kad su inače izjednačene.
  score -= drinkPackagingRank(d) * 0.35;
  if (d.meta) score -= 1.5;

  return score;
}

/** Omjer unutar pojasa — blaga kazna za cijenu po očekivanom stropu stila, ne linearno jeftino. */
export function giftValueScore(d: Drink, ctx: GiftScoreContext): number {
  const base = giftScore(d, ctx);
  const mid = drinkMidPrice(d);
  if (mid == null) return base - 5;
  const tierMid =
    d.category === "brandy" && isCognacStyle(d.style)
      ? d.style === "cognac-xo"
        ? 90
        : d.style === "cognac-vsop"
          ? 55
          : 35
      : d.category === "rum"
        ? 42
        : 40;
  const ratio = mid / tierMid;
  const valueBonus = ratio <= 0.85 ? 0.6 : ratio <= 1.05 ? 0.2 : -Math.min(1.2, (ratio - 1) * 0.8);
  return base + valueBonus;
}

export function sortDrinksForGift(pool: Drink[], pick: GiftDrinkPick, ctx: GiftScoreContext): Drink[] {
  const cmp = (a: Drink, b: Drink): number => {
    if (pick === "value" || pick === "gap") {
      return giftValueScore(b, ctx) - giftValueScore(a, ctx) || giftScore(b, ctx) - giftScore(a, ctx);
    }
    return (
      giftScore(b, ctx) - giftScore(a, ctx) ||
      (drinkMidPrice(a) ?? 9999) - (drinkMidPrice(b) ?? 9999)
    );
  };
  return [...pool].sort(cmp);
}