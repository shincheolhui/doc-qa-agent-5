# LangChain Text Splitter 청킹
from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter

def chunk_pages(pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    pages: [{ "page": 1, "text": "..."}, ...]
    return [{ "id": "0", "content": "...", "page": 1}, ...]
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
    )

    chunks: List[Dict[str, Any]] = []
    global_idx = 0

    for p in pages:
        page_num = p["page"]
        text = p["text"]
        if not text:
            continue

        page_chunks = splitter.split_text(text)
        for c in page_chunks:
            chunks.append(
                {
                    "id": str(global_idx),
                    "content": c,
                    "page": page_num,
                }
            )
            global_idx += 1

    return chunks