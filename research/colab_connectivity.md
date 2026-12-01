# Can cloud-hosted Claude drive a Colab T4? (research, 2026-11-29)

Bottom line: there IS an official, supported-looking way (Google's Colab API MCP endpoint and Colab CLI). It is not proven to work from a claude.ai connector for a consumer Google AI Pro account. The safe fallback (Drive polling notebook) works today with no new auth.

## Findings
1. VERIFIED - Hosted Colab MCP endpoint `https://colaboratory.googleapis.com/mcp`, 10 tools: list/create/get/delete_runtime, list_runtime_specs, create/list/delete_session, execute_code, get_subscription. execute_code returns text only (no images), 600 s call timeout (code keeps running, reattach with executionId), kernel state kept between calls, files persist on the runtime, large files move over HTTP. Needs no open browser tab. Source: https://developers.google.com/colab/api/reference/mcp and .../tools_list/execute_code (undated; the page does not say preview or GA). Reference REST says `v1beta`: https://developers.google.com/colab/api/reference/rest
2. VERIFIED (primary) / REPORTED (steps) - Auth: Google says "You must enable MCP servers and set up authentication before use" (https://developers.google.com/colab/api/reference/mcp). Google Cloud says Google remote MCP servers do not support Dynamic Client Registration or CIMD, so a client needs a pre-registered OAuth client or a bearer token (https://docs.cloud.google.com/mcp/authenticate-mcp). One blog (lilting.ch, 2026-11-19, REPORTED) used a Desktop OAuth client in a GCP project with the Colab API enabled, scope `https://www.googleapis.com/auth/colaboratory`, one-time browser consent, saved refresh token. Gotcha there: consent screen in "Testing" status expires refresh tokens after 7 days. https://lilting.ch/en/articles/google-colab-remote-mcp-connection
3. REPORTED (search snippet only, not opened on the primary page) - Colab API is beta and requires allowlist access via a form. If true, the user may not be able to enable it. Not confirmed.
4. VERIFIED - Official local `googlecolab/colab-mcp` (Apache-2.0, 1.6k stars, announced 2026-03-17, no GitHub releases listed). Runs locally via `uvx` on the user's machine, bridges to a Colab notebook open in a browser tab; needs a client that runs locally and supports `notifications/tools/list_changed`; lists Gemini CLI, Claude Code, Windsurf. Not usable from our cloud container. https://github.com/googlecolab/colab-mcp , https://developers.googleblog.com/announcing-the-colab-mcp-server-connect-any-ai-agent-to-google-colab/ . "Needs open tab; times out after 60 s without" is REPORTED (lilting.ch).
5. VERIFIED - Official `googlecolab/google-colab-cli` (Apache-2.0, 3.6k stars, 111 commits, 29 open issues; no releases or commit dates shown on the page). "designed for headless automation, and AI agent integrations". Commands: `colab new --gpu T4`, `colab run --gpu T4 train.py` (provision, run, tear down), `exec -f`, `upload/download/ls`, `install`, `drivemount`, `ssh`, `repl`. Auth: OAuth2 default, or `--auth adc` via `gcloud auth application-default login` with the colaboratory scope. README says Colab ToS applies; Linux/macOS only. Whether OAuth2 works headless: not found. https://raw.githubusercontent.com/googlecolab/google-colab-cli/main/README.md
6. VERIFIED - Colab VS Code extension (googlecolab/colab-vscode, official, Google sign-in in the editor; select kernel Colab > New Colab Server). Interactive editor, user-side; not usable from the cloud container. https://developers.googleblog.com/google-colab-is-coming-to-vs-code/ , https://github.com/googlecolab/colab-vscode/wiki/User-Guide
7. REPORTED - Community: `mcp-server-colab-exec` (PyPI, runs code on T4/L4; page failed to load, owner/licence/auth not found), `colab-drive-mcp` v0.1.3 2026-06-08, MIT, sole maintainer YummyTastyCode, only syncs .ipynb through Drive, does not run notebooks, local OAuth (https://pypi.org/project/colab-drive-mcp/). `colab-cli-mcp`, `google-colab-mcp`, `aerovfx/MCP_Colab`: seen in search only, not inspected. Unofficial tools using private APIs can break; treat as UNVERIFIED.
8. VERIFIED - Colab Enterprise / GCP Marketplace is Google's own answer for "guaranteed resources without Colab-enforced usage limits" (FAQ). Paid, GCP project; not needed for this goal. Local runtime (reverse direction: notebook connects to a Jupyter server you run) runs on YOUR compute, so no T4; FAQ notes Drive mounting does not work with local runtimes.
9. VERIFIED (local session) - This Claude session already lists a first-party-style Google Drive MCP (search/read/create/update/upload files). Whether it is the user's own account is not verified; claude.ai connectors are connected at https://claude.ai/customize/connectors and are read at session start (Claude Code cloud docs, via read_documentation connectors.add). Custom connector with own OAuth client: Free/Pro/Max/Team/Enterprise; redirect `https://claude.ai/api/mcp/auth_callback`; connections come from Anthropic's cloud, server must be public HTTPS:443 (https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp). That page does not mention Claude Code cloud sessions; the Claude Code cloud docs do say claude.ai connectors reach sessions.
10. Gemini-in-Colab agent features: not searched in depth; not found as an external-drive path. Open.

## ToS (Colab FAQ, https://research.google.com/colaboratory/faq.html, fetched 2026-11-29)
- All tiers disallowed: "file hosting, media serving, or other web service offerings not related to interactive compute with Colab"; "connecting to remote proxies"; "employing techniques such as containerization to circumvent anti-abuse policies".
- Free / no positive compute-unit balance, "may be terminated at any time without warning": "remote control such as SSH shells, remote desktops"; "bypassing the notebook UI to interact primarily via a web UI".
- FAQ has no specific rule on API or agent use (not found). Official API/CLI/MCP are Google's own, so running `execute_code` is plausibly in scope, but `colab ssh` and heavy "primarily bypass the UI" use hit the free-tier restriction. Read for an AI Pro account: does the account have a positive compute-unit balance? AI Pro may not equal Colab Pro units. UNVERIFIED; the user must check Colab > Manage sessions / compute units.

## Ranked options
1. Drive-polling notebook (works now, no new auth, ToS-safe). User opens a notebook and runs one cell that mounts Drive, watches `MyDrive/claude-tests/inbox/` for `*.py`, runs each on the T4 with subprocess, writes `outbox/<name>.json` (stdout, stderr, returncode, nvidia-smi, timings) plus a heartbeat file. Claude writes tests and reads results via the Drive connector. Needs the tab open and the user's one-time Drive consent; the loop stops on idle disconnect. Risk: any file Claude writes is code that runs in the user's account and Drive; the user must accept that. Latency = poll interval. Caveat: Drive sync lag can be tens of seconds (UNVERIFIED).
2. Colab API MCP as a claude.ai custom connector (best if it works; unproven). User creates a GCP project, enables the Colab API (possibly allowlist-gated, item 3), creates a Web OAuth client with the Claude redirect URI above, adds connector URL `https://colaboratory.googleapis.com/mcp` with that client ID/secret, authorises, then starts a new Claude session. Unknowns: allowlist, whether a student AI Pro account gets runtimes, whether Google's OAuth accepts that redirect/consent for the scope, whether T4 is eligible. Text-only output, so audio/video checks stay with the user.
3. Colab CLI inside the Claude container with ADC/OAuth refresh token stored as an environment secret. Needs a one-time token created on the user's own machine (the user runs `gcloud auth application-default login`, I never see it except as a stored environment secret via the credential flow), plus allowlisting `colaboratory.googleapis.com`. ADC tokens: Google says gcloud ones "expire hourly". Higher effort, more moving parts than option 2.
4. Official local Colab MCP / VS Code: only works with the user at their machine. Not what they asked.
5. Against ToS or risky: SSH/tunnel (`colab ssh`, colab-ssh, ngrok) on free/no-balance accounts, anything exposing a web UI or proxy, unofficial private-API wrappers, multiple accounts.

NO supported way found for a cloud Claude to drive Colab with zero user setup.

## Objections to this conclusion
1. The hosted endpoint may be allowlist-only or restricted to Google Cloud-billed users; I only have a snippet for that. Open until the user tries enabling the API.
2. A claude.ai custom connector may reject Google's OAuth flow (no DCR, scope consent) or not reach Claude Code cloud sessions. Not tested; cheapest test below.
3. Option 1 may itself breach "bypassing the notebook UI" or idle limits if the loop runs for hours unattended; running one cell the user watches is safer, but I cannot prove where Google draws the line.

## Open questions for the user
- Does your account show a positive compute-unit balance (Colab > Manage), or only the AI Pro bundle?
- Does the Drive connector in claude.ai point at the same Google account as Colab?
- Are you willing to create a GCP project (free) for option 2?
- Is a polling latency of ~30 s fine for option 1?

## Cheapest falsifying tests
- Option 2: in GCP, open "Enable APIs", search "Colab API"; and try `curl -i -X POST https://colaboratory.googleapis.com/mcp` from the container (no login). Expect 401 listing scope `colaboratory` per lilting.ch. If the API cannot be enabled, option 2 and 3 are dead. I did not run this curl.
- Option 1: user runs a 10-line cell that writes `heartbeat.json` to a Drive folder; Claude reads it through the Drive connector. Passes if I see the timestamp within a minute.

## Sources
- https://developers.google.com/colab/api/reference/mcp
- https://developers.google.com/colab/api/reference/mcp/tools_list/execute_code
- https://developers.google.com/colab/api/reference/rest
- https://docs.cloud.google.com/mcp/authenticate-mcp
- https://lilting.ch/en/articles/google-colab-remote-mcp-connection (2026-11-19, REPORTED)
- https://github.com/googlecolab/colab-mcp ; https://github.com/googlecolab/google-colab-cli ; https://raw.githubusercontent.com/googlecolab/google-colab-cli/main/README.md
- https://developers.googleblog.com/announcing-the-colab-mcp-server-connect-any-ai-agent-to-google-colab/ (2026-03-17)
- https://developers.googleblog.com/google-colab-is-coming-to-vs-code/ ; https://github.com/googlecolab/colab-vscode/wiki/User-Guide
- https://pypi.org/project/colab-drive-mcp/ ; https://pypi.org/project/mcp-server-colab-exec (failed to load)
- https://research.google.com/colaboratory/faq.html ; https://colab.research.google.com/terms (not read)
- https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp
