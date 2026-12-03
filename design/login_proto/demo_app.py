import sys, os, time, gradio as gr
import gate
os.makedirs("/tmp/login_proto/data", exist_ok=True)
open("/tmp/login_proto/data/secret.txt", "w").write("SECRET-FILE")

def slow(a=None):
    time.sleep(float((a or {}).get("s", 0)))
    return {"ok": True, "slept": (a or {}).get("s", 0)}

with gr.Blocks(title="Demo studio") as demo:
    gr.Markdown("# Demo studio (behind the gate)")
    t = gr.Textbox(label="say", value="hi"); o = gr.Textbox(label="out"); b = gr.Button("Echo", elem_id="echo")
    b.click(lambda x: x.upper(), t, o, api_name="echo")
    gr.HTML('<div id="h"></div>', js_on_load="window.__srv = server;", server_functions=[slow])

if __name__ == "__main__":
    mode, port = sys.argv[1], int(sys.argv[2])
    kw = dict(server_port=port, prevent_thread_lock=False, quiet=True, ssr_mode=False, allowed_paths=["/tmp/login_proto/data"])
    if mode == "gate":
        demo.launch(app_kwargs=gate.app_kwargs("studio", "correct horse"), **kw)
    elif mode == "auth":
        demo.launch(auth=("studio", "correct horse"), **kw)
    else:
        demo.launch(**kw)
