# Spec: Universal Section Inspector (design once, reuse everywhere)
Mockups: `V3_17_inspector_voice` (drawer, Form tab; also `_1920`), `V3_18_inspector_subtitles` (full-screen, split Form+JSON with an error), `V3_19_inspector_scene` (Ask AI tab), `V3_20_inspector_render` (History/diff tab, also `_1100`). Subtitle studio embeds a compact version (tabs Style/Pacing/JSON/Docs/Ask AI).

## Purpose
Every configurable thing (voice, pronunciation, subtitle style, pacing, beat/media, card, diagram, GIF, render, package, channel look, app prefs) opens the SAME panel from where the user works. One component, one schema per section; pages only supply `section id`, schema, current value, defaults, docs, AI-instruction text.

## Opening
- Row-2 button "Advanced" (`Alt .`) = the step's section. Small "Advanced / Settings" links next to any control group open the matching section (voice options, beat settings, style editor...). Ctrl K "Open <section> settings". Video home "Video settings".
- Never navigates away; closes with `Esc` / X; unsaved changes prompt "Apply / Discard / Keep editing" (no browser dialog).

## Layout
| Width | Mode |
|---|---|
| 1100 | Drawer 480 px over the page (scrim). Tab row scrolls horizontally if needed (icons only below 460). Footer buttons shrink to icons. |
| 1440 | Drawer 560 px. Expand button -> full-screen. |
| 1920 | Docked split pane 720 px that pushes the page (no scrim) so the user sees the effect live; Expand -> full-screen. |
| Full-screen | Two columns: Form (left) and the active other tab (right), e.g. JSON beside the form (V3_18). Used by Subtitles, Card, Diagram, Render when editing a lot. |
Header: section name, owner (video/step), preset select, expand/dock, close. Strip: scope (This video / Default), validity (Valid or N errors), "N changes vs saved". Footer: Reset, Diff, Undo (left); Save as preset, Apply (right; Ctrl Enter). Apply is disabled while invalid.

## Tabs
1. **Form** - generated from the JSON Schema (type, enum, min/max, default, description). Widgets: slider+stepper, segmented (<=5 enum), custom select (more), switch, swatch+picker, list editor (pronunciation), nested groups collapsible. Every field row: label, (i) short help, key path in mono, current value, **doc paragraph** (what it does, range, default, example), changed marker (clay bar on the left), per-field Reset (appears on hover/focus), error text under the field.
2. **JSON** - code editor with line numbers, syntax colour, live validation (schema + semantic rules), per-field error list with "Fix to <suggestion>" action, Format, Copy JSON, Paste JSON (validated before replacing), unknown keys kept and flagged. Form and JSON are two-way; a bad JSON never changes the form until valid (form shows "JSON has errors").
3. **Docs** - full field documentation rendered from the same schema: table of fields with type, range, default, effect, 1-2 examples, "common recipes". Search box. Links from (i) open the row.
4. **Ask AI** - "Copy AI instructions": checkboxes for what to include: schema + field docs, task wording (editable template with `{beat}` `{video}` placeholders), **hidden preamble variants** (strict-JSON, image-AI, video-AI, review) that are stored in the app, not shown in normal views, and always copied when chosen; Copy instructions; Copy blank template; Paste answer box (validated, shows a diff before applying). Token estimate shown.
5. **History** - last 20 versions for this video+section, Restore; "Now vs saved" diff table; presets list.

## Presets
Save as preset (name, scope: this channel), load, rename, delete (undo toast), duplicate. Shared across videos; marked "used in N videos". Applying a preset is one undo step. "Default" scope writes the channel default; videos can override and show "overrides default" chip. Export/import preset as JSON file.

## States
Loading: skeleton rows. Offline: Form editable, Apply queues? No: Apply disabled with "Needs the server" only for sections that need server validation; schema validation is client-side. Error: per-field plus summary count on the JSON tab badge. Reduced motion: drawer fades.

## Keyboard
`Alt .` open, `Esc` close, `Ctrl Enter` apply, `Ctrl Z/Shift Z` undo/redo, `Ctrl S` save preset, `1-5` switch tabs when focus is on the tab row, `/` search docs, `Alt R` reset section.

## Data
Reads: schema file per section (`schemas/<section>.json`), current value, defaults, presets, history. Writes: section value into the video project (or channel default), presets dir, history. Schemas are the one source for Form, validation, Docs and AI instructions (existing `spec.py` docs() / parse_paste() is the base).

## Acceptance tests
1. Changing a form field updates JSON and diff; editing JSON to valid updates the form.
2. Invalid JSON shows line + field message, Apply disabled, form unchanged.
3. Copy AI instructions output = hidden preamble + task + schema docs, and parse of an AI answer round-trips.
4. Preset save/load/rename/delete and "overrides default" chip.
5. Same component renders Voice, Subtitles, Beat, Render with only schema differences (unit test over 4 schemas).
6. At 1100/1440/1920 no page scroll; drawer body scrolls alone; focus trapped, returns to opener.
7. Undo restores previous value and JSON.
