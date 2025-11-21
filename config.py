# 경로, 환경설정
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY가 .env 에 설정되어 있어야 합니다.")

CHAT_MODEL = "gpt-4o-mini"
EMBEDDING_MODEL = "text-embedding-3-small"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
INDEX_DIR = DATA_DIR / "faiss_index"
METADATA_PATH = DATA_DIR / "metadata.json"
POPPLER_PATH = r"C:\Program Files\poppler-24.08.0\Library\bin"  # 예시 경로, 본인 PC에 맞게 수정
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# 디렉터리 생성
for d in [DATA_DIR, UPLOAD_DIR, INDEX_DIR]:
    d.mkdir(parents=True, exist_ok=True)