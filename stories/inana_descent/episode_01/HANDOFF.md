# Resume Inana’s Descent · episode 01

**V2.3 is the latest review cut.** Open private Inana/v2.3/Inana-v2.3.mp4. [Sound decisions and rebuild](v2.3/selection.md) · [Checks](v2.3/check.json) · [Captions](v2.3/Inana.en.srt). Original picture, disclaimer and dialogue from V2.2. No more generation requested. No publication authorized.

## Local workspace · 2027-01-02

Open 01-Upload at the workspace root for links to the MP4, SRT, JPG and upload sheet. Keep the originals in v2.3. Thumbnail PNG lives in v2.3/artwork. The older audio pass is in archive/v2.3-first-pass with shared music, captions and ZIP linked to v2.3. The V1 cuts and prototype shots are rebuild caches, now empty. Regenerate them before running their assembly steps. Use the full v2.3/build.sh sequence to recreate base.wav. Keep v2 and v2.1 shots for later edits.

## Start here

1. Use GitHub MCP on Muhammad-Zakriya-16721/YT, branch history-channel. Read [channel notes](../../../notes/HISTORY_CHANNEL.md), [production record](production.md), [source map](episode.md) and [workflow](../../../skills/history-storytelling/references/production.md). Resolve the current branch head. The V2 production commit is 5cc81adb5dfe0ff75412acdba660f12ef4e151a9.
2. On the original machine open the private History Channel workspace. The episode directory is Inana. Use v2/Inana-v2.mp4 for comparison. From v2.3 run `sha256sum -c SHA256SUMS`. If private media is unavailable, request access to that workspace or a private copy of the master. The repo alone cannot reproduce the film. Keep local account paths, media, credentials and reference voices private.
3. Preserve film/, prototype/, v2/, v2.1/, v2.2/ and v2.3/. Use a new sibling directory for any revision. The local v2/01-silent.mp4 and v2/02-dialogue.mp4 isolate picture and voice. The narration master is audio/03-review/Inana-dialogue-v1.wav. The effects stem is v2/effects.wav. [Rebuild instructions](v2/README.md) and [production journal](v2/log.md) cover the other inputs, interrupted jobs and checks.

## What to do next

- [V2.3 editorial review and upload sheet](v2.3/upload.md) complete. Use the existing English SRT and private v2.3/upload/Inana-thumbnail.jpg. Pending voice permission confirmation, model registration check for commercial use, device playback and creator approval. No publication authorized.
- The creator supplied the private V2.3 ZIP. All 21 assets were auditioned, 10 effects files and 3 music files used. See the selection record before considering any further generation. No GPU work needed. Do not publish without explicit approval.
- Keep narrator_v2, Ming Tiny 7.9B, 06 Story, seed 1234. Aim for 12–14 minutes initially. Defer longer stories and Atlantis.
- The creator explicitly allows Colab T4 for this project when useful. Check current access, assigned runtimes and usage first. Leave unrelated work alone. Verify downloads before shutting down only the assigned job and check usage again. Other paid accelerator types need approval. If the creator runs a job, give one pasteable cell. Never ask for codes or credentials in chat.
- Record new results and failed attempts, preserve earlier versions and update the reusable workflow when appropriate. Save scoped changes via GitHub MCP and verify the branch and file contents. Never publish the video without explicit approval.

[Technical report](v2.3/check.json) · [File digests](v2.3/SHA256SUMS) · [Release chapters](v2.3/upload.md) · [V2.3 decisions](v2.3/selection.md)
