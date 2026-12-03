import gradio as gr
with gr.Blocks() as demo:
    t = gr.Timer(1.0); o = gr.Textbox(label="tick"); n = gr.State(0)
    t.tick(lambda k: (k + 1, k + 1), n, [n, o])
demo.launch(server_port=7810, quiet=True, ssr_mode=False)
