# YouTube policy: AI media, monetization, misinformation (checked 2026-12-02)

Labels: OPENED = fetched official page (WebFetch); SEARCH-ONLY = seen only in search snippets/secondary; UNVERIFIED = not found. Most Help pages show no date (only "©2026 Google"). WebFetch returns model summaries, so quotes are as returned; re-read the page before relying on exact wording. Not legal advice.

## 1. Altered/synthetic ("GenAI") disclosure
Source: https://support.google.com/youtube/answer/14328491 (OPENED, no date; page title in some locales now "Disclosing use of GenAI content")
- Must disclose: GenAI that "Makes a real person appear to say or do something they didn't do"; altered footage of a real event/place; a realistic scene that didn't occur; music as main focus. (OPENED)
- Exempt: non-realistic content and minor "primarily aesthetic" edits (beauty filters, colour, captions); AI-assisted scripts/titles/thumbnails. Examples: "Someone riding a unicorn through a fantastical world"; an "AI-generated or altered animation of a missile in a fully animated video". (OPENED)
- How: Studio upload, Attributes > "AI use" = Yes. (OPENED)
- Label: player label for AI music/photorealistic content; non-photorealistic/animated may only show in expanded description. (OPENED)
- Not disclosing: repeat offenders may face "manual application of a label, or penalties from YouTube"; "Disclosing AI content alone won't limit a video's audience or impact its eligibility to earn money." (OPENED). Penalty detail "removal of content or suspension from YPP" = SEARCH-ONLY (snippet of en-GB page).
- Blog 2024-03-18 (OPENED, https://blog.youtube/news-and-events/disclosing-ai-generated-content): disclosure applies to "content a viewer could easily mistake for a real person, place, scene, or event"; sensitive topics (health, news, elections, finance) get a more prominent label.
- Update 2026-05-27 (OPENED, https://blog.youtube/news-and-events/improving-ai-labels-viewers-creators/): "While we still require creators to manually disclose when they use realistic AI"; YouTube now auto-labels "significant photorealistic AI use"; long-form label sits below the player; Shorts get an overlay; unrealistic/animated stays in the expanded description; labels are permanent for YouTube's own tools (Veo, Dream Screen) and C2PA "fully generative AI"; creators can fix wrong flags in Studio.
- Historical reconstructions: the disclosure page "doesn't address historical content or reconstructions" (OPENED). No official rule found = UNVERIFIED. Inference (mine): a photorealistic AI aqueduct/army/person is a "realistic scene that didn't occur" -> disclose. Clearly painterly/illustrated/animated images fall under "clearly unrealistic/animation" -> likely exempt, but YouTube gives no test, so the borderline is your judgment.
- SynthID/C2PA: "How this content was made" page (https://support.google.com/youtube/answer/15447836, OPENED, no date): YouTube reads Content Credentials (C2PA 2.1+) and shows "Made with AI" for "meaningfully altered or synthetically generated" content; the page does not mention SynthID or Veo. Searches say YouTube's detector reads SynthID too (SEARCH-ONLY; Google's Gemini help says SynthID works only for Google-AI content). Practical: Flow/Veo output may be auto-labelled even if you toggle "No".

## 2. Monetization
Source: https://support.google.com/youtube/answer/1311392 (OPENED; latest dated notice 2025-07-15)
- Renamed "repetitious content" to "inauthentic content" (2025-07-15). Not allowed: "AI-generated content made with generic or unoriginal templates giving the impression of mass production"; slideshows/scrolling text with little value; same format with superficial differences. Allowed: same intro/outro with varied main content; series with distinct storylines.
- Reused content: repurposing existing content without significant original commentary or substantive changes. Allowed: edited footage with an added storyline, real commentary. Not allowed: clip compilations with little narrative; readings of others' text without original content. Applies even with permission; separate from copyright.
- Off-putting content: ineligible if "unrelated AI clips stitched together for shock" or deceptive imagery such as a fake celebrity death. Allowed: AI "to visualize a unique character and narrative you invented".
- AI personas posing as experts on health/legal/financial/political topics: ineligible.
- Reviewers look at: channel main theme, most-viewed and newest videos, largest watch-time share, metadata (titles/thumbnails/descriptions), About section.
- TechCrunch reports a July 2026 update with three categories (SEARCH-ONLY; the official page I fetched showed no 2026 notice). Treat the 3 categories as current anyway; they match the page text above.
- AI visuals are not banned: the official page and the 2026-05 blog say disclosure alone does not affect monetization. Risk is template/mass-production, not AI itself.

## 3. Misinformation, misleading metadata
- Misinformation policies (https://support.google.com/youtube/answer/10834785, OPENED, no date): prohibits "misleading or deceptive content with serious risk of egregious harm"; "technically manipulated or doctored" content that misleads; "old footage from a past event" falsely presented as current. Exceptions for "educational, documentary, scientific, or artistic context". Legends/myths/disputed history are not a listed harm category; no mythology/"mystery" guidance found = UNVERIFIED.
- Spam/deceptive practices (https://support.google.com/youtube/answer/2801973, OPENED, no date): "Using maliciously misleading titles, thumbnails, descriptions, or imagery" (e.g. title promises full match, video is a clip). Also tells creators to disclose content "generated or meaningfully altered with AI"; disclosure "doesn't excuse policy violations".
- Inference (mine): an AI image framed as a real photo of a disputed event is "doctored/misleading imagery"; and "Lost Roman machine PROVEN" with no proof is a misleading-title risk.

## 4. Official practice
Page text supports: disclose realistic AI in Studio; keep metadata/thumbnails matching content; add original commentary and a distinct storyline per video; use AI "as a creative tool". No official wording on on-screen captions or description disclaimers = UNVERIFIED; those are my suggestions.

## 5. Likeness
YouTube Privacy Guidelines (https://support.google.com/youtube/answer/7671399, OPENED, no date): "If someone has used AI to alter or create synthetic content that looks or sounds like you, you can ask us to remove it"; must be "realistic" and the person "uniquely identified"; factors: disclosed as synthetic, parody/satire/public-interest value, public figure in "sensitive behavior". Claims are first-party; a close family member may claim for a deceased individual. Nothing on long-dead historical figures = UNVERIFIED. Inference (mine): ancient figures carry low claim risk, but realistic AI faces of living or recently deceased people are real risk.

## Channel safety checklist (R = policy-required, S = my suggestion)
1. R: Studio "AI use" = Yes for any photorealistic AI image/video of a real-looking person, place or event (incl. ancient scenes); no on-screen text is required by policy.
2. S: Per-video field `ai_disclosure` auto-set Yes if any asset is photorealistic AI image/video; flag Yes for borderline.
3. S: Stylised/painterly/clearly illustrative AI: toggle optional; default Yes if unsure (disclosure costs no reach per YouTube).
4. S: Media tag per asset: ARCHIVE (source+licence+date), DIAGRAM (own), AI_IMAGE, AI_VIDEO, DRAMATISATION; block render if untagged.
5. S: Archive photo: caption source/licence; never alter beyond cleanup; AI-colourised/upscaled = tag as AI-altered.
6. S: Diagram: no label needed.
7. S: AI image: corner label "AI illustration" (or "AI reconstruction") for the whole shot. AI video: "AI-generated video". Dramatisation: "Dramatisation, not real footage".
8. S: Never present AI media as documentary evidence; no sepia/"found photo" styling of AI images; no fake archive stamps.
9. R: Title/thumbnail must match the content (no "proven"/"found" for unproven claims); thumbnails use AI imagery only if the video discloses it (S).
10. S: Claim-status field per segment: Documented / Disputed / Legend / Speculation; narration must say so aloud; description line "Some visuals are AI-generated reconstructions."
11. R: Each video needs original narration/analysis and a distinct storyline; S: block near-duplicate template/structure across consecutive videos and long runs of unrelated AI clips.
12. S: No realistic AI depiction of living or recently deceased real people; ancient figures only as stylised art. Keep Flow/Veo C2PA/SynthID intact (don't strip), expect auto-labels.
