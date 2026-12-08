# Voice page 2026: browser/Whisper facts relied on (read 2026-12-08, MDN + Hugging Face; VERIFIED = quoted from the page)
- timeupdate fires "between about 4Hz and 66Hz", depends on load. So the head is driven by requestAnimationFrame, not timeupdate. https://developer.mozilla.org/en-US/docs/Web/API/HTMLMediaElement/timeupdate_event
- rAF "is paused in most browsers when running in background tabs"; one-shot, re-request each frame; cancelAnimationFrame(id) stops. https://developer.mozilla.org/en-US/docs/Web/API/Window/requestAnimationFrame
- document.hidden = page in background/minimised; example listens to `visibilitychange`. https://developer.mozilla.org/en-US/docs/Web/API/Document/hidden
- prefers-reduced-motion: user wants "minimize non-essential motion". https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion
- HTMLMediaElement.play() returns a Promise; rejects (e.g. NotAllowedError) if playback cannot start. https://developer.mozilla.org/en-US/docs/Web/API/HTMLMediaElement/play
- Whisper model card: output "may include texts that are not actually spoken (hallucination)" and is "prone to generating repetitive texts". Hence a transcript is only a suggestion until Accept/Edit. https://huggingface.co/openai/whisper-large-v3
- UNVERIFIED (no source): words-per-second thresholds (0.8/5 stop, 1.5/3.8 warn, 60 % similarity), the 40 % "probably cut off" rule, the limit of 5 unpinned takes (MAIN decision).
