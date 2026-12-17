import { execSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import type { Drink } from "../types";
import {
  catalogCompetitionRanks,
  catalogSortScore,
  compareCatalogQuality,
  formatCatalogQualityScore,
  hasTrustedExternalRating,
  isHeuristicQualitySource,
} from "./drinkCatalogQuality";
import { ALL_DRINKS } from "../data/index";

const stub = (partial: Partial<Drink> & Pick<Drink, "id" | "name">): Drink =>
  ({
    category: "rum",
    style: "barbados",
    region: "X",
    body: 3,
    sweetness: 2,
    flavorTags: [],
    qualityScore: 7,
    priceEUR: null,
    shopHR: "",
    pairable: true,
    serving: { neat: 3, water: 2, rocks: 1, highball: 0, cola: 0, best: "" },
    notes: { hr: "", en: "" },
    ...partial,
  }) as Drink;

describe("catalog quality sort", () => {
  it("verified beats heuristic at equal raw score", () => {
    const verified = stub({
      id: "a",
      name: "A",
      qualityScore: 8.5,
      qualitySource: "curated",
    });
    const heuristic = stub({
      id: "b",
      name: "B",
      qualityScore: 8.5,
      qualitySource: "heuristic",
      additiveSource: "Drinx ingest heuristika",
    });
    expect(compareCatalogQuality(verified, heuristic)).toBeLessThan(0);
  });

  it("heuristic catalog score is capped", () => {
    const h = stub({
      id: "h",
      name: "H",
      qualityScore: 9.5,
      qualitySource: "heuristic",
    });
    expect(catalogSortScore(h)).toBeLessThanOrEqual(7.8);
  });

  it("community blend is not capped or marked approximate", () => {
    const blended = stub({
      id: "b",
      name: "B",
      qualityScore: 8.5,
      catalogQualityScore: 9.12,
      qualitySource: "blended",
      externalRating: 9,
      reviewCount: 31,
      profileEstimated: true,
      additiveSource: "Drinx ingest heuristika",
    });
    expect(hasTrustedExternalRating(blended)).toBe(true);
    expect(isHeuristicQualitySource(blended)).toBe(false);
    expect(catalogSortScore(blended)).toBe(9.12);
    expect(formatCatalogQualityScore(blended, { catalog: true })).toBe("9.12");
  });

  it("competition ranks tie on identical keys", () => {
    const drinks = [
      stub({ id: "1", name: "Alpha", qualityScore: 9, qualitySource: "curated" }),
      stub({ id: "2", name: "Beta", qualityScore: 9, qualitySource: "curated" }),
      stub({ id: "3", name: "Gamma", qualityScore: 8, qualitySource: "curated" }),
    ];
    const ranks = catalogCompetitionRanks(drinks);
    expect(ranks.get("1")).toEqual({ rank: 1, tied: true });
    expect(ranks.get("2")).toEqual({ rank: 1, tied: true });
    expect(ranks.get("3")).toEqual({ rank: 3, tied: false });
  });

  it("detects heuristic from additive source", () => {
    expect(
      isHeuristicQualitySource(
        stub({ id: "x", name: "X", additiveSource: "Drinx ingest heuristika" }),
      ),
    ).toBe(true);
  });

  it("whisky Drinx with curated provenance is not heuristic-capped", () => {
    const drinxWhisky = stub({
      id: "wh-x",
      name: "X",
      category: "whisky",
      qualitySource: "curated",
      catalogQualityScore: 9.4,
      qualityScore: 9.4,
      additiveSource: "Drinx ingest heuristika",
    });
    expect(isHeuristicQualitySource(drinxWhisky)).toBe(false);
    expect(catalogSortScore(drinxWhisky)).toBe(9.4);
    expect(formatCatalogQualityScore(drinxWhisky, { catalog: true })).toBe("9.4");
  });

  it("brandy_shared detect_age_tier recognises French ans", () => {
    const scriptsDir = path.join(path.dirname(fileURLToPath(import.meta.url)), "../../scripts");
    const out = execSync(
      `python3 -c "from brandy_shared import detect_age_tier; print(detect_age_tier('Darroze Grand Assemblage 40 ans Bas-Armagnac'))"`,
      { cwd: scriptsDir, encoding: "utf8" },
    ).trim();
    expect(out).toBe("nas");
  });

  it("Mark XXIV and Darroze 40 ans rank in the top tier of their tabs", () => {
    const mark = ALL_DRINKS.find((d) => d.id === "rum-foursquare-mark-xxiv-12-ecs");
    const darroze = ALL_DRINKS.find((d) => d.id === "br-darroze-grand-assemblage-40-ans");
    expect(mark).toBeDefined();
    expect(darroze).toBeDefined();
    expect(mark!.qualitySource).toBe("blended");
    expect(mark!.externalRating).toBe(9);
    expect(catalogSortScore(mark!)).toBeGreaterThan(8.8);
    expect(catalogSortScore(darroze!)).toBeGreaterThan(8.9);

    const rumPool = ALL_DRINKS.filter((d) => d.category === "rum" && d.pairable !== false);
    const rumRanks = catalogCompetitionRanks(rumPool);
    const markRank = rumRanks.get(mark!.id)!.rank;
    expect(markRank).toBeLessThanOrEqual(15);

    const brandyPool = ALL_DRINKS.filter((d) => d.category === "brandy" && d.pairable !== false);
    const brRanks = catalogCompetitionRanks(brandyPool);
    const dzRank = brRanks.get(darroze!.id)!.rank;
    expect(dzRank).toBeLessThanOrEqual(12);
  });
});