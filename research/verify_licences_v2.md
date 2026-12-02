# Licence verification v2 (2026-12-02). Not legal advice.
O = OPENED (fetched by me), S = SEARCH-ONLY, U = UNVERIFIED. Adds to / corrects `verify_licences.md`, `asset_apis.md`.

## 1. Creative Commons: video, ShareAlike, credit
- O No CC FAQ entry covers video/slideshow/YouTube. Closest: adaptation "depends primarily on the applicable copyright law" (creativecommons.org/faq/).
- O Collections: CC licences "allow licensed material to be included in collections such as ... broadcasts ... this does not change the license applicable to the original material" (FAQ). No adaptation means "not required to apply a ShareAlike-license to your overall work"; adaptation vs collection is "one of the trickiest concepts ... few definitive rules" (CC Certificate unit 4.4).
- O BY-SA 3.0 code: a "Collection" needs the Work "included in its entirety in unmodified form"; "Adaptation ... includes cinematographic adaptations". 4.0 wiki (4.0/ShareAlike): SA covers adaptations only, but applies where works are "so closely tied ... the whole constitutes an Adaptation"; treating images in film like music "synching" was not adopted.
- O CC attribution best practices: a change that is not "a purely mechanical change or a simple crop/excerpt that keeps the original message undistorted" is "a new adaptation". BY 4.0 s2(a)(4): format/technical changes "never produce Adapted Material".
- O YouTube licence choices: standard or CC BY only (support.google.com/youtube/answer/2797468). A BY-SA adaptation cannot be released under SA by that setting.
- **Safest reading:** whole unmodified image = collection. Crop, pan/zoom, drawn annotation = adaptation of that image; whether the whole video is one is unsettled. **Keep BY-SA blocked.** `asset_apis.md` class UNMODIFIED_ONLY is moot (every image is zoomed): treat as BLOCKED.
- O BY 4.0 s3(a)(1)-(2): creator, copyright notice, licence notice, disclaimer notice, URI "to the extent reasonably practicable", "indicate if You modified" (FAQ example: "cropped a photo"), "any reasonable manner based on the medium, means, and context". FAQ: a link to where attribution lives can suffice. CC never says a description alone is enough or not. Its video example credits "both in the description box and in the video itself". BY 3.0 s4(b): title required; if a credits list exists, credit sits there "at least as prominent as" others. **Safest: on-screen text AND description with links.**
- O CC0/PDM need no credit; PDM "is not legally operative" (FAQ): a label, not a grant.

## 2. Wikimedia Commons
- O "no warranty regarding the copyright status or correctness of licensing terms"; credit the creator, not the uploader (Commons:Reusing_content_outside_Wikimedia). No video guidance there.
- O Live extmetadata for a PD-Art file gave only `LicenseShortName: "Public domain"`, `Copyrighted: "False"`, `Restrictions: ""`; Artist/Credit are HTML. The label hides the PD template.
- O Templates: PD-old "deprecated ... should not be used for new uploads". PD-US "might not be in the public domain outside of the United States". PD-self is the uploader's own release, not a check. PD-Art is "a rare exception to the usual Commons rule that all images must be free both in the US and in the source country"; COM:PDARTREUSE: local law may restrict reuse (UK, Spain, Nordics), "at your own risk".
- O Limits (mediawiki.org/wiki/Wikimedia_APIs/Rate_limits, "new in 2026 ... subject to change"): no-contact IP 10 req/min; compliant-UA bot 200 req/min; max 3 concurrent; honour Retry-After; without it "wait at least five seconds, or implement exponential back-off". Robot policy: Action API 1 concurrent, <5 req/s; media max 2 concurrent, 25 Mbps. Etiquette: `maxlag=5`, pause >=5 s on lag error, serial requests. UA: `CoolBot/0.0 (https://example.org/coolbot/; coolbot@example.org) generic-library/0.0`; default `python-requests/x` may be blocked.
- O Observed here: 429 `retry-after: 12`; same call 20 s later returned 200.

## 3. Rijksmuseum, Met
- O Rijks policy (data.rijksmuseum.nl/policy/): data "can be freely used, including for commercial purposes"; PD/CC0 shown under the copyright notice; CC BY 4.0 items need acknowledgement of the Rijksmuseum; copyrighted object photos are not free. Policy 3.8: credit is good practice "regardless of the licence" (a request). No key or rate limit found in Search/IIIF/OAI docs; dumps exist. Website T&Cs unreadable (JS): bot rules U.
- O Met API page (metmuseum.github.io): "unrestricted commercial and noncommercial use ... Creative Commons Zero"; "limit request rate to 80 requests per second"; v1 search retired 2026-10-01. S: metmuseum.org policy pages blocked (403/429); credit rule and bot terms U.

## 4. Cleveland, AIC, Wellcome
- O CMA (clevelandart.org/open-access): CC0 works "do not require attribution or citation"; downloads only for CC0; `share_license_status` CC0/Copyrighted/Other. No rate limit stated.
- O AIC (/image-licensing): CC0-labelled images "for any purpose, including commercial"; requested caption "Artist. Title, Date. The Art Institute of Chicago." API docs: anonymous 60 req/min; scraping one thread, ~1 s delay, prefer hotlinking; IIIF sizes 112/200/400/600/800/843, PD also 1200/1686; non-PD images can appear. `description` field is CC BY 4.0.
- **Correction:** `asset_apis.md` plans AIC `/full/2500,/`. Live: `/full/1686,/` 200, `/full/2500,/` 403, `/full/full` 403. Max 1686 px.
- O Wellcome: "different parts of the data may have different licenses"; IIIF "respect the licences on individual images". Live API ids: `pdm`, `cc-by`, `inc` (in copyright). Record credit text: "Title. Wellcome Collection. Attribution 4.0 International (CC BY 4.0). Source: Wellcome Collection." No rate limit published (U). Missing from `asset_apis.md`.

## 5. Rule table (default BLOCK)
| Licence | Allowed | Credit template | On-screen | "Modified" note | Description |
|---|---|---|---|---|---|
| CC0 / PD / PDM (CMA, AIC, Met, Rijks, Wellcome) | yes | optional `{creator}. {title}, {date}. {museum}.` | no | no | source + URL |
| CC BY 4.0 (Rijks, Wellcome, Commons) | yes | `"{title}" by {creator}, {institution}, {url}, CC BY 4.0 ({licence url}).` | yes | if crop/zoom/annotation: "Cropped, zoomed, annotated." | full block, links |
| CC BY 3.0/2.x (Commons, Pleiades) | yes | same, title mandatory | yes, end card as prominent as other credits | always | full block |
| CC BY-SA any | **no** | | | | |
| BY-NC*, ND, `inc`, Copyrighted, Other, unknown | **no** | | | | |
| Commons PD | only if `Copyrighted=False` and template is PD-old-70/100/auto or PD-Art with such a parameter; else manual review (PD-US only, PD-old, PD-self, non-2D) | as PD | no | no | source + Commons URL |

## 6. Earlier notes: wrong or thin
- `asset_apis.md`: Wikimedia "PD-old = SAFE" too trusting (s2); Rijks "OAI 410" is the old endpoint, new is `data.rijksmuseum.nl/oai` (O).
- `verify_licences.md` row 11/12: "adaptation" rests on Commons' summary; CC says case by case. Block-BY-SA stands.
