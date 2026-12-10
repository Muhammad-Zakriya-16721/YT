# Section: script
The narration text. Pause markers are written in the text itself, e.g. [pause 1.5].

RULES FOR THE AI
- Reply with ONE JSON object only, no commentary, no code-fence needed.
- Shape: {"section": "script", "name": "<short preset name>", "data": { ... }}
- Use only the fields listed below. Unknown fields are rejected. Omitted optional fields use the default.
- Respect every range and allowed value. Colours are #RRGGBB. Do not invent values you are unsure about; leave the field out.

FIELDS (path | type | limits | default | meaning)
- title | string | min length 1, max length 120 | default (required) | Video title.
- sources | list of string | - | default [] | Where the facts come from (URLs or short citations). Added to the video description as 'Sources'. Strongly recommended: wrong dates and names are the main brand risk.
- paragraphs | list of string | min items 1 | default (required) | One string per paragraph. Written exactly as it should be spoken. Optional [pause N] (seconds, 0 to 60) markers.
