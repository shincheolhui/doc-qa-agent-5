# OpenAI Embeddings + FAISS 벡터 인덱스
from typing import List, Dict, Optional, Any

from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

from config import EMBEDDING_MODEL, OPENAI_API_KEY, INDEX_DIR


def get_embeddings() -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        api_key=OPENAI_API_KEY,
    )


def load_faiss_index() -> Optional[FAISS]:
    """
    FAISS 인덱스를 로드합니다.
    - index.faiss 파일이 없거나, 깨져 있으면 None 반환
    """
    if not INDEX_DIR.exists():
        return None
    try:
        vs = FAISS.load_local(
            str(INDEX_DIR),
            get_embeddings(),
            allow_dangerous_deserialization=True,
        )
        return vs
    except Exception as e:
        print(f"[FAISS] 인덱스 로드 실패: {e}")
        return None


def save_faiss_index(vs: FAISS):
    """
    현재 벡터스토어를 로컬 디렉터리에 저장합니다.
    """
    vs.save_local(str(INDEX_DIR))


def add_document_to_index(doc_id: str, filename: str, chunks: List[Dict[str, Any]]):
    """
    chunks: [{ "id": "...", "content": "...", "page": 7 }, ...]
    를 받아서 FAISS 인덱스에 추가.
    """
    texts = [c["content"] for c in chunks]
    metadatas = [
        {
            "doc_id": doc_id,
            "chunk_id": c["id"],
            "filename": filename,
            "page": c.get("page"),
        }
        for c in chunks
    ]

    existing_vs = load_faiss_index()
    embeddings = get_embeddings()

    # 🔹 인덱스가 아직 없으면 새로 생성
    if existing_vs is None:
        vs = FAISS.from_texts(
            texts=texts,
            embedding=embeddings,
            metadatas=metadatas,
        )
    else:
        # 🔹 인덱스가 있으면 여기에 텍스트 추가
        existing_vs.add_texts(
            texts=texts,
            metadatas=metadatas,
        )
        vs = existing_vs

    # 🔹 최종 인덱스 저장
    save_faiss_index(vs)
