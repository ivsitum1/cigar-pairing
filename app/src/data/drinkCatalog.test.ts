import { describe, expect, it } from "vitest";
import { DRINKS } from "./index";
import { dedupeCatalogDrinks, catalogCanonicalKey } from "../lib/drinkCatalogDedupe";
import { compareCatalogQuality } from "../lib/drinkCatalogQuality";

describe("catalog rum/brandy integrity", () => {
  it("no duplicate canonical keys after dedupe (rum)", () => {
    const keys = dedupeCatalogDrinks(DRINKS.rum).map(catalogCanonicalKey);
    expect(keys.length).toBe(new Set(keys).size);
  });

  it("no duplicate canonical keys after dedupe (brandy)", () => {
    const keys = dedupeCatalogDrinks(DRINKS.brandy).map(catalogCanonicalKey);
    expect(keys.length).toBe(new Set(keys).size);
  });

  it("quality sort is deterministic for rum", () => {
    const list = dedupeCatalogDrinks(DRINKS.rum);
    const a = [...list].sort(compareCatalogQuality);
    const b = [...list].sort(compareCatalogQuality);
    expect(a.map((d) => d.id)).toEqual(b.map((d) => d.id));
  });

  it("ECS series overview not in deduped rum list", () => {
    const ids = dedupeCatalogDrinks(DRINKS.rum).map((d) => d.id);
    expect(ids).not.toContain("rum-foursquare-ecs-detente-2005");
  });
});