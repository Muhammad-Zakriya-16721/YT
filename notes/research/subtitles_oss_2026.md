# OSS check for caption preview parity (v3-13). Report only: no dependency added.
| Candidate | What | Licence | Size | Colab/CSP fit | Verdict |
|---|---|---|---|---|---|
| JASSUB (github.com/ThaUnknown/jassub, npm jassub) | libass compiled to WASM, renders ASS in a canvas in a worker | UNVERIFIED here (README licence text not retrieved; libass itself is ISC) | UNVERIFIED (wasm + worker files, tens of KB to MB) | needs WASM + a Worker + a font fetch: no CDN allowed by the one-file-page rule, so it would be vendored | Would give pixel-identical preview. NOT adopted: needs a vendored binary (USER decision) and the page already matches libass within 4 px using a 200-line canvas renderer + a server libass frame on pause |
| SubtitlesOctopus / @jellyfin/libass-wasm | same idea, older | libass-based | UNVERIFIED | same | same verdict |
| ASS.js / libjass | DOM/CSS renderers | MIT-style (UNVERIFIED) | small | no WASM | Not libass: would not match the final video |
| Aegisub ideas | karaoke timing UI, style manager | BSD-3 | n/a | n/a | Ideas only: word chips with start/end, snapping, undo |
| Subtitle Edit ideas | reading-speed colouring, "fix common errors", waveform | GPL | n/a | n/a | Ideas only (never copy GPL code): heat strip and Fix-all combo are built from those ideas |
Sources: https://github.com/ThaUnknown/jassub , https://npmjs.com/package/jassub , https://npmjs.com/package/@jellyfin/libass-wasm . Recommendation: stay with canvas + server libass frame; revisit JASSUB only if the 4 px tolerance proves too loose on real Colab. ASK the USER before vendoring.
