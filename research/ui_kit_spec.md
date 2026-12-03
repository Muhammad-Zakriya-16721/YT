# VS UI kit spec (2026-12-03)

Files: `design/ui_kit/ui.css`, `ui.js` (one IIFE, `window.VS`), `demo.html`, `test_kit.js`. Vanilla; classes `vs-`, tokens `--vs-*`.

## Evidence vs judgement
- OPENED: APG select-only combobox https://www.w3.org/WAI/ARIA/apg/patterns/combobox/examples/combobox-select-only/ ; APG tabs, switch, dialog-modal (same site, /patterns/); Apple HIG Motion https://developer.apple.com/design/human-interface-guidelines/motion ; web.dev https://web.dev/articles/animations-guide and /stick-to-compositor-only-properties-and-manage-layer-count ; MDN prefers-reduced-motion, will-change, View_Transition_API ; FLIP https://aerotwist.com/blog/flip-your-animations/
- NOT OPENED (page rendered empty): Material 3 motion. Our curves/ms are JUDGEMENT, not Material-verified. Slop tells: SEARCH-ONLY (blogs, not studies). WCAG numbers and View Transition limits are from memory (pages did not state them).
- Evidence-backed: only transform/opacity; `will-change` sparingly; reduce = fade instead of large movement, keep essential progress subtler; motion purposeful, brief, cancelable, not on frequent actions; APG key maps; FLIP for reorder.
- Judgement: all durations/easings, clay-only accent, no stagger, equaliser loader.

## Tokens
| Group | Values |
|---|---|
| Surface | bg #171614, rail #141311, raise #1e1c19, sunk #12110f, pop #242220, hover #2c2924 |
| Line | rgba(255,244,228) at .08 / .14 / .28 |
| Text | #ebe6dd, mute #aea89b, faint #948e82 |
| Accent | clay #d08a5c, clay2 #e6b48f (hover), ink #1c120b |
| Status | ok #93b57a, warn #d6a24a, bad #d4695a, info #7fa0c6 |
| Space | 4 8 12 16 24 32 48 |
| Radius | 4 6 8 12 pill |
| Elevation | none on surfaces (hairlines). e1 popover/toast, e2 dialog only |
| Type | UI sans stack (Inter first), serif for headings/script, mono tabular for numerals |

## Motion rules (exact)
| Token | Value | Use / why |
|---|---|---|
| `--vs-d-press` | 90 ms | press scale .965 (button), .9 (icon button); must feel instant |
| `--vs-d-1` | 140 ms | hover colour, tooltip |
| `--vs-d-2` | 200 ms | popover/select open, label float, toast |
| `--vs-d-3` | 300 ms | sliding indicators, panel in, dialog in, check draw |
| `--vs-d-4` | 480 ms | progress fill (long, eased: tracks a changing value) |
| `--vs-d-exit` | 130 ms | every exit: leaving is faster than arriving |
| ease-out `.2,.8,.2,1` | arrivals | fast start = immediate response, soft landing |
| ease-in `.4,0,1,1` | exits | accelerates away |
| ease-io `.4,0,.2,1` | loops/moves between visible states | |
| spring `.34,1.56,.64,1` | switch knob, radio dot, press release | small overshoot on small objects only |

- Only transform and opacity animate. Exceptions, each a one-property paint on a tiny box: colour/border-colour fades.
- Overlays: origin-aware scale .96 + 6 px shift; transform-origin from the trigger centre; flips side.
- No option stagger in menus (frequent interaction, HIG). No `will-change` in CSS; WAAPI promotes layers while it runs.
- Reduced motion (`prefers-reduced-motion`): shift 0, scale 1, durations 80-100 ms, so overlays fade only; indicators and thumbs jump; FLIP is skipped; spinner becomes an opacity pulse; shimmer off; indeterminate bar becomes a pulsing full bar; equaliser holds still; toast timer bar hidden. JS reads `VS.reduced()` live.

## Components: behaviour and a11y
- **Button**: primary/secondary/ghost/danger, sm. `aria-busy=true` keeps label in flow (no width jump), blocks clicks, stays focusable. Focus ring 2 px clay, offset 2.
- **IconButton**: 32 px (>=24 for WCAG 2.5.8). Needs `aria-label`. `aria-pressed` drives the two-icon swap (play/pause, copy/check).
- **Select**: APG select-only combobox. Trigger `role=combobox`, `aria-expanded`, `aria-controls`, `aria-activedescendant`; list `role=listbox`. Keys as APG: Down/Enter/Space open; Up/Home/End open on first/last; PageUp/Down 10; Enter/Space commit; Tab commits and moves on; Alt+Up commits; Esc closes, keeps value; type-ahead with 600 ms buffer, repeated letter cycles. Disabled options skipped. Highlight is one element that slides (transform). List renders in `.vs-layer` (fixed), flips above when space is smaller, so overflow:hidden parents cannot clip it. Outside pointerdown closes. Event `vs:change`. APG puts `aria-selected` on the highlighted option, not the committed one; committed value shows as a check and in the trigger text.
- **Tabs**: APG, automatic activation (panels pre-rendered), roving tabindex, Left/Right wrap, Home/End, panel `tabindex=0`. Underline = translateX + scaleX of a 100 px element. Panels cross-fade in one grid cell.
- **Segmented**: radiogroup, arrows move and select, equal columns so the thumb needs translateX only.
- **Switch / checkbox / radio**: native inputs underneath (`role=switch` on a checkbox, APG-allowed), so Space, forms, indeterminate work natively.
- **Field**: floating label, centre-growing focus line; invalid = border + line + message (`aria-invalid`, `aria-describedby`).
- **Stepper**: native number input + buttons, hold to repeat (420 ms, then 70 ms), buttons disable at min/max.
- **Tooltip**: `data-vs-tip`; 450 ms delay, 0 on keyboard focus or if one closed <400 ms ago; `aria-describedby`; Esc hides.
- **Popover**: non-modal, focus moves in, Esc and outside click close, focus returns.
- **Dialog**: `role=dialog aria-modal`, `aria-labelledby`, focus to `[data-autofocus]` or first control, Tab/Shift+Tab trapped, Esc/scrim close, focus returns to opener.
- **Toast**: `aria-live=polite` region; errors `role=alert`; 5 s (8 s errors), pause on hover/focus, close button; neighbours FLIP into the gap.
- **Progress**: `role=progressbar` + `aria-valuenow`; `VS.progress(el, 0..1 | null)`.
- **Working loader**: equaliser bars + mono elapsed time, `role=status`. Skeleton: translateX shimmer.
- **Chip**: colour + glyph shape + word (WCAG 1.4.1).
- **Card**: hover lifts 2 px, press .99, selected = clay border. **FLIP list**: `VS.flip(container, mutate)`, `VS.remove(node)`.

## Anti-slop checklist (use on every screen; sources SEARCH-ONLY, rules are judgement)
1. No purple/blue gradient. Flat surfaces, one clay accent.
2. No glassmorphism or blur. Opaque surfaces and hairlines.
3. No emoji or icon-font icons. Drawn SVG, one stroke weight.
4. No grid of identical rounded cards with heavy shadows. Rows and hairlines; shadow only on overlays.
5. Not everything centred. Left-aligned reading column, asymmetric label/content split.
6. No decorative blobs, orbs or stock hero. Every element carries information.
7. No default-looking type. Serif script/headings, mono numerals.
8. No bounce on every hover. Spring only on small toggles; hover = colour change.
9. No animation without a job (feedback, continuity, state). Frequent actions get none.
10. No spinner-only waits. Say what is working and for how long (equaliser + elapsed).
11. No colour-only status. Colour + shape + word.
12. No unstyled native popups in the main flow, no invisible focus.

## Tested
Chromium + Playwright, 72 checks pass (`node design/ui_kit/test_kit.js`): keyboard, placement, transitions, reduced motion, console errors, screenshots <300 KB.

## Known limits
- Not run inside Gradio or Colab. `gr.HTML` inserts markup via innerHTML, so inline `<script>` will not run (UNVERIFIED here): load `ui.js` through Blocks `head`/`js`, and `ui.css` through `css`/`head`. `VS.init(root)` re-wires after Gradio re-renders; a MutationObserver also does it.
- Gradio CSS may leak into `button`/`input`; check once in situ.
- Overlays live in a body-level layer; inside an iframe (Colab) they clip to it and shortcuts need iframe focus; single-key shortcuts must be focus-scoped (WCAG 2.1.4).
- Modal dialog does not set `inert` on the page behind (it traps Tab and uses `aria-modal`); screen-reader virtual cursor behaviour is untested.
- No screen reader used; only Chromium tested (`:has()`, `color-mix()` need current Safari/Firefox, unverified). Indeterminate dash uses CSS `d:path()` (Chromium only).
- View Transitions API not used (FLIP covers our lists).
- Combobox-lite not built. Inter not bundled.
