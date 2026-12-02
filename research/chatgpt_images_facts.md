# ChatGPT Images / gpt-image: facts and prompting (checked 2026-12-02)

Labels: OPENED = page read; SEARCH-ONLY = snippet or news; UNVERIFIED = no official page found. C and D block raw download (fetch-tool extract). Re-check per batch.
Sources: A help.openai.com/en/articles/11084440 · B developers.openai.com/api/docs/guides/image-prompting · C .../api/reference/resources/images/methods/generate/ · D .../guides/image-generation · E help.openai.com/en/articles/8912793 · F openai.com/policies/terms-of-use · G .../usage-policies · H .../sharing-publication-policy · I deploymentsafety.openai.com/chatgpt-images-2-6 · J openai.com/index/introducing-images-2-6 · K support.google.com/youtube/answer/14328491

## 1. Models, sizes, limits
| Item | Finding | Label |
|---|---|---|
| ChatGPT | "ChatGPT Images 2.6" (A), "across all subscription tiers" (J). "Images with thinking": Plus, Pro, Business only (A) | OPENED |
| API | `gpt-image-2.6-sunburst` (precision) and `-flare` (fast); 2.5 pair; `gpt-image-2` deprecated; `gpt-image-1` shut down 2026-10-23 (B, C) | OPENED |
| Sizes | `auto`, 1024x1024, 1536x1024, 1024x1536. Custom: edges divisible by 16, ratio 1:3 to 3:1, max 3840x2160, "above 2560x1440 is experimental" (B, C) | OPENED |
| Quality | low, medium, high, auto; xhigh/max: B says 2.6, C says only 2.5 | OPENED |
| Formats | png (default), jpeg, webp; gif, svg on 2.6. Transparent: `background="transparent"` + png/webp (B, C) | OPENED |
| Count | API `n` 1 to 10 (C). ChatGPT per-prompt count not stated | UNVERIFIED (app) |
| Plan limits | "depends on your ChatGPT plan" (A); Free has separate limits; Go "higher". No numbers officially | numbers UNVERIFIED |
| App resolution | Not stated (A) | UNVERIFIED |
| 16:9, 9:16 | A: "choose an aspect ratio from the menu or describe the shape you want in your prompt"; Resize later. Menu items not named | menu UNVERIFIED |

API 16:9 / 9:16 (our arithmetic): 1536x864 / 864x1536 (B uses 1536x864); safe ceiling 2560x1440 / 1440x2560. 1920x1080 is invalid (1080/16 is not whole); use 1920x1088.

## 2. Rights and policy
- **Ownership:** "you (a) retain your ownership rights in Input and (b) own the Output. We hereby assign to you all our right, title, and interest, if any" (F), "to the extent permitted by applicable law". OPENED. No explicit "commercial use" sentence found.
- **Forbidden:** "Represent that Output was human-generated when it was not" (F). F requires following H.
- **Usage Policies (effective 2026-11-20):** no "terrorism or violence, including hate-based violence"; no "weapons development, procurement, or use"; no photorealistic likeness "without their consent in ways that could confuse authenticity"; minors protected (G). OPENED. No history or war carve-out stated; test each prompt.
- **Real people:** "heightened restrictions" when real people are in context, "particularly robust safeguards around nudity and graphic violence" (4o launch post, 2025, OPENED). Dead historical figures: UNVERIFIED.
- **Artist styles, copyrighted characters:** a living-artist refusal appears in older cards (SEARCH-ONLY). Nothing for 2026: UNVERIFIED.

## 3. Provenance and YouTube
- E: images from ChatGPT or the API "include both signals": C2PA Content Credentials and SynthID. OPENED.
- **Visible watermark:** no official page mentions one. 2025 news reported an unconfirmed free-tier test (SEARCH-ONLY). Check a free export by eye.
- **Survival:** C2PA "can be lost through everyday actions, such as taking a screenshot or converting a file". SynthID survives "light edits... cropping, or screenshots"; "heavy image cropping, file compression" can defeat it (E). OPENED. Survival through our video render: UNVERIFIED (re-encode probably drops C2PA; our inference).
- **YouTube (K):** disclose content that "Generates a realistic scene that didn't actually occur"; not "non-realistic" content or animation. Historical recreation not mentioned. YouTube "may automatically apply an AI label" to content "that contains C2PA metadata"; those labels "can not be adjusted". OPENED. H (2022) wants AI content flagged "in a way no user could reasonably miss". Default: tick "AI use" for photoreal stills and say so in the description.

## 4. OpenAI prompting guidance (B, OPENED)
- **Structure:** subject, use, composition, aspect ratio; complex asks as "scene, subject, details, and constraints".
- **Look:** name "materials, lighting, colors, and the visual medium"; say "photorealistic" if wanted. Camera specs are "cues for appearance, not a guarantee".
- **Text:** quote it, give position and typography, "ask for no extra text", check spelling. D: text placement "can still" struggle.
- **Consistency:** "create a reusable character reference"; "Repeat the appearance constraints"; number each input image and give it a role; "same style as before" may carry context "but restate critical constraints if the result drifts". Seeds: not mentioned, UNVERIFIED.
- **Edits:** "change only X", list what to preserve, one change at a time.
- **History:** "Name the place and date... inspect clothing, staging, and surroundings". No anachronism list.
- **Negatives:** examples use "No watermarks, no logos", "Do not change anything else". No rule against negatives (Veo advice differs).

## 5. Media request template (tool-agnostic)
Fields (ours): `id, aspect, subject, era_place, materials, composition, lighting, medium, style_ref_ids[], avoid[], ai_disclosure, output_path`.
Prompt body (labeled sections from B; field choices ours):
> Scene: {era_place, year}. Subject: {subject, action}. Details: {materials, scale, weather}. Composition: {aspect}, {shot}, {camera cue}. Light and medium: {lighting}; photorealistic / {painting medium}. Style: same style as image 1; restate {3 style words}. Constraints: period-accurate for {date}; no modern objects, no text, no logos, no watermark.

- **Engineering still (ours):** subject = a structure being built or used; add "visible method: {ramp, lever, scaffold}", "{limestone, bronze, rope}", "workers in {period dress}", no inscriptions. Check tool shapes and joinery by eye.
- **Legend still (ours):** one moment; "{fresco, woodcut, oil painting}", "invented faces, no real person's likeness", "no close-up gore". Reuse one character reference.

## 6. ChatGPT Images vs Flow (Nano Banana)
| | ChatGPT Images 2.6 | Flow / Nano Banana |
|---|---|---|
| Ratios | menu or prompt; API 1:3 to 3:1 | API shows 16:9, 9:16, more on 2.1; Flow's list not stated |
| Resolution | app unstated; API to 3840x2160 | 1K, 2K, 4K (API); upscale per Flow file |
| References | upload; API edit up to 16 | up to 14 (API) |
| Invisible mark | C2PA + SynthID | SynthID (OPENED) |
| Visible mark | not documented | toggle; forced in India, S. Korea, Vietnam (OPENED) |
| Seed, ownership | no seed documented; user owns output | no seed documented; "won't claim ownership" (Flow file) |

Test in the account: menu ratios, real pixel size, free-tier mark, daily count, battle-scene refusals.
