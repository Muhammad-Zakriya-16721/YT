# Colab test (v3, sessions 1-7 + 18 + 19), 2026-12-07
Built from main after the Voices merge. Everything below is UNVERIFIED until you run it (the sandbox has no GPU, Drive, mic or tunnel).

## Set up (once)
1. Drive folder `My Drive/VoxCPM_Studio/` must hold: `voices/narrator_v2/` (voice.json + its clip, from the old integration test) and, if you want Wikimedia search, `settings.json` (never printed by the app).
2. Upload `voice-studio-core.zip` to that folder, REPLACING the old one.
3. Open `colab_app.ipynb` in Colab, Runtime > Change runtime type > GPU (L4 if possible, else T4), then Runtime > Run all. Allow the Drive pop-up.
4. Cell 3 prints a link, `Username: studio` and a new password. Open the link in a NEW tab and sign in. If the link fails, run the next cell (same app inside the page) and tell me.
5. Before you close anything: run the last cell (finishes the Drive copy).

## Check (tell me the number and what you saw; a screenshot helps)
**Start**
1. Login page appears; a wrong password shows an inline error; the right one opens the app. (5 wrong tries lock everyone out for a while.)
2. Home loads; videos that exist on Drive show "On Drive only"; Saved chip says Saved with a time.
3. F5 in the browser keeps you on the same page.

**Script**
4. New video, paste or type a script (or the demo button); Ctrl V paste works in the Colab frame.
5. Reload mid-typing: draft is back. Look in Drive `channels/...` for the script file.

**Voices page**
6. Import a real 5-30 s WAV (drop or choose), confirm rights, save. Play the sample from the list.
7. Record with the mic: allowed, or a clear blocked message with the import fallback?
8. Save a voice with an existing name: the "Replace this voice?" card appears.
9. "Make test sentence" on the GPU (first call is slow); Compare with a second voice.
10. Delete a voice, then Undo. Check `voices/_trash` on Drive. Any slowness saving, since voices are written straight to Drive?

**Voice step**
11. Pick the voice, Make clip: warm-up time on the first clip; Make all; Listen through.
12. Audio plays through the tunnel, seeking works in a long clip, speed 1x/1.5x.
13. Make the same paragraph twice with different seeds: do the takes sound different? Take 1 vs Take 2 listening.
14. Unload models: in a notebook cell run `!nvidia-smi` before and after; does GPU memory drop? First clip after unload loads again.
15. While a clip is made, pause Drive (unmount) briefly: "n to Drive" shows pending; nothing lost after reconnect.

**Look**
16. Choose a look; Next to Scenes enables. Copy test prompt; paste it into an image tool (ChatGPT image / Flow): does it keep the look? Is the hidden preamble in the pasted text but NOT on the page?
17. Copy AI instructions, paste into a chat AI, paste its answer back: 3 proposals appear.
18. An older video (made before Look): Look says Not chosen, Scenes still opens.

**Storage and safety**
19. Close the tab, run the last cell, restart the runtime, run all again: your videos and looks are back (last-opened first).
20. Files panel and Archive: archive one finished video, restore it; check the sha message.
21. Close the browser tab with an unsaved change: does the browser warn?
22. Two browser tabs on the same app: a mark made in one shows in the other.

## Send me
The numbers that fail, what the page shows, and anything slow. I fix, then start session 8.
