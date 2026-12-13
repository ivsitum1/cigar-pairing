import type { Drink } from "../types";
import { drinkBrand } from "../data";
import { qualityConfidenceRank } from "./drinkCatalogQuality";

const GIFT_STRIP =
  /u poklon kutij|gift\s*box|festive experience|ice ritual|posudi za led|in giftbox|poklon kutiji/gi;

const norm = (s: string) =>
  s.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

/** Pregled serije ili poklon-meta — ne poredamo u Katalogu kao zasebnu bocu. */
export function isCatalogSeriesOverview(d: Drink): boolean {
  if (d.seriesOverview) return true;
  if (d.lineup && /exceptional cask selection|\(ecs\)/i.test(d.name)) return true;
  return false;
}

export function catalogCanonicalKey(d: Drink): string {
  const brand = norm(drinkBrand(d.id) ?? "");
  let name = norm(d.name);
  name = name.replace(GIFT_STRIP, "");
  name = name.replace(/\b\d+\s*%\s*vol\b/g, "");
  name = name.replace(/\b0[,.]\d+\s*l\b/g, "");
  name = name.replace(/\b\d{2,3}\s*cl\b/g, "");
  name = name.replace(/\bv\.?\s*s\.?\s*o\.?\s*p\.?\b/g, "vsop");
  name = name.replace(/\bv\.?\s*s\.?\b(?!\s*o)/g, "vs");
  name = name.replace(/[^a-z0-9]+/g, " ").trim();
  return `${d.category}|${brand}|${name}`;
}

function catalogRichness(d: Drink): number {
  let score = 0;
  if (!d.hasGiftBox) score += 20;
  if (!d.priceUnreliable) score += 10;
  if (d.priceUrl) score += 5;
  if (d.notes?.hr) score += 2;
  if (!d.profileEstimated) score += 3;
  score += qualityConfidenceRank(d);
  if (d.qualityScore != null) score += d.qualityScore / 20;
  return score;
}

/** Zadrži najinformativniji zapis po kanonskom ključu. */
export function dedupeCatalogDrinks(drinks: Drink[]): Drink[] {
  const visible = drinks.filter((d) => !d.meta && !isCatalogSeriesOverview(d));
  const best = new Map<string, Drink>();
  for (const d of visible) {
    const key = catalogCanonicalKey(d);
    const prev = best.get(key);
    if (!prev || catalogRichness(d) > catalogRichness(prev)) {
      best.set(key, d);
    }
  }
  return [...best.values()];
}