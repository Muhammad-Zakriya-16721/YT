# Resume Inana’s Descent · episode 01

**Current task is editorial review of the full animated V2.** The creator preferred the [65-second study](prototype/README.md) over the earlier film. The complete V2 has passed technical checks. The creator has yet to give feedback on the full cut. No release has been authorized.

## Start here

1. Use GitHub MCP on Muhammad-Zakriya-16721/YT, branch history-channel. Read [channel notes](../../../notes/HISTORY_CHANNEL.md), [production record](production.md), [source map](episode.md) and [workflow](../../../skills/history-storytelling/references/production.md). Resolve the current branch head. The V2 production commit is 5cc81adb5dfe0ff75412acdba660f12ef4e151a9.
2. On the original machine open the private History Channel workspace. The episode directory is Inana. Start with v2/Inana-v2.mp4. From v2 run `sha256sum -c SHA256SUMS`. If private media is unavailable, request access to that workspace or a private copy of the master. The repo alone cannot reproduce the film. Keep local account paths, media, credentials and reference voices private.
3. Preserve film/, prototype/ and v2/. Use a new sibling directory for any revision. The local v2/01-silent.mp4 and v2/02-dialogue.mp4 isolate picture and voice. The narration master is audio/03-review/Inana-dialogue-v1.wav. The effects stem is v2/effects.wav. [Rebuild instructions](v2/README.md) and [production journal](v2/log.md) cover the other inputs, interrupted jobs and checks.

## What to do next

- Read any new creator feedback first. Review the actual cut at normal speed if available. Record time, observed issue, proposed fix and how to test it. Separate what was seen, heard, inferred and unavailable. Prior review sampled frames and seven short listening excerpts. Full human playback and phone checks remain open.
- Check gate continuity, the throne exchange, the drum contact, the visitors’ gestures, the defense of Ninshubur, the matching seat and judgment, the fly and the last line. Check the sound of Ur, Utu and Dumuzid. The [review questions](v2/README.md) and [earlier comparison research](v2-plan/comparisons.md) give context. The original 26-part plan contains proposals. Verify actual implementation before relying on one.
- Keep the approved narrator_v2, Ming 7.9B, 06 Story and seed 1234. Keep existing recorded speech. Aim for 12–14 minutes initially. Defer longer stories and the Atlantis project. The finished cut has original effects and no score. A restrained original music comparison is optional after feedback. Compare against V2 at matched speech level. Avoid a full redo unless evidence justifies it.
- The creator explicitly allows Colab T4 for this project when useful. Check current access, assigned runtimes and usage first. Leave unrelated work alone. Verify downloads before shutting down only the assigned job and check usage again. Other paid accelerator types need approval. If the creator runs a job, give one pasteable cell. Never ask for codes or credentials in chat.
- Record new results and failed attempts, preserve earlier versions and update the reusable workflow when appropriate. Save scoped changes via GitHub MCP and verify the branch and file contents. Never publish the video without explicit approval.

[Technical report](v2/check.json) · [File digests](v2/SHA256SUMS) · [Chapter list](v2/chapters.txt) · [Effects](v2/sound.csv)
