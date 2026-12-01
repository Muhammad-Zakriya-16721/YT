# Colab + Gradio studio: policy, versions, resilience, alternatives (2026-11-29)

Labels per WORKING_RULES. Nothing here is measured on the user's T4 (no n=1 either). Several pages could not be fetched (Colab pricing 403, Google One help 404, Kaggle docs empty); those items say "not found".

## Findings

### 1. Colab policy
- VERIFIED: Limits are not guaranteed or published; they fluctuate; "Runtimes will time out if you are idle"; free notebooks "at most 12 hours, depending on availability"; Pro+ up to 24 h with enough compute units. GPU types vary over time. https://research.google.com/colaboratory/faq.html (no page date shown; fetched 2026-11-29).
- VERIFIED (same FAQ), disallowed for ALL managed-runtime users: "file hosting, media serving, or other web service offerings not related to interactive compute with Colab"; "connecting to remote proxies"; "creating deepfakes"; torrents, mining, DoS, password cracking, multiple accounts, containerization to dodge anti-abuse.
- VERIFIED (same FAQ), additionally restricted for free tier WITHOUT a positive compute-unit balance, may be terminated without warning: "bypassing the notebook UI to interact primarily via a web UI", SSH/remote desktop, chess training, distributed workers. A paid user whose units hit zero reverts to free-tier policy.
- VERIFIED: Gradio is not named in the FAQ. Our "studio UI in an iframe" is a web UI on a managed runtime; whether it counts as "bypassing the notebook UI" is an interpretation, not stated.
- REPORTED: In 2023 Google staff said Gradio-based front-ends (Stable Diffusion WebUI) were restricted for free users; users reported bans. https://decrypt.co/197428/google-colab-stable-diffusion-web-ui-ban (2023, stale). Also the FAQ line about free users commonly seeing terminations for web-UI content generation (quoted in a search summary of the FAQ; I did not see it directly in my fetch).
- VERIFIED: Google AI Pro page lists "Google Colab: Pro includes expanded access to accelerators and longer runtimes, with 200 compute units per month"; student offer: AI Pro free 1 year (SheerID, not on school-issued accounts), or AI Pro + YouTube Premium $8.99/mo. https://one.google.com/about/google-ai-plans/ (fetched 2026-11-29, page undated). So AI Pro DOES include Colab compute units; it is not "Colab Pro" by name.
- VERIFIED: Google blog 2026-09-22: all AI subscribers get "priority access to faster accelerators and more powerful machines"; "Google AI Ultra subscribers also unlock uninterrupted background execution and Premium GPU access". https://developers.googleblog.com/en/colab-is-now-part-of-your-google-ai-plan/ . Inference (not stated): AI Pro has NO background execution, so the browser tab must stay open.
- REPORTED: a Sep 2026 secondary article says AI Pro = 200 units, Ultra 1000/2000 (matches the Google One page for Pro). Units stack with a standalone Colab subscription.
- Not found: free-tier T4 availability numbers; T4 units/hour burn rate (Colab pricing page returned 403); official unit-to-hours conversion. Do not plan 5-15 h/week on units until measured on the account (Colab shows balance in the UI).
- VERIFIED (FAQ): Drive ops can time out with huge folders; ~10k items in Drive root can break mounting; Drive may be in a distant region.

### 2. Gradio
- VERIFIED: PyPI latest stable 6.32.0 (2026-11-12); 6.31.0 Oct 28; 6.30.0 Oct 8. 7.0.0.dev0 pre-release 2026-11-09. https://pypi.org/project/gradio/ . Pin 6.32.0 and avoid 7 dev.
- VERIFIED: gr.HTML docs: `js_on_load` runs on load with `element`, `props`, `trigger`, `server`; `server_functions` = list of Python functions callable "via the `server` object", each an async method; example `server.my_func(arg1, arg2)` shows positional args. https://www.gradio.app/docs/gradio/html . Our assumption "one positional arg" is NOT what docs show: docs show multiple positional args. Not found: any statement limiting to one. Test it.
- VERIFIED: `watch` is not triggered by frontend prop changes; `head` scripts deduped by src. REPORTED (search summary of a docs page, not opened): `js_on_load` runs once, so use event delegation for dynamic elements.
- VERIFIED: Share links "expire after 1 week", public, "only a proxy... do not store any data". https://www.gradio.app/guides/sharing-your-app . Our assumption confirmed. (An older third-party mirror says 72 h: conflict, stale; official wins.) Public link = anyone with URL can call server functions; add `auth=` or treat the URL as secret.
- VERIFIED: perf guide: `default_concurrency_limit` defaults to 1; sync functions use threadpool `max_threads` 40; SSE does not time out, plain POST may be a problem for functions over 1 min. https://www.gradio.app/guides/setting-up-a-demo-for-maximum-performance . Not found: documentation of "queue off" (`queue=False`) semantics for server_functions. Our "queue off for polling" plan is untested: if server_functions go via plain POST, a 2 s-per-audio-second job of several minutes must run in a background thread with short poll calls (which is the plan), not inside the call.
- VERIFIED security (GitHub advisory list, all published 2026-02-27): GHSA-39mp-8hj3-5c49 absolute path traversal on Windows + Python 3.13+ (REPORTED fixed in 6.7, CVE-2026-28414; Colab is Linux, low relevance); GHSA-jmh7-g254-2cq9 SSRF via `proxy_url` in `gr.load()` (not used by us). https://github.com/gradio-app/gradio/security/advisories . REPORTED: CVE-2026-49119 FileExplorer path traversal, fixed 6.16.0 (GitLab advisory DB, via search). CHANGELOG: 6.27.0 upload filename sanitising; 6.31.0 brotli CVE-2026-111497 dependency (as read from changelog; CVE id format looks odd, unverified). No 2026 advisory found naming `allowed_paths`; older GHSA-8jw3-6x8j-v96g (file copy, 2025-05-29). On 6.32.0 these are all patched in principle.
- Not found: GitHub issues specific to gr.HTML + Colab iframe. Search returned none; I could not query the issue tracker directly.

### 3. Surviving disconnects
- VERIFIED: VMs are deleted when idle; 12 h cap free. So any state in /content is lost on reset.
- REPORTED (rclone forum, Colab blog 2020): Drive creates ~2-3 small files/s; zip or batch small files; use threads for many files. Colab buffers Drive writes. https://forum.rclone.org/t/mounting-mega-drive-to-google-colab-takes-to-long/37828 and https://sharkovsky.github.io/2020/09/18/colab-io-bench.html (2020, stale).
- Not found: official doc for `drive.flush_and_unmount`; official recommendation of /content staging.
- Design (our inference, UNVERIFIED): manifest.json per project with per-chunk status; write chunk to /content/tmp then `os.replace` into /content/out, then copy to Drive as tmp name + rename (rename on FUSE not guaranteed atomic: write a done-marker last, verify size/hash on resume); idempotent resume = skip chunks whose marker exists and hash matches. Sync one chunk after each finish rather than a zip only at end (a reset loses everything since last sync). Drive API/rclone is more explicit than FUSE but needs credentials in the notebook.

### 4. Alternatives (limits as of now)
- Kaggle: official docs NOT fetched (empty). REPORTED only: ~30 GPU h/week, 12 h session, 2xT4 or P100, internet needs phone verification; one user reports 30-41 h variable quota. https://www3.nd.edu/~dchiang/teaching/nlp/2023/kaggle.html (2023, stale). Web-UI/proxy terms not checked. Interactive port serving: no iframe proxy equivalent found.
- Lightning AI: VERIFIED pricing page: 30 credits (with card) ~ "50 free GPU hours" on interruptible machines, credits expire 12 months, T4/L4 sessions unlimited length, free Studios "require restart every 4 hours", 1 free Studio, 50 GB storage. https://lightning.ai/pricing (undated). One-time credit, not weekly: 50 h ~ 3-10 weeks of our load. Studios natively expose web ports (not verified).
- HF ZeroGPU: VERIFIED free account 5 min/day GPU, PRO 40 min/day (extensible, $1/10 min), per-call default 60 s, Gradio SDK only, RTX Pro 6000 Blackwell half. https://huggingface.co/docs/hub/spaces-zerogpu . 5-15 h/week = ~43-130 min/day: does not fit; PRO credits ~ $6-13/day. Reject.
- Local laptop GPU: not researched (hardware unknown). No quota, no policy risk, no reset; speed depends on GPU.
- Best for 5-15 h/week: (a) Colab with positive AI-Pro units used as notebook-driven studio, or (b) local GPU if >=T4-class. Quotas: Colab 200 units/month; T4 burn rate not found.

## Conflicts with our plan
1. FAQ forbids "web service offerings not related to interactive compute" and "connecting to remote proxies" for everyone; Gradio share link is a public reverse proxy. Private serve_kernel_port_as_iframe is Colab's own mechanism (it worked), the share link is the riskier fallback.
2. Free-tier-without-units rule on "web UI instead of notebook UI": we would be on AI Pro units; once balance reaches 0 we fall back to free-tier rules and can be terminated without warning.
3. "server functions take one positional arg": docs show multiple; unconfirmed either way.
4. No background execution on AI Pro (inference): closing the tab ends the session; a 15 h/week plan needs the tab open.
5. 200 units/month may not cover 5-15 h/week (burn rate unknown).

## Ranked recommendations
1. Run on Colab with AI Pro units, notebook cell kept as the launcher (visible log/progress in the cell), iframe proxy only; keep share link off by default (or `auth=` if used). Falsified if: units run out in under ~3 weeks, or account gets a warning/termination. Cheapest test: one real 1-h session, note unit balance before/after.
2. Local GPU for bulk generation if available; same Gradio app works unchanged. Falsified if laptop is slower than ~1x real time. Test: run the model on it.
3. Lightning AI Studio as burst/backup (free credits). Test: check T4 credit burn per hour and port serving with a small app.
4. Skip HF ZeroGPU and treat Kaggle as unverified until official limits are read in an account.

## Objections to my conclusion
1. "AI Pro = 200 units" is from one undated marketing page; actual grant, burn rate and student-plan parity are unverified. Open.
2. Policy risk may be overstated: FAQ never names Gradio, and the 2023 ban reports concerned the free tier. Or understated: enforcement is automated and undisclosed. Open; only mitigation is staying on units and keeping the notebook UI active.
3. Choosing Colab ignores Drive latency and resets; but the staged-write design addresses this only on paper (UNVERIFIED), needs a reset test.

## Cheapest falsifying tests
- Call `server.f(a, b)` with 2 args and with 1 object arg in a 6.32.0 gr.HTML.
- Long-job poll test: 10-min background thread, poll every 2 s with queue off, via the iframe proxy.
- Kill runtime mid-job; resume from Drive manifest; compare outputs.
- Read the unit balance before and after 1 h on T4.

## Open questions for the user
- Do you have a local GPU (model, VRAM)?
- Is the AI Pro student offer active and does your Colab show 200 units? (Check Colab UI.)
- Is the share link needed (second device) or is the iframe enough?
- Can you keep the tab open for multi-hour sessions?

## Sources (fetched 2026-11-29)
- https://research.google.com/colaboratory/faq.html
- https://one.google.com/about/google-ai-plans/
- https://developers.googleblog.com/en/colab-is-now-part-of-your-google-ai-plan/ (2026-09-22)
- https://pypi.org/project/gradio/
- https://www.gradio.app/docs/gradio/html
- https://www.gradio.app/guides/sharing-your-app
- https://www.gradio.app/guides/setting-up-a-demo-for-maximum-performance
- https://github.com/gradio-app/gradio/security/advisories
- https://raw.githubusercontent.com/gradio-app/gradio/main/CHANGELOG.md
- https://huggingface.co/docs/hub/spaces-zerogpu
- https://lightning.ai/pricing
- https://decrypt.co/197428/google-colab-stable-diffusion-web-ui-ban (2023, REPORTED)
- https://www3.nd.edu/~dchiang/teaching/nlp/2023/kaggle.html (2023, REPORTED)
- https://forum.rclone.org/t/mounting-mega-drive-to-google-colab-takes-to-long/37828 ; https://sharkovsky.github.io/2020/09/18/colab-io-bench.html
