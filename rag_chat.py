import re
from typing import List, Dict, Optional
from openai import OpenAI

from vectorstore import load_faiss_index
from config import OPENAI_API_KEY, CHAT_MODEL

# OpenAI API 클라이언트
client = OpenAI(api_key=OPENAI_API_KEY)

# 최근 메시지 최대 개수
MAX_HISTORY_TURNS = 3


def is_meta_or_chat_question(q: str) -> bool:
    """
    문서 검색이 아니라 '대화 자체'를 묻는 질문인지 간단 휴리스틱 판별
    """

    q = q.strip().lower()

    patterns = [
        r"조금 전.*질문",
        r"방금.*질문",
        r"내가.*뭐라고",
        r"내가.*물어",
        r"우리.*무슨 얘기",
        r"대화.*요약",
        r"방금.*말한",
        r"이전.*내용",
        r"대화.*기억",
        r"너는 누구",
        r"안녕|고마워|감사",
    ]
    return any(re.search(p, q) for p in patterns)


def build_meta_prompt(question: str, history_text: str) -> str:
    return f"""당신은 대화형 어시스턴트입니다.
    아래 [최근 대화 기록]만을 근거로 사용자의 질문에 답하세요.
    문서 검색이나 문서 출처를 붙이면 안 됩니다.

    [최근 대화 기록]
    {history_text}

    사용자 질문: {question}
    """


def build_history_text(history: Optional[List[Dict]], max_turns: int = MAX_HISTORY_TURNS) -> str:
    """
    Gradio messages history를 최근 max_truns 턴만 뽑아
    프롬프트에 넣기 좋은 텍스트로 변환.
    """
    if not history:
        return""

    # user/assistant 메시지를 시간순으로 정리
    msgs = [m for m in history if m.get("role") in ("user", "assistant")]

    # 최근 max_turns 턴 = (user+assistant) 쌍 기준
    recent = msgs[-max_turns*2:]

    lines = []
    for m in recent:
        role = "사용자" if m["role"] == "user" else "어시스턴트"
        content = (m.get("content") or "").strip()
        if content:
            lines.append(f"{role}: {content}")

    return "\n".join(lines)


def retrieve_context(question: str, history: Optional[List[Dict]] = None, top_k: int = 5) -> List[Dict]:
    """
    질문을 FAISS(VectorStore)에서 검색.
    - 검색용 query는 현재 질문 + 최근 user 질문 1~2를 합쳐 맥락 보강.
    """
    vs = load_faiss_index()

    # 최근 user 질문 1~2개를 가져와 검색 query를 확장
    prev_user_questions = []
    if history:
        for m in reversed(history):
            if m.get("role") == "user":
                prev_user_questions.append(m.get("content", ""))
                if len(prev_user_questions) >= MAX_HISTORY_TURNS:
                    break
        prev_user_questions.reverse()

    retrieve_query = "\n".join([q for q in prev_user_questions if q]) + "\n" + question
    retrieve_query = retrieve_query.strip()

    docs_and_scores = vs.similarity_search_with_score(retrieve_query, k=top_k)

    results: List[Dict] = []
    for doc, score in docs_and_scores:
        results.append(
            {
                "score": float(score),
                "content": doc.page_content,
                "metadata": doc.metadata or {},
            }
        )
    return results


def build_prompt(question: str, contexts: List[Dict], history_text: str = "") -> str:
    """검색된 문서 내용들을 하나의 컨텍스트로 묶어 프롬프트를 만든다."""
    context_text = "\n\n---\n\n".join(
        f"[{c['metadata'].get('filename', c['metadata'].get('source'))} "
        f"p.{c['metadata'].get('page')} (유사도: {c['score']:.2f})]\n"
        f"{c['content']}"
        for c in contexts
    )

    history_block = f"\n\n[최근 대화 기록]\n{history_text}\n" if history_text else ""

    return f"""당신은 회사 내부 문서 기반 질문에 답하는 어시스턴트입니다.
    사용자의 질문은 이전 대화 맥락을 이어서 물어볼 수 있습니다.
    가능하면 최근 대화 기록을 참고해 질문의 의도를 해석하세요.{history_block}

    아래는 관련된 문서 내용입니다.

    {context_text}

    위 문서 내용만을 근거로, 사용자의 질문에 한국어로 상세하게 답변하세요.
    모르는 내용이거나 문서에 없는 내용은 "문서에 없는 정보라 확실히 답변하기 어렵습니다."라고 답변하세요.
    답변 마지막에 사용한 문서 이름과 페이지를 적어주세요.

    질문: {question}
    """


def answer_question(
    question: str, 
    history: Optional[List[Dict]] = None, 
    top_k: int = 5, 
    max_turns: int = MAX_HISTORY_TURNS
) -> str:
    """사용자 질문을 받아 RAG 방식으로 답변 생성"""
    history_text = build_history_text(history, max_turns=max_turns)

    # 1. 메타/잡담 질문이면 RAG 스킵
    if is_meta_or_chat_question(question):
        prompt = build_meta_prompt(question, history_text)

        completion = client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[
                {"role": "user", "content": prompt},
            ],
        )
        return completion.choices[0].message.content

    # 2. 문서 질문이면 RAG 진행
    contexts = retrieve_context(question, history=history, top_k=top_k)
    prompt = build_prompt(question, contexts, history_text=history_text)

    completion = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[
            {"role": "user", "content": prompt},
        ],
    )
    return completion.choices[0].message.content