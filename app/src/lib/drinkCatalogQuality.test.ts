import { describe, expect, it } from "vitest";
import type { Drink } from "../types";
import {
  catalogCompetitionRanks,
  catalogSortScore,
  compareCatalogQuality,
  isHeuristicQualitySource,
} from "./drinkCatalogQuality";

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
});