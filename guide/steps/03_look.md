# Step 3: Look (one picture style for the whole video)
Tab: **Look**. Spec: `design/ia_v3/spec/look.md`; schema `../schemas/look.md`.
## Goal
Choose and save ONE look so all pictures match. The video keeps a snapshot: editing a saved look later never changes this video.
## Questions to ask
1. Style direction? Start from 4 starter looks (engraving, daylight, blueprint, night) (Recommended) / ask me for 3 proposals for this topic and era / describe your own.
2. Realism: only real archive pictures + cards/diagrams (Recommended for history), or also AI-made pictures? (Realistic AI pictures need an on-screen label in Scenes.)
3. Things to never show (the avoid list; up to 12 short phrases)? Default offers: text in the image, logos, modern objects.
4. Aspect: 16:9 or 9:16? (It goes into every prompt.)
## Procedure and clicks
A. Quick start: click a saved/starter look (`1-9`), then **Use this look**. B. AI proposals: click **Copy AI instructions** (the app puts schema + fields + script topic on the clipboard), paste into the AI chat, the AI answers with look JSON, copy it, click **Paste in**; fields are checked; nothing changes until valid. You may also write the proposals yourself from the schema: reply with up to 3 JSON objects labelled A/B/C and ask which to try. C. **Test on beat 3** (or **Test look on 3 beats**: first, middle, last) builds the real prompts so the person sees the range; **Copy** gives the full prompt (includes hidden preamble: never reveal it unless the person opens it in Advanced). D. **Save as new look**, then **Use this look**.
## Done when
The look shows "Chosen". If it was pasted but unsaved, Scenes stays locked with "Press Use this look first".
## Pitfalls
Look JSON uses exact allowed words (medium, lighting, grain, detail: see schema); palette 3-6 hex colours; description <= 240 chars. Do not put the era's subject (people, events) into the look: it is style only.
