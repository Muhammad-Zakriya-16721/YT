# YouTube Shorts research (as of 2026-12-02)

Method note: pages were opened with WebFetch, which returns a model-written extract, not raw page text. Quoted strings are as returned; re-check against the live page before putting any in a script. VERIFIED = page opened. SEARCH-ONLY = seen only in search snippets/answers. NOT FOUND = looked, absent.

## 1. Definition of a Short
- VERIFIED https://support.google.com/youtube/answer/15424877?hl=en ("Understand three-minute YouTube Shorts"):
  - Qualifies only with "a square or vertical aspect ratio" and "up to three minutes in length".
  - Standard channels: uploads dated "after October 15, 2024" are categorised as Shorts; earlier uploads stay long-form.
  - Official Artist / music-linked channels: the cutover is "after December 8, 2025".
  - To avoid Shorts, use "a wider aspect ratio such as 16:9 for long-form videos". So 16:9 is not a Short, whatever its length.
  - The page does not mention #Shorts, and says nothing on videos over 3 minutes (they are simply outside the rule).
- VERIFIED https://support.google.com/youtube/answer/10059070: "up to 3 minutes long"; "maximum resolution of 1080p"; "You can upload vertical videos". Says nothing on square, 9:16 or #Shorts. Dated note: "Starting 3/31/2025, we're updating how Shorts views are counted."
- Classification is therefore by aspect ratio + length at upload date. #Shorts hashtag required: NOT FOUND on any official page opened (so no evidence it is required; the 15424877 rule does not use it).
- Recommended resolution: only the 10059070 line "maximum resolution of 1080p". 1080x1920 as the "recommended" size is SEARCH-ONLY (vidiq: https://vidiq.com/blog/post/youtube-shorts-vertical-video). Not official.
- 9:16 exactly: not required by the official rule (any square-or-taller). 9:16 appears only in https://support.google.com/youtube/answer/6375112, which says YouTube "may add more padding" for 9:16 on desktop.

## 2. Monetisation
- VERIFIED https://support.google.com/youtube/answer/72851 (YPP eligibility), Shorts path: "Get 1,000 subscribers with 10 million qualified Shorts views in the last 90 days." Counts only public Shorts in the Shorts Feed; private, unlisted, deleted, ad-campaign views and Image Posts do not count. Shorts watch hours do not count toward the 4,000-hour long-form path. The other path is 1,000 subscribers + 4,000 qualified public watch hours (12 months).
- The page only links an item "Earlier Access to YouTube Partner Program Features" with no details: lower "early access" thresholds NOT VERIFIED (I did not open the page it links to).
- VERIFIED https://support.google.com/youtube/answer/12504220 (Shorts revenue): ad revenue "from ads running between videos in the Shorts Feed gets added together"; allocated "into the Creator Pool based on engaged views and music usage"; "Monetizing creators will keep 45% of their allocated revenue, regardless if music was used or not." Music: revenue is split between Creator Pool and music partners by track count; a one-track Short sends half to the pool. No dollar-per-view rate is published in what I opened.
- VERIFIED https://support.google.com/youtube/answer/1311392 (monetisation policies, extract):
  - Policy renamed "from 'repetitious content' to 'inauthentic content.'"
  - Content must "Not be mass-produced, generic, repetitive, or manipulative."
  - Flags "AI-generated content made with generic or unoriginal templates giving the impression of mass production".
  - Flags "Image slideshows, templated storylines, or scrolling text with minimal or no narrative, commentary, or educational value".
  - "Reused content refers to channels that repurpose content that's already on YouTube or another online source".
  - The extract does not mention AI voiceover specifically. Page is unlinked to Shorts-cut-from-own-long-video; re-using your own original footage is not addressed in what I saw. UNVERIFIED whether the full page has more.
- Implication (my inference, not YouTube's words): stills + synthetic voice is not named as banned, but "slideshow ... minimal or no narrative, commentary" and "mass-produced" templates are the risk; original scripting/commentary and variety per video are the mitigation.

## 3. Safe zones
- No official pixel/percentage figures found. A Google-hosted PDF exists (https://services.google.com/fh/files/misc/universalsafezones-youtube.pdf, "Universal Safe Zones for Video on YouTube", a "Working Doc"), but it is an ads-oriented image-only file; I could not read the numbers. A copy is saved at /root/.claude/projects/-home-user/f31a038b-bc19-59ca-8415-7ba8bce6ca80/tool-results/webfetch-1796148016554-zztzwt.pdf and can be viewed with the Read tool (pages as images). UNVERIFIED contents.
- REPORTED, third-party, NOT official, mutually inconsistent (SEARCH-ONLY snippets): "approximately 888 x 1500" centred in 1080x1920; "900x1160 px is safe"; "900x1400" universal across TikTok/Reels/Shorts; ad version "central 50% vertically". Kapwing (https://www.kapwing.com/video-editor/youtube-shorts/safe-zone) opened: gives no numbers, claims "most recent 2025 YouTube Shorts layout specifications", cites no official source.
- Practical conclusion: conservative guess, label as folk: keep text about 60-80px from the left, ~150px from the right (button column), ~250-300px clear at the bottom, ~150px at the top. These figures are MY ESTIMATE, not sourced; test on a real phone.

## 4. Captions / on-screen text
- Official: https://support.google.com/youtube/answer/6373554 ("Automatic captions on long-form videos and Shorts") opened: "If automatic captions are available, they'll automatically be published on the video." Nothing on burned-in captions, font size, or overlap. Whether auto-captions and burned-in text visually collide: NOT FOUND; the viewer-side CC toggle means it is a viewer choice, but this is inference. Test on device.
- Font sizes, characters per line, words per caption, word-highlight prevalence: no official evidence found. Everything seen is vendor blog/folk (e.g. opus.pro https://www.opus.pro/blog/youtube-shorts-caption-subtitle-best-practices, SEARCH-ONLY): avoid the bottom of the frame, no more than two stacked lines, keep captions off faces. No numbers verified, so I give none. Prevalence of word-highlight style: UNVERIFIED (vendors sell it; no measurement).

## 5. Pacing / structure
- VERIFIED https://blog.youtube/creator-and-artist-stories/youtube-shorts-deep-dive/ (creator Jenny Hoyos, not an official rule): "I really do think you have one second to hook someone, especially on Shorts." Her formula: shock, intrigue, satisfy.
- "Viewed vs swiped away": SEARCH-ONLY that it exists in Studio (Reach/Content analytics; YouTube Community post https://support.google.com/youtube/community-video/273390203/ opened but returned only a title). Help page https://support.google.com/youtube/answer/9002587 opened: no mention. No official benchmark number or first-N-seconds rule found. Anything like "first 1-3 seconds" is folk wisdom.
- Blog guidance seen only as search snippets (SEARCH-ONLY): start with a question, surprising fact or captivating visual; Short should stand alone.

## 6. Technical upload specs
- VERIFIED https://support.google.com/youtube/answer/1722171: "Container: MP4" (no edit lists, moov atom at front); "Video codec: H.264" High Profile; frame rate: same "as it was recorded" (24,25,30,48,50,60 listed); "Audio codec: AAC-LC or Opus or Eclipsa Audio", 48 kHz, stereo; "No bitrate limit is required" (recommended bitrates by resolution, incl. 1440p). Page notes player adapts to vertical/square uploads.
- Loudness: NOT FOUND on 1722171 or 6039860 (https://support.google.com/youtube/answer/6039860 recommends 48 kHz audio, 24-bit preferred, 16-bit OK). Any LUFS target is folk.
- Max file size: NOT VERIFIED. 256 GB / 128 GB / 4 GB figures are third-party, conflicting (SEARCH-ONLY). Max length/size page (answer/71673 presumably) not opened.
- 1440x2560: NOT VERIFIED as accepted for Shorts; 10059070 says Shorts "maximum resolution of 1080p"; official 1722171 lists 1440p generally. Safe plan: deliver 1080x1920, H.264/AAC MP4, native fps.

## Open questions
1. Safe-zone numbers (read the Google PDF visually or test on devices).
2. Whether #Shorts matters at all (classification page says no tag).
3. Loudness, file size, 1440x2560-for-Shorts.
4. Full text of AI-voice/inauthentic content policy and the "earlier access" thresholds.
5. Any official viewed-vs-swiped guidance.
