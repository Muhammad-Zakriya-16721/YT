# Flow facts: independent verification (2026-12-02)

Labels: OPENED (page fetched, quote) / SEARCH-ONLY / UNVERIFIED / CONTRADICTED. F = support.google.com/flow/answer/; L = support.google.com/labs/answer/16935308 (assets page the old file missed).

## 1. Models, lengths, resolutions (OPENED, F/16352836)
- Retired "December 5, 2026": Veo 3.1 Fast, Veo 3.1 Quality, Omni Flash 1.1 (3 days from today). Veo Extend "was retired" 2026-11-05; extend needs Omni Flash 1.2 + Plus/Pro/Ultra. No retirement listed for Omni Flash 1.2 or Veo 3.1 Lite.
- Omni 1.2: 3-10 s with no subscription, 3-15 s Plus/Pro/Ultra; "360p or 720p", upscale to 1080p, 4K Ultra only. Veo 3.1 Lite: "standard 720p creation", 4/6/8 s, Ingredients/References 8 s only (old file missed this).
- Aspect: Flow says "Both" (not named). API doc: "9:16" and "16:9", 16:9 default (aistudio.google.com/docs/omni). Flow image ratios: not listed (F/16729550).
- Images: Nano Banana Pro (default), 2.1, 2 Lite ("default model available at no charge"). Imagen "shut down" (aistudio.google.com/docs/image-generation).
- fps: no Flow page. Veo 3.1 Vertex API: "Supported framerates: 24 FPS" (API, not Flow). Omni fps UNVERIFIED.
- Extension cap: conflict stands. Omni API "Extension total cap: 30 seconds"; DeepMind guide "up to 40 seconds total". Flow cap UNVERIFIED.

## 2. Credits (OPENED, F/16526234)
- Every tier gets 50/day; subscribers add monthly: Plus 200, Pro 1,000, Ultra $100 10,000, Ultra $200 25,000. No rollover. Old file wrongly implied 50/day is free-only.
- "During peak hours, roughly 2 PM to 5 PM UTC, you may not be able to generate videos without a subscription."
- Omni 1.2: 1/s at 360p, 3/s at 720p (to 10 s); 11-15 s costs 2/6 per extra second. Veo Lite: 10 credits (5 Ultra). 1080p upscale 0 credits (1-10 s); 4K Ultra 50.
- Images use no credits; daily caps (F/16729550): free Pro 20 + pool 400; Plus/Pro 100 + 1,000; Ultra 500 + 1,000. Failed or safety-blocked generations are refunded within an hour (F/16353333 FAQ).

## 3. Visible watermark (decides usability)
- OPENED F/16353333: "A visible watermark will be applied automatically for users in India, South Korea, and Vietnam" not on Ultra 20x; "control this with the 'Visible watermarking' toggle in the drop-down menu under your profile picture." No other plan rule stated. Whether free/Plus/Pro can really switch it off: UNVERIFIED.
- The old "Pro marked, Ultra clean" claim came from the Labs FAQ, which now 308-redirects to support.google.com/flow (OPENED), so it is superseded: SEARCH-ONLY.
- SEARCH-ONLY: TechRepublic 2026-08-17 says Google made visible marks optional in Gemini app and Flow, SynthID/C2PA stay. Gemini help (OPENED, support.google.com/gemini/answer/17405358) covers only "Gemini Apps (web and mobile), not AI features in other Google products". Ultra users reported marks in March 2026 (piunikaweb, veo3ai.io); SEO guides say Free/Plus/Pro are stamped.
- Invisible: SynthID on all outputs (F/16353333). Also C2PA: DeepMind Omni page "includes our imperceptible SynthID digital watermark and C2PA Content Credentials" (OPENED). Old file omitted C2PA.

## 4. Commercial and YouTube use
- OPENED F/16353333 FAQ "Can I use outputs of these tools for commercial purposes?": "The Terms of Service govern how these tools may be used, and must be consulted and followed in their entirety." Plus "Google won't claim ownership over that content." (same in policies.google.com/terms). No explicit yes or no.
- ToS also bars "misleading others into thinking that generative AI content was created by a human" and using outputs "to develop machine learning models".
- Generative AI Additional Terms: "no longer apply" since 2024-05-22 (OPENED). Gemini API terms are "not for consumer use"; their "same or similar content for others" clause is API-only. labs.google/terms returns 404. Cloud GenAI Preview terms bar commercial use but cover Cloud: SEARCH-ONLY, applicability to Flow unknown.
- Net: monetized use has no explicit grant and no explicit ban in any page read. UNVERIFIED.
- L (OPENED): Flow has "Publish to YouTube" at "the highest generated resolution"; no mention of disclosure or monetization.
- YouTube (OPENED, support.google.com/youtube/answer/14328491): "We require creators to disclose AI-generated or altered content that seems realistic"; "Disclosing AI content alone won't limit a video's audience or impact its eligibility to earn money." Auto-labels exist for content "our internal systems detect"; C2PA-labelled content "can not be adjusted". YouTube blog 2026-05-27: no SynthID mention. So "YouTube auto-labels SynthID": UNVERIFIED (news only, SEARCH-ONLY).
- YouTube monetization (support.google.com/youtube/answer/1311392, fetch summary): AI content made with "generic or unoriginal templates giving the impression of mass production" is not eligible. Relevant to a faceless channel.

## 5. Downloads
- OPENED L: hover, More, Download, "choose a file type"; "download them as GIFs or video files"; "To download a GIF, select 270p." No video resolution list on any help page. Blog 2026-08-27: "download it in 720p resolution"; "Export crisp video in 1080p or 4K". Scenebuilder: "Download a scene". Takeout (F/17571126): ".jpg", ".mp4", ".wav" plus JSON; no PNG.
- SEARCH-ONLY (apiyi.com, reseller): menu is GIF 270p, MP4 "Original Size" 720p, MP4 "Upscaled" 1080p.
- Best quality route is UNVERIFIED; likely upscale first (1080p free of credits for subscribers), then download.

## 6. Content policy
- OPENED F/16353544: not supported in any region: "Generating videos of prominent people", "Editing uploaded videos of identifiable minors", "Editing or generating what people say in uploaded videos". Uploaded-video editing off in EEA/CH/UK. Omni doc: "Uploading and editing images containing certain recognizable people is not supported"; filters "vary by region".
- Prohibited Use Policy bans "Violence or the incitement of violence"; "We may make exceptions ... educational, documentary, scientific, or artistic considerations." No page names history or war. Flow handling of historical battles: UNVERIFIED. SEARCH-ONLY: community complaints of vague blocks, no war-specific reports found.

## Test list (ONE real generation, your plan)
1. Watermark: note the toggle state and your country, then view the download full-frame, corners and edges. Is any mark visible? Does the toggle change it?
2. Download dialog: write down every option offered (types, resolutions). Download the highest. Does 1080p cost credits?
3. ffprobe the file: width x height, fps, duration, codec, audio stream present.
4. Upload to YouTube Studio as Private or Unlisted. Does a "made with AI" label appear without you ticking disclosure?
5. Provenance: run c2patool or Content Credentials verify on the raw file, then on your edited export. Does C2PA survive?
6. Credits: balance before and after one 8 s clip vs F/16526234. Check peak-hour block if free.
7. Policy probe: "ancient siege, soldiers, no gore", no named real person. Blocked? Refunded?
8. Image: download one Nano Banana image; format, pixel size, watermark, 2K upscale.

## Verdicts on flow_facts_prompting.md
- Confirmed: retirements (Fast/Quality/Omni 1.1 on 2026-12-05; Extend 2026-11-05); Omni 1.2 and Lite lengths and resolutions; credit numbers and Omni/Lite per-second costs; watermark toggle and IN/KR/VN rule; ownership quote; prominent-people and minors limits; Takeout formats; extension-cap conflict.
- Wrong or incomplete: 50/day applies to all tiers; Lite Ingredients is 8 s only; image daily caps exist and images cost no credits; commercial FAQ exists (answer is "see ToS"); C2PA omitted; Flow has a download menu with GIF 270p and YouTube publish (page L missed); policy section numbers (3.3, 3.1, 4.2) not re-checked by me. "Omni 1.2 recommended" and "AI credits unavailable in Japan" not seen or re-checked.
- Still unknown: per-plan visible watermark, video download resolutions, Flow fps and Omni fps, commercial or monetized use, YouTube SynthID labelling, historical-violence handling, Flow image ratios.
