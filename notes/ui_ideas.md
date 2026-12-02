# UI ideas (appended by build sessions; one line each; not built unless approved)
- A1: Plan box (A6) must call apply_paste(..., strict_section=True); other boxes keep accepting multi-section pastes (channel_look + scene_plan in one paste is existing behaviour).
- A2: AUTOMATE/MANUAL: when a source is rate_limited, offer "retry rate-limited beats in N s" (auto, opt-in switch) AND a manual "Search again" for just those beats; job file already records per-source retry_after.
- A3: partial-search resume is cheap now (search_job.json stores planned beats + searched beats): one "Resume search" button after interrupted/cancelled/failed that runs only the unsearched beats. (Deferred item; needs approval.)
- A3: optional auto-search right after a visual_plan Apply (switch, default off) so the manual path (Search button) and automatic path both exist.
- A3: finder.find does not check cancel between queries itself (the net.Client does, during waits/requests); fine for real latency, a fake finder in tests finishes its beat.
