# Step 6: Review
Tab: **Review**. Spec: `design/ia_v3/spec/review.md`. Built and merged 2026-12-10 (v3-15): VERIFIED by automated tests, UNVERIFIED on a real Colab.
## Goal
Catch mistakes before rendering: the app runs 8 local checks, the person decides beat by beat, and watches the whole video once.
## Questions to ask
1. Do the full review (Recommended for a first video) or **Skip Review** (never gates anything; ask why)?
2. Approve all clean beats at once after reading the count (Yes (Recommended) / one by one)?
3. For each flagged beat: what is wrong? (wrong picture / licence / label / timing / subtitle text / other) then what is the fix (the flag opens the right step at that beat with a Back-to-Review chip).
## Procedure and clicks
Read the AI summary (each check has **Why?**), **Re-run** after fixes. Per beat: **Approve** (`A`, moves to next unapproved), **Flag** (`F`, a reason is required). **Approve all clean** shows the count first and has **Undo**. **Watch whole video** (`W`): in-browser player; marks done at the end or on confirm. A blocker may be passed with **Continue anyway** only with a typed reason: do not suggest it for licence blockers. Optional: **packet** copy/paste with an outside AI, Markdown export. Approvals are remembered while a beat's content is unchanged; any change resets that beat.
## Done when
All beats approved, no open flag, no blocker, whole video watched; Render unlocks. Footer shows the missing items as links.
## Pitfalls
Never approve for the person. Do not call anything "checked" that the app did not check (the checks are local and limited: picture vs text meaning needs human eyes).
