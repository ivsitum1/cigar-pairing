#!/usr/bin/env python3
"""Izvodi marku pica iz imena -> src/data/drinkBrands.json.

Pica, za razliku od cigara, nemaju `brand` polje — marka zivi samo unutar
`name`. Ovo je izvodi jednom, u datoteku koja se moze pregledati i rucno
ispraviti, umjesto da se pogadanje ukopa u osam podatkovnih datoteka.

STILSKA KAVA (Ristretto, Cold brew, Brazil Santos, Irish coffee) NAMJERNO
NEMA MARKU: to su nacini pripreme i podrijetla. Imenovane mjesavine
(Franck, illy, Lavazza…) idu kroz drink_brand_overrides.json i NE prolaze
heuristiku — inace bi "Espresso — talijanska…" postalo marka "Espresso".

Rucne ispravke idu u scripts/data/drink_brand_overrides.json i uvijek
nadjacavaju heuristiku; ponovno pokretanje ih ne gazi.

Usage:
  python3 scripts/derive-drink-brands.py
  python3 scripts/derive-drink-brands.py --check   # CI: pada ako bi se mijenjalo
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
DATA = APP / "src" / "data"
OUT = DATA / "drinkBrands.json"
OVERRIDES = APP / "scripts" / "data" / "drink_brand_overrides.json"

# Stilska kava nije u FILES (heuristika bi od "Espresso — …" napravila marku).
# Imenovane mjesavine ulaze kroz overrides, vidi main().
FILES = ["rums", "whiskies", "brandies", "gins", "wines", "tequilas", "digestifs"]

# Rijeci koje same ne mogu biti marka: clanovi, "ron/rhum" (= rum), oznake
# vinarija. Za njih se marka trazi jednu razinu dublje ("Ron Abuelo", ne "Ron").
GENERIC = {
    "the", "ron", "rhum", "rum", "gin", "gran", "don", "el", "la", "le", "les",
    "casa", "chateau", "château", "castello", "domaine", "tenuta", "vina",
    "viña", "san", "santa", "dom", "ile", "isle",
    # LCP: "Royal Salute" vs "Royal Tokaji" inace padaju na "Royal".
    "royal",
}

# Stilske / shop kategorijske rijeci na pocetku — ne ulaze u GENERIC (ne lome LCP za "The Kraken").
STYLE_LEADING = {
    "solera", "reposado", "blanco", "añejo", "anejo", "single", "double", "triple",
    "seleccion", "selección", "finest", "cuban", "spanish", "heritage",
    "authentic", "original", "old", "london", "orange",
}

# Vrsta pica na pocetku HR shop naslova — nakon njih slijedi ime kuce.
CATEGORY_LEADING = {
    "calvados", "cognac", "armagnac", "vinjak", "grappa", "brandy",
    "bas-armagnac", "bas",
}

# Marketing na pocetku shop naslova; marka je zadnja znacajna rijec.
INVERTED_LEADING = {"orange", "london"}

STRIP_PREFIX = STYLE_LEADING | CATEGORY_LEADING

# Kad LCP grupa stane na ovim frazama, marka je obicno na kraju imena (Drinx redoslijed).
LCP_PHRASE_STOPS = (
    ("single", "malt"),
    ("double", "cask"),
    ("triple", "cask"),
    ("london", "dry", "gin"),
)

# Rijeci koje ne smiju biti marka kad se citaju unatrag (opis boce, ne kuca).
TAIL_NOISE = {
    "anos", "ano", "años", "years", "year", "old", "yo", "cask", "casks", "malt",
    "peated", "mizunara", "sakura", "edition", "limited", "limitada", "vol",
    "godina", "reserve", "reserva", "the", "blended", "single", "pot", "strength",
    "dry", "kiss", "dutch", "giftbox", "gift", "box", "fin", "xo", "vsop", "vs",
    "caribbean", "cask", "heritage", "limited", "edition", "anejo", "añejo",
}

TEQUILA_STYLE_PREFIX = {"reposado", "blanco", "añejo", "anejo", "extra"}

# Vezne rijeci koje DRZE ime marke na okupu: "Wray & Nephew", "Baron de
# Sigognac", "Concha y Toro", "Gold of Mauritius", "Château du Tariquet".
# Rezanje na prvoj rijeci ondje daje krnjatak ("Wray", "Baron", "Château du").
# Clanovi ("la", "el") namjerno NISU ovdje: "Hidalgo La Gitana Manzanilla" je
# Hidalgo, a ne "Hidalgo La Gitana".
CONNECTORS = {
    "&", "and", "y", "e", "de", "del", "della", "di", "du", "des", "da", "dos",
    "of", "van", "von", "zu",
}

# Najvise rijeci u imenu marke — brana protiv gutanja cijelog naziva boce.
MAX_BRAND_WORDS = 4

# Scrape repovi koji nisu dio imena.
TAIL = re.compile(
    r"\s*(?:\d+[.,]?\d*\s*%\s*Vol\.?.*|u poklon kutij.*|"
    r"\d+[.,]?\d*\s*l\b.*|MAGNUM.*)$",
    re.I,
)


def clean(name: str) -> str:
    n = html.unescape(name or "").replace("&#039;", "'")
    n = TAIL.sub("", n)
    return re.sub(r"\s+", " ", n).strip(" -–—,")


def _norm(w: str) -> str:
    return w.strip("(),.'’\"").lower()


def _namelike(w: str) -> bool:
    """Rijec koja moze biti dio imena: pocinje slovom, nije broj ni zagrada."""
    s = w.strip("(),.'’\"")
    return bool(s) and s[0].isalpha() and not s[0].islower()


def _lcp_phrase_stop(lcp: list[str]) -> bool:
    """True kad je LCP samo uvodni stil, a ne ime kuce."""
    if not lcp:
        return False
    n = tuple(_norm(w) for w in lcp)
    for phrase in LCP_PHRASE_STOPS:
        if n == phrase:
            return True
    if len(lcp) == 1 and _norm(lcp[0]) in TEQUILA_STYLE_PREFIX:
        return True
    return False


def _trailing_producer(words: list[str]) -> str | None:
    """Marka na kraju shop naslova ('Orange Kiss Brockmans' -> Brockmans)."""
    i = len(words) - 1
    while i >= 0:
        w = words[i]
        if not _namelike(w):
            i -= 1
            continue
        if _norm(w) in TAIL_NOISE or _norm(w) in GENERIC:
            i -= 1
            continue
        # Dvije rijeci s veznikom na kraju (npr. Ron Malteco, Sailor Jerry)
        if i >= 1 and _norm(words[i - 1]) in {"ron", "rhum"}:
            return " ".join(words[i - 1 : i + 1])
        if i >= 2 and _norm(words[i - 1]) in CONNECTORS and _namelike(words[i - 2]):
            chunk = words[i - 2 : i + 1]
            if len(chunk) <= MAX_BRAND_WORDS:
                return " ".join(chunk)
        # Posvojni oblik + "Reserve" ("Chairman's Reserve" u "... Chairman's Reserve 1931")
        cleaned = w.strip("(),.'’\"")
        if (
            re.search(r"['’]s$", cleaned, re.I)
            and i + 1 < len(words)
            and _norm(words[i + 1]) == "reserve"
        ):
            nxt = words[i + 1].strip("(),.'’\"")
            return f"{cleaned} {nxt}"
        return cleaned
    return None


def _strip_leading_descriptors(words: list[str]) -> list[str]:
    """Skini vodece stilske/kategorijske rijeci shop naslova."""
    i = 0
    while i < len(words) and _norm(words[i]) in STRIP_PREFIX:
        i += 1
    return words[i:] if i < len(words) else words


def _leading_brand_chunk(words: list[str], max_words: int = 3) -> str:
    take = _span_connectors(words, min(max_words, len(words)))
    chunk = list(words[:take])
    trimmed_noise = False
    while len(chunk) > 1:
        last = _norm(chunk[-1])
        next_is_noise = len(chunk) < len(words) and _norm(words[len(chunk)]) in TAIL_NOISE
        if last in TAIL_NOISE or re.match(r"^\d+(?:y|yo)$", last):
            chunk.pop()
            trimmed_noise = True
        elif re.match(r"^\d+$", last) and (trimmed_noise or next_is_noise):
            chunk.pop()
        else:
            break
    return " ".join(chunk)


def _singleton_brand(words: list[str]) -> str:
    """Jedna boca bez LCP grupe — izbjegni prvu rijec kad je kategorija/stil."""
    if not words:
        return ""

    # "Ron Quorhum" / "Ron Malteco" bilo gdje u naslovu.
    for j, w in enumerate(words):
        if _norm(w) in ("ron", "rhum") and j + 1 < len(words):
            end = _span_connectors(words, j + 2)
            return " ".join(words[j:end])

    if _norm(words[0]) in TEQUILA_STYLE_PREFIX and len(words) > 1:
        return _leading_brand_chunk(words[1:], 2)

    if _norm(words[0]) in CATEGORY_LEADING and len(words) > 1:
        rest = words[1:]
        while rest and _norm(rest[0]) in {"xo", "vsop", "vs", "v.s.o.p"}:
            rest = rest[1:]
        if not rest:
            pass
        elif len(rest) > 1 and ("." in rest[1] or _norm(rest[1]) in TAIL_NOISE):
            return _leading_brand_chunk(rest, 1)
        else:
            return _leading_brand_chunk(rest, 2)

    if words and _norm(words[0]) in {"triple", "double", "original", "single", "old"}:
        trail = _trailing_producer(words)
        if trail:
            return trail

    if _norm(words[0]) == "the" and len(words) > 1:
        take = _span_connectors(words, 2)
        if take < len(words) and take == 2:
            nxt = _norm(words[take])
            mid = _norm(words[1])
            if (
                mid in {"real", "demon's", "demons"}
                and _namelike(words[take])
                and nxt not in TAIL_NOISE
            ):
                take = _span_connectors(words, min(3, len(words)))
        return " ".join(words[:take])

    if _norm(words[0]) in INVERTED_LEADING:
        trail = _trailing_producer(words)
        if trail:
            return trail

    if _norm(words[0]) in STRIP_PREFIX:
        rest = _strip_leading_descriptors(words)
        if rest != words and rest:
            trail = _trailing_producer(rest)
            if trail and _norm(words[0]) in {"finest", "cuban", "spanish", "heritage"}:
                return trail
            return _leading_brand_chunk(rest, 3)

    if _norm(words[0]) == "royal" and len(words) > 1:
        return _leading_brand_chunk(words, 2)

    take = 2 if _norm(words[0]) in GENERIC and len(words) > 1 else 1
    return " ".join(words[: _span_connectors(words, take)])


def _span_connectors(words: list[str], take: int) -> int:
    """Prosiri odabir preko veznih rijeci ("&", "de", "y", "of"...).

    Dva slucaja: vezna rijec je zadnja uzeta ("Château du" -> + "Tariquet") ili
    je sljedeca ("Wray" + "&" + "Nephew"). Staje na svemu ostalom, pa opisni
    rep ("Overproof", "Reserva", "10 Ans") nikad ne udje u marku.
    """
    while take < len(words) and take < MAX_BRAND_WORDS:
        last = _norm(words[take - 1])
        nxt = _norm(words[take])
        if last in CONNECTORS and _namelike(words[take]):
            take += 1
        elif (
            nxt in CONNECTORS
            and take + 1 < len(words)
            and _namelike(words[take + 1])
        ):
            take += 2
        else:
            break
    return min(take, len(words))


def derive_all(names: dict[str, str]) -> dict[str, str]:
    """Marka = najdulji zajednicki prefiks svih boca koje dijele pocetak imena.

    Podatkovno umjesto rucnog popisa: "Ardbeg Corryvreckan" i "Ardbeg Uigeadail"
    dijele samo "Ardbeg", pa je to marka; "Johnnie Walker Black/Blue Label"
    dijele obje rijeci. Kad ispadne genericna rijec ("Ron"), trazi se dublje.
    """
    values = list(names.values())

    def brand_for(name: str, level: int = 1) -> str:
        words = name.split()
        if not words:
            return name
        key = tuple(_norm(w) for w in words[:level])
        group = [n for n in values if tuple(_norm(w) for w in n.split()[:level]) == key]
        if len(group) < 2:
            return _singleton_brand(words)
        split = [g.split() for g in group]
        lcp: list[str] = []
        for i in range(min(len(s) for s in split)):
            w = _norm(split[0][i])
            if all(_norm(s[i]) == w for s in split):
                lcp.append(split[0][i])
            else:
                break
        if not lcp:
            lcp = words[:1]
        if len(lcp) == 1 and _norm(lcp[0]) in GENERIC and len(words) > 1:
            return brand_for(name, level + 1)
        if len(lcp) == 1 and _norm(lcp[0]) in STYLE_LEADING and len(words) > 1:
            return brand_for(name, level + 1)
        if _lcp_phrase_stop(lcp):
            trail = _trailing_producer(words)
            if trail:
                return trail
            return brand_for(name, level + 1)
        while lcp and re.match(r"^\d", _norm(lcp[-1])):
            lcp.pop()
        if not lcp:
            return _singleton_brand(words)
        brand = " ".join(lcp)
        if _norm(lcp[0]) in {"solera", "seleccion", "selección"}:
            for j, w in enumerate(words):
                if _norm(w) in ("ron", "rhum") and j + 1 < len(words):
                    end = _span_connectors(words, j + 2)
                    return " ".join(words[j:end])
        return brand

    return {i: brand_for(n) for i, n in names.items()}


def slugify(label: str) -> str:
    """Isti slug kao `slugifyLabel` u src/data/index.ts (deep-link adresa marke)."""
    s = unicodedata.normalize("NFKD", label)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    s = re.sub(r"['‘’`]", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def slug_collisions(brands: dict[str, str]) -> list[str]:
    """Dvije marke na istom slugu = jedna je nedohvatljiva deep-linkom.

    Skoro uvijek je uzrok isto ime pisano dvojako ("Gran Patron" / "Gran
    Patron" s naglaskom) — dakle jedna kuca razlomljena na dvije marke. Ispravlja
    se u drink_brand_overrides.json, ne ovdje.
    """
    seen: dict[str, str] = {}
    out: list[str] = []
    for brand in sorted(set(brands.values())):
        slug = slugify(brand)
        if slug in seen:
            out.append(f"{slug}: {seen[slug]!r} / {brand!r}")
        else:
            seen[slug] = brand
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    overrides = {}
    if OVERRIDES.exists():
        overrides = json.loads(OVERRIDES.read_text(encoding="utf-8")).get("brands", {})

    names: dict[str, str] = {}
    for f in FILES:
        for d in json.loads((DATA / f"{f}.json").read_text(encoding="utf-8")):
            names[d["id"]] = clean(d.get("name", ""))
    coffee_ids = {
        d["id"]
        for d in json.loads((DATA / "coffees.json").read_text(encoding="utf-8"))
    }
    brands = derive_all(names)
    for cid, brand in overrides.items():
        if cid in brands:
            brands[cid] = brand
        elif cid.startswith("cf-"):
            if cid not in coffee_ids:
                print(f"override za nepostojeću kavu: {cid}", file=sys.stderr)
                return 1
            brands[cid] = brand

    collisions = slug_collisions(brands)
    if collisions:
        print("Dvije marke dijele slug (ispravi u drink_brand_overrides.json):",
              file=sys.stderr)
        for c in collisions:
            print(f"  {c}", file=sys.stderr)
        return 1

    payload = {
        "_comment": (
            "Marka pica izvedena iz imena (pica nemaju `brand` polje). "
            "Generira scripts/derive-drink-brands.py. Rucne ispravke NE upisuj "
            "ovdje nego u scripts/data/drink_brand_overrides.json — one "
            "nadjacavaju heuristiku i prezivljavaju regeneraciju. "
            "Stilska kava nema marku; imenovane mjesavine idu kroz overrides."
        ),
        "brands": dict(sorted(brands.items())),
    }
    text = json.dumps(payload, ensure_ascii=False, indent=1) + "\n"

    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("--check: drinkBrands.json nije u skladu s podacima", file=sys.stderr)
            return 1
        print(f"--check: {len(brands)} marki na mjestu")
        return 0

    OUT.write_text(text, encoding="utf-8")
    uniq = sorted(set(brands.values()))
    print(f"{len(brands)} pica -> {len(uniq)} marki ({len(overrides)} rucnih ispravki)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
