# Section: channel_look
Per-channel defaults every new video starts from.

RULES FOR THE AI
- Reply with ONE JSON object only, no commentary, no code-fence needed.
- Shape: {"section": "channel_look", "name": "<short preset name>", "data": { ... }}
- Use only the fields listed below. Unknown fields are rejected. Omitted optional fields use the default.
- Respect every range and allowed value. Colours are #RRGGBB. Do not invent values you are unsure about; leave the field out.

FIELDS (path | type | limits | default | meaning)
- name | string | - | default "Archival documentary" | Display name of this look.
- sources | list of ("cleveland" | "aic" | "wikimedia" | "wellcome" | "own") | - | default ["cleveland", "aic", "wellcome", "wikimedia"] | Where the image finder may search. 'own' = files you add yourself.
- licences | list of ("CC0" | "PD" | "CC-BY") | - | default ["CC0", "PD", "CC-BY"] | Licences allowed in this channel's videos. Unknown or missing licence is always blocked; CC-BY needs a credit line. Share-alike (CC BY-SA) is not supported: it would force the same licence on your video.
- shot_target_s | number | min 1.5, max 15 | default 4.0 | Aim for a new visual about this often (seconds). Longer scenes are split into shots automatically. 4 = roughly 2-3 visuals per 10 s. This is a taste setting, not a researched value.
- shot_max_s | number | min 2, max 20 | default 8.0 | No single shot stays longer than this; longer scenes are auto-split into re-framed shots of the same image.
- shot_warn_s | number | min 4, max 40 | default 12.0 | Warn when any shot stays longer than this (can only happen when auto-split is off).
- auto_split | boolean | - | default true | Split scenes longer than shot_max_s into several shots with different crops of the same image. The generic crops are a fallback; explicit crops in the scene plan are better.
- motion | one of "push_pull" | "push" | "pull" | "pan" | "none" | - | default "push_pull" | Default slow movement on stills. 'push_pull' alternates so neighbours never move the same way.
- subtitle_preset | string | - | default "default" | Name of a saved subtitle_style preset.
- music | string | - | default "none" | Background music. Narration only in this version (music brings Content ID and licence risk; add it later with a mandatory licence field).

EXAMPLE (all defaults)
{
  "section": "channel_look",
  "name": "example",
  "data": {
    "name": "Archival documentary",
    "sources": [
      "cleveland",
      "aic",
      "wellcome",
      "wikimedia"
    ],
    "licences": [
      "CC0",
      "PD",
      "CC-BY"
    ],
    "shot_target_s": 4.0,
    "shot_max_s": 8.0,
    "shot_warn_s": 12.0,
    "auto_split": true,
    "motion": "push_pull",
    "subtitle_preset": "default",
    "music": "none"
  }
}
