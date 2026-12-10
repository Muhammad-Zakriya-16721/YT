# Section: package
YouTube upload text.

RULES FOR THE AI
- Reply with ONE JSON object only, no commentary, no code-fence needed.
- Shape: {"section": "package", "name": "<short preset name>", "data": { ... }}
- Use only the fields listed below. Unknown fields are rejected. Omitted optional fields use the default.
- Respect every range and allowed value. Colours are #RRGGBB. Do not invent values you are unsure about; leave the field out.

FIELDS (path | type | limits | default | meaning)
- title | string | min length 1, max length 100 | default (required) | YouTube title, 100 characters at most.
- description | string | max length 5000 | default "" | Description. The credits block is added automatically.
- tags | list of string | - | default [] | Tags, optional.
- chapters | list of object | - | default [] | First chapter must be at 0 s; YouTube needs at least 3, each 10 s or longer.
- chapters[].at_s | number | min 0 | default (required) | Start time in seconds.
- chapters[].title | string | min length 1, max length 100 | default (required) | 
