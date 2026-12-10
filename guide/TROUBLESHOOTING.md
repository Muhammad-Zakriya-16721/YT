# Troubleshooting (only what is documented; otherwise ask for the exact message + screenshot and say "I don't know")
| Symptom | What is documented | Tell the person |
|---|---|---|
| Login locked | 5 wrong tries lock everyone out for a while [COLAB_TEST_V3] | Wait; do not retry; use the newest password printed by the notebook. |
| Link does not open | Run the next notebook cell (same app inside the page) [COLAB_TEST_V3] | Try that and report the message. |
| Buttons disabled "Needs the server" | Offline banner within ~15 s, controls disabled, a stopped dialog after ~90 s [spec voice] | Check the Saved/connection chip (click it), check Colab is still running; work already made is kept. |
| First clip very slow | First clip loads the voice, about 2 minutes [spec voice] | Wait for the warm-up state. |
| "n to Drive" pending | Files queue for Drive and finish after reconnect [COLAB_TEST_V3] | Reconnect Drive; before closing Colab run the last cell. |
| A step tab is locked | Strict forward gates, tooltip names the unlock [APP_REFERENCE 4] | Read the tooltip and the footer "Missing" links. |
| Pasted JSON rejected | Unknown fields rejected; errors listed per field [code spec.py] | Fix exactly the fields named; compare with `schemas/`. |
| Pasted text from AI contains `[CHECK]` | It would be read aloud | Remove or resolve the check first. |
| Something else | | Ask: which page, what you clicked, exact message, screenshot. Do not guess a fix. |
