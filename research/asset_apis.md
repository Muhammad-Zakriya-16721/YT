# Asset finder: source API feasibility (live tests 2026-12-01)
Labels per WORKING_RULES: VERIFIED = I saw a live response or read the official doc/page myself this session; REPORTED = secondary; UNVERIFIED = not established. All live tests: one to a few curl calls per API from the sandbox proxy egress IP (a shared cloud IP, so a fair stand-in for Colab). Descriptive User-Agent sent. Not legal advice. Raw responses were kept in the scratchpad only.

## 1. Live test results (status codes, fields)
| Source | Endpoint tested | Result | Key fields seen (VERIFIED where a response was read) |
|---|---|---|---|
| Wikimedia Commons | commons.wikimedia.org/w/api.php (generator=search + imageinfo/extmetadata), also api.wikimedia.org/core/v1 | **429 on every call** (5 tries over ~2 min, UA with project name; header `x-envoy-ratelimited: true`, `retry-after: 3`) | No Commons response read. Field list below is from docs only: UNVERIFIED live |
| Met | /public/collection/v1/objects/247009 -> 200 JSON. /v1/search -> **410, retired 2026-10-01**; /v1.1/search?q=Roman coin&isPublicDomain=true&hasImages=true&limit=3 -> 200 `{"total":110,"objectIDs":[...]}`. Two later v1.1 search calls returned an Imperva challenge HTML page (no JSON) | Works, but intermittently blocked by Imperva bot wall | objectID, isPublicDomain, primaryImage (original), primaryImageSmall (web-large), additionalImages[], title, artistDisplayName, objectDate, creditLine, objectURL, rightsAndReproduction (empty here), accessionNumber. Image host images.metmuseum.org: HEAD 200, 4.39 MB original |
| Art Institute of Chicago | api.artic.edu/api/v1/artworks/search?q=aqueduct&query[term][is_public_domain]=true&fields=... | 200 (62,285 hits for the PD filtered 'aqueduct' query; 'Roman coin' unfiltered 133,375 = fuzzy matches) | id, title, artist_display, date_display, is_public_domain, image_id, thumbnail, copyright_notice; response `info.license_text`, `config.iiif_url` = https://www.artic.edu/iiif/2. IIIF info.json 200 (2912x2250, sizes up to 2912); /full/843,/0/default.jpg 200 |
| Cleveland | openaccess-api.clevelandart.org/api/artworks/?q=Roman coin&cc0=1&has_image=1&limit=3 | 200, total 212 | id, accession_number, share_license_status ("CC0"), title, creation_date, creators, creditline, url, copyright, images.{web,print,full}.{url,width,height,filesize} (print 3400x2974 JPG; full is 52 MB TIF) |
| Rijksmuseum (new) | data.rijksmuseum.nl/search/collection?title=aqueduct&imageAvailable=true -> 200 JSON-LD, 34 items; id.rijksmuseum.nl/200652586 (Accept: application/ld+json) -> 200 | Works, no key. **Old API www.rijksmuseum.nl/api/... and OAI at /api/oai/ -> 410** | Search returns only object URIs (`orderedItems[].id`), so 1 extra call per object. Linked Art object: identified_by (names, object number RP-F-2001-7-1623-7), produced_by, subject_of[].digitally_carried_by[].access_point = https://iiif.micr.io/jUnUJ/full/max/0/default.jpg, rights as `referred_to_by.content` = https://creativecommons.org/publicdomain/mark/1.0/ (label "Public Domain"). IIIF v3 info.json 200 (5406x4236); /full/2500,/0/default.jpg 200, 673 KB |
| Getty | data.getty.edu/museum/collection/sparql?query=... -> 200 sparql-results+json; /docs -> 302 then JS app (Nuxt) | SPARQL endpoint works, no key. REST search/IIIF details not read (docs page is JS-rendered) | No object/rights/image query run: UNVERIFIED for Pantheon-type items. Getty's collection is mostly Greek/Roman antiquities + photographs, so worth a follow-up |
| Smithsonian | api.si.edu/openaccess/api/v1.0/search?q=aqueduct&api_key=DEMO_KEY | **429 OVER_RATE_LIMIT** (shared-IP DEMO_KEY). Without key: 403 `API_KEY_MISSING` ("Get one at api.si.edu") | Not tested with a personal key. No response fields seen: UNVERIFIED |
| NGA | api.nga.gov/iiif/ -> 404 (no id). GitHub CSV raw.githubusercontent.com/NationalGalleryOfArt/opendata/main/data/published_images.csv range request -> 206 | Bulk CSV on GitHub works; nga.gov pages blocked earlier (see verify_licences.md) | CSV columns: uuid, iiifurl, iiifthumburl, viewtype, sequence, width, height, maxpixels, **openaccess** (1/0), created, modified, depictstmsobjectid. IIIF base https://api.nga.gov/iiif/{uuid}; thumb pattern /full/!200,200/0/default.jpg |
| Library of Congress | loc.gov/photos/?q=Pont du Gard&fo=json&c=3 -> 200; loc.gov/maps/?q=Petra&fo=json&c=3 -> 200; /pictures/search/...&fo=json -> 200 (older) | Works, no key | results[].id, title, date, url, image_url[] (e.g. ...1b03718_150px.jpg, ...r.jpg h=640, ...v.jpg h=1024), mime_type[], original_format, item{}, access_restricted. **`rights` field was null in the results I read**; rights text is on the item page / item.rights_advisory (not checked) |
| NYPL | api.repo.nypl.org/api/v2/items/search -> 401 "HTTP Token: Access denied" | Token needed AND docs page says: "The Repo API is being deprecated and will no longer be available starting August 1st, 2026. No public API replacement is planned at this time." | Today is after that date: treat NYPL as DEAD for API use. VERIFIED (doc text) |
| Europeana | api.europeana.eu/record/v2/search.json?wskey=api2demo&query=Pont du Gard&reusability=open&media=true&rows=3 -> 200 (158 hits); 'Roman coin' 104,616 | Works with the public demo key `api2demo` (shared, low quota; own free key via pro.europeana.eu/pages/get-api) | items[].id, title[], dataProvider[], **rights[]** (e.g. http://creativecommons.org/publicdomain/mark/1.0/ and http://creativecommons.org/licenses/by/3.0/ in a PAS coin result), edmIsShownBy[] (full image URL, here a Google/lh3 host or finds.org.uk thumbnails), edmPreview[], edmIsShownAt/guid, year, dcCreator (often null) |
| Walters | art.thewalters.org, api.thewalters.org | **403 Cloudflare challenge** (not circumvented) | UNVERIFIED. Walters data also exists on GitHub/Wikimedia per general knowledge: not checked |
| Harvard | api.harvardartmuseums.org/object | 401 "valid apikey parameter is required" | Free key needed; not tested |
| Brooklyn | brooklynmuseum.org/api/v2/ | 403 Vercel Security Checkpoint | UNVERIFIED, skipped |
| Yale (YCBA) | data.ycba.yale.edu | connection failed (000) | UNVERIFIED, skipped |
| Natural Earth | naciscdn.org/naturalearth/110m/physical/ne_110m_land.zip and 10m/cultural/ne_10m_admin_0_countries.zip, HEAD | 200 application/zip (CloudFront); the old naturalearthdata.com download URL -> 500 | Use naciscdn.org direct URLs. Last-modified of the 110m land file 2021-09-04 |
| Pleiades | pleiades.stoa.org/places/423025/json -> 200 (168 KB, has `features: []`, contributors, so geometry may sit in `reprPoint`/locations; not parsed). atlantides.org/downloads/pleiades/json/ index 200: daily `pleiades-places-YYYYMMDD.json.gz`, `-latest.json.gz` HEAD 200, 136,602,931 bytes (131 MB), Last-Modified 2026-11-30 | Works, no key | Dump is nightly. Licence: see verify_licences.md (CC BY, v3.0 per page metadata) |
| AWMC geodata | raw.githubusercontent.com/AWMC/geodata/master/README.md -> 200 | Raw README works; api.github.com contents -> blocked in this sandbox (session-scoped repo rule, not the site's fault); a guessed file path 404 | README: "ODC Open Database License"; "Cultural Data contains data on aqueducts, roads, regional names..." Exact file names not found by me |

Not testable from here: Wikimedia (see 429 below), Smithsonian with a real key, Getty rights fields, Walters, Brooklyn, Yale, Harvard key, NYPL.

## 2. Per-source feasibility
| Source | Docs | Auth / limits (VERIFIED from docs read today unless noted) | Open-only filter | Image URL / sizes | Licence + attribution fields | Non-open items in results? | Colab-like IP |
|---|---|---|---|---|---|---|---|
| Wikimedia Commons | mediawiki.org/wiki/Wikimedia_APIs/Rate_limits; foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy | No key. Rate-limit page (2026): unidentified IP-only 10 req/min; compliant-UA unauthenticated bots 200 req/min; max 3 concurrent; honour Retry-After. UA must be descriptive with contact, e.g. `CoolBot/0.0 (https://example.org/coolbot/; coolbot@example.org) generic-library/0.0`; `python-requests/x` default is non-compliant | None server-side. Filter client-side on extmetadata `LicenseShortName`/`UsageTerms` | imageinfo `url`, `thumburl` (with iiurlwidth=2500), width/height | `extmetadata`: LicenseShortName, UsageTerms, LicenseUrl, Artist (HTML!), Credit (HTML), Attribution, AttributionRequired, Copyrighted, Restrictions (field names from API docs, UNVERIFIED live) | YES, large share is BY-SA, fair-use is not on Commons but "Restrictions" (trademark, personality, etc.) exist | **At risk**: I got 429 even with a UA, probably because the sandbox IP is shared and counts toward the 10/min bucket. Colab IPs are shared too (UNVERIFIED) |
| Met | metmuseum.github.io (read) | No key; docs ask max 80 req/s. v1 search retired 2026-10-01 | `isPublicDomain=true` on search AND re-check `isPublicDomain` on the object | `primaryImage` (original, often 3000+ px), `primaryImageSmall`, `additionalImages` | creditLine, objectURL, rightsAndReproduction, artistDisplayName | Search without the flag returns non-PD | Imperva wall blocked 2 of 4 search calls: expect failures from cloud IPs. Bulk alternative: the Open Access CSV on GitHub (named in the 410 message) |
| AIC | api.artic.edu/docs | No key, anonymous 60 req/min; docs ask scrapers for 1 req/s | `query[term][is_public_domain]=true` + re-check field | Build IIIF URL: {iiif_url}/{image_id}/full/{w},/0/default.jpg; info.json gives max (2912 px here). Docs: API itself holds no image files | `copyright_notice`; data CC0, `description` CC-BY 4.0 (VERIFIED in `info.license_text`); licensing page requests a caption (verify_licences.md) | Yes, non-PD records exist (hence the filter) | Worked from the sandbox |
| Cleveland | openaccess-api.clevelandart.org | No key. No limit stated in what I read (not found) | `cc0=1` and re-check `share_license_status == "CC0"` (values CC0 / Copyrighted / Other, per changelog) | images.print 3400 px JPG (best fit), full = TIF | creditline, image_credit, copyright, url | Non-CC0 only if filter omitted | Worked |
| Rijksmuseum | data.rijksmuseum.nl/docs, /policy | No key (Search API, Linked Art, IIIF v3). Rate limit not found | None in search; read rights per object | IIIF: `/full/2500,/0/default.jpg` returned 200 | rights URI on the DigitalObject (PDM or CC0 or CC BY 4.0 where labelled) | CC BY 4.0 items exist: SAFE-with-credit | Worked (but 1 + N calls per result page) |
| Getty | data.getty.edu/museum/collection (SPARQL) | No key | UNVERIFIED | UNVERIFIED (IIIF) | UNVERIFIED | UNVERIFIED | SPARQL worked |
| Smithsonian | edan.si.edu/openaccess/apidocs (JS template page, key text not extractable by me) | Free key via api.data.gov signup (REPORTED; the 403 message said "Get one at api.si.edu"). DEMO_KEY shared and exhausted here | CC0 flag per record (`online_media.media[].usage.access == "CC0"` per general knowledge: UNVERIFIED) | UNVERIFIED | UNVERIFIED | Yes, non-CC0 records present (verify_licences.md row 2) | DEMO_KEY unusable from shared IPs: need own key |
| NGA | github.com/NationalGalleryOfArt/opendata | No key, bulk CSV + IIIF | `openaccess == 1` in published_images.csv | IIIF `/full/{w},/0/default.jpg`, `maxpixels`, width, height columns | Object metadata in objects.csv (not read) | Yes, openaccess=0 rows | CSV worked. Counts ~60k via search summary only |
| LoC | loc.gov/apis/json-and-yaml (read) | No key; rate limited, blocking when exceeded (numbers not found) | None reliable: `rights` was null. Use `fa=` facets (not tested) | image_url[]: sizes 150, 640, 1024 px in photos; maps have IIIF `pct:` URLs | None structured; read rights_advisory on item (UNVERIFIED) | YES: many items have unknown rights; URAA issue unverified | Worked |
| Europeana | pro.europeana.eu, europeana.atlassian.net (Search API doc) | Free key (pro.europeana.eu/pages/get-api); `api2demo` worked for 6 calls | `reusability=open` + `media=true`; then check `rights[]` | edmIsShownBy[] (provider-hosted, size varies) | `rights[]` URI, dataProvider, edmIsShownAt | `open` still includes CC BY and CC BY-SA, so map the rights URI | Worked |
| Harvard / Walters / Brooklyn / Yale / NYPL | | Key needed / blocked / blocked / unreachable / dead | | | | | Skip in v1 |

Maps
| Source | Access | Licence (per verify_licences.md) | Feasibility |
|---|---|---|---|
| Natural Earth | direct zips on naciscdn.org (200) | Public domain | Easy. Vector shapefile/GeoJSON; no ancient borders |
| Pleiades | nightly gz dump (131 MB) or per-place JSON | CC BY (3.0 US per metadata) | Dump for places; credit required. Do not hit per-place API in loops |
| AWMC geodata | raw files on GitHub (README read) | ODbL 1.0 | Aqueducts, roads in "Cultural Data". Keep notice; share-alike applies to the database, rendered maps are "Produced Works" (legal reading UNVERIFIED) |
| Commons maps | same API as above | per file | Same blocking risk |

## 3. Proposed architecture
**Principle:** the finder never decides "safe" from a search hit alone. Search -> candidate -> detail fetch -> licence classifier -> only then download. Default is BLOCKED.

**Unified result schema** (dataclass `Asset`): `source`, `source_id` (object ID), `title`, `creator`, `date_text`, `page_url`, `thumb_url`, `image_url_best`, `image_width`, `image_height`, `licence_raw` (exact string/URI from the API), `licence_url`, `licence_class` (SAFE / SAFE_CREDIT / UNMODIFIED_ONLY / BLOCKED / UNKNOWN), `credit_text`, `fetched_at`, `sha256` (after download), `local_path`, `notes`.

**Adapters** (one function per source: `search(q, n) -> [Asset]`, `detail(Asset) -> Asset`). Build order by what worked: AIC, Cleveland, Met (with retry/backoff and bulk CSV fallback), Rijksmuseum, Europeana, NGA (CSV), LoC (v2, manual-review class), Wikimedia (needs polite throttling + own UA + ideally logged-in/OAuth; see objections), Getty and Smithsonian after follow-up tests.

**Licence normalisation** (match on URI first, then on exact string; unknown = BLOCKED):
| Raw value | Class |
|---|---|
| CC0 1.0 / publicdomain/zero; Public Domain Mark (publicdomain/mark/1.0); Met isPublicDomain true; AIC is_public_domain true; CMA share_license_status "CC0"; NGA openaccess=1; Wikimedia "Public domain", "PD-old...", "CC0" | SAFE |
| CC BY 3.0/4.0 (Rijks CC BY 4.0, Pleiades data, Europeana CC BY) | SAFE_CREDIT (credit string must go in video description/on screen) |
| CC BY-SA any version | UNMODIFIED_ONLY (pan/zoom, crop, overlay are adaptations per verify_licences.md row 11; default off in the UI, user opt-in with warning) |
| ODbL (AWMC) | SAFE_CREDIT for rendered maps, flag share-alike for data redistribution |
| CC BY-NC*, CC BY-ND, "all rights reserved", "Copyrighted"/"Other", empty/missing, rights statements like InC, NoC-NC, unknown URI | BLOCKED |

**Known-bad blocking (defence in depth):** (1) the allowlist above: any unknown licence is BLOCKED, so Penn/Louvre/BM/Rumsey are never reached because those sources have no adapter. (2) Domain denylist applied to every `page_url`, `image_url`, `credit_text`, `dataProvider` and Europeana `edmIsShownAt`: penn.museum, upenn.edu, louvre.fr, britishmuseum.org, davidrumsey.com, rmn.fr/rmngp (substring list, case-insensitive). Europeana and Wikimedia can carry these museums' items, so this check matters there. (3) Text denylist on Wikimedia `Credit`/`Artist`/`UsageTerms`: "Penn Museum", "Louvre", "British Museum", "Trustees of the British Museum", "Rumsey", "Rmn". (4) Re-verify after download: record licence URL; refuse to write the file if class is not SAFE/SAFE_CREDIT/UNMODIFIED_ONLY.

**Download sizes:** target >= 2500 px long side. AIC: IIIF `/full/2500,/` (clamp to available width, 2912 here). Cleveland: `images.print` (3400 px). Rijks: IIIF `/full/2500,/`. Met: `primaryImage` (check width after download; some are smaller). NGA/LoC: IIIF/size lists, pick the largest <= needed. Wikimedia: `iiurlwidth=2500` thumburl (never exceeds original; flag when original < 2500 as "low-res, will blur on zoom"). Avoid TIFs (50 MB).

**Rights record** (JSON next to each file): the Asset fields + licence URL + the exact `licence_raw`, attribution text, query used, API endpoint, retrieval timestamp, adapter version, sha256, a note "not legal advice; museum disclaims third-party rights" for CMA/AIC/Met.

**Caching:** SQLite `asset_cache.db` on Drive: key = (source, query, page) with TTL 24 h for searches, 30 d for object details; files cached by sha256 and source_id; honour conditional GET (ETag/Last-Modified) where seen (Pleiades dump). Cache the licence verdict WITH the raw string so it is re-evaluated when the table changes.

**Failure modes -> behaviour:** 429/403/Imperva HTML (Met, Wikimedia, Walters): exponential backoff using Retry-After, max 3 tries, then mark source "unavailable" and carry on; never rotate IPs/UAs. JSON expected but HTML received: treat as blocked, not as "no results". 410 (retired endpoints: Met v1 search, old Rijks): adapter version pinning + startup self-test. Missing/empty licence: BLOCKED. Image smaller than 2500 px: warn. Download fail/size mismatch: retry once, else drop. Source ordering: show results from all sources, badge each.

**Test plan:** (a) daily self-test per adapter with the 5 queries ('Pantheon dome', 'Pont du Gard', 'aqueduct', 'Roman coin', 'Petra Siq'), asserting >=1 hit and parseable fields; (b) unit tests of the classifier with golden rows: every row of the table above plus negatives (CC BY-NC, empty, "Copyrighted", Louvre URL, Penn credit); each test must fail when the corresponding rule is removed (rule 11); (c) a "poisoned" fixture set: fake Wikimedia/Europeana responses carrying Penn/Louvre/BM/Rumsey credit strings must produce BLOCKED; (d) download test: file width >= 2500 where claimed; (e) Colab run of the full flow before release.

## 4. Objections to my own conclusions
1. **Wikimedia may be unusable from Colab.** The 429s came from a shared sandbox IP; a Colab IP may behave differently, or the same. Falsify: run one imageinfo call from Colab (cheapest test). Mitigation: bulk-free route via Wikimedia account/OAuth or fetch only specific file titles found via other sources; the 10 req/min IP-only tier is enough for a human-driven finder if the UA is compliant and we cache.
2. **"Works from my sandbox" is not "works from Colab".** The Met Imperva wall blocked half my calls; Colab traffic may get the same or worse. Falsify: same 5 queries from Colab. Mitigation: Met Open Access CSV for IDs plus object endpoint, or accept Met as best-effort.
3. **A licence field is not a legal guarantee.** AIC/CMA disclaim third-party rights; Europeana/Wikimedia labels come from aggregators/uploaders and are sometimes wrong; photos of 3D objects remain unsettled (verify_licences.md rows 23-25). The badge says "metadata says X", not "safe". Keep the rights record and screenshots as evidence.

## 5. Open questions
- Smithsonian: get a free key and test CC0 flag/size fields (key signup not verified by me).
- Getty: image/IIIF and rights fields via SPARQL or the JS docs page (not read).
- Wikimedia live extmetadata shapes (only docs knowledge).
- LoC: where machine-readable rights live (`rights` null in my sample).
- Rate limits not found: Cleveland, Rijksmuseum, Europeana (key tiers), LoC numbers.
- AWMC exact aqueduct/road file names (GitHub API blocked in sandbox).
- Whether Pleiades per-place JSON has geometry in this shape (got `features: []`).
- Walters, Brooklyn, Yale, Harvard key: skipped; Walters/Brooklyn bot-blocked.

## 6. Sources (all fetched 2026-12-01 unless noted)
- https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits (rate table, 2026)
- https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy
- https://metmuseum.github.io/ and 410 message at /public/collection/v1/search
- https://api.artic.edu/docs/ ; https://www.artic.edu/iiif/2/{image_id}/info.json
- https://openaccess-api.clevelandart.org/ (docs/changelog)
- https://data.rijksmuseum.nl/docs/ ; https://data.rijksmuseum.nl/search/collection ; https://id.rijksmuseum.nl/{id}
- https://data.getty.edu/museum/collection/sparql
- https://api.si.edu/openaccess/api/v1.0/ (429 / 403 messages)
- https://raw.githubusercontent.com/NationalGalleryOfArt/opendata/main/data/published_images.csv
- https://www.loc.gov/apis/json-and-yaml/ ; loc.gov/photos|maps/?fo=json
- https://api.repo.nypl.org/ (deprecation notice)
- https://api.europeana.eu/record/v2/search.json ; Search API docs on europeana.atlassian.net
- https://naciscdn.org/naturalearth/ ; https://atlantides.org/downloads/pleiades/json/ ; https://raw.githubusercontent.com/AWMC/geodata/master/README.md
- Licence background: /home/user/research/verify_licences.md
