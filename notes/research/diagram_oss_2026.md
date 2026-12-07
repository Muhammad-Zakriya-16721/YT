# OSS check for the Diagram editor (v3-11), 2026-12-07
Scope: edge routing and auto-layout ideas only. Time-boxed. I did NOT add any dependency. UNVERIFIED: licence and size lines below come from my memory of these projects and were not re-checked online in this session (no web check was run); verify before any adoption decision.
| Candidate | Licence (UNVERIFIED) | Idea worth copying | Adopt? |
|---|---|---|---|
| dagre / ELK (elkjs) | MIT / EPL-2.0 | layered layout: columns by link distance, then crossing reduction. Built here as `diagram_doc.layout_all` (columns by BFS depth, rows evenly spread; no crossing reduction) | No: one-file page, no CDN; ours is 30 lines |
| React Flow | MIT | handles on node edges, drag-from-handle to link: copied as the edge strip on nodes | No (React) |
| Excalidraw | MIT | bend handle on an arrow midpoint: copied | No (heavy; card editor already ruled it out) |
| tldraw | watermark / licence key | not adopted (user rule R3) | No |
| Mermaid | MIT | text-to-diagram; our JSON is the text form | No |
Recommendation: keep the custom editor. Possible later: crossing reduction for auto-layout (suggestion in notes/suggestions/diagram.md).
