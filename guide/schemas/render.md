# Section: render
Final video encode settings.

RULES FOR THE AI
- Reply with ONE JSON object only, no commentary, no code-fence needed.
- Shape: {"section": "render", "name": "<short preset name>", "data": { ... }}
- Use only the fields listed below. Unknown fields are rejected. Omitted optional fields use the default.
- Respect every range and allowed value. Colours are #RRGGBB. Do not invent values you are unsure about; leave the field out.

FIELDS (path | type | limits | default | meaning)
- aspect | one of "16:9" | "9:16" | - | default "16:9" | 16:9 = normal landscape video. 9:16 = vertical, for Shorts: the frame is turned around (1080p becomes 1080x1920) and landscape pictures fill it with a slow drift.
- resolution | one of "480p" | "720p" | "1080p" | "1440p" | - | default "1080p" | Output height. 480p is the quick draft preview; 1440p is 2560x1440.
- fps | one of 24 | 25 | 30 | - | default 30 | Frames per second.
- x264_preset | one of "veryfast" | "fast" | "medium" | - | default "medium" | Slower = smaller file for the same quality.
- crf | integer | min 14, max 28 | default 20 | Quality. Lower = better and larger. 18-22 is typical.
- audio_kbps | one of 128 | 192 | 256 | - | default 192 | AAC audio bitrate.
- loudness_lufs | number | min -30, max -8 | default -14.0 | Normalise the narration to this integrated loudness (LUFS) in the final mix. -14 is the commonly quoted streaming reference; YouTube's exact figure was not confirmed from an official page. null = leave the level as generated.
- outro_s | number | min 0, max 30 | default 0.0 | Seconds of end card after the last word (the last image stays, no captions, silence). YouTube end screens need the last 5-20 s of the video to be free, so 10-20 is typical if you use them.
- burn_captions | boolean | - | default true | Draw captions into the video. The SRT file is always written separately.

EXAMPLE (all defaults)
{
  "section": "render",
  "name": "example",
  "data": {
    "aspect": "16:9",
    "resolution": "1080p",
    "fps": 30,
    "x264_preset": "medium",
    "crf": 20,
    "audio_kbps": 192,
    "loudness_lufs": -14.0,
    "outro_s": 0.0,
    "burn_captions": true
  }
}
