# Look (Look step "Paste in" / "Copy AI instructions") [VERIFIED in studio-app/studio/looks.py, 2026-12-10]
RULES FOR THE AI: reply with ONE JSON object only. Allowed fields (others are rejected): `name`, `medium`, `palette`, `lighting`, `grain`, `detail`, `avoid`, `description`, `preambles` (leave `preambles` out: hidden prompt text owned by the app). Optional `section`, `id`, `v` are tolerated.
- name: string, 1-60 characters.
- medium: one of `engraving` (Engraving/etching), `oil` (Oil painting), `photo` (Archival photograph), `watercolour` (Watercolour/ink wash), `blueprint` (Technical drawing/blueprint), `fresco` (Fresco/mural), `illustration` (Flat illustration), `render3d` (3D render), `cinematic` (Cinematic still).
- palette: list of 3 to 6 hex colours like `#3a3228`.
- lighting: `soft` or `dramatic`.
- grain: `none`, `low` or `high`.
- detail: `low`, `mid` or `high`.
- avoid: list of up to 12 short phrases, 1-60 characters each (e.g. "text in the image", "logos", "modern objects").
- description: up to 240 characters, plain words, style only (no story content).
EXAMPLE
{"name": "Engraving on aged paper", "medium": "engraving", "palette": ["#3a3228", "#d9c8a8", "#b5895b"], "lighting": "soft", "grain": "low", "detail": "mid", "avoid": ["text in the image", "logos", "modern objects"], "description": "Fine cross-hatching on aged paper."}
NOTE: `channel_look.md` is a DIFFERENT section (per-channel defaults for search sources, allowed licences, shot length, motion, subtitle preset). Do not mix them up.
