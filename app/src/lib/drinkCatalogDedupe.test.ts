import { describe, expect, it } from "vitest";
import type { Drink } from "../types";
import { catalogCanonicalKey, dedupeCatalogDrinks, isCatalogSeriesOverview } from "./drinkCatalogDedupe";

const base = (partial: Partial<Drink> & Pick<Drink, "id" | "name">): Drink =>
  ({
    category: "brandy",
    style: "cognac-xo",
    region: "Cognac",
    body: 4,
    sweetness: 3,
    flavorTags: [],
    qualityScore: 8,
    priceEUR: { min: 100, max: 100 },
    shopHR: "ecuga.com",
    pairable: true,
    serving: { neat: 3, water: 2, rocks: 1, highball: 0, cola: 0, best: "" },
    notes: { hr: "n", en: "n" },
    ...partial,
  }) as Drink;

describe("catalog dedupe", () => {
  it("hides series overview ECS", () => {
    const ecs = base({
      id: "rum-ecs",
      name: "Foursquare ECS (Exceptional Cask Selection)",
      category: "rum",
      style: "barbados",
      lineup: ["Covenant", "Sovereignty"],
    });
    expect(isCatalogSeriesOverview(ecs)).toBe(true);
  });

  it("keeps richer record per canonical key", () => {
    const rich = base({ id: "a", name: "Martell VSOP", qualityScore: 7.8, priceUrl: "https://x" });
    const poor = base({
      id: "b",
      name: "Martell VSOP",
      qualityScore: 6,
      hasGiftBox: true,
      priceUnreliable: true,
    });
    expect(catalogCanonicalKey(rich)).toBe(catalogCanonicalKey(poor));
    const out = dedupeCatalogDrinks([poor, rich]);
    expect(out).toHaveLength(1);
    expect(out[0].id).toBe("a");
  });
});