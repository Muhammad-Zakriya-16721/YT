# Text-prompted box proposal for archival aqueduct pictures: model survey + real test

Date: 2026-12-02. Everything marked UNVERIFIED was not confirmed from a page or file I opened.

## 1. Candidate models (all facts below come from pages I opened)

| Model | Exact HF ids (confirmed to exist via HF API) | Code licence | Weights licence | Size | Notes |
|---|---|---|---|---|---|
| OWL-ViT | google/owlvit-base-patch32 | HF tag apache-2.0 | HF tag apache-2.0 | 153M params (safetensors metadata) | transformers native |
| OWLv2 | google/owlv2-base-patch16-ensemble, google/owlv2-base-patch16, google/owlv2-large-patch14-ensemble | Apache-2.0 (HF tag) | apache-2.0 (HF tag) | base 155M, large 438M | 960x960 input, transformers native; see padding caveat |
| Grounding DINO | IDEA-Research/grounding-dino-tiny, IDEA-Research/grounding-dino-base (also openmmlab-community/mm_grounding_dino_tiny_o365v1_goldg_v3det) | Apache-2.0 (github.com/IDEA-Research/GroundingDINO page shows "Apache-2.0 license"; README has no commercial-use statement) | apache-2.0 (HF tag) | tiny 172M, base 233M | README AP: COCO zero-shot 48.4 (T) / 56.7 (B); the page gives inconsistent numbers (52.5, 48.4, 48.5), so treat as approximate. No FPS in README. |
| Florence-2 | microsoft/Florence-2-base, microsoft/Florence-2-large, florence-community/Florence-2-base | n/a on card | MIT (card: "License: mit") | base 232M, large 777M | Needs trust_remote_code=True on the microsoft/ repos. Tasks listed on the card: `<OD>`, `<CAPTION_TO_PHRASE_GROUNDING>` (needs caption text), dense region caption, OCR. The card did not list open-vocabulary detection or referring-expression segmentation. Zero-shot COCO det mAP 37.5 (large). |
| YOLO-World | wondervictor/YOLO-World (.pth checkpoints, not transformers) | GPL-3.0 (LICENSE file opened). README: "supported for commercial usage", commercial licence available by contacting the authors | HF tag gpl-3.0; README states no separate weights licence | n/a (not on page) | Abstract: 35.4 AP on LVIS at 52.0 FPS on V100 (arxiv.org/abs/2401.17270). Not run through transformers. GPL is the awkward one for a closed pipeline; you only run it, but get legal advice. |
| GLIP | GLIPModel/GLIP (checkpoints .pth, no licence tag) | MIT (repo page) | Not stated on repo page | n/a | Repo archived read-only (page says archived 26 Oct 2026), checkpoint links had expired and moved. Not recommended. |
| SAM 2 / 2.1 | facebook/sam2.1-hiera-tiny, facebook/sam2.1-hiera-large | Apache-2.0 | Apache-2.0 (README: checkpoints, demo and training code) | tiny 39M, large 224M | A MASK model, takes point/box prompts, no text. Useful only AFTER a box exists (spotlight shape). README A100 FPS: tiny 91.2, large 39.5. |
| Multimodal LLM | n/a (API) | n/a | Per provider terms (not checked) | n/a | Gemini docs (aistudio.google.com/docs/image-understanding) say boxes come back as `box_2d` `[ymin,xmin,ymax,xmax]` normalised 0-1000, segmentation masks supported since 2.5; the page's examples all use a model named `gemini-4-hydrogen`. No accuracy figures given. Claude docs (platform.claude.com/docs/en/build-with-claude/vision-coordinates) say Claude works best with absolute pixel coordinates, does not do well with 0-1000 normalised ones, images are resized server-side (you must rescale), spatial reasoning has limits, and results should be spot-checked visually. |

Monetised-video question: the Apache-2.0 and MIT licences above permit commercial use; I did not find any non-commercial clause on the pages opened for OWL, Grounding DINO, Florence-2, SAM2. Boxes you generate are just numbers; the licence matters for redistributing code/weights, not for the output. I am not a lawyer; I did not read the full licence texts of weights in the training-data sense (dataset terms: UNVERIFIED). GPL-3.0 (YOLO-World) is the only copyleft one; GLIP weights licence is unstated.

GPU RAM and speed for T4: no page I opened gives T4 numbers. See section 3.

### transformers snippet used (works; transformers 5.25.0, torch 2.15.0+cpu)
```python
proc=Owlv2Processor.from_pretrained("google/owlv2-base-patch16-ensemble")
model=Owlv2ForObjectDetection.from_pretrained(...)
inp=proc(text=[["a photo of arch","a photo of river"]],images=img,return_tensors="pt")
out=model(**inp)
S=max(img.size)   # OWLv2 pads to a square: boxes are relative to the PADDED square
r=proc.image_processor.post_process_object_detection(out,threshold=0.0,target_sizes=torch.tensor([[S,S]]))[0]
```
Gotchas hit: in transformers 5.x `Owlv2Processor` has no `post_process_object_detection` (use `.image_processor.`, or `post_process_grounded_object_detection`); target_sizes must be the padded square, not (H,W).

## 2. Experiment

Images: all 5 downloaded fine (HTTP 200) from iiif.wellcomecollection.org at 1000 px wide; Wellcome catalogue API confirms licence `pdm` (Public Domain Mark) for all five. Weights downloaded from huggingface.co without problems in this sandbox. Model: google/owlv2-base-patch16-ensemble, CPU, fp32. Prompts (same for every image): arch, aqueduct, river, bridge, people, tower, each sent as "a photo of <word>". ("arches" was not run; 6 prompts only.) Top-3 boxes per prompt are drawn (red = top-1, thick). Raw numbers: results.json.

Per-image contact sheets (6 panels each): `/home/user/research/grounding_test/<ID>_owlv2_top3_per_prompt.png`

### Results (judged by me looking at each panel; top-1 box only)

| Image | Prompt | Top-1 score | Correct? | Judgement |
|---|---|---|---|---|
| V0014488 Smyrna | arch | 0.381 | YES | box on one top-tier arch, tight; next two boxes also single arches |
| | aqueduct | 0.190 | NO | box on masonry building at right edge, not the arcade |
| | river | 0.189 | PARTLY | box covers the stream but also the bush and rocks, loose |
| | bridge | 0.648 | PARTLY | box around the arcade AND everything below it (rocks); acceptable for "the whole thing", not for the arcade alone |
| | people | 0.081 | NO | no people present; box on a pale hole in rock. Low score, correctly |
| | tower | 0.031 | NO | no tower; box on tree/edge. Low score, correctly |
| V0031015 Pont du Gard | arch | 0.408 | YES (clipped) | lower-tier arch at right, box cut by image edge; it is NOT the largest arch |
| | aqueduct | 0.076 | NO | small box on a rock/lower arch |
| | river | 0.643 | PARTLY | covers river but spreads onto the bank; left-biased |
| | bridge | 0.607 | YES (loose) | one big box over the upper two tiers; misses lower tier |
| | people | 0.011 | n/a | no visible people; score ~0, correct to be low |
| | tower | 0.111 | NO | box on bush/rock |
| V0012838 Lisbon | arch | 0.334 | YES (plausible) | one tall arch near the centre, at the tall arch's position; roughly tight |
| | aqueduct | 0.147 | NO | box on hillside at left, not the arcade |
| | river | 0.341 | YES | stream at left foreground, small portion only |
| | bridge | 0.513 | YES | whole arcade |
| | people | 0.089 | YES | small figures at bottom (very low score for a correct hit) |
| | tower | 0.101 | NO | village buildings |
| V0020176 Segovia engraving | arch | 0.305 | NO | box on the arcaded loggia of a building at far left, not the aqueduct (second box: an aqueduct pier, 0.25) |
| | aqueduct | 0.069 | NO | ground at bottom left |
| | river | 0.037 | NO | no river in the picture; box on street |
| | bridge | 0.236 | NO | cart and horses |
| | people | 0.127 | YES (partial) | small group near the cart; there are many more people, only one group boxed first |
| | tower | 0.498 | YES | the church bell tower at left, tight |
| V0031018 Segovia photo | arch | 0.197 | NO | tiny box on a pier under the second tier; the big arches at left got lower-ranked boxes |
| | aqueduct | 0.307 | YES but useless | box = whole image |
| | river | 0.063 | NO | no river; box on street/building |
| | bridge | 0.046 | NO | box on a roof |
| | people | 0.128 | YES (tiny) | tiny figures at bottom right |
| | tower | 0.449 | NO/doubtful | box on building at right edge; bell tower in the distance not boxed |

Tally (top-1, my judgement, 30 rows): correct 11 (incl. one clipped and one whole-image box), partly correct 3, wrong 15, not applicable 1 (people in V0031015). Of the wrong ones, several are prompts for things not in the picture (people/tower in Smyrna, river in the Segovia engraving), where a low score is the right answer.

### Failure modes observed
- Whole structure instead of the part: "aqueduct" and "bridge" boxes take the entire arcade or the whole frame; "aqueduct" on V0031018 returns the whole image (technically right, useless).
- Plural/part ambiguity: "arch" returns ONE arch, never "the tallest". Which arch wins is arbitrary (small lower-tier arch beat the big central arches on Pont du Gard and Segovia photo). "Tallest arch" cannot be expressed by this model; a superlative needs a rank-by-box-height step after getting all arch boxes (not tested).
- Score is not comparable across prompts or images: a correct "arch" is 0.38, a correct "people" 0.09, a loose "bridge" 0.65, a wrong "tower" 0.45 (Segovia photo). A single global threshold would pass wrong boxes and reject right ones.
- Absent things still get boxes: "river" in the Segovia engraving (0.037), "tower" in the Smyrna photo (0.031). Only the low score signals this.
- Domain confusion in engravings: the building arcade in V0020176 beat the aqueduct for "arch". Captions printed on engraving margins did not win any top-1 box in this run (no text confusion seen, not tested with text-related prompts).
- Small objects: people are found only as small low-score boxes, never reliably the whole crowd.
- Box clipping at the image edge (V0031015 arch).
- The model pads to a square: forgetting to scale by the padded size silently shifts boxes (I hit this API and handled it).

## 3. Timing

CPU here: 4 vCPU, 15 GB RAM, torch 2.15 CPU, OWLv2 base, 960x960, fp32, forward pass only (excludes preprocessing and model load):

| Image | 6 prompts in one pass | 1 prompt |
|---|---|---|
| V0014488 | 6.3 s (first call, includes warm-up) | 3.8 s |
| V0031015 | 3.4 s | 3.2 s |
| V0012838 | 3.2 s | 3.2 s |
| V0020176 | 3.7 s | 3.4 s |
| V0031018 | 3.4 s | 3.4 s |

So cost is per IMAGE (~3.3 s), not per prompt: the image encoder dominates; 6 prompts cost about the same as 1 (about 0.55 s per prompt amortised over 6). Cache the image embedding if the same picture is queried repeatedly (not implemented in my script).

T4 estimate (ESTIMATE, UNVERIFIED): no OWLv2-on-T4 number was found in any page I opened. Rough reasoning only: a T4 is typically 1-2 orders of magnitude faster than 4 CPU cores for ViT inference, so I would expect on the order of 0.1-0.5 s per image in fp16. Treat as a guess and measure on Colab. Published nearby numbers I did open: YOLO-World 52.0 FPS on V100 (arXiv abstract); SAM 2.1 tiny 91.2 / large 39.5 FPS on A100 (GitHub README). Both are different GPUs, so only an order-of-magnitude hint. GPU RAM for OWLv2 base: not measured (155M params, ~0.6 GB of fp32 weights from the param count; activations UNVERIFIED).

Not run: Grounding DINO, Florence-2, YOLO-World, GLIP, SAM2, Gemini/Claude. Their rows in section 1 are from model cards/READMEs only, with no accuracy tested on these pictures.

## 4. Recommendation

Should the app auto-propose boxes? Yes as a PROPOSAL only, never auto-applied. On my 30 rows the top-1 box was right 11 times, partly right 3, wrong 15. That is far too weak to publish unreviewed in a video about historical monuments.

Conditions:
- Always show the proposed box over the image and require a human click (accept / drag-adjust / reject). Treat the box as a starting position, not a fact.
- Confidence: thresholds must be per-prompt-type, not global. In this run a score >= 0.35 gave: correct (arch 0.38, arch 0.41, river 0.64, bridge 0.65, bridge 0.61, bridge 0.51, river 0.34 ok, arch 0.33 ok, tower 0.50 ok) and wrong (tower 0.45 on V0031018). So even high scores err. Use score only to order candidates and to decide the default UI state: >= 0.35 "proposed, needs approval"; 0.10-0.35 "low confidence, show top-3 candidates to pick from"; < 0.10 "not found, ask a human to draw". These numbers are tuned on 5 images only (UNVERIFIED as general).
- Prefer asking for the specific part ("arch") and let the app pick by geometry (e.g. tallest = max box height among top-N arch boxes above a score floor) rather than trusting the model with superlatives. Not tested.
- Add a second opinion where cheap: when an MLLM can see the image, let it choose among the model's top-3 candidates (candidate ids drawn on the picture) instead of inventing coordinates. Not tested. Claude's own docs say pixel coordinates are best and need rescaling and visual spot-check.
- Fallback when score is low: keep the annotation but mark `unresolved`; the UI prompts the human to draw. Never render an unresolved annotation in the final video.

JSON sketch:
```json
{
  "type": "box",
  "target": "the tallest arch",
  "resolve": {
    "status": "proposed",            // unresolved | proposed | approved | manual
    "model": "google/owlv2-base-patch16-ensemble",
    "query": "arch",
    "score": 0.38,
    "candidates": [{"x":0.38,"y":0.14,"w":0.04,"h":0.12,"score":0.38}],
    "rule": "max_height_of_top5"
  },
  "x": 0.38, "y": 0.14, "w": 0.04, "h": 0.12   // present only once approved or manual
}
```
The renderer must refuse any annotation whose status is not `approved` or `manual`, and the approver, model id and score should be stored for audit.

### 5 ways this could silently mislead a viewer
1. Wrong but confident-looking box: a plausible arch/tower box on the wrong object (Segovia engraving "arch" on a building loggia; photo "tower" on a roof-edge building) is accepted at a glance, so the narration says one thing while the viewer sees another.
2. Plausible box for something that is not there: absent items still get boxes (river in the Segovia engraving), so a highlight can "prove" a feature that does not exist in the picture.
3. Superlative drift: "the tallest/largest arch" is turned into "an arch", and the app highlights a small one; the viewer infers the wrong monument proportions.
4. Whole-vs-part: "aqueduct" or "bridge" resolves to the entire frame or a loose region including rocks and buildings, so a spotlight implies the highlighted surroundings are part of the structure (e.g. the later lower bridge, the rocks).
5. Coordinate/geometry errors that look fine: OWLv2's padded-square coordinates, MLLM images resized server-side (Claude docs), Gemini's 0-1000 [y,x,y,x] order, and box clipping at edges all shift or crop boxes by small amounts, and a cropped video frame or a different aspect ratio re-shifts them; the highlight lands next to the object and nobody notices. (Also: box score looks "scientific" but is not calibrated across prompts.)

## Caveats
Only 5 images x 6 prompts, single model, my own visual judgement (no ground truth boxes). Only OWLv2-base on CPU was run. Image licence check relied on Wellcome catalogue API `pdm` label. The Gemini doc's model name `gemini-4-hydrogen` is quoted from the page, not verified by running it.
