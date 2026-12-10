# Section: subtitle_style
How burned-in captions look and how they are cut into cues.

RULES FOR THE AI
- Reply with ONE JSON object only, no commentary, no code-fence needed.
- Shape: {"section": "subtitle_style", "name": "<short preset name>", "data": { ... }}
- Use only the fields listed below. Unknown fields are rejected. Omitted optional fields use the default.
- Respect every range and allowed value. Colours are #RRGGBB. Do not invent values you are unsure about; leave the field out.

FIELDS (path | type | limits | default | meaning)
- font | string | - | default "Inter" | Font family name (letters, digits, space, dot, dash). Must be installed on the render machine; the app lists what is available and falls back to DejaVu Sans.
- size | integer | min 24, max 140 | default 64 | Font size in pixels at 1080p (scaled for other resolutions).
- bold | boolean | - | default true | Bold text.
- italic | boolean | - | default false | Italic text.
- uppercase | boolean | - | default false | Show text in capitals. Subtitle files (SRT/VTT) are never affected.
- text_color | string | - | default "#FFFFFF" | Colour of words not currently spoken, #RRGGBB.
- highlight_mode | one of "word" | "karaoke" | "none" | - | default "word" | 'word' = each word changes to highlight_color the moment it is said and stays that colour until the line ends. 'karaoke' = the same, but the colour fills each word from left to right while it is said. 'none' = static text.
- highlight_color | string | - | default "#F2C14E" | Colour of the word being spoken, #RRGGBB. Ignored when highlight_mode is 'none'.
- outline_color | string | - | default "#000000" | Outline colour, #RRGGBB.
- outline_width | number | min 0, max 10 | default 3.0 | Outline thickness in pixels at 1080p. 0 = none.
- shadow | number | min 0, max 8 | default 1.0 | Drop shadow distance in pixels. 0 = none.
- box | object | - | default {} | Optional background box.
- box.enabled | boolean | - | default false | Draw a filled box behind the text (instead of an outline only).
- box.color | string | - | default "#000000" | Box colour, #RRGGBB.
- box.opacity | number | min 0, max 1 | default 0.55 | 0 = invisible, 1 = solid.
- box.padding | integer | min 0, max 60 | default 10 | Space between text and box edge, in pixels at 1080p.
- position | one of "bottom" | "middle" | "top" | - | default "bottom" | Vertical anchor of the caption block.
- margin_v | integer | min 0, max 500 | default 70 | Distance from the top/bottom edge in pixels at 1080p. Ignored for 'middle'.
- margin_h | integer | min 0, max 500 | default 120 | Left/right safe margin in pixels at 1080p.
- fade_ms | integer | min 0, max 600 | default 80 | Fade in/out time per cue in milliseconds. 0 = hard cut.
- max_chars | integer | min 16, max 70 | default 42 | Maximum characters per line. 42 is the Netflix English guideline.
- max_lines | integer | min 1, max 3 | default 2 | Maximum lines per cue.
- max_cps | number | min 8, max 30 | default 20.0 | Reading-speed ceiling in characters per second; cues are lengthened into silence to respect it.
- min_dur | number | min 0.3, max 3 | default 0.8 | Minimum cue length in seconds.
- max_dur | number | min 2, max 12 | default 7.0 | Maximum cue length in seconds.
- break_gap | number | min 0.1, max 2 | default 0.5 | A pause this long (seconds) always starts a new cue.
- shift | number | min 0, max 0.3 | default 0.0 | Show captions this many seconds late (0 to 0.3). 0 is fine for most voices.

EXAMPLE (all defaults)
{
  "section": "subtitle_style",
  "name": "example",
  "data": {
    "font": "Inter",
    "size": 64,
    "bold": true,
    "italic": false,
    "uppercase": false,
    "text_color": "#FFFFFF",
    "highlight_mode": "word",
    "highlight_color": "#F2C14E",
    "outline_color": "#000000",
    "outline_width": 3.0,
    "shadow": 1.0,
    "box": {
      "enabled": false,
      "color": "#000000",
      "opacity": 0.55,
      "padding": 10
    },
    "position": "bottom",
    "margin_v": 70,
    "margin_h": 120,
    "fade_ms": 80,
    "max_chars": 42,
    "max_lines": 2,
    "max_cps": 20.0,
    "min_dur": 0.8,
    "max_dur": 7.0,
    "break_gap": 0.5,
    "shift": 0.0
  }
}
