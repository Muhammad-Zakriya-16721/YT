"""RULE LEARNED HERE (measured on Gradio 6.32.0): a server function receives ONE argument. server.f(a, b) from the browser arrives as a single
list [a, b] in the first parameter, so every call must pass ONE object, e.g. server.edit({index: 1, text: '...'}).

Gradio spike: proves, on the real Colab proxy, the UI plumbing the studio needs before any real UI is built.
It exposes a TINY page (no design) wired to a real Engine: multi-argument server calls, 1 s polling during a long job, toggling switches and
editing text while the job runs, stop, and page reload mid-job (state lives in the Engine, so a reload must keep showing progress).
Every error is printed into the page itself (the earlier Colab test showed an empty box when a call failed)."""
import json

HTML = """
<div id="sp" style="font:14px system-ui;padding:12px;color:#ddd;background:#111;border-radius:8px">
 <div><button id="b_ping">ping(1 arg)</button> <button id="b_add">add(object)</button> <button id="b_tog">toggle(object)</button>
 <button id="b_start">start</button> <button id="b_stop">stop now</button> <button id="b_edit">edit text of paragraph 2 while running</button></div>
 <div style="margin:8px 0">state: <b id="st">-</b> &nbsp; overall: <b id="ov">-</b> &nbsp; polls: <b id="np">0</b> &nbsp; max gap between polls: <b id="gap">-</b> ms</div>
 <pre id="out" style="white-space:pre-wrap;background:#000;padding:8px;min-height:80px">(nothing yet)</pre>
</div>
"""
JS = """
const $ = s => element.querySelector(s), out = $('#out');
const show = (label, v) => { out.textContent = label + ': ' + (typeof v === 'string' ? v : JSON.stringify(v, null, 1)).slice(0, 1500); };
const wrap = (id, label, fn) => $(id).addEventListener('click', async () => { try { show(label, await fn()); } catch (e) { show(label + ' ERROR', String(e && e.message || e)); } });
wrap('#b_ping', 'ping', () => server.ping(1));
wrap('#b_add', 'add', () => server.add({a: 2, b: 3}));
wrap('#b_tog', 'toggle', () => server.toggle({index: 1, stage: 'check', value: false}));
wrap('#b_start', 'start', () => server.start(null));
wrap('#b_stop', 'stop', () => server.stop('now'));
wrap('#b_edit', 'edit', () => server.edit({index: 1, text: 'This paragraph was edited while the job was running.'}));
let last = performance.now(), n = 0, maxgap = 0;
window.__snap = null;
setInterval(async () => {
  try {
    const t = performance.now(); maxgap = Math.max(maxgap, t - last); last = t; n++;
    const s = await server.snapshot(null); window.__snap = s;
    $('#st').textContent = s.state; $('#ov').textContent = Math.round(100 * s.overall) + '%'; $('#np').textContent = n; $('#gap').textContent = Math.round(maxgap);
    window.__polls = n; window.__maxgap = maxgap;
  } catch (e) { $('#st').textContent = 'POLL ERROR ' + (e && e.message || e); }
}, 1000);
"""


def build(engine):
    import gradio as gr

    def ping(x=None):
        return {"pong": x}

    def add(args):                                   # ONE object argument: {a, b}
        return {"sum": args["a"] + args["b"]}

    def toggle(args):
        engine.set_flag(args["index"], args["stage"], args["value"])
        return {"ok": True}

    def start(_=None):
        engine.start()
        return {"started": True}

    def stop(mode):
        engine.request_stop(mode)
        return {"stopping": mode}

    def edit(args):
        engine.update_text(args["index"], args["text"])
        return {"ok": True}

    def snapshot(_=None):
        s = engine.snapshot()
        return {k: s[k] for k in ("state", "error", "overall", "eta_s", "paragraphs", "sync")}

    with gr.Blocks() as demo:
        gr.HTML(HTML, js_on_load=JS, server_functions=[ping, add, toggle, start, stop, edit, snapshot])
    return demo
