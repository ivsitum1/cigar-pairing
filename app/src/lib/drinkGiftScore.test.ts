import { describe, expect, it } from "vitest";
import { ALL_DRINKS } from "../data";
import {
  drinkGiftEligible,
  findGifts,
  type GiftAnswers,
} from "./giftFinder";
import { drinkGiftPriceOk, isImplausibleGiftPrice } from "./drinkGiftSanity";
import { drinkGiftCanonicalKey, giftScore, isCognacStyle } from "./drinkGiftScore";

const CATALOG = { cigars: [], drinks: ALL_DRINKS };

const BANDS = ["20to40", "40to60", "60to100", "over100"] as const;

function topGiftDrink(answers: GiftAnswers): string | undefined {
  return findGifts(answers, CATALOG, "HR").find((p) => p.drink)?.drink?.id;
}

describe("drinkGiftSanity", () => {
  it("flagira poznate krive cijene", () => {
    const frapin = ALL_DRINKS.find((d) => d.id === "br-frapin-vsop-grande-champagne");
    const zacapa30 = ALL_DRINKS.find((d) => d.id === "rum-zacapa-30-aniversario");
    expect(frapin).toBeTruthy();
    expect(zacapa30).toBeTruthy();
    expect(drinkGiftPriceOk(frapin!)).toBe(false);
    expect(drinkGiftPriceOk(zacapa30!)).toBe(false);
  });
});

describe("giftScore picks", () => {
  it("cognac poklon vraća samo cognac stilove", () => {
    const picks = findGifts(
      {
        recipient: "drinks-only",
        budget: "40to60",
        drink: "cognac",
        intensity: "mild",
        shape: "bottle",
      },
      CATALOG,
      "HR",
    );
    expect(picks.length).toBeGreaterThan(0);
    for (const p of picks) {
      expect(p.drink).toBeTruthy();
      expect(isCognacStyle(p.drink!.style)).toBe(true);
    }
  });

  it("ostali brandy ne vraća cognac", () => {
    const pick = findGifts(
      {
        recipient: "drinks-only",
        budget: "40to60",
        drink: "brandy",
        intensity: "medium",
        shape: "bottle",
        drinkPick: "top",
      },
      CATALOG,
      "HR",
    ).find((p) => p.drink);
    expect(pick?.drink).toBeTruthy();
    expect(isCognacStyle(pick!.drink!.style)).toBe(false);
  });

  it("ne znam rum 20–40 / 40–60 ne stavlja Rum Fire ni Smith & Cross na vrh", () => {
    for (const budget of ["20to40", "40to60"] as const) {
      const id = topGiftDrink({
        recipient: "unknown",
        budget,
        drink: "rum",
        intensity: "unknown",
        shape: "bottle",
        drinkPick: "top",
      });
      expect(id).toBeTruthy();
      expect(id).not.toMatch(/rum-fire|smith/i);
    }
  });

  it("nema sumnjivih cijena u cognac/rum poklonima po pojasima", () => {
    for (const budget of BANDS) {
      for (const drink of ["cognac", "rum"] as const) {
        const picks = findGifts(
          {
            recipient: "drinks-only",
            budget,
            drink,
            intensity: "medium",
            shape: "bottle",
            drinkPick: "value",
          },
          CATALOG,
          "HR",
        );
        for (const p of picks) {
          if (!p.drink) continue;
          expect(drinkGiftEligible(p.drink, "HR")).toBe(true);
          expect(drinkGiftPriceOk(p.drink)).toBe(true);
          expect(isImplausibleGiftPrice(p.drink)).toBe(false);
        }
      }
    }
  }, 60_000);

  it("tri boce nemaju isti kanonski ključ", () => {
    const blank: GiftAnswers = {
      recipient: "unknown",
      budget: "unknown",
      drink: "unknown",
      intensity: "unknown",
      shape: "unknown",
    };
    const picks = findGifts(blank, CATALOG, "HR");
    const drinks = picks.filter((p) => p.drink).map((p) => p.drink!);
    const keys = drinks.map((d) => drinkGiftCanonicalKey(d));
    expect(new Set(keys).size).toBe(keys.length);
  });

  it("polarizirajući rum ima niži giftScore kad je primatelj ne znan", () => {
    const funky = ALL_DRINKS.find((d) => d.id === "rum-hampden-rum-fire");
    const safe = ALL_DRINKS.find((d) => d.id === "rum-zacapa-centenario-23");
    expect(funky && safe).toBeTruthy();
    const ctx = { recipient: "unknown" as const, intensity: "unknown" as const, pick: "top" as const };
    expect(giftScore(safe!, ctx)).toBeGreaterThan(giftScore(funky!, ctx));
  });
});