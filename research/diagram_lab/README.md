# diagram_lab: 4 recipes for the current JSON engine (2026-12-02)

Specs are plain engine JSON (`studio-app/studio/diagram_schema.py`). All four pass the validator and render with the unchanged engine.
`make_recipes.py` only generates them (it does the trig for the arch stones and the pseudo-random gravel); the JSON is the real input.

## Render (nothing in the project is written except the output folder you name)
```
cd /home/user/yt/research/diagram_lab
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/home/user/yt/studio-app
python3 -m studio.diagram 1_arch_load_path.json         --size 960x540 --out /tmp/dl --png 4,12
python3 -m studio.diagram 2_road_layers_buildup.json    --size 960x540 --out /tmp/dl --png 5,13
python3 -m studio.diagram 3_timeline_three_dates.json   --size 960x540 --out /tmp/dl --png 3,10
python3 -m studio.diagram 4_before_after_beam_arch.json --size 960x540 --out /tmp/dl --png 7,12
```
Add `--size 1920x1080` for final quality. `--size 540x960` = 9:16 (see below). Exit code 2 = invalid spec.

## Measured here (4 CPUs, ss=2, 30 fps)
| spec | elements / 60 | steps / 120 | 960x540 s per video-s | 1080p s per video-s |
|---|---|---|---|---|
| 1 arch | 26 | 27 | 0.25 | 0.92 |
| 2 road layers | 43 | 43 | 0.28 | 0.93 |
| 3 timeline | 19 | 23 | 0.27 | not run |
| 4 before/after | 28 | 27 | 0.27 | not run |

## Files
- `png/*_t*.png`: end frames I looked at. `png/limit_dashed_arrows_v1.png` = first draft of spec 2, kept because it shows the dashed-arrow artefact (dashes render as scribbled dots). The shipped spec 2 uses solid arrows.
- `png/3_timeline_three_dates_9x16_t11.png`: 9:16 render, a small 16:9 picture centred in a tall frame.
- Spec 4 fails validation at `--size 540x960` (text scale 1.3 makes its bottom message overlap the caption).
- Spec 3 dates (312 BC, 144 BC, AD 52) and aqueduct names are demo values and were not checked against a source; the on-frame caption says so.
