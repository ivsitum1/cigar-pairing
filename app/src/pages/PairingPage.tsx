import { useEffect, useMemo, useState } from "react";
import type {
  Cigar,
  Drink,
  DrinkCategory,
  PairingResult,
  RegionFilter,
  ServeStyle,
  Vitola,
} from "../types";
import {
  ALL_DRINKS,
  CIGARS,
  brandDisplayName,
  brandSearchHaystack,
  cigarInRegion,
  cigarForItemId,
  cigarPriceForMarket,
  cigarShopLinks,
  drinkBrand,
  drinkById,
  formatPrice,
  resolveCigarId,
} from "../data";
import { pairCigarsForDrink, pairDrinksForCigar } from "../engine/pairing";
import { dayKey, softBandWindow, stableBestRotate } from "../engine/softBandRank";
import { buildPrefs } from "../engine/personal";
import { curatedPairingOpinion } from "../engine/curatedOpinion";
import { pairingBlurb, pairingNarrative } from "../engine/pairingExplain";
import {
  occasionKeep,
  rankByOccasion,
  type OccasionFilter,
} from "../engine/occasion";
import { useI18n, STYLE_LABELS, leafMetaParts, leafLabel, type StringKey } from "../i18n";
import { Chip, Meter, ScoreBand, SearchInput, SectionTitle } from "../components/ui";
import { getItemState, lineState, useCollection } from "../store/collection";
import {
  CigarBrowseSheets,
  useCigarBrowseSheets,
} from "../components/useCigarBrowseSheets";
import { EveningSessionSheet } from "../components/EveningSessionSheet";
import { MarketFilter } from "../components/MarketFilter";
import { ServeChips } from "../components/ServeChips";
import { buildShareCardModel, sharePairing } from "../lib/shareCard";
import { ritualHint } from "../lib/cigarRitual";
import { OcrScan } from "../components/OcrScan";
import { VitolaPicker } from "../components/VitolaPicker";
import { applyVitola, expandForPairing, needsVitolaPickInMarket, vitolasForMarket } from "../lib/cigarVitola";
import { formatEur, vitolaPriceForMarket } from "../lib/cigarPrice";
import { cigarItemId } from "../lib/cigarItemId";
import { buildCigarOcrCandidates } from "../lib/ocrCigarCandidates";
import { drinkPrimaryLink } from "../lib/drinkShopLinks";
import { drinkNameLoc, drinkNameHaystack } from "../lib/drinkName";
import { readJsonStringArray } from "../lib/safeStorage";
import { useMarket } from "../store/market";
import { useTasteProfiles } from "../store/tasteProfile";
import { withTasteAll } from "../lib/tasteProfile";
import { consumePairingIntent, usePairingNavVersion } from "../store/pairingNav";
import { navigate, useRoute } from "../store/route";
import { CustomPairing } from "./CustomPairing";

function cigarProductPriceUrl(cigar: Cigar, region: RegionFilter): string | undefined {
  const links = cigarShopLinks(cigar);
  const pool = region === "ALL" ? links : links.filter((l) => l.region === region);
  const direct = pool.find((l) => l.kind === "product") ?? pool.find((l) => l.kind === "line");
  return direct?.url;
}

function drinkProductPriceUrl(drink: Drink): string | undefined {
  const link = drinkPrimaryLink(drink);
  return link.kind === "product" ? link.href : undefined;
}

type Mode = "cigarToDrink" | "drinkToCigar" | "custom";
type DrinkTypeFilter = "any" | DrinkCategory;

const DRINK_TYPE_FILTERS: DrinkTypeFilter[] = [
  "any",
  "rum",
  "whisky",
  "brandy",
  "wine",
  "gin",
  "coffee",
  "tequila",
  "digestif",
];

// pretraga neosjetljiva na naglaske i velika/mala slova
const norm = (s: string) =>
  s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
// cigara -> po jedan prijedlog; gin zadnji; kava i tequila pune kartice
const SUGGEST_CATEGORIES: DrinkCategory[] = [
  "rum",
  "whisky",
  "brandy",
  "wine",
  "coffee",
  "tequila",
  "gin",
  "digestif",
];

export function PairingPage() {
  const { t, lx, lang, sv } = useI18n();
  const collection = useCollection();
  const [mode, setMode] = useState<Mode>("cigarToDrink");
  const [occasion, setOccasion] = useState<OccasionFilter>("any");

  // osobni afiniteti iz ocijenjenih zapisa dnevnika (sve lokalno)
  const prefs = useMemo(() => {
    const rated = collection.journal.map((j) => ({
      rating: j.rating,
      drinkStyle: drinkById(j.drinkId)?.style,
      cigarBrand: cigarForItemId(j.cigarId)?.brand,
    }));
    const built = buildPrefs(rated);
    return built.entries > 0 ? built : undefined;
  }, [collection.journal]);
  const [query, setQuery] = useState("");
  const [drinkType, setDrinkType] = useState<DrinkTypeFilter>("any");
  const [selectedCigar, setSelectedCigar] = useState<Cigar | null>(null);
  const [pendingCigar, setPendingCigar] = useState<Cigar | null>(null);
  const [selectedDrink, setSelectedDrink] = useState<Drink | null>(null);
  const [serve, setServe] = useState<ServeStyle | undefined>(undefined);
  const [onlyMine, setOnlyMine] = useState(false);
  const market = useMarket();
  // indeks "sljedeceg prijedloga" po kategoriji (cigara->pice) ili offset (pice->cigare)
  const [cycle, setCycle] = useState<Record<string, number>>({});
  const [showPrefs, setShowPrefs] = useState(false);
  const [selectedCountries, setSelectedCountries] = useState<string[]>(() => {
    localStorage.removeItem("prefs-excluded-countries");
    return readJsonStringArray("prefs-selected-countries");
  });
  const [selectedBrands, setSelectedBrands] = useState<string[]>(() => {
    localStorage.removeItem("prefs-excluded-brands");
    return readJsonStringArray("prefs-selected-brands");
  });

  const toggleSelected = (
    value: string,
    list: string[],
    set: (v: string[]) => void,
    key: string,
  ) => {
    const next = list.includes(value)
      ? list.filter((x) => x !== value)
      : [...list, value];
    localStorage.setItem(key, JSON.stringify(next));
    set(next);
  };
  const {
    line,
    detail,
    openCigar,
    openVitola,
    openDrink,
    openLine,
    closeLine,
    closeDetail,
    closeSheets,
  } = useCigarBrowseSheets();
  const [sessionOpen, setSessionOpen] = useState(false);
  const [sessionFlash, setSessionFlash] = useState<string | null>(null);
  const [sessionPrefill, setSessionPrefill] = useState<{
    cigarId?: string;
    drinkId?: string | null;
  } | null>(null);
  const pairingNavVersion = usePairingNavVersion();
  const route = useRoute();

  const selected = mode === "cigarToDrink" ? selectedCigar : selectedDrink;

  // tvoja ocjena snage i tijela ulazi prije bodovanja, ne poslije
  const taste = useTasteProfiles();
  const marketCigars = useMemo(
    () =>
      withTasteAll(
        CIGARS.filter(
          (c) =>
            cigarInRegion(c, market) &&
            (selectedCountries.length === 0 ||
              selectedCountries.includes(c.country)) &&
            (selectedBrands.length === 0 || selectedBrands.includes(c.brand)),
        ),
        taste,
      ),
    [market, selectedCountries, selectedBrands, taste],
  );

  // Multi-vitola lines (Cusano Robusto vs Figurado) need scoped OCR ids
  const cigarOcrCandidates = useMemo(
    () =>
      buildCigarOcrCandidates(marketCigars, (b) => brandDisplayName(b, market)),
    [marketCigars, market],
  );

  const allCountries = useMemo(
    () => [...new Set(CIGARS.map((c) => c.country))].sort(),
    [],
  );
  const allBrands = useMemo(
    () =>
      [...new Set(CIGARS.map((c) => c.brand))].sort((a, b) =>
        brandDisplayName(a, market).localeCompare(brandDisplayName(b, market)),
      ),
    [market],
  );

  // PUNI popis — identican onome iz kojeg engine predlaze (bez skracivanja).
  // Pretraga ignorira naglaske ("Partagas" nalazi "Partagás").
  const pickList = useMemo(() => {
    const q = norm(query);
    if (mode === "cigarToDrink") {
      return marketCigars.filter(
        (c) =>
          !q ||
          norm(
            `${brandSearchHaystack(c.brand)} ${c.line} ${c.country} ${c.wrapper} ${c.vitolas
              .map((v) => v.name)
              .join(" ")}`,
          ).includes(q),
      );
    }
    return ALL_DRINKS.filter(
      (d) =>
        d.pairable &&
        (drinkType === "any" || d.category === drinkType) &&
        (!q || norm(`${drinkNameHaystack(d)} ${d.style} ${d.region}`).includes(q)),
    );
  }, [mode, query, marketCigars, drinkType]);

  // RANGIRANJE je odvojeno od ROTACIJE: gumb "Sljedeći prijedlog" mijenja samo
  // `cycle`, a to ne dira poredak. Dok je `cycle` bio u deps ovog memo-a, svaki
  // je klik iznova bodovao cijeli katalog (~2400 cigara ≈ 44 ms na desktopu,
  // višestruko na mobitelu) da bi na kraju samo pomaknuo prozor.

  // cigara -> rangirana pića po kategoriji (gin zadnji). Bez `cycle`.
  const rankedDrinksByCategory = useMemo(() => {
    if (mode !== "cigarToDrink" || !selectedCigar) return null;
    let drinks = ALL_DRINKS;
    if (onlyMine) drinks = drinks.filter((d) => getItemState(d.id).owned);
    if (occasion !== "any") {
      drinks = drinks.filter(occasionKeep(occasion, selectedCigar.body));
    }
    const ranked = pairDrinksForCigar(
      selectedCigar,
      drinks,
      prefs,
      undefined,
      occasion === "any" ? undefined : occasion,
    );
    // Unutar kategorije: među izjednačenima presuđuje doba dana. Pojas se
    // računa po kategoriji jer kartica pokazuje po jedno piće iz svake — inače
    // bi jedan globalno najbolji par gušio razlikovanje u ostalim kategorijama.
    return SUGGEST_CATEGORIES.map((cat) => ({
      category: cat,
      list: rankByOccasion(
        ranked.filter((r) => r.item.category === cat),
        selectedCigar,
        occasion === "any" ? undefined : occasion,
      ),
    }));
  }, [mode, selectedCigar, onlyMine, occasion, prefs]);

  // cycle 0 = vrh; gumb rotira soft-band (prvo stilovi, pa dublje u stil).
  // tieSeed: kad je vrh bodovno izjednačen (npr. 21 konjak s identičnim
  // profilom u katalogu), boca se bira po cigari i danu umjesto da uvijek
  // pobjeđuje ista — izbor ostaje stabilan kroz dan i kroz re-render.
  const drinkSuggestions = useMemo(() => {
    if (!rankedDrinksByCategory || !selectedCigar) return null;
    return {
      cards: rankedDrinksByCategory.map(({ category, list }) => {
        const { pick, total } = stableBestRotate(list, cycle[category] ?? 0, {
          keyOf: (d) => d.style,
          // sidro na cigaru: među izjednačenim bocama (a unutar kategorije ih je
          // većina) svaka cigara dobiva svoju, a ne uvijek istu najskuplju
          anchorId: cigarItemId(selectedCigar),
          tieKeyOf: (d) => drinkBrand(d.id) ?? d.name,
        });
        return { category, result: pick, total };
      }),
    };
  }, [rankedDrinksByCategory, selectedCigar, cycle]);

  // pice -> rangirane cigare (po vitoli, ne po golom bundleu). Bez `cycle`.
  const rankedCigars = useMemo(() => {
    if (mode !== "drinkToCigar" || !selectedDrink) return null;
    let cigars = marketCigars;
    // "samo moje": linija se broji ako je posjedovana u bilo kojoj vitoli
    if (onlyMine) cigars = cigars.filter((c) => lineState(c.id).owned);
    const expanded = cigars.flatMap(expandForPairing);
    return pairCigarsForDrink(
      selectedDrink,
      expanded,
      prefs,
      serve,
      occasion === "any" ? undefined : occasion,
    );
  }, [mode, selectedDrink, onlyMine, marketCigars, prefs, serve, occasion]);

  // tocno 3 cigare RAZLICITIH brendova u soft-bandu (max−5);
  // cycle 0 = vrh ljestvice; gumb pomiče prozor unutar pojasa
  const cigarSuggestions = useMemo(() => {
    if (!rankedCigars || !selectedDrink) return null;
    if (rankedCigars.length === 0) return { window: [], total: 0 };
    const { window, total } = softBandWindow(rankedCigars, {
      anchorId: selectedDrink.id,
      dayKey: dayKey(),
      cycle: cycle["cigars"] ?? 0,
      stableTop: true,
      keyOf: (c) => c.brand,
    });
    return { window, total };
  }, [rankedCigars, selectedDrink, cycle]);

  // kandidati za večernji zapis: trenutno vidljivi prijedlozi
  const sessionDrinks: Drink[] = useMemo(() => {
    if (mode === "drinkToCigar" && selectedDrink) return [selectedDrink];
    return (
      drinkSuggestions?.cards
        .map((c) => c.result?.item)
        .filter((d): d is Drink => !!d) ?? []
    );
  }, [mode, selectedDrink, drinkSuggestions]);

  const sessionCigars: Cigar[] = useMemo(() => {
    if (mode === "cigarToDrink" && selectedCigar) return [selectedCigar];
    return cigarSuggestions?.window.map((r) => r.item) ?? [];
  }, [mode, selectedCigar, cigarSuggestions]);

  // solo dopušten — dovoljna je barem jedna cigara u kontekstu
  const canLogEvening = sessionCigars.length > 0;

  const sheetCigars = useMemo(() => {
    const base = [...sessionCigars];
    if (sessionPrefill?.cigarId) {
      const c = cigarForItemId(sessionPrefill.cigarId);
      if (c && !base.some((x) => cigarItemId(x) === sessionPrefill.cigarId)) {
        base.unshift(c);
      }
    }
    return base;
  }, [sessionCigars, sessionPrefill]);

  const sheetDrinks = useMemo(() => {
    const base = [...sessionDrinks];
    if (sessionPrefill?.drinkId) {
      const d = drinkById(sessionPrefill.drinkId);
      if (d && !base.some((x) => x.id === d.id)) base.unshift(d);
    }
    return base;
  }, [sessionDrinks, sessionPrefill]);

  const openSession = (prefill?: { cigarId?: string; drinkId?: string | null }) => {
    setSessionPrefill(prefill ?? null);
    setSessionOpen(true);
  };

  const reset = () => {
    setSelectedCigar(null);
    setPendingCigar(null);
    setSelectedDrink(null);
    setServe(undefined);
    setQuery("");
    setDrinkType("any");
    setCycle({});
    navigate({ page: "pairing" }, { replace: true });
  };

  const pickCigar = (raw: Cigar) => {
    const cigar = resolveCigarId(raw.id) ?? raw;
    if (needsVitolaPickInMarket(cigar, market)) {
      setPendingCigar(cigar);
      return;
    }
    const vitolas = vitolasForMarket(cigar, market);
    setSelectedCigar(vitolas.length === 1 ? applyVitola(cigar, vitolas[0]) : cigar);
    navigate({ page: "pairing", pair: { kind: "cigar", id: cigar.id } });
  };

  const confirmVitola = (vitola: Vitola) => {
    if (!pendingCigar) return;
    setSelectedCigar(applyVitola(pendingCigar, vitola));
    navigate({ page: "pairing", pair: { kind: "cigar", id: pendingCigar.id } });
    setPendingCigar(null);
  };

  const openSelectedDetail = () => {
    if (mode === "cigarToDrink" && selectedCigar) openCigar(selectedCigar);
    else if (mode === "drinkToCigar" && selectedDrink) openDrink(selectedDrink);
  };

  const pickDrink = (drink: Drink) => {
    setSelectedDrink(drink);
    setServe(undefined);
    navigate({ page: "pairing", pair: { kind: "drink", id: drink.id } });
  };

  useEffect(() => {
    const intent = consumePairingIntent();
    if (!intent) return;
    setCycle({});
    closeSheets();
    if (intent.mode === "cigarToDrink") {
      setMode("cigarToDrink");
      setSelectedDrink(null);
      setQuery(`${brandDisplayName(intent.cigar.brand, market)} ${intent.cigar.line}`);
      const cigar = resolveCigarId(intent.cigar.id) ?? intent.cigar;
      if (needsVitolaPickInMarket(cigar, market)) {
        setPendingCigar(cigar);
        setSelectedCigar(null);
      } else {
        const vitolas = vitolasForMarket(cigar, market);
        setSelectedCigar(vitolas.length === 1 ? applyVitola(cigar, vitolas[0]) : cigar);
        setPendingCigar(null);
      }
    } else {
      setMode("drinkToCigar");
      setSelectedCigar(null);
      setPendingCigar(null);
      setSelectedDrink(intent.drink);
      setServe(undefined);
      setQuery(intent.drink.name);
    }
  }, [pairingNavVersion]);

  // deep-link i back tipka: hash je izvor istine za ODABRANU stavku.
  // Odabir kroz UI zove navigate(), pa se ovdje samo uskladjujemo kad se
  // hash promijeni izvana (podijeljeni link, back/forward).
  useEffect(() => {
    if (route.page !== "pairing") return;
    const pair = route.pair;
    if (!pair) {
      if (selectedCigar || selectedDrink || pendingCigar) {
        setSelectedCigar(null);
        setPendingCigar(null);
        setSelectedDrink(null);
        setQuery("");
        setCycle({});
      }
      return;
    }
    if (pair.kind === "cigar") {
      if (selectedCigar?.id === pair.id || pendingCigar?.id === pair.id) return;
      const cigar = resolveCigarId(pair.id);
      if (!cigar) return;
      setMode("cigarToDrink");
      setSelectedDrink(null);
      setCycle({});
      setQuery(`${brandDisplayName(cigar.brand, market)} ${cigar.line}`);
      // podijeljeni link na liniju s više formata pita za vitolu, isto kao
      // odabir kroz UI — inače bi dnevnik i zaliha išli na cijelu liniju
      if (needsVitolaPickInMarket(cigar, market)) {
        setPendingCigar(cigar);
        setSelectedCigar(null);
      } else {
        const vitolas = vitolasForMarket(cigar, market);
        setSelectedCigar(vitolas.length === 1 ? applyVitola(cigar, vitolas[0]) : cigar);
        setPendingCigar(null);
      }
    } else {
      if (selectedDrink?.id === pair.id) return;
      const drink = drinkById(pair.id);
      if (!drink) return;
      setMode("drinkToCigar");
      setSelectedCigar(null);
      setPendingCigar(null);
      setCycle({});
      setQuery(drink.name);
      setSelectedDrink(drink);
      setServe(undefined);
    }
  }, [route]);

  useEffect(() => {
    setCycle((c) => (c.cigars ? { ...c, cigars: 0 } : c));
  }, [market]);

  return (
    <div className="pb-4">
      {/* mode toggle */}
      <div className="mt-4 grid grid-cols-3 gap-2">
        {(["cigarToDrink", "drinkToCigar", "custom"] as Mode[]).map((m) => (
          <button
            key={m}
            onClick={() => {
              setMode(m);
              reset();
            }}
            className={`rounded-lg border py-2.5 font-display text-micro uppercase tracking-[0.12em] transition-colors ${
              mode === m
                ? "border-zlato bg-zlato/15 text-zlato-2"
                : "border-dim/25 text-dim hover:border-zlato/40"
            }`}
          >
            {t(
              m === "cigarToDrink"
                ? "pair.cigarToDrink"
                : m === "drinkToCigar"
                  ? "pair.drinkToCigar"
                  : "pair.custom",
            )}
          </button>
        ))}
      </div>

      {mode === "custom" && (
        <>
          <div className="no-scrollbar mt-3 flex gap-2 overflow-x-auto">
            {(["morning", "afternoon", "evening"] as const).map((o) => (
              <Chip
                key={o}
                active={occasion === o}
                onClick={() => setOccasion(occasion === o ? "any" : o)}
              >
                {t(`occ.${o}` as StringKey)}
              </Chip>
            ))}
          </div>
          <CustomPairing
            prefs={prefs}
            occasion={occasion === "any" ? undefined : occasion}
            onOpenDetail={(d) => {
              if (d.kind === "cigar") openCigar(d.item);
              else openDrink(d.item);
            }}
          />
        </>
      )}

      {/* tržište: puna širina ispod načina, uvijek vidljivo (i kad je boca odabrana).
          App ima overflow-x-hidden — stari chipovi u jednom redu su se odrezali. */}
      <div className="mt-3">
        <MarketFilter label={t("pair.availability")} />
        {mode !== "custom" && (
          <div className="mt-2">
            <Chip
              active={showPrefs || selectedCountries.length > 0 || selectedBrands.length > 0}
              onClick={() => setShowPrefs(!showPrefs)}
            >
              ⚙ {selectedCountries.length + selectedBrands.length || ""}
            </Chip>
          </div>
        )}
      </div>

      {/* preferencije: zemlje/marke koje ZELIS vidjeti (prazno = sve) */}
      {mode !== "custom" && showPrefs && (
        <div className="mt-2 rounded-xl border border-dim/20 bg-cedar p-3">
          <div className="mb-1 font-display text-micro uppercase tracking-[0.2em] text-zlato">
            {t("pair.prefs")}
          </div>
          <div className="mb-2 text-micro text-dim">{t("pair.prefsHint")}</div>
          <div className="flex flex-wrap gap-1.5">
            {allCountries.map((cty) => (
              <Chip
                key={cty}
                active={selectedCountries.includes(cty)}
                onClick={() =>
                  toggleSelected(
                    cty,
                    selectedCountries,
                    setSelectedCountries,
                    "prefs-selected-countries",
                  )
                }
              >
                {cty}
              </Chip>
            ))}
          </div>
          <div className="band-rule my-2" />
          <div className="flex max-h-32 flex-wrap gap-1.5 overflow-y-auto">
            {allBrands.map((b) => (
              <Chip
                key={b}
                active={selectedBrands.includes(b)}
                onClick={() =>
                  toggleSelected(
                    b,
                    selectedBrands,
                    setSelectedBrands,
                    "prefs-selected-brands",
                  )
                }
              >
                {brandDisplayName(b, market)}
              </Chip>
            ))}
          </div>
        </div>
      )}

      {/* picker + OCR (fotografiraj bocu/cigaru) */}
      {mode !== "custom" && !selected && !pendingCigar && (
        <>
          <div className="mt-3 flex items-stretch gap-2">
            <div className="flex-1">
              <SearchInput
                value={query}
                onChange={setQuery}
                placeholder={`${t(mode === "cigarToDrink" ? "pair.pickCigar" : "pair.pickDrink")} — ${t("pair.search")}`}
              />
            </div>
            <OcrScan
              candidates={
                mode === "cigarToDrink"
                  ? cigarOcrCandidates
                  : ALL_DRINKS.filter((d) => d.pairable).map((d) => ({
                      id: d.id,
                      label: d.name,
                    }))
              }
              enableReceipt={mode === "cigarToDrink"}
              enableBand={mode === "cigarToDrink"}
              onConfirmCigar={
                mode === "cigarToDrink"
                  ? (id, action) => {
                      if (action === "dismiss") return;
                      const c =
                        cigarForItemId(id) ??
                        resolveCigarId(id) ??
                        marketCigars.find((x) => x.id === id);
                      if (!c) return;
                      if (action === "pair") {
                        pickCigar(c);
                        return;
                      }
                      openCigar(c);
                    }
                  : undefined
              }
              onMatch={(id) => {
                if (mode === "cigarToDrink") {
                  const c =
                    cigarForItemId(id) ??
                    resolveCigarId(id) ??
                    marketCigars.find((x) => x.id === id);
                  if (c) openCigar(c);
                } else {
                  const d = ALL_DRINKS.find((x) => x.id === id);
                  if (d) openDrink(d);
                }
              }}
              onText={setQuery}
            />
          </div>
          {mode === "drinkToCigar" && (
            <div className="no-scrollbar mt-2 flex gap-2 overflow-x-auto">
              {DRINK_TYPE_FILTERS.map((cat) => (
                <Chip
                  key={cat}
                  active={drinkType === cat}
                  onClick={() => setDrinkType(cat)}
                >
                  {cat === "any"
                    ? t("pair.drinkTypeAll")
                    : t(`cat.${cat}` as StringKey)}
                </Chip>
              ))}
            </div>
          )}
          <div className="mt-3 space-y-1.5">
            {pickList.map((item) =>
              mode === "cigarToDrink" ? (
                <PickRow
                  key={`${item.id}::${(item as Cigar).line}`}
                  title={`${brandDisplayName((item as Cigar).brand, market)} ${(item as Cigar).line}`}
                  sub={`${(item as Cigar).vitolas.length > 1 ? `${(item as Cigar).vitolas.length} ${t("common.vitolaCountSuffix")} · ` : `${(item as Cigar).vitola} · `}${leafMetaParts((item as Cigar).wrapper, (item as Cigar).country, lang).join(" · ")}`}
                  onPick={() => pickCigar((item as Cigar))}
                />
              ) : (
                <PickRow
                  key={item.id}
                  title={lx(drinkNameLoc(item as Drink))}
                  sub={lx(STYLE_LABELS[(item as Drink).style]) || (item as Drink).style}
                  onPick={() => pickDrink(item as Drink)}
                />
              ),
            )}
          </div>
        </>
      )}

      {pendingCigar && !selected && (
        <VitolaPicker
          cigar={pendingCigar}
          onPick={confirmVitola}
          onBack={() => setPendingCigar(null)}
        />
      )}

      {/* odabrano + 3 prijedloga */}
      {selected && (
        <>
          <div className="mt-4 rounded-xl border border-zlato/40 bg-cedar p-3">
            <div className="flex items-center justify-between gap-2">
              {/* cijeli blok otvara karticu odabrane stavke — iz sparivanja se
                  do podataka o cigari inače nije moglo doći bez povratka u katalog */}
              <div
                onClick={openSelectedDetail}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    openSelectedDetail();
                  }
                }}
                aria-label={t("pair.openInfo")}
                title={t("pair.openInfo")}
                className="min-w-0 cursor-pointer text-left"
              >
                <div className="font-display text-base text-papir">
                  {mode === "cigarToDrink"
                    ? `${brandDisplayName((selected as Cigar).brand, market)} ${(selected as Cigar).line}`
                    : lx(drinkNameLoc(selected as Drink))}
                </div>
                {mode === "cigarToDrink" && (
                  <div className="mt-0.5 text-xs text-dim">
                    {(selected as Cigar).vitola} ·{" "}
                    {leafMetaParts(
                      (selected as Cigar).wrapper,
                      (selected as Cigar).country,
                      lang,
                    ).join(" · ")}
                  </div>
                )}
                {/* kratka oznaka, ne rečenica — puni tekst je u tooltipu;
                    ranije je cijela napomena stajala ondje gdje bi trebao opis */}
                {mode === "cigarToDrink" &&
                  ((selected as Cigar).profileEstimated ||
                    (selected as Cigar).flavorTags.length === 0) && (
                    <div
                      className="mt-1 text-micro uppercase tracking-wider text-dim/80"
                      title={t("common.estimatedProfile")}
                    >
                      ≈ {t("common.estimatedShort")}
                    </div>
                  )}
                <div className="mt-1.5 flex gap-4">
                  {mode === "cigarToDrink" ? (
                    <>
                      <Meter value={(selected as Cigar).strength} label={t("common.strength")} accent="var(--color-oxblood)" />
                      <Meter value={(selected as Cigar).body} label={t("common.body")} />
                    </>
                  ) : (
                    <>
                      <Meter value={(selected as Drink).body} label={t("common.body")} />
                      <Meter value={(selected as Drink).sweetness} label={t("common.sweetness")} accent="var(--color-lista)" />
                    </>
                  )}
                </div>
                {mode === "cigarToDrink" &&
                  (() => {
                    const rh = ritualHint((selected as Cigar).smokeTimeMin, lang);
                    return rh ? (
                      <div className="mt-2 text-micro leading-snug text-dim/85">
                        {rh.icon} {rh.text}
                      </div>
                    ) : null;
                  })()}
              </div>
              <button
                onClick={reset}
                className="shrink-0 rounded-md border border-dim/30 px-3 py-1.5 text-xs text-dim hover:border-zlato/50"
              >
                ✕
              </button>
            </div>
          </div>

          <div className="no-scrollbar mt-3 flex gap-2 overflow-x-auto">
            <Chip active={onlyMine} onClick={() => setOnlyMine(!onlyMine)}>
              {t("pair.onlyMine")}
            </Chip>
            {(["morning", "afternoon", "evening"] as const).map((o) => (
              <Chip
                key={o}
                active={occasion === o}
                onClick={() => setOccasion(occasion === o ? "any" : o)}
              >
                {t(`occ.${o}` as StringKey)}
              </Chip>
            ))}
          </div>

          {mode === "drinkToCigar" && selectedDrink && (
            <ServeChips drink={selectedDrink} serve={serve} onChange={setServe} />
          )}

          <SectionTitle>{t("pair.suggestions")}</SectionTitle>

          {/* Bez profila okusa engine ima samo tijelo i snagu — reci to, umjesto
              da prijedlog izgleda kao da je pogođen po notama. */}
          {mode === "cigarToDrink" &&
            selectedCigar &&
            selectedCigar.flavorTags.length === 0 && (
              <p className="mb-2 rounded-lg border border-dim/25 bg-cedar/60 px-3 py-2 text-micro leading-snug text-dim">
                ≈ {t("pair.noFlavorProfile")}
              </p>
            )}

          {/* CIGARA -> kategorije (gin zadnji) */}
          {drinkSuggestions && (
            <div className="space-y-3">
              {drinkSuggestions.cards.map(({ category, result, total }) => (
                <div key={category}>
                  <div className="mb-1 flex items-center justify-between">
                    <span className="font-display text-micro uppercase tracking-[0.2em] text-oxblood">
                      {t(`cat.${category}` as StringKey)}
                    </span>
                    {total > 1 && (
                      <button
                        onClick={() =>
                          setCycle((c) => ({ ...c, [category]: (c[category] ?? 0) + 1 }))
                        }
                        className="text-micro text-dim hover:text-zlato-2"
                      >
                        ↻ {t("pair.next")}
                      </button>
                    )}
                  </div>
                  {result && selectedCigar ? (
                    <ResultCard
                      result={result}
                      cigar={selectedCigar as Cigar}
                      drink={result.item}
                      title={lx(drinkNameLoc(result.item))}
                      sub={`${t(`cat.${category}` as StringKey)} · ${lx(STYLE_LABELS[result.item.style]) || result.item.style}${
                        result.item.serving?.best
                          ? ` · ${t("serve.best")}: ${sv(result.item.serving.best)}`
                          : ""
                      }`}
                      price={formatPrice(result.item.priceEUR)}
                      priceUrl={drinkProductPriceUrl(result.item)}
                      onOpen={() => openDrink(result.item)}
                      onLog={() =>
                        openSession({
                          cigarId: cigarItemId(selectedCigar),
                          drinkId: result.item.id,
                        })
                      }
                    />
                  ) : (
                    <p className="rounded-xl border border-dim/15 bg-cedar p-3 text-xs text-dim">
                      {t("pair.noResults")}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* PICE -> 3 cigare */}
          {cigarSuggestions && (
            <div className="space-y-3">
              {cigarSuggestions.total > 3 && (
                <div className="flex justify-end">
                  <button
                    onClick={() => setCycle((c) => ({ ...c, cigars: (c["cigars"] ?? 0) + 1 }))}
                    className="text-micro text-dim hover:text-zlato-2"
                  >
                    ↻ {t("pair.next")}
                  </button>
                </div>
              )}
              {cigarSuggestions.window.length === 0 && (
                <p className="text-sm text-dim">{t("pair.noResults")}</p>
              )}
              {cigarSuggestions.window.map((r) => {
                if (!selectedDrink) return null;
                const mp = cigarPriceForMarket(r.item, market);
                const priceStr =
                  mp.price != null
                    ? `${mp.fromMany ? t("price.from") + " " : ""}${mp.approx ? "~" : ""}${formatEur(mp.price)}`
                    : t("price.check");
                return (
                  <ResultCard
                    key={cigarItemId(r.item)}
                    result={r}
                    cigar={r.item}
                    drink={selectedDrink}
                    title={`${brandDisplayName(r.item.brand, market)} ${r.item.line}${
                      r.item.selectedVitola ? ` · ${r.item.selectedVitola}` : ""
                    }`}
                    sub={`${leafLabel(r.item.wrapper, lang)}${
                      r.item.profileEstimated || r.item.flavorTags.length === 0
                        ? ` · ≈ ${t("common.estimatedShort")}`
                        : ""
                    }`}
                    price={priceStr}
                    priceUrl={cigarProductPriceUrl(r.item, market)}
                    vitolas={r.item.vitolas}
                    serve={serve}
                    onOpen={() => openCigar(r.item)}
                    onLog={() =>
                      openSession({
                        cigarId: cigarItemId(r.item),
                        drinkId: selectedDrink.id,
                      })
                    }
                  />
                );
              })}
            </div>
          )}

          {canLogEvening && (
            <button
              onClick={() => openSession()}
              className="mt-4 w-full rounded-lg border border-zlato/40 py-2.5 font-display text-xs uppercase tracking-widest text-zlato hover:bg-zlato/10"
            >
              {t("session.log")}
            </button>
          )}
          {sessionFlash && (
            <p className="mt-2 text-center text-xs text-zlato-2">{sessionFlash}</p>
          )}
        </>
      )}

      {sessionOpen && sheetCigars.length > 0 && (
        <EveningSessionSheet
          cigars={sheetCigars}
          drinks={sheetDrinks}
          initialCigarId={
            sessionPrefill?.cigarId ??
            (sheetCigars[0] && cigarItemId(sheetCigars[0]))
          }
          initialDrinkId={
            sessionPrefill
              ? sessionPrefill.drinkId
              : sheetDrinks[0]?.id
          }
          onClose={() => {
            setSessionOpen(false);
            setSessionPrefill(null);
          }}
          onSaved={() => {
            setSessionFlash(t("session.saved"));
            setTimeout(() => setSessionFlash(null), 2500);
          }}
        />
      )}

      <CigarBrowseSheets
        line={line}
        detail={detail}
        onCloseLine={closeLine}
        onOpenVitola={openVitola}
        onCloseDetail={closeDetail}
        onOpenLine={openLine}
        onLogEvening={(cigar) => {
          closeSheets();
          openSession({
            cigarId: cigarItemId(cigar),
            drinkId: selectedDrink?.id ?? null,
          });
        }}
      />
    </div>
  );
}

function PickRow({
  title,
  sub,
  onPick,
}: {
  title: string;
  sub: string;
  onPick: () => void;
}) {
  return (
    <button
      onClick={onPick}
      className="flex w-full items-baseline justify-between gap-2 rounded-lg border border-dim/15 bg-cedar px-3 py-2.5 text-left hover:border-zlato/40"
    >
      <span className="min-w-0 truncate text-sm text-papir">{title}</span>
      <span className="min-w-0 shrink truncate text-right text-xs text-dim">{sub}</span>
    </button>
  );
}

function ResultCard({
  result,
  cigar,
  drink,
  title,
  sub,
  price,
  priceUrl,
  vitolas,
  serve,
  onOpen,
  onLog,
}: {
  result: PairingResult<Cigar> | PairingResult<Drink>;
  cigar: Cigar;
  drink: Drink;
  title: string;
  sub: string;
  price: string;
  priceUrl?: string | null;
  vitolas?: import("../types").Vitola[];
  serve?: ServeStyle;
  onOpen: () => void;
  onLog?: () => void;
}) {
  const { t, lx, lang } = useI18n();
  const market = useMarket();
  const [open, setOpen] = useState(false);
  const [shareMsg, setShareMsg] = useState<string | null>(null);
  const positive = result.reasons.filter((r) => r.score > 0);
  const negative = result.reasons.filter((r) => r.score < 0);

  const onShare = async () => {
    const model = buildShareCardModel(cigar, drink, serve, result.score, result.reasons, lang);
    try {
      const how = await sharePairing(model);
      setShareMsg(t(how === "shared" ? "share.shared" : "share.downloaded"));
    } catch {
      setShareMsg(t("share.failed"));
    }
    setTimeout(() => setShareMsg(null), 2500);
  };
  const pairingOpinion = curatedPairingOpinion(
    cigar,
    drink,
    result.reasons,
    result.score,
  );
  const blurb = pairingBlurb(cigar, drink, result.reasons, result.score);
  const narrative = pairingNarrative(cigar, drink, result.reasons, result.score);
  // par koji nosi kurirano upozorenje nije preporuka: priguši karticu i ne vodi
  // pozitivnim blurbom (inače "note se nadopunjuju" proturječi "ne preporučujemo")
  const weak = pairingOpinion?.tone === "warning";
  return (
    <div className={`rounded-xl border bg-cedar p-3 ${weak ? "border-dim/10 opacity-70" : "border-dim/15"}`}>
      <div className="flex items-center gap-3">
        <ScoreBand score={result.score} title={t("rate.matchWhat")} />
        <div
          onClick={onOpen}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => e.key === "Enter" && onOpen()}
          className="min-w-0 flex-1 cursor-pointer text-left"
        >
          <div className="truncate font-display text-base text-papir">{title}</div>
          <div className="truncate text-xs text-dim">
            {sub} ·{" "}
            {priceUrl ? (
              <a
                href={priceUrl}
                target="_blank"
                rel="noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="text-zlato-2 underline decoration-zlato/40 underline-offset-2"
              >
                {price} ↗
              </a>
            ) : (
              price
            )}
          </div>
        </div>
        <button
          onClick={onShare}
          className="shrink-0 rounded-md border border-dim/25 px-2 py-1 text-xs text-dim hover:border-zlato/50"
          aria-label={t("share.pairing")}
          title={t("share.pairing")}
        >
          ⤴
        </button>
        <button
          onClick={() => setOpen(!open)}
          className="shrink-0 rounded-md border border-dim/25 px-2 py-1 text-xs text-dim hover:border-zlato/50"
          aria-expanded={open}
          aria-label={t("pair.why")}
        >
          {open ? "▴" : "▾"}
        </button>
      </div>
      {shareMsg && (
        <p className="mt-2 text-center text-micro text-zlato-2">{shareMsg}</p>
      )}
      {vitolas && vitolas.length > 0 && (
        <div className="no-scrollbar mt-2 flex gap-1.5 overflow-x-auto">
          {vitolas.map((v) => {
            const vp = vitolaPriceForMarket(v, market);
            return (
              <span
                key={v.name}
                className="inline-flex shrink-0 items-center gap-1 rounded-md border border-dim/25 px-2 py-1 text-micro text-papir/85"
              >
                {v.name}
                {v.smokeTimeMin != null && (
                  <span className="text-dim">⏱{v.smokeTimeMin}′</span>
                )}
                {vp.price != null && (
                  <span className="text-zlato-2">
                    {vp.approx ? "~" : ""}
                    {formatEur(vp.price)}
                  </span>
                )}
              </span>
            );
          })}
        </div>
      )}
      {!weak && (
        <p className="mt-2 text-xs leading-relaxed text-papir/80">{lx(blurb)}</p>
      )}
      {pairingOpinion && (
        <div
          className={`mt-2 rounded-md border px-2.5 py-1.5 text-xs ${
            pairingOpinion.tone === "praise"
              ? "border-zlato/25 bg-zlato/10 text-zlato-2"
              : "border-oxblood/50 bg-oxblood/10 text-papir/90"
          }`}
        >
          {pairingOpinion.tone === "praise"
            ? `★ ${t("pair.excelHint")}`
            : `⚠ ${t("pair.curatedWarn")}`}
          : {lx(pairingOpinion.text)}
        </div>
      )}
      {onLog && (
        <button
          type="button"
          onClick={onLog}
          className="mt-2 w-full rounded-md border border-zlato/35 py-1.5 font-display text-micro uppercase tracking-widest text-zlato hover:bg-zlato/10"
        >
          {t("session.logThis")}
        </button>
      )}
      {open && (
        <div className="mt-2 space-y-2 border-t border-dim/15 pt-2">
          <p className="text-xs leading-relaxed text-papir/85">{lx(narrative)}</p>
          <ul className="space-y-1">
            {(weak ? [...negative, ...positive] : [...positive, ...negative]).map((r, i) =>
              r.score < 0 ? (
                <li key={i} className="flex gap-2 text-xs leading-relaxed text-dim">
                  <span className="text-oxblood">−</span> {lx(r.text)}
                </li>
              ) : (
                <li key={i} className="flex gap-2 text-xs leading-relaxed text-papir/85">
                  <span className="text-lista">＋</span> {lx(r.text)}
                </li>
              ),
            )}
          </ul>
        </div>
      )}
    </div>
  );
}
