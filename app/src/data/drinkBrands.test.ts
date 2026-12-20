// Marke pića su IZVEDENE iz imena (pića nemaju `brand` polje), pa moraju
// ostati u skladu s podacima — inače filter po marki prikazuje marke bez boca
// ili gubi boce koje su u međuvremenu dodane.
import { describe, expect, it } from "vitest";
import {
  ALL_DRINKS,
  ALL_DRINK_BRANDS,
  drinkBrand,
  drinkBrandSlug,
  drinksByBrand,
} from "./index";

describe("marke pića", () => {
  // Stilska kava (Ristretto, Brazil Santos) nema proizvođača. Imenovane
  // mješavine (Franck, illy…) imaju marku iz overrides.
  const NAMED_COFFEE: Record<string, string> = {
    "cf-franck-bonus-espresso": "Franck",
    "cf-franck-crema": "Franck",
    "cf-franck-espresso": "Franck",
    "cf-franck-jubilarna": "Franck",
    "cf-franck-jubilarna-intense": "Franck",
    "cf-franck-jubilarna-sensual": "Franck",
    "cf-illy-classico": "illy",
    "cf-illy-intenso": "illy",
    "cf-julius-meinl-vienna-espresso": "Julius Meinl",
    "cf-lavazza-qualita-oro": "Lavazza",
    "cf-lavazza-qualita-rossa": "Lavazza",
    "cf-segafredo-intermezzo": "Segafredo",
  };
  const withBrand = ALL_DRINKS.filter(
    (d) => d.category !== "coffee" || d.id in NAMED_COFFEE,
  );

  it("svako piće osim stilske kave ima marku", () => {
    const missing = withBrand.filter((d) => !drinkBrand(d.id)).map((d) => d.id);
    expect(
      missing,
      "Novo piće? Pokreni `python3 scripts/derive-drink-brands.py`.",
    ).toEqual([]);
  });

  it("stilska kava nema marku; imenovane mješavine imaju", () => {
    const coffee = ALL_DRINKS.filter((d) => d.category === "coffee");
    expect(coffee.length).toBeGreaterThan(0);
    const styleBranded = coffee
      .filter((d) => !(d.id in NAMED_COFFEE) && drinkBrand(d.id))
      .map((d) => d.id);
    expect(styleBranded).toEqual([]);
    const wrong: string[] = [];
    for (const [id, brand] of Object.entries(NAMED_COFFEE)) {
      const got = drinkBrand(id);
      if (got !== brand) wrong.push(`${id}: ${got} ≠ ${brand}`);
    }
    expect(wrong).toEqual([]);
  });

  it("svaka marka ima barem jednu bocu", () => {
    const empty = ALL_DRINK_BRANDS.filter((b) => drinksByBrand(b).length === 0);
    expect(empty).toEqual([]);
  });

  it("marka nije prazna ni sam broj", () => {
    const NUMERIC_HOUSE = new Set(["1689", "1731", "818 Tequila", "1800 Tequila"]);
    const bad = ALL_DRINK_BRANDS.filter(
      (b) =>
        !NUMERIC_HOUSE.has(b) && (!b.trim() || /^[\d\s.,%]+$/.test(b)),
    );
    expect(bad).toEqual([]);
  });

  it("boce marke su poredane po kvaliteti pa imenu", () => {
    const brand = ALL_DRINK_BRANDS.find((b) => drinksByBrand(b).length > 2);
    expect(brand).toBeDefined();
    const list = drinksByBrand(brand!);
    for (let i = 1; i < list.length; i++) {
      const a = list[i - 1].qualityScore ?? 0;
      const b = list[i].qualityScore ?? 0;
      expect(a >= b).toBe(true);
    }
  });

  it("zbroj boca po markama pokriva sva pića koja imaju marku", () => {
    const total = ALL_DRINK_BRANDS.reduce((n, b) => n + drinksByBrand(b).length, 0);
    expect(total).toBe(withBrand.length);
  });

  // Boca koja je jedina s tom prvom rijecju nema s cim usporediti prefiks, pa
  // je heuristika rezala na prvu rijec — "Sailor" umjesto "Sailor Jerry".
  // Vezne rijeci ("&", "de", "y", "of") skripta drzi na okupu sama; ostalo je
  // rijeseno u scripts/data/drink_brand_overrides.json.
  it("dvorječne marke nisu odrezane na prvu riječ", () => {
    const expected: Record<string, string> = {
      "rum-sailor-jerry": "Sailor Jerry",
      "rum-smith-cross": "Smith & Cross",
      "rum-wray-nephew-overproof-63": "Wray & Nephew",
      "rum-sol-tarasco-4-yo-charanda": "Sol Tarasco",
      "rum-captain-morgan-spiced-white-black": "Captain Morgan",
      "rum-gold-of-mauritius-dark-heritage-solera": "Gold of Mauritius",
      "wh-buffalo-trace": "Buffalo Trace",
      "wh-makers-mark": "Maker's Mark",
      "wh-woodford-reserve": "Woodford Reserve",
      "wh-knob-creek-9": "Knob Creek",
      "br-baron-de-sigognac-10-ans": "Baron de Sigognac",
      "br-cardenal-mendoza-solera-gran-reserva": "Cardenal Mendoza",
      "wine-don-melchor": "Concha y Toro",
      "wine-moet-brut-imperial": "Moet & Chandon",
      "wine-veuve-clicquot-yellow": "Veuve Clicquot",
      "tq-reposado-1800-tequila": "1800 Tequila",
      "wh-single-malt-mizunara-cask-matsui": "Matsui",
      "wh-12-years-old-triple-cask-macallan": "Macallan",
      "gin-orange-kiss-brockmans": "Brockmans",
      "gin-london-dry-gin-berryshka": "Berryshka",
      "rum-seleccion-1992-ron-malteco": "Ron Malteco",
      "wh-royal-salute-21-godina": "Royal Salute",
      "rum-1931-finest-st-lucia-chairman-s-reserve": "Chairman's Reserve",
      "rum-23-anos-solera-ophyum": "Ophyum",
    };
    const wrong: string[] = [];
    for (const [id, brand] of Object.entries(expected)) {
      const got = drinkBrand(id);
      if (got !== brand) wrong.push(`${id}: ${got} ≠ ${brand}`);
    }
    expect(wrong).toEqual([]);
  });

  // Marka je kuca, ne kuca + vrsta pica ("Boulard Calvados", "Berta Grappa").
  it("marka ne nosi vrstu pića u imenu", () => {
    const KIND = /\b(rum|rhum|gin|whisky|whiskey|calvados|grappa|vinjak|armagnac|cognac|tequila|vodka|liqueur|liker)\b/i;
    // Iznimke: vrsta JEST dio registriranog imena marke.
    const OK = new Set([
      "Rhum J.M",
      "Four Monkey's Rum",
      "Gin Mare",
      "Gin & P",
      "GIN & P",
      "The Bush Rum",
      "Rum Exchange",
      "Rum Nation",
      "Rum Fire",
      "Rum Barrel",
      "Transcontinental Rum Line",
      "818 Tequila", // registrirano ime lifestyle marke (Kendall Jenner)
      "1800 Tequila", // registrirani brand (José Cuervo)
      "Hrvatski lozovača / vinjak (craft)", // generički unos, nije marka
      "'N Berry Gin",
      "Bloom London Dry Gin",
      "Blue Mauritius Gin",
      "CANNABIS SATIVA GIN",
      "Drumshanbo Gunpowder Irish Gin",
      "Gin Mare Mediterranean Gin",
      "Jacopo Poli, Grappa Amorosa di Settembre",
      "KI NO BI Kyoto Dry Gin",
      "Nikka Coffey Gin",
      "OPIHR Oriental Spiced Gin",
      "Rhum Rasins",
    ]);
    const bad = ALL_DRINK_BRANDS.filter(
      (b) => !OK.has(b) && b.split(/\s+/).length > 1 && KIND.test(b),
    );
    expect(bad).toEqual([]);
  });

  // Kad dvije RAZLICITE marke dijele prvu rijec ("Black Tot" i "Black Bottle"),
  // najdulji zajednicki prefiks ispadne goli krnjatak — algoritam ih ne moze
  // razluciti bez znanja o svijetu. Prelazak kategorija je jak signal: isti
  // proizvodac rijetko radi i gin i bourbon.
  //
  // Poznate iznimke su stvarni proizvodaci s vise kategorija.
  it("nema krnjataka iz Ivanove revije (PR #286)", () => {
    const expected: Record<string, string> = {
      "br-v-s-o-p-dartigalongue": "Dartigalongue",
      "wine-beaucastel-cdp": "Château de Beaucastel",
      "br-chateau-de-montifaud-xo": "Château de Montifaud",
      "br-boulard-calvados-xo": "Boulard",
      "brandy-boulard-grand-solage": "Boulard",
      "wh-yellow-spot-mitchell-son": "Yellow Spot",
      "wh-yellow-rose-outlaw-bourbon": "Yellow Rose",
      "wh-the-glenallachie-10yo-cask-strength-batch-8": "GlenAllachie",
      "wh-glenallachie-12": "GlenAllachie",
      "wh-the-famous-the-naked-grouse": "Naked Grouse",
      "wh-sheep-dip-0-7-l": "Sheep Dip",
      "wh-sheery-cask-tamnavulin": "Tamnavulin",
      "wh-ian-macleod-s-as-we-get-it-highland-single-malt": "Ian Macleod",
      "wh-jack-daniel-s-2-case": "Jack Daniel's",
      "wh-gentleman-jack": "Jack Daniel's",
      "wh-glen-moray-12y-single-malt": "Glen Moray",
      "wh-americki-whiskey-slipknot-iowa-no-9-small-batch": "Slipknot",
      "rum-a-h-riise-non-plus-ultra-la-galante": "A.H. Riise",
      "rum-bourbon-10-yo-ablforths": "Ableforth's",
      "rum-spanish-caribbean-xo-1731": "1731",
    };
    const wrong: string[] = [];
    for (const [id, brand] of Object.entries(expected)) {
      const got = drinkBrand(id);
      if (got !== brand) wrong.push(`${id}: ${got} ≠ ${brand}`);
    }
    expect(wrong).toEqual([]);
  });

  it("živi katalog nema marki-krnjataka (fragment)", () => {
    const bad = ALL_DRINK_BRANDS.filter((b) => {
      const parts = b.trim().split(/\s+/);
      if (parts.length !== 1) return false;
      const w = parts[0].toLowerCase().replace(/\.$/, "");
      const fragments = new Set([
        "glen",
        "jack",
        "yellow",
        "ian",
        "sheep",
        "gentleman",
        "američki",
        "sheery",
        "the",
        "a",
        "vsop",
        "xo",
        "panama",
        "small",
        "broken",
        "hunter",
      ]);
      return fragments.has(w) || /^[a-z]\.?$/.test(w);
    });
    expect(bad, bad.join(", ")).toEqual([]);
  });

  it("nema The X / X duplikata niti više pisnih oblika iste marke", () => {
    const labels = ALL_DRINK_BRANDS;
    const theDup: string[] = [];
    const labelSet = new Set(labels);
    for (const b of labels) {
      if (!b.toLowerCase().startsWith("the ") && labelSet.has(`The ${b}`)) {
        theDup.push(`${b} / The ${b}`);
      }
    }
    const bySlug = new Map<string, string[]>();
    for (const b of labels) {
      const slug = drinkBrandSlug(b);
      const list = bySlug.get(slug) ?? [];
      list.push(b);
      bySlug.set(slug, list);
    }
    const identityDup = [...bySlug.entries()].filter(([, v]) => v.length > 1);
    expect(theDup, theDup.join("; ")).toEqual([]);
    expect(
      identityDup.map(([s, v]) => `${s}: ${v.join(" | ")}`),
      "slug duplikati",
    ).toEqual([]);
  });

  it("jednorječna marka ne spaja različite proizvođače", () => {
    const MULTI_CATEGORY_HOUSES = new Set([
      "Nikka", // whisky + Coffey Gin
      "Nonino", // grappa + amaro
      "Antinori", // vino + grappa
      "Gaja", // vino + grappa
      "Ableforth's", // gin + rum
      "AURA", // pelinkovac + gin
      "Dictador", // rum + gin
      "Kavalan", // whisky + gin
      "Poli", // grappa + gin
      "Tobermory", // whisky + gin
      "Copeland", // rum + whisky (Drinx)
      "Dingle", // gin + whisky
      "FEW", // gin + bourbon
      "Kyrö", // gin + rye whisky
      "Mackmyra", // gin + whisky
      "Scapegrace", // gin + whisky
      "Aura", // rakija/grappa + pelinkovac + gin (Aura, Pazin)
      "Big", // Big Peat / Big Smoke (istinski brendovi, ne krnjatak)
      "Cambridge", // Cambridge Distillery gin + whisky linije
      "Krauthaker", // vinjak + vino (Kutjevo)
      "Lustau", // sherry + brandy de Jerez
      "Masahiro", // Okinawa gin + Japanese whisky
      "Matsui", // Japanese whisky + gin (same distillery)
      "1689", // registrirana marka gina
      "1731", // registrirana linija ruma (Spanish Caribbean XO 1731)
      "Drumshanbo", // The Shed Distillery gin + pot still whiskey
      "MASAHIRO", // Okinawa gin + whisky (shop casing)
      "Few", // Evanston FEW gin + bourbon
      "Berryshka", // slovenska destilerija (gin + single malt whisky)
    ]);
    const suspects = ALL_DRINK_BRANDS.filter((b) => {
      if (b.split(/\s+/).length !== 1 || MULTI_CATEGORY_HOUSES.has(b)) return false;
      const cats = new Set(drinksByBrand(b).map((d) => d.category));
      return cats.size > 1;
    });
    expect(
      suspects,
      "Marka od jedne riječi s bocama u više kategorija vjerojatno spaja dva proizvođača. " +
        "Razdvoji ih u scripts/data/drink_brand_overrides.json, ili — ako je stvarno " +
        "ista kuća — dopiši je u MULTI_CATEGORY_HOUSES.",
    ).toEqual([]);
  });
});
