# Resume Inana’s Descent · episode 01

**Current cut is complete V2.2.** Open private Inana/v2.2/Inana-v2.2.mp4. [Guide](v2.2/README.md) · [Checks](v2.2/check.json) · [Captions](v2.2/Inana.en.srt). All 18 A100 recordings have been received, verified and integrated. The creator was advised they can disconnect. No runtime action taken or needed. No publication authorized.

## Start here

1. Use GitHub MCP on Muhammad-Zakriya-16721/YT, branch history-channel. Read [channel notes](../../../notes/HISTORY_CHANNEL.md), [production record](production.md), [source map](episode.md) and [workflow](../../../skills/history-storytelling/references/production.md). Resolve the current branch head. The V2 production commit is 5cc81adb5dfe0ff75412acdba660f12ef4e151a9.
2. On the original machine open the private History Channel workspace. The episode directory is Inana. Use v2/Inana-v2.mp4 for comparison. From v2.2 run `sha256sum -c SHA256SUMS`. If private media is unavailable, request access to that workspace or a private copy of the master. The repo alone cannot reproduce the film. Keep local account paths, media, credentials and reference voices private.
3. Preserve film/, prototype/, v2/, v2.1/ and v2.2/. Use a new sibling directory for any revision. The local v2/01-silent.mp4 and v2/02-dialogue.mp4 isolate picture and voice. The narration master is audio/03-review/Inana-dialogue-v1.wav. The effects stem is v2/effects.wav. [Rebuild instructions](v2/README.md) and [production journal](v2/log.md) cover the other inputs, interrupted jobs and checks.

## What to do next

- Review V2.2 with the creator. Keep the narrator and historical framing in the project and GitHub workflow. The home installation is older. Every replacement has been heard in the AAC mix. Continuous human playback and phone checks remain open.
- Sound is a separate decision. V2.2 retains the prior effects with no music. Compare the natural drum, bolt and orchard candidates first if requested. See [prior proposals](v2.1/README.md). Do not assume the earlier ZIP was generated or music approved. The creator offered a user-run L4 High RAM cell for a later session. Do not allocate another GPU. Compare any new mix against V2.2 with matched speech and preserve the original.
- Keep narrator_v2, Ming Tiny 7.9B, 06 Story, seed 1234. Aim for 12–14 minutes initially. Defer longer stories and Atlantis.
- The creator explicitly allows Colab T4 for this project when useful. Check current access, assigned runtimes and usage first. Leave unrelated work alone. Verify downloads before shutting down only the assigned job and check usage again. Other paid accelerator types need approval. If the creator runs a job, give one pasteable cell. Never ask for codes or credentials in chat.
- Record new results and failed attempts, preserve earlier versions and update the reusable workflow when appropriate. Save scoped changes via GitHub MCP and verify the branch and file contents. Never publish the video without explicit approval.

[Technical report](v2.2/check.json) · [File digests](v2.2/SHA256SUMS) · [Chapter list](v2/chapters.txt) · [Effects](v2/sound.csv)
