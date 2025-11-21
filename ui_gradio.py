# Gradio UI
import time
import uuid
import shutil

from langchain_core.documents.base import Document
from typing import Tuple
from pathlib import Path

import gradio as gr

from config import UPLOAD_DIR
from pdf_ocr import extract_text_by_page
from chunker import chunk_pages
from vectorstore import add_document_to_index, load_faiss_index
from metadata_store import load_metadata, save_metadata
from rag_chat import answer_question

# --------- Gradio 콜백 함수들 ---------
def handle_upload(pdf_file: gr.File):
    if pdf_file is None:
        return "PDF 파일을 업로드해주세요."

    # Gradio 5에서는 pdf_file이 NamedString (사실상 temp 파일 경로 문자열)
    temp_path = Path(str(pdf_file))

    # orig_name 속성이 있으면 원래 파일명, 없으면 temp 파일명 사용
    original_name = getattr(pdf_file, "orig_name", temp_path.name)

    # 파일 저장
    doc_id = str(uuid.uuid4())
    dest_path = UPLOAD_DIR / f"{doc_id}.pdf"

    # 파일 복사 (read() 대신 경로 기반 복사)
    shutil.copy(temp_path, dest_path)

    # 텍스트 추출 (OCR 포함)
    text = extract_text_by_page(dest_path)
    if not text:
        return f"텍스트를 추출하지 못했습니다: {original_name}"

    # 청킹
    chunks = chunk_pages(text)

    # 인덱스에 추가
    add_document_to_index(doc_id, original_name, chunks)

    # 메타데이터 업데이트
    meta = load_metadata()
    meta[doc_id] = {
        "doc_id": doc_id,
        "filename": original_name,
        "stored_path": str(dest_path),
        "num_chunks": len(chunks),
    }
    save_metadata(meta)

    return (
        f"업로드 완료: {original_name}\n"
        f"문서 ID: {doc_id}\n"
        f"추출된 청크 수: {len(chunks)}"
    )

def list_documents():
    meta = load_metadata()
    if not meta:
        return "등록된 문서가 없습니다."

    lines = []
    for doc_id, info in meta.items():
        lines.append(
            f"- 문서ID: {doc_id}\n"
            f"  파일명: {info.get('filename')}\n"
            f"  청크 수: {info.get('num_chunks')}\n"
        )
    return "\n".join(lines)

def search_documents(query: str, top_k: int = 5):
    if not query.strip():
        return "질문을 입력해주세요."

    vs = load_faiss_index()
    if vs is None:
        return "FAISS 인덱스가 없습니다. 먼저 PDF를 업로드해서 인덱스를 생성해주세요."

    docs = vs.similarity_search_with_score(query, k=top_k)

    if not docs:
        return "검색 결과가 없습니다."

    outputs = []
    for i, (d, score) in enumerate[Tuple[Document, float]](docs, start=1):
        meta = d.metadata or {}
        filename = meta.get("filename", "unknown")
        page = meta.get("page", "unknown")
        doc_id = meta.get("doc_id", "unknown")
        chunk_id = meta.get("chunk_id", "unknown")
        outputs.append(
            f"[검색결과 {i}번째(유사도: {score:.2f})]\n"
            f"문서: {filename}\n"
            f"페이지: {page}\n"
            f"내용: \n{d.page_content}\n"
            "================================================\n"
        )
    return "\n".join(outputs)

# --------- 채팅 인터페이스 ---------
def add_user_message(message, history):
    """사용자 메시지를 먼저 화면에 추가"""
    if history is None:
        history = []

    history = history + [
        {"role": "user", "content": message},
    ]
    return "", history

def bot_reply_stream(history):
    """assistant 메시지를 타이핑하듯 스트리밍 출력"""

    if not history:
        return history
    
    # 1. 마지막 user 메시지 가져오기
    last_user_message = None
    for m in reversed(history):
        if m.get("role") == "user":
            last_user_message = m.get("content")
            break

    if last_user_message is None:
        return history

    # 2. 전체 답변 생성
    full_answer = answer_question(last_user_message, history=history)

    # Assistant 메시지 템플릿 추가
    history.append({"role": "assistant", "content": ""})

    # 3. 타이핑 효과: 한 글자씩 추가
    for ch in full_answer:
        history[-1]["content"] += ch
        time.sleep(0.01)
        yield history

    # 최종 completions
    yield history

# --------- Gradio UI 빌더 ---------
def build_gradio_app():
    with gr.Blocks(title="PDF RAG with OCR") as demo:
        gr.Markdown(
            "# 📄 PDF 검색 서비스 (OCR + FAISS)\n"
            "PDF를 업로드하면 텍스트를 추출하고(필요시 OCR), "
            "청킹 & 임베딩 후 FAISS 벡터 인덱스를 생성합니다."
        )

        with gr.Tab("📤 문서 업로드"):
            upload_file = gr.File(label="PDF 업로드", file_types=[".pdf"])
            upload_btn = gr.Button("업로드 및 인덱싱")
            upload_output = gr.Textbox(label="처리 결과", lines=8)

            upload_btn.click(
                fn=handle_upload,
                inputs=upload_file,
                outputs=upload_output,
            )

        with gr.Tab("📂 문서 관리"):
            refresh_btn = gr.Button("문서 목록 새로고침")
            docs_output = gr.Textbox(label="등록된 문서 목록", lines=12)

            refresh_btn.click(
                fn=list_documents,
                inputs=None,
                outputs=docs_output,
            )

        with gr.Tab("🔍 검색"):
            query_box = gr.Textbox(label="질문 또는 검색어", lines=2)
            topk_slider = gr.Slider(
                label="검색 결과 개수 (k)",
                minimum=1,
                maximum=10,
                step=1,
                value=5,
            )
            search_btn = gr.Button("검색 실행")
            search_output = gr.Textbox(label="검색 결과", lines=15)

            search_btn.click(
                fn=search_documents,
                inputs=[query_box, topk_slider],
                outputs=search_output,
            )

        with gr.Tab("💬 문서 기반 AI챗봇"):
            chatbot = gr.Chatbot(height=500, type="messages")
            msg = gr.Textbox(label="질문을 입력하세요.")
            clear = gr.Button("채팅 초기화")

            # 1. 사용자 메시지 먼저 표시
            msg.submit(
                add_user_message, 
                [msg, chatbot], 
                [msg, chatbot],
            ).then(
                # 2. 답변 생성 후 assistant 메시지 표시
                bot_reply_stream,
                [chatbot],
                [chatbot],
            )
            clear.click(lambda: ([], ""), None, [chatbot, msg])

    return demo
