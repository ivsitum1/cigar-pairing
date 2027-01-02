# Content license (documentation and editorial material)

Copyright (c) 2026-2027 Ivan Šitum

The documentation and original editorial content listed below are licensed
under the [Creative Commons Attribution-NonCommercial 4.0 International
License](https://creativecommons.org/licenses/by-nc/4.0/legalcode) (CC BY-NC 4.0).

You may share and adapt this material for **noncommercial** purposes only,
with attribution to Ivan Šitum and a link to the license. Commercial use
requires a separate paid licence — see [COMMERCIAL-LICENSE.md](COMMERCIAL-LICENSE.md).

## In scope (author’s own content)

- Project documentation in the repository root and under `docs/` (research notes,
  runbooks, and similar prose written for this project).
- Club and pairing editorial copy shipped in the app, including:
  - `app/src/data/dictionary.json` (definitions and explanations)
  - `app/src/data/lexicon.json` (essays and pairing language)
  - `app/src/data/bonton.json` (etiquette and host/guest guidance)
  - `app/src/data/club101.json`, `app/src/data/club.json`, `app/src/data/hrGuide.json`
  - `app/src/data/ratingPrompts.json` (rating scale and prompt copy)
  - `app/src/data/eveningArchetypes.json`, `app/src/data/giftQuestions.json`
    (user-facing question and archetype copy)
- Pairing explanations and rule commentary in `app/src/engine/` and related
  pairing notes surfaced in the UI.
- Original UI strings and help copy in `app/src/i18n/` (Croatian and English
  prose authored for this app, not third-party attributions).
- Author-written marketing and copy drafts under `marketing/` when present in
  the repository.

Editorial overrides and neutral-tone patches in `app/scripts/neutral_overrides.json`
and similar author-maintained copy files are included when they contain original
prose rather than purely structural data.

## Explicitly excluded (not covered by CC BY-NC 4.0)

The following remain outside this content licence. They stay subject to their
respective owners’ terms, fair use, or whatever rights apply to facts and
third-party materials:

- **Product images** (shop hotlinks, normalized cutouts under
  `app/public/img/products/`, and manifests `productImages.json` /
  `productImagesLocal.json`).
- **Product and catalogue data** scraped or compiled from retailers and public
  sources (cigar and drink records, prices, availability, barcodes, taxonomy
  tables, and related structured fields in `app/src/data/*.json` except the
  editorial files named in “In scope” above).
- **Brand names, product names, and trademarks** — all remain the property of
  their respective owners; this project does not grant any trademark licence.
- **Third-party materials** bundled with separate licences (for example background
  music credited under CC BY 4.0 in `app/public/music/CREDITS.md`).

Software source code is licensed under [LICENSE](LICENSE) (PolyForm Noncommercial
1.0.0), not under CC BY-NC 4.0.
