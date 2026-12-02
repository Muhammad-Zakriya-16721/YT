# Phase 1 critique: image sources for engineering beats

Date 2026-12-02. Labels: TESTED = I called the API from the sandbox this session; SEARCH-ONLY = only listing/headers seen; UNVERIFIED = not reached or not read. Scratch code and raw output: `/tmp/research_src/`. Relevance was judged by me from titles/descriptions only (no image was viewed). Counts are from the top 10-15 hits per query, so they are lower bounds.

## 1. Source evaluation

| Source | Key / limits (observed) | Per-item licence field | Size | Verdict |
|---|---|---|---|---|
| Wikimedia Commons | No key. Action API gave 429 on about half my calls (shared IP, `retry-after` 7-47 s); polling with 12 s backoff worked. TESTED | `extmetadata.LicenseShortName` per file; server-side filters work: `haswbstatement:P6216=Q19652` (public domain) and `incategory:"CC-Zero"` TESTED | Original up to 15000 px; mostly >=2000 | Best coverage by far for technical beats; mixed licences, so gate hard |
| Met Open Access | No key. Old `/v1/search` is retired (410, 2026-10-01); use `/v1.1/search`. `isPublicDomain=true` is NOT honoured in search (non-PD came back), `hasImages` is. TESTED | `isPublicDomain` per object (needs 1 detail call each) | primaryImage 2000-4000 px (measured from JPEG headers) | Good for prints and old views; fuzzy search |
| Rijksmuseum (new Linked Art API) | No key. Matching is exact and AND-based, titles are Dutch: English multi-word queries returned 0. TESTED | PD Mark URI per object | 3500-7500 px (IIIF info.json) | Excellent for aqueduct/bridge views, needs Dutch terms |
| Europeana | `api2demo` demo key works (shared). `reusability=open` includes CC BY and BY-SA, so filter to PDM/CC0 yourself. AND matching. TESTED | `rights[]` URI per item | `qf=IMAGE_SIZE:extra_large` (Europeana's own class, not measured by me) | Aggregates Rijks (duplicates), British Library, Leuven, Segovia; noisy |
| Library of Congress (P&P, HABS/HAER) | No key, 200 OK, `loc.gov/photos/?fo=json`. TESTED | Only "No known restrictions on publication" or, for HAER, "No known restrictions on images made by the U.S. Government; images copied from other sources may be restricted". Not an affirmative PD/CC0 statement: needs a manual-review class | JPG derivatives stop at 1024 px; larger only as TIFF master (size not given, 1600 px JPG via IIIF UNVERIFIED, my guessed IIIF URL gave 404) | Niche (postcards, Piranesi plate, HAER); fails 1600 px without TIFF |
| Smithsonian Open Access | DEMO_KEY: `x-ratelimit-limit: 10`, then 429 `OVER_RATE_LIMIT`; real key needed. TESTED partial | `media[].usage.access == "CC0"` plus width/height | up to 6000+ px | Noisy (botany specimens dominate); low value here |
| Internet Archive | No key. `advancedsearch` and IIIF info.json TESTED | `licenseurl` / `possible-copyright-status` only on some items (the 1925 Frontinus translation says "Permission Granted to Digitize") | Page scans | Book-level only. Flickr "Internet Archive Book Images": public feed gives only the latest 20, tag filters returned nothing (TESTED); Flickr API key UNVERIFIED |
| NYPL | `api.nypl.org` returned 502 from the proxy; token needed per general knowledge | UNVERIFIED | UNVERIFIED | Not evaluated |

## 2. Five sample beats

Cell = relevant AND licence-usable AND long side >=1600 px. Usable = PD/CC0 field. "BY" = CC BY or BY-SA found (usable only with credit, per the project's UNMODIFIED_ONLY rule).

| Beat | Existing (AIC, CMA, Wellcome) | Met | Rijks | Europeana | LoC | Smithsonian | Commons |
|---|---|---|---|---|---|---|---|
| Pont du Gard arches | Wellcome 2 (size not measured), AIC/CMA 0 | 4-5 | 8 | 5 (some Rijks duplicates) | 6, but 1024 px JPG | 1 | 0 PD in first 52 files; ~41 BY. 513 files in category, so PD ones may exist deeper (PD filter not run for this beat) |
| Roman concrete | 0 | 0 (3 context: vaults, Basilica of Maxentius) | 0 | 0 | 0 | 0 | 0 PD (the one PD hit is 1015 px); ~20 BY (Heerlen, "Ancient Roman concrete vault", "Roman concrete.jpg") |
| Inverted siphon | 0 | 0 | 0 | 0 | 0 ancient (HAER modern siphons as context) | 0 | 5 PD/CC0: Penhouët 1818 "Siphons renversés" (2919 px), Beaunant views (3514, 4600 CC0), Perrault siphon drawing (1671), Garon section (1645); ~6 BY |
| Groma | 0 | 0 | 0 | 0 (matched a Polish partisan unit) | 1-2 book plates, 150 px listed | 0 | 1 CC0 (MULSA, 2141x2702); ~25 BY (Deutsches Museum, Pompeii) |
| Roman road cross-section | 0 | 1 (Piranesi, Appian Way pavement) | 0 (Via Appia views only as context) | 0 | 1 (Piranesi "Surface and substrata layers", 1024 px listed) | 0 | 1 PD (same Piranesi plate, 3277x4096) |

Findings:
- Only Commons reaches the technical beats (siphon, groma, road layers). The museum APIs serve beat 1 and context pictures.
- Commons plain text search is full of noise: `groma` returns typewriters and grooming animals; PDF/DjVu book pages marked "Public domain" appear in results; filter mime to image/*.
- A "Public domain" label on Commons is not enough: `Pont du Gard, Provence (BM 1878,0713.4623).jpg` is labelled PD but is British Museum material that the project denylist blocks.
- Concrete has no PD hit >=1600 px in any source: a real gap.

## 3. Recommendation

Add in this order:
1. Wikimedia Commons (only source that moves the technical beats). Needs a BY/BY-SA policy decision, a compliant User-Agent, 12 s+ backoff on 429, caching.
2. Rijksmuseum (no key, PD Mark, 5000+ px) for aqueduct/bridge/ruin views, with Dutch query terms (`aquaduct`, `Romeinse brug`, `landmeter`).
3. Met v1.1 (CC0, large, no key) as a second museum source; query short terms, check `isPublicDomain` client-side.
Defer: Europeana (duplicates Rijks), LoC (needs a manual-review class and TIFF handling), Smithsonian (key, noisy), IA, NYPL.

Query tactics:
- Commons: search by category, not text. Discover the category with a namespace-14 search (`groma` gives `Category:Groma`, 27 files; `opus caementicium` gives `Category:Opus caementicium`, 45 files), then list members or use `incategory:"..."`. Guessed category names are often missing (`Roman aqueduct siphons`, `Roman road construction`: missing).
- Add server-side licence filters: `haswbstatement:P6216=Q19652` raised PD hits for the siphon beat (Penhouët, Beaunant) above BY-SA ones; `incategory:"CC-Zero"` works. My OR-list of PD-category names returned nothing, so do not use it (UNVERIFIED why).
- Depicts search `haswbstatement:P180=<QID>` works (Pont du Gard Q189764) but returned only BY-SA.
- Use the local-language and place name: French `aqueduc romain siphon` found Perrault and Garon drawings that the English query missed; Dutch needed for Rijks. German and Italian queries gave nothing useful.
- Shorten queries to 1-3 words (Met, Rijks and Europeana are AND/exact and return 0 on long phrases); search by named site (Beaunant, Gier, Mont-Pila) rather than generic terms.

Coverage-aware pipeline when evidence is weak:
- Score each beat on counts of relevant + licence-clear + >=1600 px candidates; define "weak" as fewer than 2 (concrete: 0, groma: 1, road: 1).
- On weak: widen once (other language, place name, category), then fall back to (a) a BY/BY-SA candidate with credit overlay shown to the user, (b) a drawn/animated diagram from the project's drawn-visuals path, (c) an explicit "no image" card.
- Never fill a technical beat with a context picture silently: label it "context, not the object".
- Log per-beat coverage in the rights record so the user sees which beats need a diagram.

Limits: relevance is title-based; Smithsonian was cut short by the demo key limit; no legal advice.
