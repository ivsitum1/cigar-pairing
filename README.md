# Cigar & Drink Pairing

PWA za sparivanje cigara i pića (rum, whisky, konjak/brandy, gin, vino, tequila, kava) s
indeksima rangiranim po kvaliteti za sipping uz cigaru.

**Live:** https://ivsitum1.github.io/cigar-pairing/ (instalabilno na mobitel, radi offline)

## Uređivačka politika: neutralno i informativno

- **Deklaracija umjesto osude.** Sve što ima dodatke ostaje na popisu; app
  jasno navodi *što* je dodano i *koliko* (izmjerene vrijednosti g/L gdje
  postoji javni izvor: Systembolaget/Alko lab, hidrometrijski testovi).
- **Ocjena unutar stila + transparentan Katalog.** `qualityScore` (1–10) je
  procjena *unutar vlastitog stila* (pairing engine). Rum/konjak u
  **Katalogu** (`Kvaliteta ↓`) koristi `catalogQualityScore` (konjak:
  usporedba preko stilova), `qualitySource` (zajednica / YouTube-kurirano iz
  `scripts/data/youtube/rum_enrichments.json` + kanala u `clubSources.json` /
  urednički MASTER / procjena) i Bayesian shrinkage kad postoji
  `scripts/output/rumratings_raw.json` (`calibrate-drink-catalog-quality.py`).
  Heurističke ocjene nose prefiks ≈ i ne smiju nadmašiti provjerene samo zbog
  cijene. Serijski pregledi (Foursquare ECS) i duplikat SKU-ovi (poklon kutije)
  se dedupliciraju u prikazu.
- **Sve je pairable.** Engine pošteno boduje spoj po tijelu/slatkoći/okusima;
  korisnik bira što voli.
- **Različita pravila po kategoriji** (prikazano u appu): rum EU ≤20 g/L
  šećera; whisky bez doslađivanja (samo E150a); konjak/armagnac šećer + E150a
  + boisé do 4% obskuracije; London Dry gin ništa nakon destilacije; vino
  sulfiti standard, fortificirana vina dodani destilat.
- Neutralne izmjene tona čuvaju se u `app/scripts/neutral_overrides.json` i
  primjenjuju s `python scripts/apply-neutral-overrides.py` (pokrenuti nakon
  svake regeneracije iz Excela).

## Struktura

- `app/` — Vite + React + TS + Tailwind PWA
  - Hash-routing s deep-linkovima: `#/pairing/cigar/<id>` i `#/pairing/drink/<id>`
    otvaraju pairing s odabranom stavkom (dijeljivi linkovi, back tipka radi);
    `#/shopping/gift` je poklon u pet pitanja (cigara, boca ili kombinacija,
    s cijenom u trgovini u blizini; razredi do 20 / 20–40 / 40–60 / 60–100 €).
    Kombinacija cigare i pića izlazi samo iznad 80 % slaganja; kad u traženoj
    kategoriji nema pogotka, prijedlog prelazi na najbližu susjednu (whisky →
    brandy → rum → vino) prije nego što dira budžet ili oblik poklona
  - `src/data/*.json` — indeksi (615 rum, 1006 whiskyja, 233 brandy/grappa, 298 gin,
    124 vina, 76 tequila, 50 kava, 13 digestiva, 3293 cigara);
    build ih dijeli u odvojene chunkove (`data-cigars`, `data-whiskies`, `data-rums`…) radi
    paralelnog downloada i boljeg cachea
  - **ID-jevi se nikad ne brišu.** Kolekcija i dnevnik žive u `localStorage` i
    ključaju na te ID-jeve, pa uklonjen zapis tiho osiroti korisnikove oznake.
    Kad se linija preimenuje ili razdvoji, nasljednik ide u `drinkIdAliases.json`
    odnosno `cigarIdAliases.json`; `drinkIdRegistry.json` + testovi to čuvaju
  - Personalizacija: ocjene iz dnevnika lokalno naginju prijedloge (±5 bodova,
    s objašnjenjem); filter prilike (jutro/poslijepodne/večer); s pairing rezultata
    **Zabilježi večer** sprema spoj u dnevnik i može označiti stavke kao probane;
    cigare s heuristički izvedenim profilom nose oznaku "procijenjeni profil"
  - `scripts/seed/whiskies_classics_seed.json` — klasici koje allez/ecuga ne drže
    (Talisker 10, Ardbeg 10, Springbank 10, bourboni…); nakon regeneracije iz
    Excela vrati ih s `python scripts/merge-extras.py`
  - `src/data/wines.json` — vino po istom principu punoće (porto, sherry,
    madeira, prošek, puna/srednja crna, bijela, pjenušava, desertna); HR cijene
    (Vivat/Miva/Vrutak/vinoteke), približne označene `priceApprox` (124 zapisa;
    regeneracija: `python scripts/expand-wines.py`)
  - `src/engine/` — rule-based pairing engine s objašnjenjima (kalibracija u `rules.ts`)
  - **`scripts/pipeline.py` — orkestrator: vrti korake regeneracije ispravnim
    redoslijedom i staje na prvoj grešci** (`--category rum|whisky|brandy|gin|tequila|cigars|all`,
    `--scrape` za osvježenje kataloga, `--from <skripta>` za nastavak nakon ručne
    kalibracije Excela, `--list` za pregled koraka); ručno nabrajanje ispod ostaje
    kao referenca
  - `scripts/excel-to-json.py` — regenerira rums.json + shopping.json iz lokalnog Excela
  - `scripts/scrape-rumratings.py` + `scripts/compare-rumratings.py` — ocjene zajednice s
    rumratings.com i usporedba s našim `qualityScore` (po bodu i po rangu); izvještaj
    `scripts/output/rumratings_report.md` nosi i kandidate za katalog te izvorne citate
    za Club/Bonton (**prerada obavezna, ne doslovno**). Runbook:
    `docs/superpowers/plans/2026-08-20-rumratings-crosscheck.md`
  - `scripts/export-serve-corrections.py` + `scripts/fix-excel-data.py` — ispravni podaci za Excel Serviranje + Cigare
  - `scripts/scrape-whisky-catalog.py` — scrape allez.hr + ecuga.com → whisky_catalog_raw.json
  - `scripts/build-whisky-excel.py` — gradi Whisky_Kolekcija_Checklist.xlsx iz raw kataloga
  - `scripts/excel-to-whisky-json.py` — regenerira whiskies.json iz whisky Excela
  - `scripts/scrape-brandy-catalog.py` — scrape allez.hr + ecuga.com → brandy_catalog_raw.json
  - `scripts/build-brandy-excel.py` — gradi Konjak_Brandy_Checklist.xlsx iz raw kataloga
  - `scripts/excel-to-brandy-json.py` — regenerira brandies.json iz brandy Excela
  - `scripts/scrape-gin-catalog.py` / `build-gin-excel.py` / `excel-to-gin-json.py` — gin pipeline
  - `scripts/scrape-tequila-catalog.py` / `build-tequila-excel.py` / `excel-to-tequila-json.py` — tequila pipeline
  - `scripts/scrape-drinx-catalog.py` — scrape drinx.hr (rum/whisky/gin/tequila/cognac/armagnac) → `output/drinx_catalog_raw.json`
  - `scripts/match-drinx-drinks.py` — spoji Drinx SKU s postojećim pićima (`--apply` piše `priceUrl`/`priceEUR`/`shopHR` kad AlleZ/Ecuga nemaju product URL)
  - `scripts/ingest-drinx-gaps.py` — doda pairing-relevantne nove boce (€28–220, 0.7 L) + `drinkIdRegistry.json`
  - `scripts/script_io.py` — UTF-8 stdout/stderr za Windows konzole (`configure_stdio`)
  - `scripts/calibrate-master.py` — agent kalibracija MASTER sheetova (gin/tequila/brandy)
  - `scripts/enrich-cigars.py` — vitole/cijene/linkovi iz humidor.hr scrape podataka
  - `scripts/profile-cigars.py` — obogaćuje cigare bez profila (prazan flavorTags →
    izvodi snagu/tijelo/wrapper/okuse iz wrappera, marke i bilješki)
  - `scripts/merge-leaf-details.py` — vezni list i punjenje (sorta + podrijetlo) iz
    `neptune_raw.json` i `cigarworld_flavor_raw.json`; popunjava samo prazno,
    `--check` je CI gate, `--dry-run` ispisuje što bi upisao
  - `scripts/attach-product-images.py` — nađe adrese fotografija kod dućana → `src/data/productImages.json`
  - `scripts/fetch-product-images.py` — preuzme te slike u `scripts/output/product-images/raw/` (git-ignorirano)
  - `scripts/normalize-product-images.py` — makne im podlogu i spremi WebP u
    `public/img/products/` + popis u `src/data/productImagesLocal.json` (traži Pillow)
  - `scripts/dedupe-data.py` — uklanja duple ID-jeve nakon regeneracije (pokreni zadnje)
  - `scripts/build-world-outline.mjs` — generira `src/data/world_outline.json`
    (monokromni atlas za Club kartu) iz Natural Earth land TopoJSON-a
  - `scripts/export-indexes.py` — generira `*_Index.xlsx` u root (git-ignorirano)
  - **Redoslijed nakon regeneracije cigara:** `enrich-cigars.py` → `profile-cigars.py`
    → `dedupe-data.py` → `npm test`
  - **Club** (`src/pages/ClubPage.tsx`) — citat dana, činjenice, kviz, karta zemalja + urednički slojevi (redoslijed na indexu):
    1. **101** (`club101.json`) — kurikulum: cigare, pića, pribor, savjeti (33 lekcije u 4 trake)
    2. **Leksikon** (`lexicon.json`) — jezik degustacije i pairing mostova (9 unosa, uklj. gin-koktel most)
    3. **HR vodič** (`hrGuide.json`) — kupnja i dostupnost u HR (7 poglavlja)
    4. **Arhetipovi** (`eveningArchetypes.json`) — stilske slike večeri (6 eseja)
    5. **Bonton** (`bonton.json`) — manire za stol (10 poglavlja; rukopis se ne rewrita u rolloutu)
    - Rotirajući sadržaj: `club.json` (83 činjenice, 80 kviz pitanja)
    - **Kupi vs Traži online:** `src/lib/drinkBuyLink.ts` prikazuje **Kupi** samo kad URL izgleda kao stranica *tog* proizvoda (slug↔ime, bez kategorijskih `/katalog/` linkova); inače **Traži online**. Root cause fuzzy matcha u pipelineu dokumentiran u `docs/superpowers/plans/2026-07-17-content-rollout.md` (Task 0 runtime safeguard; Task 1b stroži match kasnije).
    - **Redoslijed content valova** (kurirane bilješke + `cigarHint` u katalogu): rum MASTER → whisky klasici → fortificirana vina/sherry → brandy/XO i HR vinjak → cigare s `profileEstimated` (vidi brainstorm spec).
- **OCR** (`src/lib/ocrEngine.ts`, `components/OcrScan.tsx`) — fotografiraj
  etiketu/prsten ili račun: `tesseract.js` za etikete, `@paddleocr/paddleocr-js`
  za račune (bolji na termalnim tablicama), pa `lib/receiptParse.ts` složi
  stavke u batch „Imam".
  - OCR bundle je **lazy** (~10,9 MB) — povuče se tek na prvu upotrebu, nije u
    prvom učitavanju ni u SW precacheu. Modeli se dohvaćaju s jsDelivr /
    HuggingFace / ModelScope i keširaju (`ocr-models`, CacheFirst, 30 dana) —
    app je offline-first za vlastite podatke, ali ne i za OCR modele.
- `backend/` — **neobavezan lokalni FastAPI servis** (port 8787) za jači OCR
  računa (PaddleOCR) i vizualno prepoznavanje prstena cigare. Nije dio deploya:
  PWA ga zove samo ako je postavljen `VITE_OCR_API_URL`; bez toga (zadano na
  GitHub Pagesu) koristi ugrađeni paddleocr-js. Vidi `backend/README.md`.
- Prijava Google računom u „Dojmovi za katalog" — **neobavezna i zadano
  ugašena**. Bez `VITE_GOOGLE_CLIENT_ID` se nigdje ne nudi i Googleova skripta
  se ne učitava. Služi samo da potpis istog čovjeka ostane isti s više uređaja
  (u repo ide haš, e-mail nikad). Nije provjeren identitet — vidi
  `docs/google-prijava.md`.
- `docs/brand/` — znak i pravila korištenja (`LOGO.md`). Sve ikone, SVG-ovi i
  `app/src/components/brandArt.ts` su **ispis** skripte
  `python docs/brand/generate_logo_assets.py` — ne uređivati ručno; geometrija
  se mijenja u skripti. Odbačeni smjerovi: `docs/brand/LOGO_BRAINSTORM.md`.
- Deploy: push na `master` → GitHub Actions → GitHub Pages

## Podaci o kolekciji (imam / probao / ocjene / dnevnik)

Spremaju se **lokalno u pregledniku** (localStorage), po uređaju. Backup:
Kolekcija → Export/Import JSON. Nema accounta ni slanja podataka ikamo.

### Dojmovi više ljudi → natrag u katalog

Snagu i tijelo katalog za velik dio linija samo procjenjuje. Jedini izvor koji
ne procjenjuje nego zna je onaj tko je cigaru popušio, a app koristi više ljudi.
Put od pušenja do kataloga ide ovako:

1. Nakon zabilježene večeri app pita **„Kako ti je sjela?”** — snaga i tijelo,
   jednom po liniji. Ocjena odmah nadjačava katalog *na tom uređaju* i mijenja
   preporuke (`store/tasteProfile.ts`).
2. Kolekcija → **Dojmovi za katalog** skuplja sve ocjene s uređaja, traži potpis
   i otvara **već popunjenu GitHub prijavu**. App je statična stranica i nema
   gdje čuvati ključ, pa ne piše u repo sama — prijavu šalje čovjek, pod svojim
   imenom. Tko nema GitHub račun, kopira isti tekst i pošalje ga kako mu drago.
3. U repou, sve prijave odjednom:

   ```bash
   cd app
   python3 scripts/fetch-taste-reports.py     # pokupi s GitHuba (oznaka „dojmovi")
   python3 scripts/apply-taste-reports.py
   ```

   `fetch-taste-reports.py` koristi `gh` ako je instaliran (radi i za privatni
   repo), inače `GITHUB_TOKEN` iz okoline, inače ide bez prijave — javni repo
   tada dopušta 60 zahtjeva na sat. Ništa ne piše na GitHub: prijavu zatvara
   čovjek kad provjeri diff. Za pojedinačnu prijavu ili tekst koji je stigao
   mimo GitHuba postoji ručni put:

   ```bash
   python3 scripts/import-taste-report.py prijava.md   # ili < stdin
   ```

   Dojmovi se upisuju u `src/data/tasteReports.json` (po osobi i cigari; novija
   ocjena iste osobe zamjenjuje stariju, ocjena drugoga stoji uz nju), a
   `apply-taste-reports.py` ih primjenjuje na
   `cigars.json`: kad istu cigaru ocijeni više ljudi uzima se prosjek, remi
   prema gore, a zapis dobiva `strengthFromTasting` s brojem ocjenjivača i
   prestaje biti `profileEstimated` — pa ga spajanja iz trgovina više ne diraju.

`apply-taste-reports.py --check` je blokirajući CI gate, pa se katalog i
zapisani dojmovi ne mogu tiho razići.

### Plan za kasnije: cloud sync (faza 2)

Kad zatreba sync mobitel ↔ računalo:

1. Supabase free projekt (EU regija), tablica `collections(user_id uuid pk, data jsonb, updated_at)`.
2. Auth: e-mail magic link (`@supabase/supabase-js`), bez lozinki.
3. `store/collection.ts` dobiva sync sloj: localStorage ostaje offline cache
   (source of truth offline), push na svaku promjenu (debounce), pull + merge
   (last-write-wins po stavki) na login/fokus.
4. UI: sekcija "Račun" na stranici Kolekcija (prijava/odjava/status syncanja).
5. Export/Import ostaje kao backup neovisan o cloudu.

## Napomene

- Online prodaja duhana u HR nije dozvoljena — linkovi na cigare su referentni
  (humidor.hr prikazuje cijene po vitoli; havana-cigar-shop.com ima age-gate).
- **Trgovine po regiji** (`app/src/data/shops.ts` — jedini izvor istine):
  HR = The Humidor + Havana Cigar Shop, uz Tobacco Peticu i Aficionado kao
  dućane bez web kataloga (`walkIn` — bez linka po proizvodu);
  EU = CigarWorld (cigarworld.de/en);
  USA = Holt's + Cigars Daily. Filter u Katalogu/Pairingu (**Sve · HR · EU · USA**;
  zadano **Sve** = bez filtera → sve cigare, sortirano) mijenja i popis cigara i
  prikazane trgovine. Detalj cigare grupira linkove po regiji; HR daje izravan link
  na proizvod gdje postoji, EU/USA vode na pretragu po nazivu. HR cijena je jedina
  scrapana pa se prikazuje i u "Sve"; EU/USA nemaju cijenu (ne izmišlja se broj).
  Detaljan popis: **Katalog → Trgovine** (`docs/shops-by-region.md`).
- **Whisky: zemlja → škotska regija** (`app/src/lib/scotchRegion.ts`,
  `app/src/data/whiskyRegions.json`). Kartica whiskyja ima red **Zemlja** (s brojem boca),
  a kad je odabrana Škotska otvara se drugi red — **Regija**: Speyside, Islay, Highlands,
  Otoci, Campbeltown, Lowlands. Regija se ne drži kao zasebno polje nego se izvodi iz
  `region` niza ("Orkney, Škotska" → `islands`); blendovi (`Škotska (blend)`) i nezabilježeno
  `Škotska` namjerno ostaju bez regije — blend miješa više njih. Pet je regija službeno
  (Scotch Whisky Regulations 2009); **Otoci su praksa, ne propis** — zakonski su dio Highlanda,
  a kartica to izrijekom kaže. Uz odabranu regiju ide objašnjenje (sažetak + „Više o regiji"),
  a uz odabranu vrstu jedan redak pouke; duga verzija je lekcija **Klub 101 → Pića →
  „Škotske regije: karta okusa"**.
- **Link mora pripadati odabranoj vitoli** (`app/src/lib/vitolaLinkMatch.ts`):
  `regionLinks` na razini linije nose jedan scrapani proizvod (npr. CigarWorld „Bellas Artes
  Maduro Gordo”), pa su prije sve vitole te linije otvarale istu — krivu — vitolu i nasljeđivale
  njenu cijenu (1416 od 3372 nasljeđivanja u katalogu). Uz to je i sam scrape znao vitoli
  pripisati sestrinski proizvod (Robusto → Toro; 331 od 4884 linkova) — to se čisti jednom, na
  ulazu (`sanitizeVitolaLinks` u `src/data/index.ts`): ako linija ima product URL te vitole na
  istom hostu (`sourceUrls`), link se zamijeni njime i **cijena otpada** (pripadala je drugom
  proizvodu); inače link otpada. Što ostane bez linka postaje **pretraga koja nosi ime odabrane
  vitole**. Stranica cijele linije (Holt's `all-cigar-brands/…`) ostaje, ali je označena
  „stranica linije” i bez cijene — ista je za svaku veličinu.
- Cijene pića: točni linkovi na allez.hr/ecuga.com gdje postoje (rum, whisky i brandy iz Excel
  kataloga), inače fallback na pretragu. **„Gdje kupiti”** prikazuje izravni shop link samo kad
  URL izgleda kao stranica *tog* proizvoda; inače „Traži online” (fuzzy match kataloga inače
  često veže krivi SKU ili kategoriju — to je posebno vidljivo u Shopping → Praznine).
- **Trgovine pićem po regiji** (`app/src/data/drinkShops.ts` — jedini izvor istine):
  potvrđenu stranicu boce ima trećina zapisa (313/963; vino 2/124, rum 42/321), pa detalj
  boce slaže police **HR → Europa → SAD → svjetski cjenik → web**. HR: potvrđena stranica
  (*izravno*) → najviše dvije pretrage po nazivu (Tipsy, Cugaklik) → najviše jedan katalog
  (allez.hr, ecuga.com, Roto, Vrutak, Vivat). EU: The Whisky Exchange; SAD: Total Wine —
  jedine dvije kojima znamo endpoint pretrage, ostale se ne dodaju jer se URL **ne izmišlja**.
  Kad boce nema ni na jednoj potvrđenoj polici, zadnji gumb je **Google pretraga** — prije je
  na njeno mjesto išao zid kataloških linkova na kojima te boce nema.
  Uz svaku regiju piše koliko app zna: *potvrđena stranica boce* / *orijentir — provjeri
  zalihu* / *nemamo podatak*. EU nasljeđuje HR (Hrvatska je u EU), za SAD se ništa ne
  pretpostavlja. `shopHR` je urednička napomena, pa ostaje orijentir osim kad ista trgovina
  ima potvrđenu stranicu proizvoda.
  Detaljno: **[docs/drink-shops-hr.md](docs/drink-shops-hr.md)**.
- **Sortiranje u Katalogu** je tri-stanje: prvi klik zadani smjer (cijena uzlazno, ocjene
  silazno), drugi klik obrnuti smjer, treći gasi sortiranje i vraća zadani poredak kartice
  (`app/src/lib/sortToggle.ts`).

## Whisky indeks (pipeline)

Isti model kao rum: puni shop katalog u Excelu + kurirani **MASTER Ocjene** za app.

| Artefakt | Lokacija | Broj stavki |
|----------|----------|-------------|
| Raw scrape | `app/scripts/output/whisky_catalog_raw.json` | ~1098 |
| Excel (lokalno, git-ignorirano) | `Whisky_Kolekcija_Checklist.xlsx` | 7 sheetova |
| App JSON | `app/src/data/whiskies.json` | 274 (MASTER) |
| Export | `Whisky_Index.xlsx` | 274 |

**Sheetovi u Excelu:** Katalog allez+ecuga, Svi viskiji (rang), MASTER Ocjene,
Po tipu (kupnja), Serviranje + Cigare, Kolekcija (plan), Vodič (sažetak).

```powershell
cd app
python scripts/scrape-whisky-catalog.py    # osvježi allez + ecuga katalog
python scripts/build-whisky-excel.py       # gradi/ažurira Whisky_Kolekcija_Checklist.xlsx
# ručna kalibracija MASTER / Po tipu u Excelu (po potrebi)
python scripts/excel-to-whisky-json.py     # regenerira whiskies.json
python scripts/merge-extras.py             # vrati seed dodatke (klasici, grappe)
python scripts/apply-neutral-overrides.py  # neutralni ton + splitovi
python scripts/localize-detail-fields.py   # dvojezicni additiveDetail/cigarHint
python scripts/export-indexes.py           # Whisky_Index.xlsx
npm test
```

Izvori: [allez.hr/shop/whiskey](https://allez.hr/shop/whiskey),
[ecuga.com/katalog/whisky](https://ecuga.com/katalog/whisky) (+ podkategorije).
Flavoured stavke ulaze u app s jasnom deklaracijom (liker/spirit drink) i
ocjenom unutar vlastitog stila — vidi Uređivačka politika.

## Brandy indeks (pipeline)

Isti model kao rum/whisky: puni shop katalog u Excelu + kurirani **MASTER Ocjene** za app.

| Artefakt | Lokacija | Broj stavki |
|----------|----------|-------------|
| Raw scrape | `app/scripts/output/brandy_catalog_raw.json` | ~128 |
| Excel (lokalno, git-ignorirano) | `Konjak_Brandy_Checklist.xlsx` | 7 sheetova |
| Seed (ručne ocjene) | `app/scripts/seed/brandies_seed.json` | 41 |
| App JSON | `app/src/data/brandies.json` | 84 (MASTER) |
| Export | `Konjak_Brandy_Index.xlsx` | 84 |

**Sheetovi u Excelu:** Katalog allez+ecuga, Svi brendiji (rang), MASTER Ocjene,
Po tipu (kupnja), Serviranje + Cigare, Kolekcija (plan), Vodič (sažetak).

```powershell
cd app
python scripts/pipeline.py --category brandy --scrape
# ili korak po korak:
python scripts/scrape-brandy-catalog.py
python scripts/build-brandy-excel.py
python scripts/calibrate-master.py --category brandy
python scripts/excel-to-brandy-json.py
python scripts/export-indexes.py
npm test
```

Izvori: [allez.hr/shop/cognac-calvados-armagnac](https://allez.hr/shop/cognac-calvados-armagnac),
[allez.hr/shop/absinthe-brandy-grappa-sake](https://allez.hr/shop/absinthe-brandy-grappa-sake),
[ecuga.com/katalog/spirits-and-liqueurs/cognac](https://ecuga.com/katalog/spirits-and-liqueurs/cognac).
Grappa/pisco/absinthe/likeri koji uđu u app nose jasnu deklaraciju kategorije
i neutralnu ocjenu unutar vlastitog stila.
HR vinjak (Badel itd.) zadržava se iz seed datoteke i može ostati bez shop linka.

## Gin indeks (pipeline)

Isti model: scrape allez+ecuga → Excel MASTER → agent kalibracija → `gins.json` (merge sa seedom).

```powershell
cd app
python scripts/pipeline.py --category gin --scrape
```

Izvor: [allez.hr/shop/gin1](https://allez.hr/shop/gin1). Flavoured/pink/sloe/RTD ostaju u Katalogu, ne u MASTER-u.

## Tequila indeks (pipeline)

```powershell
cd app
python scripts/pipeline.py --category tequila --scrape
```

Izvor: [allez.hr/shop/tequila-mezcal](https://allez.hr/shop/tequila-mezcal).
Mixto/aromatizirano van MASTER-a; mezcal u MASTER samo uz quality ≥ 7.

## Fotografije proizvoda (cigare i boce)

Kartica cigare i kartica boce nose fotografiju proizvoda uz naziv. Slike su
dućanske (`attach-product-images.py` ih poveže s katalogom u
`productImages.json`) — ništa se ne izmišlja.

**Dva sloja, jedan odgovor.** `productImages.json` drži adresu kod dućana i
njime app radi i bez ijedne obrađene slike. `productImagesLocal.json` drži
obrađene, u `public/img/products/`. `lib/productImage.ts` bira: obrađena ako
postoji, inače dućanska. Obrada zato može stati na pola, a kartica i dalje ima
sliku.

**Problem koji rješava obrada.** Svaki dućan snima na svojoj podlozi: Humidor i
CigarWorld na bijeloj, Neptune često na crnoj, Allez na smeđem drvu. Poredane u
istoj kartici izgledaju kao da su iz tri različite aplikacije.

**Rješenje.** Podloga se ne prebojava u jednu boju nego se **miče** — postaje
prozirna, pa slika sjedne na pozadinu koju crta sama aplikacija. Ujednačenost je
time posljedica, a ne pogađanje nijanse: promijeni li se tema kartice, slike idu
za njom bez ponovne obrade.

Podloga se čita s vijenca piksela uz rub slike (proizvod je u sredini). Miču se
samo pikseli koji su boje podloge **i** povezani s rubom — zato bijeli natpis na
cigari preživi bijelu podlogu umjesto da ostane rupa. Fotografija bez jednolične
podloge (ruka, stol, ambijent) se **ne** reže: dobiva oznaku `framed` i prikazuje
se u okviru. Uz izrez ide i blago poravnanje svjetline, pa podsvijetlo i
presvijetlo snimljen proizvod ne odskaču jedan od drugoga.

```powershell
cd app
pip install Pillow
python scripts/fetch-product-images.py --kind cigars   # traži mrežu, radi lokalno
python scripts/fetch-product-images.py --kind drinks
python scripts/normalize-product-images.py             # obrada + popis za app
```

Originali ostaju u `scripts/output/product-images/raw/` i **ne idu u git** (tuđe
fotografije u punoj veličini). U repo ulazi samo obrađeni WebP u
`public/img/products/` i popis `src/data/productImagesLocal.json`.

Obrađena slika prikazuje se bez plohe iza sebe (podloge više nema), a
neobrađena zadržava tamnu zaobljenu plohu koja tuđu pozadinu drži unutar
jednog oblika. Okvir je u oba slučaja jednake veličine, pa visina kartice ne
ovisi o tome je li obrada pokrenuta.

## License

**Copyright (c) 2026-2027 Ivan Šitum**

| Material | Licence |
|----------|---------|
| Software (app, scripts, backend) | [PolyForm Noncommercial 1.0.0](LICENSE) — noncommercial use only |
| Documentation and author’s editorial content | [CC BY-NC 4.0](LICENSE-CONTENT.md) |
| Commercial use of either | Paid licence — [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md) |

**Third-party exclusion:** Product photographs, scraped or compiled product
catalogue data (prices, SKUs, availability, and similar fields), brand names,
and trademarks belong to their respective owners and are **not** licensed under
the terms above. This repository may contain those materials for reference and
pairing convenience; clearing rights for redistribution or commercial use is
your responsibility.

Background music in the app is credited separately (CC BY 4.0, Kevin MacLeod);
see `app/public/music/CREDITS.md`.
