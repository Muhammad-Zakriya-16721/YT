# Design notes - UI mockups (2026-12-02)
Mocks: `design/mock/ms_S1..S8.html` (rebuild: `python3 design/mock/build.py`), PNGs 1440x900 in `design/screens/`. All demo text is invented (placeholder). The Words (transcript) view is NOT designed here; it only has a tab ("Words" + "transcript" tag) and "Words view" buttons.

## Tokens (copied from `studio-app/prototype.html`)
bg #171614, rail #141311, raise #1e1c19, sunk #12110f, pop #242220, line rgba(255,244,228,.08/.14), text #ebe6dd, mute #aea89b, faint #948e82, clay #d08a5c / clay2 #e6b48f, ok #93b57a, warn #d6a24a, bad #d4695a. Fonts: Inter UI 13px, serif (Iowan/Charter/Georgia) for headings and script text, mono for numerals. Radii 6/8/12; pills 99.

## Components
Top bar (46 px: brand, 7 tabs, "Info" i-button, no status pills); left rail (paragraph/step list with chips); cards (raise, 12 px radius, clay border = selected); tags/chips (neutral, ok, warn, bad, clay); segmented control; switch; checkbox; radio; progress bar; grid table; dashed drop zone; grey hatched image placeholder; tools pair "Paste JSON" + "Copy AI instructions" (top right of each content screen).

## Spacing
Page padding 22-34 px, card padding 16 px, gaps 8/12 px, rail 300-360 px, right panel 330-380 px. Everything fits 1440x900 without scrolling in the mocks.

## Decisions (approve or change)
1. Tabs: Script, Voice, Visuals, Words, Media, Preview, Package, always visible. Default: yes.
2. Info is one round "i" button top right; GPU/Drive/timings only in its card. Default: yes.
3. "Heard back" has 3 states (sounds right / redo / not heard), keys H and R, cleared when text changes. Default: yes.
4. Stale audio shows an amber banner plus a "stale" chip in the rail and blocks Final render. Default: yes.
5. Visuals stepper is a left column of 5 cards with chips; the active step fills the right. Default: yes.
6. AI check runs first and its flags show as chips; you do a full pass in Words view before Final unlocks. Default: yes.
7. Draft vs Final and 16:9 vs Shorts are two segmented controls in the Preview right panel. Default: yes.
8. AI media needs an on-screen label; photoreal AI with no label blocks the beat. Default: block.
9. Package: first title option is the AI pick, you can still pick another; disclosure checklist must be 5/5 before "ready". Default: yes.
10. Home shows a "Continue" card for the last video above the full list. Default: yes.
