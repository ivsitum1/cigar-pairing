// Price/volume sanity for standalone bottle gifts (and shopping value picks).
// Pairing engine keeps raw catalog prices — this gate is gift/shopping only.

import type { Drink } from "../types";
import { drinkMidPrice } from "./shoppingPicks";

const MIN_FULL_BOTTLE_L = 0.35;

const MINIATURE =
  /(?:\b0\s*[,.]\s*0[1-5]\s*l\b|\b50\s*ml\b|\b5\s*cl\b|\b0[,.]05\b|\d\s*x\s*0[.,]0[1-5]\b|miniature|minijatura|tasting set|uzorak)/i;

const COGNAC_STYLES = new Set(["cognac-vs", "cognac-vsop", "cognac-xo"]);

function parseLiterToken(raw: string): number {
  const normalized = raw.replace(",", ".");
  if (/^0\d+$/.test(normalized) && !normalized.includes(".")) {
    return Number(`0.${normalized.slice(1)}`);
  }
  return Number(normalized);
}

/** Litri iz imena ili priceUrl (0,7 l / 70cl / slug 070l). */
export function extractVolumeLiters(d: Drink): number | null {
  const hay = `${d.name} ${d.priceUrl ?? ""}`;
  const multi = hay.match(/\b(\d+)\s*x\s*(\d+[.,]?\d*)\s*l\b/i);
  if (multi) return Number(multi[1]) * parseLiterToken(multi[2]);
  const m = hay.match(/\b(\d+[.,]?\d*)\s*l\b/i);
  if (m) return parseLiterToken(m[1]);
  const cl = hay.match(/\b(\d{2,3})\s*cl\b/i);
  if (cl) return Number(cl[1]) / 100;
  return null;
}

export function isMiniatureOrSampler(d: Drink): boolean {
  if (MINIATURE.test(d.name) || (d.priceUrl && MINIATURE.test(d.priceUrl))) return true;
  const vol = extractVolumeLiters(d);
  return vol != null && vol < MIN_FULL_BOTTLE_L;
}

function tierFloorEUR(d: Drink): number | null {
  const n = d.name.toLowerCase();
  if (d.category === "brandy" && COGNAC_STYLES.has(d.style)) {
    if (d.style === "cognac-xo" || /\bxo\b|x\.o\.|paradis|hors d|louis xiii/i.test(n)) return 45;
    if (d.style === "cognac-vsop" || /vsop|v\.s\.o\.p|1738/i.test(n)) return 22;
    if (d.style === "cognac-vs" || /\bvs\b|v\.s\.|very special/i.test(n)) return 18;
    return 20;
  }
  if (d.category === "rum") {
    if (/\b\d{2}\s*(?:yo|years?)\b/i.test(n) || /30\s+aniversario|extra añejo/i.test(n)) return 35;
    if (/\b\d{2}\s*(?:yo|years?)\b/i.test(n)) return 22;
    if (d.style === "jamaica" || d.style === "agricole" || d.style === "navy") return 18;
    return 12;
  }
  return null;
}

/** Očito kriva cijena za punu bocu (scrape gubitak decimala, krivi SKU). */
export function isImplausibleGiftPrice(d: Drink): boolean {
  if (d.priceUnreliable) return true;
  const mid = drinkMidPrice(d);
  if (mid == null) return true;
  if (mid < 3) return true;

  const vol = extractVolumeLiters(d) ?? 0.7;
  if (vol >= MIN_FULL_BOTTLE_L && mid / vol < 4) return true;

  const floor = tierFloorEUR(d);
  if (floor != null && mid < floor * 0.45) return true;

  const q = d.qualityScore ?? 0;
  if (q >= 8 && mid < 12) return true;
  if (q >= 7.5 && mid < 8 && d.category === "brandy") return true;

  return false;
}

export function drinkGiftPriceOk(d: Drink): boolean {
  if (d.priceEUR == null) return false;
  if (isMiniatureOrSampler(d)) return false;
  return !isImplausibleGiftPrice(d);
}