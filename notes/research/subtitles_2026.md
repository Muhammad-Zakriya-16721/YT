# Subtitles research (v3-13, 2026-12-07). Labels: VERIFIED = measured in this build; SOURCE = read online; UNVERIFIED = needs real Colab or an official page I could not find.

## Preview vs final renderer
- VERIFIED (libass frame from ffmpeg `ass` filter, this container): `\k` = the word flips to PrimaryColour at its start and STAYS until the cue ends. `\kf` = colour fills the syllable (text + the following space) left to right. So the style's `word` mode keeps its old meaning; `karaoke` (new) = `\kf`.
- VERIFIED: libass sizes a font so that OS/2 winAscent + winDescent = the ASS font size (VSFilter rule); em px = size * unitsPerEm / (winAscent + winDescent); line height = size. The canvas renderer uses these numbers read from the font files (`subtitle_api.font_info`). Result: caption block edges within 4 px at 1280 wide on 14 fixtures (16:9 and 9:16, serif, box, karaoke, shadow, italic); blurred mean difference <= 2.35 (tests/playwright_subtitles.py "parity").
- VERIFIED: ASS `WrapStyle: 2` means no automatic wrapping, so `margin_h` has no visible effect on centred text; the page's side handles set `max_chars` instead.
- Underline / Pop: NOT built. Underlining or enlarging ONE word needs per-word events or `\t` scaling, which moves the words after it (reflow), so the canvas could not match libass. Written up in suggestions.

## YouTube loudness (information for session 16, no mixer built here)
- SOURCE (secondary, not YouTube): creator guides say playback is normalised to about -14 LUFS integrated, louder audio is turned down, quieter audio is not turned up (https://workflow.frame.io/guide/loudness-for-youtube, https://productionadvice.co.uk/youtube-loudness/). One retailer article gives -13 to -15 (https://www.sweetwater.com/insync/how-to-master-audio-for-youtube/).
- UNVERIFIED: I did not find an official YouTube Help page that states a loudness figure. Official pages found: Stable volume / audio enhancements (https://support.google.com/youtube/answer/16619284: viewer-side, on by default, channel can opt out for future uploads) and upload specs (https://support.google.com/youtube/answer/4603579: AAC-LC or Opus, stereo, 48 kHz, 384 kbps stereo).
- Practical value to hand to session 16: aim narration near -14 LUFS integrated with true peak below -1 dBTP (the -1 dBTP is a common practice, NOT from YouTube); do not boost above it. Ask the USER to confirm before it becomes a rule.

## Browser / app facts used
- Clipboard in the Colab iframe, font serving through the share tunnel, ffmpeg/libass build on Colab: UNVERIFIED (see the report's Colab list).
