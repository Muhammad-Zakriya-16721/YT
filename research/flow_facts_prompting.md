# Google Flow: facts and prompting (checked 2026-12-02)

Labels: OPENED = page fetched and read; SEARCH-ONLY = seen only in a search snippet; UNVERIFIED = not found in any official page.
Flow changes fast. Re-check the models page (S1) before each batch.

Sources:
- S1 https://support.google.com/flow/answer/16352836 (models)
- S2 .../16353334 (create videos)
- S3 .../16729550 (images)
- S4 .../16526234 (credits)
- S5 .../16353333 (get started, watermark, terms)
- S6 .../16353544 (regions)
- S7 .../16935718 (edit and scenes)
- S8 .../17571126 (download your data)
- S9 https://aistudio.google.com/docs/omni (Omni API)
- S10 https://aistudio.google.com/docs/image-generation
- S11 https://docs.cloud.google.com/vertex-ai/generative-ai/docs/video/video-gen-prompt-guide
- S12 https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-veo-3-1
- S13 https://deepmind.google/models/gemini-omni/prompt-guide/
- S14 https://deepmind.google/models/gemini-image/prompt-guide/
- S15 https://blog.google/products-and-platforms/products/gemini/prompting-tips-nano-banana-pro/
- S16 https://policies.google.com/terms and https://policies.google.com/terms/generative-ai/use-policy
- S17 https://blog.google/technology/ai/flow-video-tips/ (June 2025, partly outdated)

## 1. Capabilities

| Item | Finding | Verified |
|---|---|---|
| Video models in Flow | Omni Flash 1.2 (recommended). Veo 3.1 Lite (720p). Veo 3.1 Fast, Veo 3.1 Quality and Omni Flash 1.1 are **retired 2026-12-05**. Veo Extend was retired 2026-11-05. (S1) | OPENED |
| Image models | Nano Banana Pro (default; default for Ultra), Nano Banana 2.1, Nano Banana 2 Lite (free default). Imagen is shut down (S3, S1, S10) | OPENED |
| Clip length | Omni 1.2: 3-10 s without a subscription, 3-15 s on Plus/Pro/Ultra. Veo 3.1 Lite: 4, 6 or 8 s (S1) | OPENED |
| Resolution | Veo Lite: 720p. Omni: 360p or 720p native, upscale to 1080p (Plus/Pro/Ultra) and 4K (Ultra only). Image upscale: 2K on all plans, 4K on Ultra (S1, S3, S4) | OPENED |
| Aspect ratios | "Both aspect ratios", which the Omni API doc gives as 16:9 (default) and 9:16 (S1, S9). Other ratios are not listed for Flow video. Flow image ratios are not listed on S3 | OPENED, partly UNVERIFIED |
| Frame rate | Not stated on any page read | UNVERIFIED |
| Audio | Omni: "synchronized video and native audio up to 15 seconds" (S9). Audio on Veo 3.1 Lite in Flow is not stated | OPENED (Omni only) |
| Modes | Text to video, Frames to video (first, or first and last), Ingredients/References to video (`@` references, up to 3 images when extending), Video to video edit (Omni only), Extend (Omni 1.2, Plus/Pro/Ultra, 3-10 s per extension), Scenebuilder, insert/remove/camera edit modes (not on extended clips) (S1, S2, S7) | OPENED |
| Extension cap | The two docs disagree: the API says total 30 s (S9), DeepMind says 40 s (S13). Flow's cap is not stated | OPENED, conflicting |
| Camera controls | Only a "camera" edit mode is named (S7). | OPENED |
| Export | In Flow: "Download a scene" from Scenebuilder (S7). Takeout export gives .jpg images, .mp4 video and a JSON per file (S8). The in-app per-clip download format and resolution are not stated. GIF and PNG are not mentioned | OPENED, partly UNVERIFIED |
| Credits | Free: 50/day, no rollover, video may be blocked at peak hours (about 14:00-17:00 UTC). Plus 200, Pro 1,000, Ultra $100 10,000, Ultra $200 25,000 per month. Omni 720p costs 3 credits/s. Veo Lite 720p costs 10 credits (5 for Ultra). 1080p upscale costs 0 credits for Plus/Pro/Ultra. 4K upscale costs 50 credits (Ultra) (S4) | OPENED |
| Country limits | 18+, supported regions only. No editing of uploaded video in the EEA, Switzerland or UK. AI credits are unavailable in Japan. Some Omni features and voices are region-limited (S5, S6, S1) | OPENED |

## 2. Terms and rights

- **Ownership:** "Some of our services allow you to generate original content. Google won't claim ownership over that content." (S16) OPENED. S5 repeats this and says the Terms "must be consulted and followed in their entirety."
- **Commercial use and monetized YouTube:** no Flow page says "you may use outputs commercially" or mentions YouTube monetization. UNVERIFIED. Read the Terms of Service before monetizing.
- **Invisible watermark:** "All outputs generated in Google Flow using Veo, Omni, or Nano Banana include invisible SynthID watermarks." (S5) OPENED.
- **Visible watermark:** there is a "Visible watermarking" toggle under the profile picture. Users in India, South Korea and Vietnam who are not on Ultra 20x get it automatically (S5). OPENED. The per-plan rule is not stated, so whether free or Pro can turn it off is UNVERIFIED. A search snippet of an older Labs FAQ said Pro outputs carry a visible Veo mark and Ultra outputs do not. That is SEARCH-ONLY and probably dated.
- **People and minors:** Flow does not support "generating videos of prominent people" or "editing uploaded videos of identifiable minors" (S6). OPENED. Image handling of prominent people "may vary by region." Uploads of recognizable people are restricted (S9).
- **Copyrighted characters:** no Flow-specific rule found. UNVERIFIED.
- **Content policy:** S5 says you are "prohibited from knowingly generating harmful, illegal, or inappropriate content" and that "some queries may not be generated." The Prohibited Use Policy bars violence or incitement (3.3), hate speech (3.1) and impersonating a living or deceased person to deceive (4.2). It allows exceptions for "educational, documentary, scientific, or artistic considerations" (S16, OPENED). "Historical" is not named. War scenes are not banned by name, but test each prompt.

## 3. Google prompting guidance

- **Veo formula (S12):** `[Cinematography] + [Subject] + [Action] + [Context] + [Style & Ambiance]`. Optional parts are audio, pacing and cinematic terms (S11). OPENED.
- **Omni (S13, S9):** it needs less prescriptive prompts. It may cut to several shots, so say "In a single continuous shot" or "No scene cuts." "Vague prompts like 'make it move' produce less compelling results." Name image roles in plain language. OPENED.
- **Camera vocabulary (S11):** low/high-angle, bird's-eye, close-up, wide/establishing, POV; static, pan, tilt, dolly, crane, aerial/drone, handheld, arc; shallow depth of field, rack focus. "Some advanced camera angles/lenses are not officially supported."
- **Consistency:** make reference images first (Nano Banana), then use Ingredients, up to 3 per prompt in S17 and up to 6 in the Omni API. Give each element a distinct name and state each image's role (S14, S15). S15 warns "character consistency across edits may vary." There is no official "style bible" feature. A style bible is our own design: fixed text plus a reference image, reused in every prompt. Gemini can be told to "repeat all essential details from prior prompts" (S17).
- **Negatives:** Veo guide: describe what to exclude, and avoid "no" or "don't" (S11). Example: "a desolate landscape with no buildings or roads" is preferred over "no man-made structures" (S12). The Omni API does not support a negative-prompt field. Write "Do not do X" inside the prompt (S9).
- **Text:** quote the wanted words and name the typography (S14). "Rendering small text... may not work perfectly" (S15). Our recommendation: add captions in our own app, not in the model.
- **Limits:** keep change subtle in short clips (S11). Google gives no guidance on extra fingers, physics or crowds. UNVERIFIED.

## 4. Ancient and historical subjects

- Google says: "Reference... historical eras" to use the model's knowledge (S14). "Specify the need for accuracy and ensure your inputs themselves are factual", e.g. "Ensure historical accuracy for the Victorian era." (S15). OPENED. Put era in the Context field of Veo prompts (S11 lists "historical period").
- Google lists no failure modes for history. Anachronisms, wrong architecture and wrong costume are not covered. UNVERIFIED. Our mitigation, not Google's: name materials, dates, region and lighting. Put "modern objects, plastic, text, power lines" in the negatives. Review every clip by eye.

## 5. Templates (Google = Google-sourced element; ours = design choice)

Shared record fields (ours): `id, project_id, kind(image|video|i2v), model, subject, era_place, style_bible_id, camera, motion, lighting, duration_s, aspect, resolution, negatives[], ref_asset_ids[], seed_note, prompt_text, status, output_path, synthid_note`.

**(a) Still image.** Google-sourced fields: style, subject, setting, action, composition, optional lens (S10, S14). Ours: `style_bible_id`, `negatives`, `aspect`.
> "A photorealistic wide shot of {subject} in {era_place}, {action}. Materials: {materials}. {lighting}. Shot from {camera_angle} with a {lens}. {style_bible_text}. Ensure historical accuracy for {era}. Avoid: modern objects, text, extra limbs."

**(b) 8-second establishing clip.** Google-sourced: cinematography, subject, action, context, style (S12), the "single continuous shot" instruction (S9), 8 s as a Veo Lite length (S1). Ours: store `duration_s` explicitly, and `aspect` 16:9 or 9:16.
> "{Wide establishing shot, slow aerial dolly forward}. {subject}, {action}. {era_place} with {architecture/materials}. {time_of_day, weather}. {style_bible_text}. In a single continuous shot, no scene cuts. A desolate scene with no modern buildings, vehicles, wires or text."

**(c) Image-to-video from an existing still.** Google-sourced: Frames to Video start frame (S2), "describe the transition" (S12), camera and motion terms (S11). Ours: `ref_asset_ids=[still_id]`, `motion_intensity` (subtle|medium).
> "Start from the provided image. {camera_move, e.g. slow push-in}. Only this changes: {motion, e.g. torch flames flicker, dust drifts, cloak moves in wind}. Keep composition, faces and architecture unchanged. Single continuous shot. Avoid: new objects, text, morphing."

Gaps (check in your account): in-app download resolution/format, fps, watermark rule per plan, commercial-use wording, other aspect ratios.
