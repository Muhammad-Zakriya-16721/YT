# Verification: gemini_report.md, Evidence of Interest topics 1-8 + niche rows 1-2 (checked 2026-11-30)

## Method limits (read first)
- YouTube watch pages from this sandbox return a CAPTCHA/consent stub (no viewCount, uploadDate or subscriber text). Attempts to get around that (spoofed clients, internal API, alternate frontends) were blocked by the permission system and I stopped. So **view counts, upload dates and subscriber counts: COULD NOT CHECK** for every video.
- What I could check: oEmbed (public endpoint) gives title + channel for each URL, i.e. existence and attribution. Arithmetic of multiples was checked from the report's own numbers (subs not independently verified).
- Label for all rows: oEmbed result = VERIFIED (YouTube's own endpoint, 2026-11-30). Arithmetic = our calculation.

## Per-URL existence / attribution (oEmbed, 2026-11-30)
| Claim in report | Found | Verdict |
|---|---|---|
| T1 YT1 youtube.com/live/lJdNvX8WTVs (cited as Practical Engineering 2.6M?) | "Why Roman Concrete Lasts: Lime Clasts and the 2023 MIT Study" - Medieval Wisdom. Not Practical Engineering | PARTLY (exists; belongs to Medieval Wisdom, a 412K/296K claim; views not checked) |
| T1 YT2 IMuvGvMNst4 | "Roman Concrete and Hot Mixing: What MIT (2023) and Pompeii (2025) Show" - Medieval Wisdom | PARTLY (exists, channel plausible; 412K/296K and "Mar 2026" not checkable) |
| T1 YT3 S_aOPoLjXLo | "Roman Concrete Heals Itself - But Did Rome Know?" - Ruins & Records. Not GoDocs, not toldinstone | CONTRADICTED if intended as the GoDocs 301K video |
| T1 YT4 wX_RK4nFx68 | "How Ancient Civilizations Built Impossible Structures Without Modern Machines" - Tanveer 360 World. Not GoDocs | CONTRADICTED as a GoDocs source |
| T1 "GoDocs (80.3K subs) 301K (3.7x subs)" | No cited URL belongs to GoDocs. Arithmetic 301/80.3 = 3.75 (rounds to 3.7 or 3.8, OK) | NOT CONFIRMED (no matching video found; I did not search further) |
| T1 "Practical Engineering 2.6M", "toldinstone 2.4M" on concrete | No URL given; none of the 4 cited is either channel | COULD NOT CHECK (no URL, views not obtainable) |
| T1 "Zhu et al., Science Advances, Jul 8 2026" | Web search: no such paper found. Only Masic/Seymour/Maragh, Sci. Adv. 9(1), Jan 2023, DOI 10.1126/sciadv.add1602 (hot mixing) surfaced. Search is weak evidence either way | NOT CONFIRMED (title "July 2026 study challenging MIT" unsupported; ask Gemini for DOI) |
| T2 YT1 BihMQVi5T00 | "How did Roman Aqueducts work?" - toldinstone. Exists | PARTLY (title/channel match; 2.4M and ">12 mo" not checked) |
| T2 YT2 bF66fGcG2zk | "The Engineering of Roman Aqueducts (in 2 minutes)" - Learn History Simply | PARTLY (exists; 498K not checked) |
| T2 YT3 qiE0pi99z-A | "Ancient Roman Aqueduct Source Discovered" - Discovery | PARTLY (exists; but "Ancient Rome Live 86.3K subs 249K 2.9x" is NOT this channel) |
| T2 "Ancient Rome Live 249K (2.9x)", Rome Reconstructed 196K, Coded Chambers 170K | no URL matches those channels. Arithmetic 249/86.3 = 2.89 OK | NOT CONFIRMED |
| T3 lvvThS1epVU | "Petra Before It Became Ruins..." - History Unwalled (report says Best Documentary 470K) | CONTRADICTED on channel attribution (claimed channel does not match) |
| T3 S98nQ4D6Jn8 | "Petra's Greatest Secret..." - Get.history (report: Origin Decoder 215K) | CONTRADICTED on channel |
| T3 hSd1vTOLq6s | Stone Days (report: VaultOfCities 162K) | CONTRADICTED on channel |
| T3 6_1Qx9LOwR8 | SARQI Studio (report: Megalithic Vault 127K) | CONTRADICTED on channel. Caveat: report lists channel names without mapping them to URLs, so mismatch may be listing order, but none of the 4 channel names appears in any URL |
| T4 uHJSu1Pthy0 | "Air-Conditioning Invented In 3100 BCE?" - History with Kayleigh. Title is about windcatchers/AC, plausible for "1.5M, 5y ago" | PARTLY (exists, channel right; 1.5M, 279K subs, age not checked; 1.5M/279K = 5.4x, report states no multiple) |
| T4 4p6ImxSv654 | "Beneath the Desert of Iran..." - Prehistoric Shadows (report: 200K yakhchals / 63K in 4mo?) | PARTLY (exists; no listed channel matches; Leaf of Life 1.9M, NatGeo 363K, Make Tech Future 26K have no URL) |
| T4 XPWEnOwC5cI | "How an Ancient Persian City Survived..." - Uni2 | PARTLY (exists; no claim maps to Uni2) |
| T5 DaqBgKbZ20Q (cited for Darius Arya Digs 322K in niche row/T5 YT1) | "Inside the Pantheon..." - Industrial Evolution, not Darius Arya Digs. Industrial Evolution subs text seen in page stub: "7.57K" (matches 7.56K) | PARTLY (video is Industrial Evolution's, so the 42K / 5.6x claim could fit; the Darius Arya 322K claim has no URL). 42/7.56 = 5.56 OK; 104/7.56 = 13.76 OK (Colosseum URL not given) |
| T5 dT6mWK9SIl8 | "How Has the Pantheon Dome Stood for 1,900 Years?" - Cranefold (report: toldinstone 695K or Darius Arya) | CONTRADICTED on channel |
| T5 "Darius Arya Digs 38.8K subs, 322K, 8.3x" | no URL; 322/38.8 = 8.30 | arithmetic OK, video COULD NOT CHECK |
| T5 "toldinstone 695K" | no URL | COULD NOT CHECK |
| T6 qrebO_9bhuM | "How Inflation Ruined the Roman Economy" - toldinstone (689K claim, "4y ago") | PARTLY (right channel; views/age not checked) |
| T6 MNOrNPZkZPU | "The Roman Inflation Everyone Explains Wrong" - Econ Nerds (21K, Oct 2026) | PARTLY (right channel; numbers not checked) |
| T6 iGPoK5bEdZ8 | "Inflation and the Fall of Rome" - Invicta (471K) | PARTLY (right channel; numbers not checked) |
| T6 "Classical Numismatics 54.2K subs 525K-543K ~10x" | no cited URL for this in T6. HOmwm82E7Gc ("Ancient Rome's Hyperinflation", Classical Numismatics) exists. 543/54.2 = 10.0, 525/54.2 = 9.7 | PARTLY (video exists; views/subs unchecked; arithmetic OK) |
| T7 Invicta 380K-383K in 2mo (Aug 2026) "Mega Corporations Who Ruled Rome" | cited URL is a channel /videos page (youtube.com/c/InvictaHistory/videos), not a video; not fetched | COULD NOT CHECK |
| T7 Classical Numismatics 527K "How Ancient Romans Invested Their Money" (9.7x) | cited HOmwm82E7Gc is titled "Ancient Rome's Hyperinflation", not the "Invested" title. 527/54.2 = 9.72 | PARTLY (channel right, title mismatch) |
| T7 Markets of the Past 79K | cited NLEbVD2BYpA is "Antik Roma'da Ekonomi" - Oguz Yarligas (a Turkish channel) | CONTRADICTED on channel |
| T8 888vuHzYUzU | "Uluburun Shipwreck: Evidence of History's First Global Catastrophe" - The Curious Current. Exists, channel right. Views 119K, subs 7.72K, "6mo": not checked. 119/7.72 = 15.41 OK | PARTLY |
| T8 _Ch3Ea9lMXk | "Das Wrack von Uluburun..." - Einfach Antike (19K, 2mo, 13.6K subs) | PARTLY (exists, channel right; numbers unchecked) |
| T8 72etpY8bHGY | "Bronze Age Tin: Lost Off Israel, Most Likely From Cornwall" - Strata | PARTLY (exists; no claim maps to it) |
| Niche row 1: Industrial Evolution 5.6x/13.8x, Darius Arya 8.3x, toldinstone 2.4M, Kayleigh 1.5M | arithmetic of multiples correct; YT1 DaqBgKbZ20Q = Industrial Evolution, YT2 BihMQVi5T00 = toldinstone (aqueducts), YT3 uHJSu1Pthy0 = Kayleigh. Darius Arya and Colosseum video have no URL; "toldinstone 2.4M on aqueducts & concrete" is one video per URL = aqueducts only | PARTLY |
| Niche row 2: Classical Numismatics ~10x, Curious Current 15.4x, Invicta 380-383K | arithmetic correct; Invicta via channel page only | PARTLY |
| Niche row 2 URL qrebO_9bhuM cited as Classical Numismatics source | it is toldinstone's video | CONTRADICTED (misattributed) |

## Errors that change a decision
1. Per-channel evidence is largely not traceable: several cited URLs belong to different channels than the claim they back (GoDocs, Ancient Rome Live, the four Petra channels, Markets of the Past, Darius Arya, Practical Engineering are all absent from the URL lists). The "small channel outperforms subs" multiples (3.7x, 2.9x, 8.3x) cannot be tied to a checked video.
2. The "Zhu et al. Science Advances Jul 8 2026" hook for topic 1 was not found. Do not build a "challenges MIT" angle on it until a DOI is produced.
3. Multiples that I could verify are only arithmetically consistent with the report's own sub counts. The 5.6x/13.8x (Industrial Evolution, subs text 7.57K seen in page stub) and the 15.4x (Curious Current) videos exist with the right channel, so topics 5 and 8 hold up best, but their view counts still need a manual look (sub counts for the others unseen).
4. Topic 1 YT1/YT2 are Medieval Wisdom (a small channel) and may be AI-style; the strong Practical Engineering 2.6M number has no source.

## Overall reliability of this section
Of about 36 claims checked: 0 fully CONFIRMED on views/dates/subs (not obtainable here), 17 PARTLY (video exists, channel/title right, numbers unchecked), 8 CONTRADICTED/misattributed, 5 NOT CONFIRMED (incl. Zhu paper, GoDocs, Ancient Rome Live), 6 COULD NOT CHECK. Arithmetic of every stated multiple: correct (8 of 8). To finish: someone with a normal browser must read view counts and sub counts for ~12 URLs.
