# Gap map: Voice Studio vs the reviewed repos (2026-12-15)

Labels follow AGENT_RULES.md: **VERIFIED** = ran here or read in the repo's own files; **REPORTED** = the repo's README says so, not run; **UNVERIFIED** = my reading, not checked.
**Update, later the same day:** music + ducking, sound effects, name bars (lower thirds), AI B-roll, two-pass loudness, an optional film look and an optional dip-to-black scene change are now in the app on this branch; see [CHANGELOG.md](CHANGELOG.md). The table below is the original map. Every "Decide" line is yours (taste, cost, rights), so I picked none of them. The rows still open (second voice, maps and title cards, parallax, upscaling, Shorts) each wait on a choice of yours, so I left them.
Licences are the ids GitHub shows (checked 2026-12-14/15). Full repo list with stars, dates and licences: [REPORT.md](REPORT.md).

| Gap in Voice Studio today | Best candidates | Licence | T4 / cost | Status |
|---|---|---|---|---|
| No background music | ffmpeg sidechain ducking (prototype here); ideas from mromidev/claude-animated-shorts, sarpstar/cinecode | ffmpeg; MIT | CPU, free | **VERIFIED** on test tones: music drops 9.8 dB under speech (`prototypes/test_duck_mix.py`). Not tried on real narration. |
| No sound effects | stickman-video-director SFX library; claude-animated-shorts `sfx_gen` | check each SFX file's licence | CPU | REPORTED. Decide: which SFX source, and whether SFX fit a history channel at all. |
| One narration tone only | VoxCPM2 style prefix `(slow, solemn tone)...` | Apache-2.0 | already loaded in the app | README text **VERIFIED**; effect on your voice and with `prompt_text` **UNVERIFIED** -> `colab/voxcpm_tone_prefix_test.ipynb` |
| Second narrator / other voices | GPT-SoVITS (MIT), CosyVoice | MIT; Apache-2.0 | REPORTED Colab notebooks exist | UNVERIFIED on T4. Decide: whether you want more than one voice. |
| No B-roll footage | Wan2.1 T2V 1.3B (Diffusers copy), CogVideoX, FramePack, ComfyUI | Apache-2.0 (Wan) | REPORTED 8.19 GB VRAM at 480p | Official Wan code needs flash-attention 2 (**VERIFIED** in its source), may fail on T4. Diffusers route -> `colab/wan21_broll_test.ipynb`, **UNVERIFIED**. |
| Title cards, lower-thirds, maps | hyperframes (Apache-2.0), Remotion, manim | Remotion needs a paid company licence above 3 people (REPORTED) | CPU/browser | UNVERIFIED. Decide: HTML-based (hyperframes/Remotion) vs Python (manim). |
| Subtitle timing and line splits | whisperX; VideoLingo line splitting | BSD-2-Clause (whisperX) | REPORTED < 8 GB | App already aligns with wav2vec2; gain is **UNVERIFIED**. Only worth it if current subtitles look wrong to you. |
| Still images feel flat | rembg cut-out + parallax pan | MIT | CPU or GPU | UNVERIFIED. |
| Low-res images | Real-ESRGAN | BSD-3-Clause | T4 OK (REPORTED) | UNVERIFIED. |
| No Shorts from long videos | autoclip and similar clippers | see REPORT.md | varies | UNVERIFIED. Decide: whether you want Shorts. |

## Licence warnings that matter for a monetised channel
Not usable for money as-is: 3b1b/videos, avatarify, huobao-drama (CC BY-NC); insightface models (research only); Waifu2x-Extension-GUI (personal use).
AGPL (fine to use, but if you ship modified code to others you must share it): OpenMontage, ArcReel, Deep-Live-Cam, video2x, Cap, VoiceStudio, short-video-factory. Own licences to read first: fish-speech, index-tts, Hunyuan.

## Repos to avoid
claude-animated-shorts ships other creators' frames (take ideas, not assets). VideoCaptioner's free speech-to-text sends audio to Bilibili/JianYing. peach-mitao/peach and MyDouyin have content/account-sharing problems.
