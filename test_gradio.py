import gradio as gr
import pandas as pd

def update_df():
    return pd.DataFrame(columns=["A", "B", "C"])

with gr.Blocks() as demo:
    df = gr.Dataframe(headers=["A", "B", "C"])
    btn = gr.Button("Update")
    btn.click(update_df, outputs=df)

demo.launch(server_port=7869)
