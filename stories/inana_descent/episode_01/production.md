# Inana · episode 01 production record

**Current checkpoint** — opening A accepted. Next prepare the isolated Ming Tiny runner and verify dependencies, rights and pronunciation. Paid GPU requires fresh approval. The narration is a draft. No audio or video generated here.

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
