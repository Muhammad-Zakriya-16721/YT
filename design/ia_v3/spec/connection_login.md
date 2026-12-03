# Spec: Connection manager and login
Mockup: `html/V3_10a_reconnecting.html`, `V3_10b_server_stopped.html`, `V3_11_login.html` (+ error, lockout). Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
One honest connection state; a login that is the single focal point.

## Entry / exit
Heartbeat from first load; login page precedes everything (own gate, `research/login_colab_gif.md`).

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Saved/Connection chip (row 1) | Click for details: last save, last contact, GPU, Drive | Only place for these facts |
| Reconnecting banner | After 2 fails: backoff 2/4/8/15 s, "Try now" | Server-bound controls disabled |
| Stopped dialog | After ~90 s or 8 fails: steps (open notebook, run last cell, open new link), Copy steps (flips to check), Check again | Polling stops |
| Login | Username + password POST to /login; error text; lockout countdown with doubling wait | Rate limit is global behind the tunnel (owner can be locked out; stated in the page) |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `Enter` submit, `Tab` order username, password, button.

## Empty / error / loading
Offline browser: "No internet" distinct from "Server stopped". Health ok but 401: redirect to /login.

## QoL (little to big; combos marked COMBO)
- Back online toast once, state reloaded.
- Unsaved editor text is never lost (kept in memory and localStorage draft).
- Login props off with reduced motion.

## Advanced panel (Section Inspector, section id `connection_login`)
None (security settings in Settings).

## Data read / written
Reads /healthz only.

## Acceptance tests
1. Fake 502 HTML: no toasts, one banner.
2. Stopped: zero timers pending.
3. Login wrong password 5 times: 429 UI with countdown.
