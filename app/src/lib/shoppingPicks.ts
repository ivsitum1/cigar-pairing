// Preporuke za kupovinu — racunaju se iz indeksa, ne iz staticnog Excela.
// Segmenti (bucketi stilova) po kategoriji + tri vrste preporuka po kategoriji
// + "buffet petorka": 5 boca koje pokrivaju cijeli spektar kategorije
// + rupe u kolekciji: segmenti u kojima korisnik jos nema nijednu bocu.

import type { Drink, DrinkCategory, LocalizedText } from "../types";
import { drinkGiftPriceOk } from "./drinkGiftSanity";

export interface StyleBucket {
  id: string;
  label: LocalizedText;
  styles: string[];
}

export const BUCKETS: Partial<Record<DrinkCategory, StyleBucket[]>> = {
  rum: [
    { id: "clean", label: { hr: "Čisti klasik", en: "Clean classic" }, styles: ["barbados", "blend", "trinidad", "puerto-rico", "dominican", "st-lucia", "cuba", "nicaragua-dry", "colombia", "mixing"] },
    { id: "jamaica", label: { hr: "Jamajka / esteri", en: "Jamaica / esters" }, styles: ["jamaica"] },
    { id: "agricole", label: { hr: "Agricole / Cachaça", en: "Agricole / Cachaça" }, styles: ["agricole", "cachaca"] },
    { id: "rich", label: { hr: "Bogati / tamni", en: "Rich / dark" }, styles: ["demerara", "solera", "venezuela", "panama", "navy", "other"] },
    { id: "dessert", label: { hr: "Desertni / spiced", en: "Dessert / spiced" }, styles: ["spiced", "liqueur"] },
  ],
  whisky: [
    { id: "scotch", label: { hr: "Scotch (sherry / voćni)", en: "Scotch (sherry / fruity)" }, styles: ["speyside-sherry", "speyside-fruity", "highland", "lowland", "blended-scotch"] },
    { id: "peat", label: { hr: "Treset / otoci", en: "Peat / islands" }, styles: ["islay-peated", "island", "campbeltown"] },
    { id: "america", label: { hr: "Bourbon / rye", en: "Bourbon / rye" }, styles: ["bourbon", "tennessee", "rye"] },
    { id: "irish", label: { hr: "Irska", en: "Ireland" }, styles: ["irish-pot-still", "irish-blend", "irish-single-malt"] },
    { id: "world", label: { hr: "Japan / svijet", en: "Japan / world" }, styles: ["japanese", "world", "canadian", "liqueur"] },
  ],
  brandy: [
    { id: "cognac", label: { hr: "Cognac", en: "Cognac" }, styles: ["cognac-vs", "cognac-vsop", "cognac-xo"] },
    { id: "armagnac", label: { hr: "Armagnac / Calvados", en: "Armagnac / Calvados" }, styles: ["armagnac", "calvados"] },
    { id: "spain", label: { hr: "Španjolska", en: "Spain" }, styles: ["brandy-de-jerez", "brandy-spanish"] },
    { id: "mediteran", label: { hr: "Grappa / mediteran", en: "Grappa / Mediterranean" }, styles: ["grappa", "brandy-italian", "brandy-greek", "vinjak", "brandy-armenian", "brandy-german", "brandy-other", "brandy-irish"] },
    { id: "liqueur", label: { hr: "Liker", en: "Liqueur" }, styles: ["liqueur"] },
  ],
  wine: [
    { id: "port", label: { hr: "Porto / fortificirano", en: "Port / fortified" }, styles: ["port-ruby", "port-tawny", "madeira", "prosek"] },
    { id: "sherry", label: { hr: "Sherry", en: "Sherry" }, styles: ["sherry-dry", "sherry-sweet"] },
    { id: "red", label: { hr: "Crno", en: "Red" }, styles: ["red-full", "red-medium"] },
    { id: "white", label: { hr: "Bijelo / pjenušavo", en: "White / sparkling" }, styles: ["white-fresh", "white-rich", "sparkling"] },
    { id: "dessert", label: { hr: "Desertno", en: "Dessert" }, styles: ["dessert-wine"] },
  ],
  coffee: [
    { id: "espresso", label: { hr: "Espresso", en: "Espresso" }, styles: ["espresso", "espresso-dark", "espresso-medium", "ristretto", "lungo", "americano"] },
    { id: "filter", label: { hr: "Filter", en: "Filter" }, styles: ["filter", "filter-light", "filter-medium", "filter-dark", "french-press"] },
    // instant stoji uz kuhanje bez aparata; kvalitetom nikad ne pobjeđuje
    // tursku ni moku, pa preporuku ne kvari — ali nijedan stil ne ispada
    { id: "classic", label: { hr: "Klasika / turska", en: "Classic / Turkish" }, styles: ["turkish", "moka", "instant"] },
    { id: "milk", label: { hr: "S mlijekom / hladno", en: "With milk / cold" }, styles: ["milk", "cold-brew", "cold"] },
    { id: "spiked", label: { hr: "S alkoholom", en: "Spiked" }, styles: ["spiked"] },
  ],
  tequila: [
    { id: "blanco", label: { hr: "Blanco", en: "Blanco" }, styles: ["blanco"] },
    { id: "reposado", label: { hr: "Reposado", en: "Reposado" }, styles: ["reposado"] },
    { id: "anejo", label: { hr: "Añejo", en: "Añejo" }, styles: ["anejo"] },
    { id: "extra", label: { hr: "Extra añejo / mezcal", en: "Extra añejo / mezcal" }, styles: ["extra-anejo", "mezcal"] },
    { id: "entry", label: { hr: "Pristupačno", en: "Approachable" }, styles: ["blanco", "reposado"] },
  ],
  gin: [
    { id: "london", label: { hr: "London Dry", en: "London Dry" }, styles: ["london-dry"] },
    { id: "premium", label: { hr: "Premium dry", en: "Premium dry" }, styles: ["premium-dry"] },
    { id: "plymouth", label: { hr: "Plymouth / meki stil", en: "Plymouth / soft style" }, styles: ["plymouth", "navy-strength", "old-tom", "genever"] },
    { id: "contemporary", label: { hr: "Contemporary", en: "Contemporary" }, styles: ["contemporary"] },
    { id: "croatian", label: { hr: "HR craft", en: "Croatian craft" }, styles: ["croatian"] },
  ],
  digestif: [
    {
      id: "central-bitter",
      label: { hr: "Središnja Europa", en: "Central Europe" },
      styles: ["herbal-bitter-central"],
    },
    {
      id: "italian-bitter",
      label: { hr: "Talijanski gorki", en: "Italian bitter" },
      styles: ["herbal-bitter-italian", "fernet"],
    },
    {
      id: "monastic",
      label: { hr: "Monastički", en: "Monastic" },
      styles: ["herbal-monastic"],
    },
    {
      id: "yellow-herbal",
      label: { hr: "Žuti biljni", en: "Yellow herbal" },
      styles: ["herbal-saffron-yellow"],
    },
    {
      id: "local-unique",
      label: { hr: "Lokalno / jedinstveno", en: "Local / unique" },
      styles: ["pelinkovac", "specialty-botanical"],
    },
  ],
};

// za rangiranje koristimo SREDINU raspona — kombinirani zapisi (min jeftine
// boce + ocjena skupe) inace nepravedno pobjedjuju sve ostale
export function drinkMidPrice(d: Drink): number | null {
  if (!d.priceEUR) return null;
  return (d.priceEUR.min + d.priceEUR.max) / 2;
}

export function drinkByQuality(a: Drink, b: Drink): number {
  return (
    (b.qualityScore ?? 0) - (a.qualityScore ?? 0) ||
    (drinkMidPrice(a) ?? 9999) - (drinkMidPrice(b) ?? 9999)
  );
}

/** Vrijednost = kvaliteta uz blagu kaznu za cijenu (25 EUR ~ 0.5 boda). */
export function drinkValueScore(d: Drink): number {
  return (d.qualityScore ?? 0) - (drinkMidPrice(d) ?? 100) * 0.02;
}

const price = drinkMidPrice;
const byQuality = drinkByQuality;
const valueScore = drinkValueScore;

// bife petorka: najbolja ocjena uz razuman strop cijene po boci
const BUFFET_PRICE_CAP = 120;

/** "Najbolji, ali isplativ": najvisa ocjena medu bocama do stropa cijene;
 *  kod izjednacenja pobjedjuje jeftinija. Ako nijedna nije unutar stropa,
 *  pada na omjer kvalitete i cijene. */
const bestWorthPick = (candidates: Drink[]): Drink | undefined => {
  const capped = candidates.filter(
    (d) => price(d) != null && (price(d) as number) <= BUFFET_PRICE_CAP,
  );
  if (capped.length > 0) return [...capped].sort(byQuality)[0];
  return [...candidates].sort((a, b) => valueScore(b) - valueScore(a))[0];
};

export interface SegmentPicks {
  top: Drink | null;
  value: Drink | null;
  budget: Drink | null;
}

/** Tri preporuke za kategoriju: vrh ponude, najbolji omjer, pristupacno (<=30 EUR). */
const SPIRIT_PRICE_GATE: DrinkCategory[] = ["rum", "brandy", "whisky", "gin", "tequila", "digestif"];

function shoppingPoolBase(drinks: Drink[], isOwned: (id: string) => boolean): Drink[] {
  return drinks.filter((d) => d.pairable && !d.meta && !isOwned(d.id));
}

function shoppingPool(drinks: Drink[], isOwned: (id: string) => boolean): Drink[] {
  return shoppingPoolBase(drinks, isOwned).filter((d) => {
    if (SPIRIT_PRICE_GATE.includes(d.category) && !drinkGiftPriceOk(d)) return false;
    return true;
  });
}

export function segmentPicks(drinks: Drink[], isOwned: (id: string) => boolean): SegmentPicks {
  const base = shoppingPoolBase(drinks, isOwned);
  const top = [...base].sort(byQuality)[0] ?? null;
  const pool = shoppingPool(drinks, isOwned);
  const priced = pool.filter((d) => price(d) != null);
  const value =
    [...priced].sort((a, b) => valueScore(b) - valueScore(a)).find((d) => d.id !== top?.id) ?? null;
  const budget =
    [...priced]
      // i gornja granica raspona mora biti unutar 30 EUR — etiketa "do 30" ne smije lagati
      .filter((d) => (d.priceEUR as { max: number }).max <= 30)
      .sort(byQuality)
      .find((d) => d.id !== top?.id && d.id !== value?.id) ?? null;
  return { top, value, budget };
}

/** Bife petorka: iz svakog segmenta po jedna boca — najbolja ocjena uz
 *  razuman strop cijene. Namjerno NE gleda listu zelja (neovisne liste);
 *  preskace samo boce oznacene kao "Imam". */
export function buffetFive(
  category: DrinkCategory,
  drinks: Drink[],
  isOwned: (id: string) => boolean,
): { bucket: StyleBucket; drink: Drink }[] {
  const buckets = BUCKETS[category] ?? [];
  const used = new Set<string>();
  const out: { bucket: StyleBucket; drink: Drink }[] = [];
  for (const bucket of buckets) {
    const pick = bestWorthPick(
      shoppingPool(drinks, isOwned).filter(
        (d) => bucket.styles.includes(d.style) && !used.has(d.id),
      ),
    );
    if (pick) {
      used.add(pick.id);
      out.push({ bucket, drink: pick });
    }
  }
  return out;
}

export const buffetTotal = (picks: { drink: Drink }[]): number =>
  picks.reduce((s, p) => s + (price(p.drink) ?? 0), 0);

/**
 * Rupe u kolekciji: segmenti kategorije u kojima korisnik NEMA nijednu bocu,
 * s po jednom preporukom (najbolji omjer) za popuniti rupu. Zivi "moj plan".
 */
export function collectionGaps(
  category: DrinkCategory,
  drinks: Drink[],
  isOwned: (id: string) => boolean,
): { bucket: StyleBucket; suggestion: Drink | null }[] {
  const buckets = BUCKETS[category] ?? [];
  return buckets
    .filter((b) => !drinks.some((d) => b.styles.includes(d.style) && isOwned(d.id)))
    .map((bucket) => ({
      bucket,
      suggestion:
        shoppingPool(drinks, isOwned)
          .filter((d) => bucket.styles.includes(d.style))
          .sort((a, b) => valueScore(b) - valueScore(a))[0] ?? null,
    }));
}

/** Tekst liste zelja za kopiranje/share — ponijeti u ducan. */
// ☆ lista zelja grupirana po trgovini — jedan odlazak u ducan = jedna grupa.
// Sitni dobavljaci ("Vrutak", "Lidl", "svugdje"...) padaju pod "ostalo".
export interface ShopGroup {
  shop: string;
  count: number;
  total: number; // zbroj poznatih cijena (min za pica)
}

/** Normalizirani ključ trgovine za listu želja (isti kao u groupWishlistByShop). */
export function wishlistShopKey(
  raw: string | null | undefined,
  otherLabel: string,
): string {
  const t = (raw ?? "").trim();
  // "allez.hr (rijetko)" -> "allez.hr"
  return t ? t.replace(/\s*\(.*\)$/, "") : otherLabel;
}

export function groupWishlistByShop(
  items: { shop?: string | null; price: number | null }[],
  otherLabel: string,
): ShopGroup[] {
  const groups = new Map<string, ShopGroup>();
  for (const it of items) {
    const shop = wishlistShopKey(it.shop, otherLabel);
    const g = groups.get(shop) ?? { shop, count: 0, total: 0 };
    g.count += 1;
    g.total += it.price ?? 0;
    groups.set(shop, g);
  }
  return [...groups.values()].sort((a, b) => b.total - a.total || b.count - a.count);
}

/** Lista zelja: pića po kategoriji, prazne kategorije se ispuštaju. */
export function groupWishlistDrinksByCategory(
  drinks: Drink[],
  categories: DrinkCategory[],
): { category: DrinkCategory; drinks: Drink[] }[] {
  return categories
    .map((category) => ({
      category,
      drinks: drinks.filter((d) => d.category === category),
    }))
    .filter((g) => g.drinks.length > 0);
}

export type WishlistShareItem = {
  name: string;
  price: number | null;
  shop?: string;
};

export type WishlistShareSection = {
  title: string;
  items: WishlistShareItem[];
};

export function wishlistText(
  items: WishlistShareItem[],
  totalLabel = "Ukupno",
): string {
  return wishlistTextSections([{ title: "", items }], totalLabel);
}

/** Share tekst s odvojenim sekcijama (cigare / vrste pića). */
export function wishlistTextSections(
  sections: WishlistShareSection[],
  totalLabel = "Ukupno",
): string {
  const lines: string[] = [];
  let total = 0;
  for (const section of sections) {
    if (section.items.length === 0) continue;
    if (section.title) {
      if (lines.length > 0) lines.push("");
      lines.push(section.title);
    }
    for (const it of section.items) {
      total += it.price ?? 0;
      lines.push(
        `• ${it.name}${it.price != null ? ` — ~${it.price.toFixed(0)} €` : ""}${it.shop ? ` (${it.shop})` : ""}`,
      );
    }
  }
  lines.push(`${totalLabel}: ~${total.toFixed(0)} €`);
  return lines.join("\n");
}
