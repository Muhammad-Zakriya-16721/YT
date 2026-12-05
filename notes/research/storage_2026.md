# Storage research (session 19). Fetched 2026-12-04. VERIFIED = read on the cited page today; UNVERIFIED = not found / needs real Colab.

## Colab (https://research.google.com/colaboratory/faq.html, no "last updated" shown on page)
- VERIFIED: Free notebooks "can run for at most 12 hours, depending on availability and your usage patterns"; Pro+ up to 24 h with compute units. "Runtimes will time out if you are idle." "Virtual machines are deleted when idle for a while, and have a maximum lifetime."
- VERIFIED: "Colab does not publish these limits" -> no numeric idle timeout is documented for the consumer product. (Colab Enterprise doc says 180 min idle default, 10 min-24 h range, https://docs.cloud.google.com/colab/docs/idle-shutdown: a different product, NOT used here.)
- UNVERIFIED: /content disk size (FAQ states no number; "purchasing more space on Drive will not increase the amount of disk available on Colab VMs. Subscribing to Colab Pro will"). The app must read it at run time (shutil.disk_usage), never assume a number.
- VERIFIED: Drive folders: "more than approximately ten thousand items" in a folder can make mounting/IO fail (Errno 5). Drive quota: "per-user and per-file operation count and bandwidth quotas"; exceeding gives Input/output error; "Wait a day". "Reduce read/writes from Drive". "If you attempt to move files ... and your operation is interrupted, you may lose all of the data in transit" -> design: COPY then verify, never move.
- UNVERIFIED: whether Drive writes are buffered until flush (FAQ silent; a third-party page recommends drive.flush_and_unmount()). Design: after each copy we re-read the Drive file size + sha256 (read-back verify), so we never trust the mount's buffer.
- VERIFIED (Nov 2026 reports, colabtools issue 5904): drive.mount can fail "credential propagation was unsuccessful" on Chrome 145. Not our code path, but a hiccup the app must survive: Drive missing = pending stays queued.

## Drive API limits (https://developers.google.com/workspace/drive/api/guides/limits, page notes May 1 2026 quota update)
- VERIFIED: 750 GB/day upload per user (also applies to copies); max file 5 TB; 403 "User rate limit exceeded" / 429 -> exponential backoff recommended. Our copies are small; the queue backs off per file after failures.

## PyTorch GPU memory
- VERIFIED (docs.pytorch.org 2.2/2.11 empty_cache pages via search, forum threads): empty_cache() only frees cached blocks that are not in use; tensors still referenced keep memory. Order: drop every reference (set attributes to None, del), gc.collect(), then torch.cuda.empty_cache(). A small CUDA-context residue stays (one author's analysis, UNVERIFIED).
- UNVERIFIED on a real GPU: that VoxCPM2 / whisper pipeline / wav2vec2 aligner actually give the memory back (other references may exist inside the voxcpm package, e.g. cached voices in `make_tts`). No GPU in this sandbox. Colab checklist in the report.

## Browser
- VERIFIED (MDN): beforeunload shows only a generic browser dialog (text cannot be customised); handler must call preventDefault(); add it only while something is unsaved. Colab iframe behaviour (does the browser ask when the Colab tab closes): UNVERIFIED.
