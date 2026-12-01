# On-screen annotation research (history/engineering documentary, still images)
Date: 2026-12-01. Status labels: OPENED = I fetched the page and read content; ABSTRACT = abstract text only (via Consensus search tool or repository page); SEARCH-ONLY = seen only in a search-result snippet; UNVERIFIED = could not open; JUDGEMENT = mine, no source.
Many publisher pages (Springer, ScienceDirect, Frontiers PDF, EBU PDF, ASU PDF) were blocked or unreadable, so most effect sizes below are from abstracts.

## 1. Evidence that cues help

### Meta-analyses (ABSTRACT level, via Consensus tool)
- Schneider, Beege, Nebel & Rey (2018, Educational Research Review 23:1-24), "A meta-analysis of how signaling affects learning with media". 103 studies, N = 12,201. Retention g+ = 0.53 (95% CI 0.42-0.64); transfer g+ = 0.33 (0.22-0.43). Also positive for motivation/affect, learning time and learning-relevant fixations; cognitive load significantly reduced. Prior knowledge was NOT a moderator (against the expertise-reversal hypothesis). Nine moderators were coded (e.g. type of signaling), but the abstract does not give their values. Source: https://consensus.app/papers/details/w:2a7681f3-0cf3-46de-bce0-8ec3c6904b40/ . Springer page itself (doi 10.1007/s10648-017-9421-7 was my guess; correct DOI unverified) was UNREADABLE. Note: a Consensus-listed date of 2017 and a citing paper's date of 2018 differ; cite as 2018 per the citing reference list (SEARCH-ONLY).
- Alpizar, Adesope & Wong (2020, Educ Technol Res Dev): 29 experiments, 44 effects, N = 2,726; d = .38 overall; moderated by study, participant, presentation and methodological features; benefits larger in high-quality studies, with pretests and prior-knowledge control. https://consensus.app/papers/details/w:e99d2937-1135-4be9-b0a5-0a5c64d49526/ (ABSTRACT).
- Richter, Scheiter & Eitel (2016) text-picture signaling: r = .17, CI [.11, .22] (SEARCH-ONLY, quoted in a search summary; not opened).
- Ma et al. (2026, Frontiers in Psychology), 40 online-learning studies, N = 5,049: visual cues (subtitles, colour, bold, highlighting) g = 0.261; social cues (teaching proxy, gestures) g = 0.634; combined social+visual cues g = -0.635 (negative). Moderated by learner level, material, video length, total gaze duration. Single recent paper, abstract only: https://consensus.app/papers/details/w:89548566-4118-46f3-bdab-7257babf1b4b/ . Relevance: stacking many cue types may hurt.
- Reading of the numbers (JUDGEMENT): small-to-medium benefit, strongest for retention; transfer smaller. These are mostly lab tests with short instructional material, not entertainment documentaries, so do not expect these sizes for a history channel.

### Cue types
- Colour change, arrows, spotlight, bold/underline, labels: listed as the usual cue types, with spotlights (de Koning 2010; Jarodzka 2013), colour (Ozcelik 2010) and arrows (Kriz & Hegarty 2007; Boucheix & Lowe 2010) (SEARCH-ONLY, from a search summary of a 2023 Frontiers paper https://www.frontiersin.org/journals/education/articles/10.3389/feduc.2023.1140272/pdf whose PDF I could not read).
- van Gog chapter, Cambridge Handbook of Multimedia Learning: cueing text, pictures or both, plus cues derived from expert eye movements; concludes several cue types can benefit learning. ABSTRACT only: https://www.cambridge.org/core/books/abs/cambridge-handbook-of-multimedia-learning/signaling-or-cueing-principle-in-multimedia-learning/E1DB12F23DEC7C6BABF198FB991523F4 (OPENED, abstract). I did not get her 2014 version or effect sizes from it.
- de Koning (2009 dissertation, Erasmus) OPENED abstract: cueing directs attention in text-free animations but is not sufficient to produce learning alone; active processing helped only when cues were present. https://repub.eur.nl/pub/17496
- de Koning et al. 2009 framework (SEARCH-ONLY): cue functions = selection, organization, integration; arrows may be too imprecise for small, fast changes.
- Eye tracking: signalled conditions show longer fixation on relevant areas (Schneider meta-analysis abstract, above; Jamet diagram study SEARCH-ONLY). Wang, Lin, Han & Spector 2020 (Computers in Human Behavior) tested cues in short instructional videos with a Tobii eye tracker (SEARCH-ONLY; results not seen).
- Ozcelik et al.: named only in snippets; I have no verified numbers. Not cited as evidence.

### When cueing did NOT help
- Mixed findings exist; some experiments found no benefit (Mayer & DaPra 2012, named in the Alpizar abstract). Cueing benefits shrink in low-quality studies (Alpizar abstract).
- Combined cue types: negative effect in Ma et al. 2026 (abstract; g = -0.635).
- Expertise reversal: Schneider found prior knowledge not a moderator, but a separate 2020 Cognitive Processing paper reports the argument that high-prior-knowledge learners cope better with extra information (SEARCH-ONLY). Net: unsettled.
- Cue precision: arrows can be too coarse for small targets (SEARCH-ONLY).
- "Too many cues" and "redundancy" as formal boundary conditions: I did NOT find an opened source with numbers. Mark as plausible (JUDGEMENT; consistent with the negative combined-cue result above).

### Timing of cue vs speech
- SEARCH-ONLY: a 2017 Chinese study compared cues appearing 2.6 s before, in sync with, or 2.6 s after the commentary; synchronized cues helped text-diagram integration and reduced perceived difficulty, but did not compensate for low prior knowledge (jps.ecnu.edu.cn/CN/Y2017/V40/I5/1104, not opened). The ASU JCAL15 PDF was blocked (403/404).
- Conclusion: no opened source gives a reliable lead/lag. Best-supported default is cue synchronized with the spoken referent, never after it (weak). Lead of roughly 0.2-0.5 s is JUDGEMENT.

## 2. Practical conventions (text sources)
I could not open any professional motion-design guide giving callout durations, line widths or max annotations. Everything in those categories is JUDGEMENT unless stated.
- Safe areas: SMPTE ST 2046-1 says action-safe 93%, title-safe 90%; EBU R95 margins 3.5% action / 5% graphics; older 90%/80% presets persist. SEARCH-ONLY summary (Netflix partner page and EBU PDF could not be read): https://tech.ebu.ch/docs/r/r095.pdf , https://studiopartner.netflix.net/studio/title-safe-and-safe-action (content empty). At 1920x1080, 90% title-safe = 96 px side margin, 54 px top/bottom (my arithmetic).
- YouTube player UI: I found no official 16:9 safe-area spec. Sources found were for Shorts (bottom ~35% / 672 px of 1920 occupied by UI; SEARCH-ONLY). For long-form, progress bar, captions and end-screen elements sit at the bottom/right (JUDGEMENT; Google's universal safe-zones PDF https://services.google.com/fh/files/misc/universalsafezones-youtube.pdf was found but not read).
- Okabe-Ito colour-blind-safe palette (Okabe & Ito 2008; popularised by Wong 2011, Nature Methods, doi:10.1038/nmeth.1618): orange #E69F00, sky blue #56B4E9, bluish green #009E73, yellow #F0E442, blue #0072B2, vermillion #D55E00, reddish purple #CC79A7, black #000000. Hex values read from a secondary site (OPENED, not the original): https://conceptviz.app/blog/okabe-ito-palette-hex-codes-complete-reference . The original Okabe-Ito page https://jfly.uni-koeln.de/color/ was OPENED but lists names only, no hex values; it also advises orange over yellow for thin lines/small text.
- Motion timing: Nielsen Norman Group: <0.1 s feels instantaneous, 1 s keeps flow (OPENED https://www.nngroup.com/articles/response-times-3-important-limits/). That is UI response, not animation; Material 3 duration tokens page returned no numbers. So fade/draw-on durations are JUDGEMENT.

## 3. Text readability
- WCAG 2.2 SC 1.4.3 (OPENED https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html): 4.5:1 normal text, 3:1 large text (>=18 pt, or >=14 pt bold; 18 pt ~ 24 px). Text in images is covered (images of text), with an exemption for incidental text inside a photo.
- WCAG 1.4.11 (OPENED https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html): 3:1 for graphical parts needed to understand content (arrows, outlines); exempt if text conveys the same info. Applies to web content; using it for video is my extension.
- Captions: WCAG note says captions "should not obscure or obstruct relevant information in the video" (OPENED https://www.w3.org/WAI/WCAG22/Understanding/captions-prerecorded.html). No position numbers there.
- Netflix English timed-text guide (OPENED https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-Timed-Text-Style-Guide): max 42 chars/line, 2 lines, up to 20 chars/s for adult programs. Position and min duration not given on that page.
- Apple HIG: ~11 pt minimum legible size, 17 pt body (OPENED, summary only: https://developer.apple.com/design/human-interface-guidelines/typography).
- Phone size derivation (my arithmetic, JUDGEMENT): a 1080p frame in a portrait phone player ~390 pt wide scales by ~0.2, so 56 px text = ~11 pt, matching Apple's minimum; fullscreen landscape (~844 pt) scales ~0.44, so 56 px = ~24 pt. Therefore min label 56 px, default 64 px at 1080p.
- No source found for minimum px size of video text on phones from a video platform; treat as derived.

## 4. Rulebook (1920x1080)
| Parameter | Default | Strength |
|---|---|---|
| Outline/arrow stroke | 6 px (min 4, max 10) | JUDGEMENT; 3:1 contrast target from WCAG 1.4.11 |
| Annotation colour | Vermillion #D55E00 or yellow #F0E442 on dark/sepia images; sky blue #56B4E9 on warm browns; always add dark 2 px outline/shadow | Palette = source-backed (Okabe-Ito); choice of colour per image = JUDGEMENT; check ratio per shot |
| Label text | 64 px, bold sans, white on 70% black plate (min 56 px) | Contrast numbers evidence-backed (WCAG); size derived (see section 3) |
| Label plate contrast | >= 4.5:1 | WCAG |
| Fade-in / draw-on | 250-400 ms fade, 400-600 ms draw-on for arrows/circles; ease-out | JUDGEMENT |
| Cue timing vs speech | start 0-300 ms before the spoken word, hold through it | Weak: sync better than delayed (SEARCH-ONLY); lead = JUDGEMENT |
| Min visible duration | 1.5 s; labels at least 2 s, then 1 s per 17-20 characters (reading speed) | Netflix 20 cps (evidence); rest JUDGEMENT |
| Max simultaneous annotations | 2 (1 highlight + 1 label), 3 hard cap | JUDGEMENT; supported only loosely by negative combined-cue result (Ma 2026 abstract) |
| Spotlight dim | 55-65% black outside region, 300 ms ramp, soft 40 px edge | JUDGEMENT; spotlight as cue type exists in literature |
| Zoom | slow push 5-15% over the shot; for detail zoom, hold 2+ s | JUDGEMENT |
| Safe margins | keep labels inside 90% title-safe (96 px sides, 54 px top/bottom) and out of the bottom ~150 px (captions, progress bar) | 90% = SMPTE/EBU (SEARCH-ONLY); 150 px = JUDGEMENT |
| One cue type per idea | do not stack arrow + circle + glow on same target | JUDGEMENT + Ma 2026 negative combined effect (abstract) |
| Numbered markers | 80 px circle, number 48 px min; keep to 3 per shot | JUDGEMENT |

## 5. Pitfalls and YouTube policy
- Pitfalls (JUDGEMENT unless noted): covering the subject; arrows imprecise for small details (de Koning, SEARCH-ONLY) so use a circle/box or zoom; red on red-brown sepia (use outline plate); text on busy textured paper without plate; annotation appearing after the narrator moves on; labels colliding with burned-in or auto captions (WCAG: captions must not obscure relevant info); stacking effects; bouncy/pop animations on serious archival material; cues on non-essential details (cue only what narration names, since cues are meant to direct attention to critical elements per Schneider abstract); inconsistent colour meaning across the video; tiny text; low-contrast thin lines.
- YouTube policy (https://support.google.com/youtube/answer/2801973, OPENED): no rule about annotation or overlay styling. Related: scraped/reposted content without commentary, educational value or unique editing is prohibited; misleading thumbnails are prohibited; repetitive AI mass-produced content is prohibited. Whether overlays alone count as transformative is not stated. The reused-content monetization page I tried (answer/12505019) returned 404, so monetization policy on reused images is UNVERIFIED.
- Licence caution outside the question: annotating open-licence images may need credit text; not researched.

## Gaps
Not opened: full Schneider, van Gog 2014, Ozcelik, Wang 2020, cue-timing studies, any motion-design guide, official YouTube safe-area guidance. Treat all rulebook numbers marked JUDGEMENT as starting defaults to A/B on your own retention data.
