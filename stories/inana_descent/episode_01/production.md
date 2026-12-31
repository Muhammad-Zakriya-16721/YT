# Inana · episode 01 production record

**Current checkpoint** — opening A accepted. Mixed audition prepared. L4 allocation blocked by HTTP 503. No runtime started. Next retry L4 when available under confirmed approval. Check sessions and usage first. The narration is a draft. No audio or video generated here.

## 2026-12-31 · initial record

- VERIFIED · Creator chose Inana first, mixed historical and mythic visuals, initial 12–14 minute releases and later approximately 20 minutes. Scott-Elliot deferred until existing research is exhausted. Creator approved A and specified Ming-3.0-tts-tiny, 7.9B. REPORTED · Drama 3 is doing separate voice work. Leave all unrelated workloads alone.
- VERIFIED · Editorial preparation. Read Gilgamesh first and all twelve supplied transcripts. [Inventory](../../../skills/history-storytelling/references/corpus.md) and [analysis](../../../skills/history-storytelling/references/readings.md). Checked the Oxford text and two Nippur witnesses. Sources and adaptation decisions are in [episode.md](episode.md). Keep all seven questions. Protect the uncertain ending.
- PROPOSED · Codex condensed the existing three chapters into one film. Narrator speaks for one listener. Estimated 13:08 at 130 words per elapsed minute. Title, remaining script and visuals await review.
- VERIFIED · Extracted opening-a.txt and return.txt directly from narration.txt. Used whitespace counts and SHA-256 on UTF-8 files. Kept opening-b.txt for history. [Audition plan](audition.md) and [production workflow](../../../skills/history-storytelling/references/production.md) specify the next checks.
- VERIFIED · Repo base c2d1f632328673ef4a7f4ed2e2a53e542beb34e8. Earlier CPU-only subset tests concerned the old Voice Studio workflow. They do not validate Ming. Reviewed [upstream Tiny instructions](https://github.com/inclusionAI/Ming-3.0-tts#quick-start). Local skill passed quick_validate.py. No application change, install, runtime start or paid generation for this checkpoint.
- UNVERIFIED · Ming adapter and L4 fit, actual pronunciation, voice continuity, runtime and cost, end-to-end aligner, footage rights, final render and package.

| Input | Words | SHA-256 |
|---|---:|---|
| narration.txt | 1707 | 09836e867af963db6160e8f3d18b9b00460e86ed21e5fdf937c648fab7bdff6a |
| opening-a.txt | 68 | 385f7b62c643364978b99419c40ea609f71f9d17a4c2aa93fc083fc8c33640e1 |
| return.txt | 87 | 512d209736d1806e247fd5cd3b9a6e3d63aabb012165f58a9e6111e73221f909 |

Append dated entries for each operation, decision, failure, correction and verification. Update the top checkpoint after each milestone.

## 2026-12-31 · mixed audition preparation

- VERIFIED · Creator selected E with A as lead and authorized one separate L4 for four opening auditions only. Codex selected two male and two female designs. See [casting notes](audition.md). No extra takes or follow-up GPU authorized.
- VERIFIED · Colab CLI 0.8.1. Read-only session and usage checks showed no assignments before the request. The separate production was left untouched. Studio adapters.py uses VoxCPM. Stage Ming independently.
- VERIFIED · Inspected [upstream Tiny](https://github.com/inclusionAI/Ming-3.0-tts/tree/c88c023ea6ccc08fd1e7a1d289cb6246c21deff1/ming_tiny) and [model card](https://huggingface.co/inclusionAI/Ming-3.0-tts-tiny/tree/4eda056fd56d6e368514b6f0aac6271f6e486f6c). Code license and model metadata indicate MIT. Local uv pip compile --python 3.10.15 --index-strategy unsafe-best-match requirements-tiny.txt resolved 58 packages. Four requests validated with upstream task_protocol and prompt_contract on 3.10.15. Substitution of opening B failed the approved hash check as intended. No new packages added to Voice Studio.
- VERIFIED · bash -n run_l4.sh passed. The three-file upload archive passed zipfile testing. SHA-256 675356ebf2946e9f36d5a66b6666e090814f1798f9b01bd2f8de816d32da85db. Audio verification rehearsal used four local test tones, matched to −18.05 LUFS each. Mutating a WAV triggered a checksum error. These were synthetic fixtures, not narrator takes.
- VERIFIED · Requested colab new -s history-inana-ming-01 --gpu L4. No second allocation request submitted while the CLI negotiates this one.

## 2026-12-31 · allocation blocked

- VERIFIED · All three sequential CLI invocations ended with HTTP 503 before allocation. The first used standard retry behavior. After confirming no assignment, the next two used COLAB_CLI_REQUEST_TIMEOUT=180 COLAB_CLI_ASSIGN_RETRIES=0 with the same session name and L4. No alternate GPU or model was used. No upload, weight download, GPU execution or speech output occurred.
- VERIFIED · Final colab sessions and colab usage returned zero active assignments, 0.00 units/hour, no balance change. No runtime to stop. Local and remote preparation files matched at a56b55b4a67cdfbfde44023e81b24de4109786a2.
- UNVERIFIED · Cause of HTTP 503. Retry after availability changes. Do not infer a model or VRAM failure. Approval was specific to a single L4 for the four samples. Any hardware change requires the creator's decision.

## 2026-12-31 · allocation diagnosis

- VERIFIED · The creator's terminal screenshot shows the same L4 allocation 503 as our three earlier invocations. A fresh read-only check of colab version, colab sessions and colab usage succeeded with CLI 0.8.1, zero assignments and 0.00 units/hour. No reconnect, account change or runtime launch was attempted during diagnosis.
- VERIFIED · Checked installed colab_cli/client.py, commands/session.py and commands/run.py. The error message is generic. See [recovery steps](../../../skills/history-storytelling/references/production.md#distinguish-login-from-allocation--verified-on-google-colab-cli-081).
- UNVERIFIED · Exact backend cause and same-account web allocation. Creator offered to investigate the matching failure. Avoid parallel GPU requests. No change to audition inputs.

## 2026-12-31 · authorized T4 High-RAM connectivity test

- VERIFIED · User reported browser success and the CLI initially listed one L4. This supersedes the earlier unknown browser result. CLI 0.8.1 with existing OAuth then succeeded with COLAB_CLI_ASSIGN_RETRIES=0 colab new -s history-t4-highmem-check-31 --gpu T4 --high-mem. The server listed only the new T4 before any stop command. Reason for L4 disappearance unknown.
- VERIFIED · Remote Python read /proc/meminfo and nvidia-smi. [Downloaded probe](t4-probe.json) confirms 54,750,392,320 bytes host RAM and Tesla T4 with 15,360 MiB VRAM. SHA-256 matched on both ends, e6cdcb5b0cd0c5eee10b068157a454bdbacdfe068a2059197de85e98a5e15bff. Only the named T4 received a stop command. Two subsequent account checks showed zero active assignments and zero usage rate.
- UNVERIFIED · CLI L4 availability, concurrent runtime support and Ming fit. No model loaded. Keep auditions pending.
