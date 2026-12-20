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
from collections import Counter, defaultdict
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
    "viña", "san", "santa", "dom", "ile", "isle", "bodega", "bodegas", "cantina",
    "finca", "clos", "marquis", "maison",
    # LCP: "Royal Salute" vs "Royal Tokaji" inace padaju na "Royal".
    "royal",
}

# Samo ove rijeci kao cijela marka = krnjatak (LCP trazi dublje).
FRAGMENT_BRANDS = GENERIC | {
    "glen", "ben", "loch", "port", "old", "wild", "red", "black", "white", "blue",
    "green", "gold", "golden", "silver", "big", "little", "king", "queen",
    "captain", "admiral", "colonel", "copper", "iron", "stone", "three", "four",
    "five", "two", "yellow", "gentleman", "sheep", "jack", "ian", "single",
    "blended", "reserve", "cask", "bourbon", "sheery", "američki", "škotski",
    "irski", "japanski", "francuski", "kubanski", "jamajčanski", "karipski",
    "domaći", "indijski", "tajvanski", "tajvai", "njemački", "njemacki",
    "slovenski", "british", "central", "spanish", "cuban", "panama", "finest",
    "authentic", "original", "v.s.o.p.", "vsop", "vs", "xo", "xxo", "small",
    "broken", "hunter", "cannabis",
}

GEOGRAPHIC_LEADING = {
    "panama", "cuba", "jamaica", "barbados", "british", "central", "spanish",
    "nicaragua", "venezuela", "martinique", "guadeloupe", "trinidad", "guyana",
}

FIRST_NAME_FRAGMENTS = {
    "jack", "jim", "john", "johnny", "johnnie", "george", "william", "robert",
    "charles", "james", "thomas", "henry", "arthur", "edward", "daniel", "samuel",
    "paul", "jean", "pierre", "michel", "henri", "louis", "francois", "don", "ian",
    "santa", "san", "saint", "st", "st.",
}

GRADE_LEADING = {
    "v.s.o.p.", "vsop", "v.s.o.p", "vs", "v.s.", "xo", "xxo", "napoleon",
}

# HR shop kategorijske riječi — nikad marka.
HR_ORIGIN_LEADING = {
    "američki", "americki", "škotski", "skotski", "irski", "japanski", "francuski",
    "kubanski", "jamajčanski", "jamajcanski", "karipski", "domaći", "domaci",
    "indijski", "tajvanski", "tajvai", "kanadski", "velški", "velski", "engleski",
    "švedski", "svedski", "njemački", "njemacki", "australijski", "novozelandski",
    "meksički", "meksicki", "kolumbijski", "venezuelanski", "peruanski", "brazilski",
    "dominikanski", "portorikanski", "talijanski", "španjolski", "spanjolski",
    "portugalski", "hrvatski", "srpski", "slovenski", "grčki", "grcki", "turski",
    "ruski", "ukrajinski", "belgijski", "švicarski", "svicarski", "austrijski",
    "nizozemski", "danski", "norveški", "norveski", "finski", "islandski", "waleski",
    "škotska", "skotska", "irska", "japanska", "američka", "americka",
}

# Nakon HR_ORIGIN često slijedi vrsta pića — ne ulazi u marku.
HR_ORIGIN_SPIRIT_TAIL = {
    "whiskey", "whisky", "viski", "rum", "rhum", "gin", "brandy", "konjak", "rakija",
    "vino", "wine", "cognac", "armagnac", "calvados", "grappa", "vinjak", "tequila",
    "bourbon", "scotch", "liker", "liqueur",
}

FRAGMENT_BRANDS |= HR_ORIGIN_LEADING | {
    "london", "peat", "six", "broody", "temple", "singapore", "irish", "velvet",
}

TYPO_CASK_PREFIX = {"sheery", "shery"}

_COMPACT_INITIALS_RE = re.compile(r"^(?:[A-Za-z]\.){2,}$")

KNOWN_EXPRESSION_BRANDS = {
    "gentleman jack": "Jack Daniel's",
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


def _norm_apos(s: str) -> str:
    return s.replace("’", "'").replace("‘", "'").replace("`", "'")


def _norm(w: str) -> str:
    return _norm_apos(w.strip("(),.'’\"")).lower()


def _norm_phrase(text: str) -> str:
    return _norm_apos(text).lower().strip()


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
        # Dvije rijeci s veznikom na kraju (npr. Ron Malteco, Sailor Jerry, Paul John)
        if i >= 1 and _norm(words[i - 1]) in {"ron", "rhum"}:
            return " ".join(words[i - 1 : i + 1])
        if i >= 1 and _norm(words[i - 1]) in FIRST_NAME_FRAGMENTS and _namelike(words[i - 1]):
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


def _is_fragment_brand(brand: str) -> bool:
    """True kad marka ne može stajati sama (Glen, Jack, Chateau de, V.S.O.P.)."""
    if not brand.strip():
        return True
    parts = brand.split()
    if len(parts) == 1:
        w = _norm(parts[0])
        if w in FRAGMENT_BRANDS or w in FIRST_NAME_FRAGMENTS:
            return True
        if re.match(r"^[a-z]\.?$", w):
            return True
        raw = parts[0].strip("(),'’\"")
        if _COMPACT_INITIALS_RE.match(_norm_apos(raw)):
            return True
        if re.match(r"^\d+\s*yo$", w, re.I):
            return True
        return False
    n = tuple(_norm(p) for p in parts)
    if n == ("chateau", "de") or n == ("château", "de"):
        return True
    if n == ("the", "famous"):
        return True
    if len(parts) == 2 and re.match(r"^\d+$", parts[0]) and _norm(parts[1]) == "yo":
        return True
    if (
        len(parts) >= 2
        and _norm(parts[0]) in HR_ORIGIN_LEADING
        and _norm(parts[1]) in HR_ORIGIN_SPIRIT_TAIL
    ):
        return True
    return False


def _strip_grade_prefix(words: list[str]) -> list[str]:
    rest = list(words)
    while rest and _norm(rest[0]) in GRADE_LEADING:
        rest = rest[1:]
    return rest


def _strip_hr_origin_prefix(words: list[str]) -> list[str]:
    if not words:
        return words
    if _norm(words[0]) in HR_ORIGIN_LEADING:
        rest = words[1:]
        while rest and _norm(rest[0]) in HR_ORIGIN_SPIRIT_TAIL:
            rest = rest[1:]
        return rest if rest else words
    return words


def _initials_leading_brand(words: list[str]) -> str | None:
    """A. H. Riise / A.H. Riise / J.W. Walker — inicijali ne smiju biti marka 'A.'."""
    if not words:
        return None
    w0_compact = _norm_apos(words[0].strip("(),'\""))
    if (
        _COMPACT_INITIALS_RE.match(w0_compact)
        and _norm(words[0]) not in GRADE_LEADING
        and len(words) >= 2
    ):
        take = _span_connectors(words, 2)
        return " ".join(words[:take])
    if len(words) < 2:
        return None
    w0 = _norm_apos(words[0].strip(".,'"))
    w1 = _norm_apos(words[1].strip(".,'"))
    if re.match(r"^[A-Za-z]\.?$", w0) and (
        re.match(r"^[A-Za-z]\.?$", w1) or w1.endswith(".")
    ):
        take = _span_connectors(words, min(3, len(words)))
        return " ".join(words[:take])
    return None


def _line_1731_brand(words: list[str]) -> str | None:
    if words and _norm(words[-1]) == "1731":
        return "1731"
    return None


def _typo_producer_brand(words: list[str]) -> str | None:
    """Shop typo 'Ablforths' → Ableforth's."""
    hay = " ".join(_norm(w) for w in words)
    if "ablforth" in hay:
        return "Ableforth's"
    return None


def _two_word_house_prefix(words: list[str]) -> str | None:
    """Poznata dvorječna kuća — Yellow Spot, Glen Moray, Sheep Dip…"""
    if len(words) < 2:
        return None
    pair = (_norm(words[0]), _norm(words[1]))
    two_word = {
        ("yellow", "spot"), ("yellow", "rose"), ("sheep", "dip"), ("port", "charlotte"),
        ("glen", "moray"), ("glen", "scotia"), ("glen", "breton"), ("glen", "fiddich"),
        ("glen", "dronach"), ("jack", "daniel's"), ("jack", "daniels"), ("ian", "macleod's"),
        ("broken", "bones"), ("hunter", "laing"), ("paul", "john"),
    }
    if pair in two_word:
        return " ".join(words[:2])
    return None


def _trim_brand_tail_words(parts: list[str]) -> list[str]:
    """Skini opisne repove koji su upali u LCP (Glen Scotia Double, Yellow Rose OUTLAW)."""
    tail = TAIL_NOISE | STYLE_LEADING | {
        "outlaw", "bourbon", "rye", "mitchell", "son", "edition", "batch", "select",
    }
    trimmed = list(parts)
    while len(trimmed) > 2 and _norm(trimmed[-1]) in tail:
        trimmed.pop()
    while len(trimmed) > 2 and _norm(trimmed[-1]) in {"&"}:
        trimmed.pop()
    return trimmed


def _cap_fixed_house(words: list[str], brand: str) -> str:
    """Neke kuće u shopu nose '… Gin' u naslovu, ali marka je jedna riječ."""
    if words and _norm(words[0]) == "drumshanbo":
        return _brand_casing_from_name(words[0], " ".join(words))
    return brand


def _polish_brand_label(brand: str) -> str:
    if brand.lower().startswith("chateau de "):
        return "Château de " + brand[11:]
    if brand.lower().startswith("chateau du "):
        return "Château du " + brand[11:]
    brand = brand.strip().rstrip(",").strip()
    # A.H. Riise / A. H. RIISE → uskladi s ostatkom kataloga (A.H. Riise).
    toks = brand.split()
    if len(toks) >= 2 and _COMPACT_INITIALS_RE.match(_norm_apos(toks[0].strip("(),'\""))):
        init = toks[0].strip("(),'\"").replace(" ", "")
        rest = " ".join(toks[1:])
        if rest.isupper():
            rest = rest[:1].upper() + rest[1:].lower()
        return f"{init} {rest}"
    if (
        len(toks) >= 3
        and re.match(r"^[A-Za-z]\.?$", toks[0].strip(".,'"))
        and re.match(r"^[A-Za-z]\.?$", toks[1].strip(".,'"))
    ):
        i0 = toks[0].strip(".,'")[0].upper()
        i1 = toks[1].strip(".,'")[0].upper()
        rest = " ".join(toks[2:])
        rest = rest[:1].upper() + rest[1:].lower() if rest.isupper() else rest
        return f"{i0}.{i1}. {rest}"
    if brand.endswith("'s") and brand.lower().startswith("ian macleod"):
        return "Ian Macleod"
    return brand


def _brand_casing_from_name(brand: str, name: str) -> str:
    """Uskladi pisanje marke s početkom imena boce (BOULARD vs Boulard)."""
    b_words = brand.split()
    n_words = name.split()
    if len(n_words) < len(b_words):
        return brand
    if tuple(_norm(w) for w in n_words[: len(b_words)]) != tuple(_norm(w) for w in b_words):
        return brand
    return " ".join(n_words[: len(b_words)]).rstrip(",").strip()


def _pick_canonical_label(candidates: list[tuple[str, int]]) -> str:
    """Odaberi jedno pisanje: bez The (osim obveznih), ne cijeli ALL CAPS."""
    for label, _ in candidates:
        if _requires_leading_the(label):
            return label
    for label, _ in candidates:
        low = label.lower()
        if low.startswith("the "):
            continue
        if not label.isupper():
            return label
    for label, _ in candidates:
        if not label.lower().startswith("the "):
            return _canonical_without_the(label)
    return candidates[0][0]


def _unify_brand_casing(brands: dict[str, str], names: dict[str, str]) -> dict[str, str]:
    """Jedna identitet-slug = jedna marka; odluči pisanje po frekvenciji u imenima."""
    tallies: dict[str, Counter[str]] = defaultdict(Counter)
    for did, brand in brands.items():
        nm = names.get(did, brand)
        key = _identity_slug(brand)
        tallies[key][_brand_casing_from_name(brand, nm)] += 1
    canon = {
        key: _pick_canonical_label(cnt.most_common())
        for key, cnt in tallies.items()
    }
    return {did: canon[_identity_slug(b)] for did, b in brands.items()}


# Registrirano ime nosi "The"; ne spajati s verzijom bez člana.
THE_REQUIRED_LOWER = frozenset({
    "the famous grouse",
    "the real mccoy",
    "the kraken",
    "the demon's share",
    "the demons share",
    "the bush rum",
    "the dead rabbit",
})

# Registrirano ime nosi "The" i ostaje cijelo (ne skraćuj na prvu riječ iza člana).
THE_REQUIRED_PREFIXES = (
    "the famous grouse",
    "the real mccoy",
    "the demon",
    "the bush rum",
    "the dead rabbit",
    "the london",
    "the peat",
    "the six isles",
    "the broody",
    "the temple",
    "the kraken",
    "the singapore",
    "the velvet",
)


def _requires_leading_the(brand: str) -> bool:
    low = _norm_phrase(brand)
    if low in THE_REQUIRED_LOWER:
        return True
    return any(low.startswith(p) for p in THE_REQUIRED_PREFIXES)


def _bare_after_the(brand: str) -> str:
    if not brand.lower().startswith("the "):
        return brand
    return brand[4:].strip()


def _extend_the_brand_take(words: list[str], take: int) -> int:
    """Proširi 'The …' dok god bi skidanje člana ostavilo krnjatak."""
    while take < len(words) and take < MAX_BRAND_WORDS:
        candidate = " ".join(words[:take])
        bare = _bare_after_the(candidate)
        if _requires_leading_the(candidate) and not _is_fragment_brand(bare):
            break
        bare_parts = bare.split()
        if len(bare_parts) == 1 and not _is_fragment_brand(bare):
            break
        if len(bare_parts) >= 2 and not _is_fragment_brand(bare):
            break
        nxt = _span_connectors(words, min(take + 1, len(words)))
        if nxt <= take:
            break
        take = nxt
    return take


def _canonical_without_the(brand: str) -> str:
    """Kanon bez vodećeg The, osim registrirano-obveznih marki / krnjataka."""
    if _requires_leading_the(brand):
        return brand
    low = _norm_phrase(brand)
    if not low.startswith("the "):
        return brand
    bare = _bare_after_the(brand)
    if not bare:
        return brand
    if _is_fragment_brand(bare):
        return brand
    return bare


def _merge_the_canonical(
    brands: dict[str, str], _names: dict[str, str]
) -> tuple[dict[str, str], int]:
    """Spoji The X i X u jednu marku (preferiraj X). Vrati broj spojenih parova."""
    labels_before = set(brands.values())
    bare_by_slug: dict[str, str] = {}
    for b in sorted(labels_before):
        if not b.lower().startswith("the "):
            bare_by_slug.setdefault(slugify(b), b)

    pairs_before = sum(
        1
        for b in labels_before
        if b.lower().startswith("the ") and slugify(b[4:]) in bare_by_slug
    )

    out: dict[str, str] = {}
    for did, b in brands.items():
        if b.lower().startswith("the ") and not _requires_leading_the(b):
            bare_match = bare_by_slug.get(slugify(b[4:]))
            if bare_match:
                out[did] = bare_match
                continue
        out[did] = b

    labels_after = set(out.values())
    bare_after = {slugify(b) for b in labels_after if not b.lower().startswith("the ")}
    pairs_after = sum(
        1
        for b in labels_after
        if b.lower().startswith("the ") and slugify(b[4:]) in bare_after
    )
    merged_pairs = pairs_before - pairs_after
    return out, merged_pairs


def _identity_slug(brand: str) -> str:
    """Slug bez vodećeg The — za detekciju duplikata (Château ≈ Chateau)."""
    s = _canonical_without_the(brand)
    return slugify(s)


def _singleton_brand(words: list[str]) -> str:
    """Jedna boca bez LCP grupe — izbjegni prvu rijec kad je kategorija/stil."""
    if not words:
        return ""

    full = " ".join(words)
    expr = KNOWN_EXPRESSION_BRANDS.get(full.lower())
    if expr:
        return expr

    line = _line_1731_brand(words)
    if line:
        return line

    typo = _typo_producer_brand(words)
    if typo:
        return typo

    initials = _initials_leading_brand(words)
    if initials:
        return initials

    words = _strip_hr_origin_prefix(words)
    words = _strip_grade_prefix(words)

    if words and _norm(words[0]) in {"bourbon", "whiskey", "whisky", "rum"}:
        words = words[1:]
    while len(words) >= 2 and re.match(r"^\d+$", words[0]) and _norm(words[1]) == "yo":
        words = words[2:]

    pref = _two_word_house_prefix(words)
    if pref:
        return _polish_brand_label(pref)

    if words and _norm(words[0]) in GEOGRAPHIC_LEADING:
        trail = _trailing_producer(words)
        if trail:
            return _polish_brand_label(trail)

    if words and _norm(words[0]) in TYPO_CASK_PREFIX:
        trail = _trailing_producer(words)
        if trail:
            return trail

    if (
        len(words) >= 2
        and _norm(words[0]) in FIRST_NAME_FRAGMENTS
        and re.search(r"['’]s$", words[1].strip("(),.'’\""), re.I)
    ):
        return " ".join(words[:2])

    if len(words) >= 2 and _norm(words[0]) == "sheep" and _norm(words[1]) == "dip":
        return "Sheep Dip"

    if (
        len(words) >= 3
        and _norm(words[0]) == "the"
        and _norm(words[1]) == "famous"
        and _norm(words[2]) == "the"
    ):
        # The Famous The Naked Grouse → Naked Grouse (sestra The Famous Grouse).
        return "Naked Grouse"

    if (
        len(words) >= 3
        and _norm(words[0]) == "the"
        and _norm(words[1]) == "famous"
        and _norm(words[2]) != "the"
    ):
        return " ".join(words[:3])

    if len(words) >= 2 and _norm(words[0]) == "the" and _norm(words[1]) == "original":
        trail = _trailing_producer(words)
        if trail:
            return _polish_brand_label(trail)
        if len(words) > 2:
            return _leading_brand_chunk(words[2:], 2)

    if len(words) >= 3 and _norm(words[0]) in {"chateau", "château"} and _norm(words[1]) == "de":
        return " ".join(words[: _span_connectors(words, 3)])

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
            mid = _norm_apos(_norm(words[1]))
            if (
                mid in {"real", "demon's", "demons"}
                and _namelike(words[take])
                and nxt not in TAIL_NOISE
            ):
                take = _span_connectors(words, min(3, len(words)))
        take = _extend_the_brand_take(words, take)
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
    brand = " ".join(words[: _span_connectors(words, take)])
    if _is_fragment_brand(brand):
        return _leading_brand_chunk(words, min(3, len(words)))
    return brand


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
    stripped_names: dict[str, str] = {}
    had_origin: set[str] = set()
    plain_first_words: set[str] = set()
    for i, n in names.items():
        w = n.split()
        s = _strip_hr_origin_prefix(w)
        stripped_names[i] = " ".join(s)
        if s != w:
            had_origin.add(i)
        elif w:
            plain_first_words.add(_norm(w[0]))

    values = list(stripped_names.values())
    all_first_words = {_norm(v.split()[0]) for v in values if v.split()}

    def brand_for(name: str, level: int = 1, from_origin: bool = False) -> str:
        words = name.split()
        if not words:
            return name
        if from_origin and (
            _norm(words[0]) not in plain_first_words or _norm(words[0]) in FRAGMENT_BRANDS
        ):
            trail = _trailing_producer(words)
            if (
                trail
                and not _is_fragment_brand(trail)
                and _norm(trail.split()[0]) in all_first_words
                and _norm(trail) != _norm(words[0])
            ):
                return trail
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
        if _is_fragment_brand(" ".join(lcp)):
            return brand_for(name, len(lcp) + 1)
        pref = _two_word_house_prefix(words)
        if pref:
            return _polish_brand_label(pref)
        lcp = _trim_brand_tail_words(lcp)
        if lcp and _norm(lcp[0]) == "the":
            end = _extend_the_brand_take(words, len(lcp))
            lcp = words[:end]
        brand = " ".join(lcp)
        if _is_fragment_brand(brand):
            return brand_for(name, len(lcp) + 1)
        if _norm(lcp[0]) in {"solera", "seleccion", "selección"}:
            for j, w in enumerate(words):
                if _norm(w) in ("ron", "rhum") and j + 1 < len(words):
                    end = _span_connectors(words, j + 2)
                    return _polish_brand_label(" ".join(words[j:end]))
        return _polish_brand_label(_cap_fixed_house(words, brand))

    return {
        i: _polish_brand_label(
            _cap_fixed_house(
                stripped_names[i].split(),
                brand_for(stripped_names[i], from_origin=(i in had_origin)),
            )
        )
        for i in names
    }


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
    brands, _the_pairs_merged = _merge_the_canonical(brands, names)
    brands = _unify_brand_casing(brands, names)
    for cid, brand in overrides.items():
        if cid in brands:
            brands[cid] = brand
        elif cid.startswith("cf-"):
            if cid not in coffee_ids:
                print(f"override za nepostojeću kavu: {cid}", file=sys.stderr)
                return 1
            brands[cid] = brand

    brands = _unify_brand_casing(brands, names)
    brands, the_pairs_merged_2 = _merge_the_canonical(brands, names)
    brands = {did: _polish_brand_label(b) for did, b in brands.items()}
    brands = _unify_brand_casing(brands, names)
    brands = {did: b.rstrip(",").strip() for did, b in brands.items()}
    total_the_pairs_merged = _the_pairs_merged + the_pairs_merged_2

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
    the_dup = sum(
        1 for b in uniq if not b.lower().startswith("the ") and f"The {b}" in uniq
    )
    print(
        f"{len(brands)} pica -> {len(uniq)} marki ({len(overrides)} rucnih ispravki); "
        f"the-merge: {total_the_pairs_merged} parova, preostalo The-duplikata: {the_dup}",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
