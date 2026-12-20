// Prikazno ime pića po jeziku. Većina imena su vlastiti nazivi (GlenDronach,
// Don Julio…) i jednaka su u oba jezika; opisna imena kave ("Turska kava",
// "ledena", "tamna mješavina") nose `nameLoc` s prijevodom.
// Scrape-repovi (% Vol, volumen, poklon kutija) čiste se u drinkDisplayNames.json
// — sirovi `name` ostaje za buy-link i pretragu.

import drinkDisplayNamesJson from "../data/drinkDisplayNames.json";
import type { Drink, LocalizedText } from "../types";

const DISPLAY_NAMES: Record<string, string> =
  (drinkDisplayNamesJson as { names?: Record<string, string> }).names ?? {};

/** LocalizedText prikaznog imena — nameLoc > display map > sirovo name. */
export function drinkNameLoc(d: Drink): LocalizedText {
  if (d.nameLoc) return d.nameLoc;
  const cleaned = DISPLAY_NAMES[d.id];
  if (cleaned) return { hr: cleaned, en: cleaned };
  return { hr: d.name, en: d.name };
}

function stripBrandPrefix(name: string, brand: string): string | null {
  if (!brand.trim()) return null;
  const escaped = brand.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/\s+/g, "\\s+");
  const m = name.match(new RegExp(`^${escaped}\\s*`, "i"));
  if (!m) return null;
  return name.slice(m[0].length).trim();
}

function brandPrefixVariants(brand: string): string[] {
  const out = new Set<string>([brand]);
  if (/^the\s+/i.test(brand)) {
    out.add(brand.replace(/^the\s+/i, ""));
  } else {
    out.add(`The ${brand}`);
  }
  return [...out];
}

/**
 * Naziv boce bez imena marke — u tablici marke prefiks je šum na svakom retku
 * („GlenDronach 12" → „12"). Skida The &lt;Brand&gt; i &lt;Brand&gt; bez obzira
 * na pisanje marke u katalogu.
 */
export function bottleLabel(name: string, brand: string): string {
  for (const prefix of brandPrefixVariants(brand)) {
    const rest = stripBrandPrefix(name, prefix);
    if (rest === null) continue;
    if (name.localeCompare(prefix, undefined, { sensitivity: "accent" }) === 0) {
      return name;
    }
    if (!rest) continue;
    let out = rest;
    if (!/^the\s+/i.test(brand) && /^the\s+/i.test(out)) {
      const withoutThe = out.replace(/^the\s+/i, "").trim();
      if (withoutThe) out = withoutThe;
    }
    return out;
  }
  return name;
}

/** Sve varijante imena (za pretragu neosjetljivu na jezik). */
export function drinkNameHaystack(d: Drink): string {
  const loc = drinkNameLoc(d);
  const parts = [d.name, loc.hr, loc.en];
  const mapped = DISPLAY_NAMES[d.id];
  if (mapped) parts.push(mapped);
  return [...new Set(parts)].join(" ");
}

// Katalozi trgovina nose istu bocu i kao poklon-pakiranje ("… u poklon kutiji",
// "3x0,05l", "with Shaker"). Kao ARTIKL su ravnopravni, ali kao PREPORUKA su
// šum — "Monkey 47 Kiosk Set 41% Vol. 3x0,05l u poklon kutiji" je bilo prvo
// predloženo pice uz gotovo svaku cigaru samo zato što je abecedno ispalo prvo
// među izjednačenima.
const PACKAGING =
  /u poklon kutij|gift ?box|in giftbox|kiosk set|ritual set|\bwith (?:shaker|glass)\b|sa[  ][cčć]a[sš]om|\d\s*x\s*0[.,]\d/i;

/** 0 = obična boca, 1 = poklon/višebočno pakiranje. Samo za razrješenje neriješenog. */
export function drinkPackagingRank(d: Drink): number {
  return PACKAGING.test(d.name) ? 1 : 0;
}