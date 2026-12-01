# Working rules (v1, 2026-11-29). Claude and every sub-agent follow these. Upgrade them when a mistake teaches something (see "Lessons").

## Research rules
1. Today is 2026-11-29. Search for 2026 material; flag anything older than ~6 months as possibly stale (ML tooling moves fast).
2. Every claim carries: source URL, the source's own date, and a label.
   - VERIFIED = primary source (official docs/repo/source code/release notes/maintainer comment) or measured by us on the real T4.
   - REPORTED = secondary (blog, forum, Reddit, issue comment by a non-maintainer). A lead only; cross-check before relying on it.
   - UNVERIFIED = anything else. Unlabelled claims are not allowed.
3. Never state versions, APIs, parameters, licenses, prices or limits from memory. Open the source and check.
4. Not found or sources conflict -> write "not found" / "conflict: A says X, B says Y". Never fill a gap with a plausible guess.
5. Separate "measured on the user's T4" from "claimed by others". An n=1 result is labelled n=1.
6. Every recommendation names what would falsify it and the cheapest test that would.
7. Before reporting, write the 3 strongest objections to your own conclusion and answer them or flag them open.
8. Check license, telemetry and terms before recommending any tool. Do not install or download anything on the user's behalf; ask first.
9. Report format: direct, short, no fluff, no hype words. Explain only what needs explaining.

## Build rules
10. No new feature before the thing it depends on is confirmed on the real model (not a fake).
11. Each change gets a test that fails without it. "Done" means run and passed, with the output seen.
12. Decisions that are the user's (voice, style, defaults) go through AskUserQuestion. Facts are checked, not asked.
13. Important facts go into /home/user/yt-history-channel-notes.md immediately, with date and label.
15. Sub-agent reports are leads, not facts: re-check numbers/claims that drive a decision on the primary source before using them.
14. Measurements must use the same units the model uses (spoken words, not written text).

## Lessons (add one line per mistake)
- 2026-11-29: voicecheck reference pace was computed from the WRITTEN transcript (digits like "1453" count 4 chars but are spoken as 20), so the reference looked slower than it is and good takes got a false "pace" flag. Rule 14.
- 2026-11-29: a sub-agent claimed YPP will need 8,000 watch hours from 2027-02-01; the official page text I fetched showed only the 4,000 rule + a "Feb 1, 2027 updates" banner. Rule 15: agent reports are leads; re-check any number that changes a decision against the primary page myself.
- 2026-11-29: my own regression assertion used `... or True` and hasattr guards, so it could not fail. Rule 11 applied: every new test was run against the unfixed behaviour (or must be) to prove it fails without the fix.
- 2026-11-30: I sent a notebook whose cell 3 had a syntax error (an "\n" escape inside the generator's string) because the generator wrote the file before its own parse check failed and I sent it without confirming the build succeeded. Rule 16: only send a generated file after the build command exits 0 AND the dry-run passes; never chain a send after a build that printed a traceback.
- 2026-11-30: a line-coverage run showed the em-dash handling I added (punctuation-only tokens in subtitles) was never executed by any test. Rule 17: before calling a build "final": (a) mutation-check each new test, (b) run line coverage and read the missed lines, (c) extract the zip into a clean folder and run tests + notebook dry-runs from THAT copy, (d) diff the zip against the working tree.
