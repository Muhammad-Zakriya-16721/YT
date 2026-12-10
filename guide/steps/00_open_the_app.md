# Step 0: open the app (once per session)
Goal: the person sees Home in a browser. **Source:** `notes/COLAB_TEST_V3.md`, `APP_REFERENCE.md` section 1. Anything about the exact notebook cell text = UNVERIFIED (the notebook may have changed: tell the person to follow the notebook's own printed instructions).
## Questions to ask
1. Is the Drive folder `My Drive/VoxCPM_Studio/` already there with `voices/`? (Yes / No / Not sure.) Recommended: check together.
2. Which GPU does Colab give you (Runtime > Change runtime type)? (L4 / T4 / none shown.) A GPU runtime is required for the voice.
3. Do you have the app zip/notebook (`colab_app.ipynb` + `voice-studio-core.zip` in the Drive folder)? (Yes / No: ask the owner of the project.)
## Steps to tell
1. Upload/replace `voice-studio-core.zip` in `My Drive/VoxCPM_Studio/`. 2. Open `colab_app.ipynb` in Colab. 3. Runtime > Change runtime type > GPU. 4. Runtime > Run all; allow the Drive pop-up. 5. The cell that prints a link also prints `Username: studio` and a new password: open the link in a NEW tab and sign in. If the link fails, run the next cell (same app inside the page) and tell the guide. 6. Home appears. 7. **Before closing Colab: run the last cell** (finishes the Drive copy).
## Done when
Home is visible and the Saved chip shows a time. If login fails 5 times everyone is locked out for a while (tell the person to wait, not retry). 
## If not
Ask for the exact message and which cell printed it; read `TROUBLESHOOTING.md`.
