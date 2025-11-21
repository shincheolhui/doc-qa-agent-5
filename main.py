# FastAPI + Gradio 엔트리 포인트
from fastapi import FastAPI
import gradio as gr

from ui_gradio import build_gradio_app

app = FastAPI()

# Gradio 앱 생성 및 FastAPI에 마운트
demo = build_gradio_app()
app = gr.mount_gradio_app(app, demo, path="/")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)