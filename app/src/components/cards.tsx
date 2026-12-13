import type { Cigar, Drink } from "../types";
import {
  useI18n,
  STYLE_LABELS,
  ADDITIVE_LABELS,
  leafMetaParts,
  type StringKey,
} from "../i18n";
import { cigarPriceForMarket, formatPrice, brandDisplayName } from "../data";
import { Meter } from "./ui";
import { getItemState, useCollection } from "../store/collection";
import { useMarket } from "../store/market";
import { drinkNameLoc } from "../lib/drinkName";
import { isCognacStyle } from "../lib/drinkGiftScore";
import { formatCatalogQualityScore, isHeuristicQualitySource } from "../lib/drinkCatalogQuality";
import { cigarItemId } from "../lib/cigarItemId";
import { cigarDescription } from "../lib/cigarNote";
import { lineTotalStock, totalStock, useHumidors } from "../store/humidor";
import { uniqueVitolas } from "../lib/cigarVitola";
import { formatEur } from "../lib/cigarPrice";

// Cijena cigare koja odgovara odabranom tržištu (HR = konkretna, ostalo = "provjeri")
export function CigarPrice({ cigar }: { cigar: Cigar }) {
  const { t } = useI18n();
  const market = useMarket();
  const { price, fromMany, approx } = cigarPriceForMarket(cigar, market);
  if (price == null) {
    return <span className="text-dim/70">{t("price.check")}</span>;
  }
  return (
    <span>
      {fromMany ? `${t("price.from")} ` : ""}
      {approx ? "~" : ""}
      {formatEur(price)}
    </span>
  );
}

/**
 * Koliko ih je u humidorima — brojka je korisnija od točke kad zaliha postoji.
 *
 * Redak linije (bez odabrane vitole) broji cijelu liniju: zaliha stoji po
 * vitoli (`cig-x@robusto`), pa bi brojanje golog ključa uvijek dalo nulu.
 */
function StockBadge({ cigar }: { cigar: Cigar }) {
  const { t } = useI18n();
  useHumidors();
  const count = cigar.selectedVitola
    ? totalStock(cigarItemId(cigar))
    : lineTotalStock(cigar.id);
  if (count <= 0) return null;
  return (
    <span
      className="ml-1.5 rounded-full border border-zlato/40 px-1.5 py-0.5 align-middle text-micro text-zlato-2"
      title={t("hum.inHumidor")}
    >
      ⌂ {count}
    </span>
  );
}

function OwnedDot({ id }: { id: string }) {
  const { t } = useI18n();
  useCollection();
  const s = getItemState(id);
  if (s.owned || s.tried) {
    return (
      <span
        className="ml-1 inline-block h-2 w-2 rounded-full"
        style={{ background: s.owned ? "var(--color-lista)" : "var(--color-dim)" }}
        title={s.owned ? t("coll.inCollection") : t("coll.triedTitle")}
      />
    );
  }
  if (s.favorite) {
    return (
      <span className="ml-1 text-xs text-zlato-2" title={t("coll.onFavorite")}>
        ♥
      </span>
    );
  }
  if (s.wishlist) {
    return (
      <span className="ml-1 text-xs text-zlato-2" title={t("coll.onWishlist")}>
        ☆
      </span>
    );
  }
  return null;
}

export function CigarRow({
  cigar,
  onClick,
}: {
  cigar: Cigar;
  onClick?: () => void;
}) {
  const { t, lang } = useI18n();
  const market = useMarket();
  const displayBrand = brandDisplayName(cigar.brand, market);
  // generirano prepricavanje atributa (zemlja/wrapper/snaga/okusi) vec je gore
  // na kartici — kao "opis" bi bilo samo ponavljanje
  const description = cigarDescription(cigar, lang);
  const vitolaN = uniqueVitolas(cigar).length;
  const sizeLabel =
    vitolaN > 1
      ? `${vitolaN} ${t("common.vitolaCountSuffix")}`
      : (cigar.selectedVitola ?? cigar.vitola);
  const meta = [sizeLabel, ...leafMetaParts(cigar.wrapper, cigar.country, lang)]
    .filter(Boolean)
    .join(" · ");
  return (
    <button
      onClick={onClick}
      className="w-full rounded-xl border border-dim/15 bg-cedar p-3 text-left transition-colors hover:border-zlato/40"
    >
      <div className="flex items-baseline justify-between gap-2">
        <span className="font-display text-base text-papir">
          {displayBrand} <span className="text-zlato-2">{cigar.line}</span>
          <OwnedDot id={cigarItemId(cigar)} />
          <StockBadge cigar={cigar} />
        </span>
        <span className="shrink-0 text-xs text-dim">
          <CigarPrice cigar={cigar} />
        </span>
      </div>
      <div className="mt-1 text-xs text-dim">
        {meta}
        {vitolaN <= 1 ? (
          <>
            {" · "}
            {cigar.smokeTimeMin} {t("common.minutes")}
          </>
        ) : null}
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1">
        <Meter value={cigar.strength} label={t("common.strength")} accent="var(--color-oxblood)" />
        <Meter value={cigar.body} label={t("common.body")} />
      </div>
      {description && (
        <div className="mt-1.5 line-clamp-2 text-xs leading-relaxed text-dim/90">
          {description}
        </div>
      )}
    </button>
  );
}

export function DrinkRow({
  drink,
  rank,
  rankLabel,
  catalogRanking,
  onClick,
}: {
  drink: Drink;
  rank?: number;
  rankLabel?: string;
  /** Katalog: prikaži kalibrirani catalogQualityScore umjesto within-style qualityScore. */
  catalogRanking?: boolean;
  onClick?: () => void;
}) {
  const { t, lx, lxStrict } = useI18n();
  const style = STYLE_LABELS[drink.style];
  const notes = lxStrict(drink.notes);
  return (
    <button
      onClick={onClick}
      className="w-full rounded-xl border border-dim/15 bg-cedar p-3 text-left transition-colors hover:border-zlato/40"
    >
      <div className="flex items-baseline justify-between gap-2">
        <span className="font-display text-base text-papir">
          {(rankLabel ?? (rank != null ? `#${rank}` : null)) && (
            <span className="mr-1.5 text-xs text-dim">
              {rankLabel ?? `#${rank}`}
            </span>
          )}
          {lx(drinkNameLoc(drink))}
          <OwnedDot id={drink.id} />
        </span>
        <span className="shrink-0 text-xs text-dim">
          {formatPrice(drink.priceEUR)}
        </span>
      </div>
      <div className="mt-1 text-xs text-dim">
        <span className="text-zlato/70">
          {t(
            `cat.${drink.category === "brandy" && isCognacStyle(drink.style) ? "cognac" : drink.category}` as StringKey,
          )}
        </span>
        {" · "}
        {style ? lx(style) : drink.style}
        {drink.qualityScore != null && (
          <span className="text-zlato-2">
            {" · "}
            {formatCatalogQualityScore(drink, { catalog: catalogRanking })}/10
            {isHeuristicQualitySource(drink) && (
              <span className="text-dim/80"> · {t("quality.badge.estimate")}</span>
            )}
            {drink.qualitySource === "community" && (
              <span className="text-dim/80"> · {t("quality.badge.community")}</span>
            )}
            {drink.qualitySource === "youtube-curated" && (
              <span className="text-dim/80"> · {t("quality.badge.youtube")}</span>
            )}
          </span>
        )}
        {drink.additiveStatus && (
          <span> · {lx(ADDITIVE_LABELS[drink.additiveStatus])}</span>
        )}
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1">
        <Meter value={drink.body} label={t("common.body")} />
        <Meter
          value={drink.sweetness}
          label={t("common.sweetness")}
          accent="var(--color-lista)"
        />
      </div>
      {notes && (
        <div className="mt-1.5 line-clamp-2 text-xs leading-relaxed text-dim/90">
          {notes}
        </div>
      )}
    </button>
  );
}
