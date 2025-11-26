# 📄 doc-qa-agent-5  
문서 업로드 → 텍스트 추출 → 청킹 → 임베딩 → FAISS 인덱스 생성 →  
**문서 기반 검색 & AI 챗봇**까지 제공하는 PDF RAG 서비스

---

## 🚀 Overview

`doc-qa-agent-5`는 PDF 문서를 업로드하면 자동으로 텍스트를 추출하고,  
청킹/임베딩하여 **FAISS 벡터 인덱스(VectorStore)** 를 생성합니다.

또한, 이를 기반으로:

- 🔍 **문서 내용 기반 검색(Search)**
- 💬 **문서 기반 AI 챗봇 (RAG)**
- 🧠 **대화 히스토리 반영 (Follow-up 질문 이해)**
- ⌨️ **AI 답변 스트리밍 출력 (Typing Effect)**  
  까지 포함된 실사용 가능한 문서 QA 서비스입니다.

UI는 Gradio로 구성되어 있으며,  
문서 업로드 / 관리 / 검색 / 챗봇 기능을 제공하는 탭 구조입니다.

---

## 🛠 주요 기능 (Features)

### 1) 📤 PDF 업로드 & 인덱싱  
- PDF 업로드 → 텍스트 추출  
- 페이지 단위 청킹  
- OpenAI Embeddings  
- FAISS 벡터 인덱스 생성 및 저장  
- 문서 메타데이터 저장(파일명, 페이지, chunk_id 등)

### 2) 🔍 문서 기반 검색(Search)  
- 질문 또는 키워드 입력  
- FAISS 벡터 검색  
- 상위 top-k 결과 출력

### 3) 💬 문서 기반 AI 챗봇 (RAG Chatbot)
- 문서를 근거로 한 정확한 답변 생성  
- 문서 출처(파일명, 페이지) 표시  
- 타이핑 효과(스트리밍 출력) 지원  
- 챗봇 타입: `type="messages"`

### 4) 🧠 대화 히스토리 반영 (Context-aware Chat)
다음과 같은 후속 질문도 자연스럽게 처리합니다:

- “그게 적용된 지역은?”  
- “조금 전 내가 뭐라고 했지?”  
- “앞에서 말한 2번은?”

입력 히스토리 중 최근 N턴을 사용하여 문맥을 유지합니다.

### 5) 🧹 Meta 질문 자동 분류  
- “내가 어떤 질문을 했던가?”  
- “방금 무슨 말 했어?”  
- “우리 지금까지 무슨 얘기했지?”

이런 질문은 **문서 검색(RAG)을 스킵하고**,  
대화 히스토리만 기반으로 답변합니다.

---

## 🏗 폴더 구조

```

doc-qa-agent-5/
│
├─ main.py                 # FastAPI + Gradio 서버 시작
├─ ui_gradio.py            # Gradio UI (업로드/검색/챗봇/스트리밍)
│
├─ pdf_ocr.py              # PDF 처리, OCR
├─ chunker.py              # 청킹 로직(Text Splitter)
├─ metadata_store.py       # 문서 메타데이터 JSON 관리
├─ vectorstore.py          # FAISS 관리 (Load/Save/Add/Search)
│
├─ rag_chat.py             # RAG 챗봇, Retrieval, Prompt Builder
├─ config.py               # API Key, 모델명 등 환경 설정
│
├─ data/
│   ├─ faiss_index/        # 생성된 FAISS 인덱스(index.faiss, index.pkl)
│   └─ uploads/            # 업로드된 PDF
│
├─ metadata.json           # 업로드된 PDF 파일의 메타데이터
│
└─ README.md

````

---

## 🔧 설치 및 실행 방법

### 1. 의존성 설치

```bash
# 가상환경 생성
python -m venv .venv

# 가상환경 활성화
.venv\Scripts\activate

# Windows PowerShell 실행 오류 발생 시
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# 다시 가상환경 활성화
.venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt
```

### 2. 🖼 Poppler 설치 (pdf2image 사용)

1. Poppler Windows ZIP 다운로드
   [https://github.com/oschwartz10612/poppler-windows/releases/](https://github.com/oschwartz10612/poppler-windows/releases/)

2. 압축 해제 → 예: `C:\poppler-24.08.0`

3. 환경 변수 등록
   시스템 환경 변수(PowerShell):

```bash
setx PATH "%PATH%;C:\poppler-24.08.0\Library\bin"
```

4. 동작 확인

```bash
pdftoppm -h
```

---

### 3. 🔍 Tesseract 설치 (OCR)

다운로드:
[https://github.com/UB-Mannheim/tesseract/wiki](https://github.com/UB-Mannheim/tesseract/wiki)

설치 시 옵션:

* Additional language data →

  * **Korean**(선택해야함)
  * **English**(기존설치됨)
  * (필요 시 추가)

환경변수 자동 등록됨
확인:

```bash
tesseract --version
```

---


### 4. 환경 변수 설정

`.env` 파일 또는 `config.py`에 OpenAI API Key를 설정:

```env
OPENAI_API_KEY=sk-xxxx
CHAT_MODEL=gpt-4.1-mini
EMBEDDING_MODEL=text-embedding-3-small
```

### 5. Gradio UI 실행

```bash
python main.py
```

➡ 브라우저에서 자동으로 열림
URL: [http://localhost:3200](http://localhost:3200)

---

## 💬 챗봇 UX 설명

### ✔ 타이핑(스트리밍) 출력

AI 답변이 “한 글자씩” 타이핑되는 형태로 출력됩니다.

### ✔ 히스토리 기반 맥락 이해

최근 대화 N턴을 분석해 후속 질문을 자연스럽게 이해합니다.

### ✔ 메타 질문 자동 분리

“내가 어떤 질문을 했지?” 같은 질문은
문서 기반 RAG를 사용하지 않고, 대화 기록만으로 답변합니다.

---

## 🔍 기술 구성요소

| 기술                | 역할        |
| ----------------- | --------- |
| Gradio            | 웹 UI      |
| OpenAI API        | 임베딩 + LLM |
| LangChain (FAISS) | 벡터 DB     |
| Python            | 전체 코드     |
| FAISS             | 벡터 인덱스 검색 |
| Streaming Chat    | 타이핑 UI 효과 |

---

## 📦 배포 / GitHub 연결 (회사망: SSH 443 포트 사용)

회사/사내망에서 GitHub SSH 기본 포트(22)가 막혀 있는 경우가 많아  
**SSH 443 포트(https와 동일 포트)를 사용**해 연결합니다.

아래 순서대로 하면 “처음부터 끝까지” 안전하게 GitHub로 push할 수 있습니다.

---

### 0) 사전 확인

- Git 설치 확인

```bash
git --version
````

* SSH 설치 확인 (Git Bash 포함)

```bash
ssh -V
```

---

### 1) Git 사용자 이름/이메일 설정

Git 커밋에는 작성자 정보가 필요합니다.

```bash
git config --global user.name "your_name"
git config --global user.email "your_email@example.com"
```

설정 확인:

```bash
git config --list
```

---

### 2) SSH 키 생성 (ed25519 권장)

이미 SSH 키가 있다면( `~/.ssh/id_ed25519` 존재 ) 이 단계는 건너뛰어도 됩니다.

```bash
ssh-keygen -t ed25519 -C "your_email@example.com"
```

* 질문이 뜨면 기본 경로 그대로 Enter
* 비밀번호(passphrase)는 선택(입력해도 되고 비워도 됨)

생성 결과(기본):

```
~/.ssh/id_ed25519
~/.ssh/id_ed25519.pub
```

---

### 3) SSH 에이전트 등록

Git Bash에서:

```bash
eval "$(ssh-agent -s)"
ssh-add ~/.ssh/id_ed25519
```

등록 확인:

```bash
ssh-add -l
```

---

### 4) 공개키(GitHub 등록용) 확인/복사

```bash
cat ~/.ssh/id_ed25519.pub
```

출력되는 내용을 **전체 복사**합니다.
(ssh-ed25519 로 시작하는 긴 문자열)

---

### 5) GitHub에 SSH 키 등록

1. GitHub 로그인
2. 우측 상단 프로필 → **Settings**
3. 좌측 메뉴 **SSH and GPG keys**
4. **New SSH key**
5. Title: 예) `company-vdi`
6. Key: 방금 복사한 공개키 붙여넣기
7. **Add SSH key**

---

### 6) SSH 443 포트용 설정 추가

`~/.ssh/config` 파일을 열거나 새로 만듭니다.

```bash
notepad ~/.ssh/config
```

아래 내용을 추가:

```sshconfig
Host github.com
  HostName ssh.github.com
  User git
  Port 443
  IdentityFile ~/.ssh/id_ed25519
```

> 이 설정이 있으면 이후엔 그냥 `github.com`으로 push해도
> 자동으로 443 포트로 우회 연결됩니다.

---

### 7) SSH 연결 테스트 (443)

```bash
ssh -T git@github.com
```

아래처럼 나오면 성공입니다:

```
Hi <username>! You've successfully authenticated, but GitHub does not provide shell access.
```

> 실패하면 443 설정(6단계) 또는 키 등록(5단계)을 다시 확인하세요.

---

### 8) 프로젝트에서 Git 초기화 & 커밋

프로젝트 루트에서:

```bash
git init
git add .
git commit -m "doc-qa-agent-5: 문서 기반 AI 챗봇 버전 완성"
```

---

### 9) 원격 저장소(remote) 연결

GitHub에서 새 repo를 만든 뒤 주소를 연결합니다.

```bash
git remote add origin git@github.com:<username>/doc-qa-agent-5.git
```

원격 확인:

```bash
git remote -v
```

---

### 10) push

브랜치가 main이 아니라면 먼저 main으로 변경:

```bash
git branch -M main
```

푸시:

```bash
git push -u origin main
```

---

## 🚦 Troubleshooting

### 1. Poppler 미설치 상태

```
Unable to get page count. Is poppler installed and in PATH?
```

→ Poppler PATH 문제

### 2. Tesseract 인식 안됨

```
tesseract is not installed or it's not in your PATH
```

→ Tesseract 환경변수 PATH 재확인

---

## 📘 다음 단계 (doc-qa-agent-6 계획)

* LangGraph 기반 “Router → RAG or Chat” 에이전트 그래프 구성
* 대화 라우팅을 구조적으로 강화
* 워크플로우 상태 및 재시작 기능
* Multi-Agent RAG 구조
* 문서 요약/인덱싱/질문 흐름 전체의 그래프화

---

## 📝 라이선스

MIT License

---
