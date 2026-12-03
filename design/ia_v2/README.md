# IA v2 mockups (proposal, 2026-12-03)

HTML in `html/` (`python3 build.py`, then `node shoot.js`). All text is invented. Not tested in Colab or Gradio.

## Structure
```
Row 1 (global): brand | video switcher | + | Home  Voices  Styles  Library  Settings | saved, bell, gear, Paste JSON, Info
 Home      videos list, Continue, New video (always blank)
 Voices    voice library (record, import, manage)
 Styles    subtitle styles | channel looks | card+diagram styles
 Library   reusable media
 Settings
Row 2 (per video, only when open): Back to Home + title | Script  Voice  Scenes  Subtitles  Review  Render  Package | progress line
 Video Home = dashboard of the 7 steps (reached by the title or Back)
Every step page: sticky footer = Done / Missing (derived) | Back | Next: <step>
```
Row 2 glyphs: done (check), in progress, needs attention (triangle), locked (padlock), plus "ready, not started" (dashed circle).

## Steps: entry and exit
| Step | Unlocked when | Next unlocks when |
|---|---|---|
| Script | Start of a new video | Script pasted; press Start process (creates the video) |
| Voice | Start process done | Every paragraph has non-stale audio (heard back is optional) |
| Scenes | Voice done | Every beat has media; no blocked beat (e.g. missing AI label) |
| Subtitles | Scenes done | A style is chosen |
| Review | Subtitles done | Every beat reviewed, no open flag |
| Render | Review done | A draft exists (final is optional) |
| Package | Render done | Title, description, credits, AI-use checklist 5/5 |

Switching video keeps the step; if the target step is still locked, it opens that video's Video Home.

## Row contents
Row 1 is the same everywhere. Row 2 exists only inside a video. Editors (IA12) and Login (IA11) hide both rows.

## Open questions (my default first)
1. Strict order or free jumps? Strict forward, free return to done steps.
2. Hearing every voice before Next? Optional, shown as a warning.
3. Gear icon and Settings tab overlap? Gear = quick motion/theme popover, tab = full page.
4. Video title shown twice (switcher and row 2)? Keep both; row 2 is the anchor, switcher is for changing.
5. Where do voice and look live? Chosen in the Script step, changeable in Voice and Scenes, with a stale warning.
6. Is "Scenes" the right name? Yes; alternatives: Pictures, Media.
7. Review before or after Subtitles? After (it reviews the whole result).
8. Delete a video from Home? Row menu with a confirm dialog, not in the footer.

Files: IA1..IA13 PNGs (IA9 shows both menus together); `*_1100.png` are 1100 px versions.
