# PDF 텍스트 추출 + OCR
from typing import List, Dict, Tuple
from pathlib import Path

import pypdf
import re
import time
from datetime import datetime

from pdf2image import convert_from_path
import pytesseract
from PIL import Image # noqa: F401  # (pdf2image/pytesseract 내부에서 사용)
from config import POPPLER_PATH, TESSERACT_PATH

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# ------------------------------
# 로그 출력 도우미
# ------------------------------
def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(msg: str):
    print(f"[{now()}] {msg}")


# ------------------------------
# OCR 적용 판단 함수
# ------------------------------
def should_use_ocr(text: str) -> bool:
    """
    OCR 적용 여부를 다중 조건으로 판단하는 함수.

    기준:
    1. 텍스트가 거의 없거나 공백뿐일 때
    2. 글자 수가 너무 적을 때 (<30)
    3. 유효한 문자 비율(한글/영문/숫자)이 너무 낮을 때(< 0.3)
    4. 깨진 문자(대체 문자 U+FFFD, Private Use Area 등)가 일정 개수 이상일 때
    """

    if not text or text.isspace():
        return True

    length = len(text)

    # 1. 너무 짧은 텍스트는 신뢰하기 어렵다고 보고 OCR 후보로
    if length < 30:
        return True

    # 2. 깨진 문자(�, U+FFFD) 개수
    repl_chars = text.count("\uFFFD") # '�' 문자의 유니코드

    # 3. 유니코드 Private Use Area(폰트 매핑 깨짐에 자주 사용됨)
    pua_chars = len(re.findall(r"[\uE000-\uF8FF]", text))

    # 4. 유효한 문자 비율(한글/영문/숫자)
    vaild_chars = len(re.findall(r"[가-힣a-zA-Z0-9]", text))
    vaild_ratio = vaild_chars / max(length, 1)

    # 조건 조합 (필요에 따라 튜닝 가능)
    if repl_chars >= 3:
        return True
    if pua_chars >= 3:
        return True
    if vaild_ratio < 0.3:
        return True

    return False


# ------------------------------
# PDF 텍스트 + OCR 추출
# ------------------------------
def extract_text_by_page(pdf_path: Path) -> List[Dict]:
    """
    다중 조건 OCR 적용 버전
    1. pypdf로 페이지별 텍스트를 먼저 추출
    2. 각 페이지 텍스트에 대해 should_use_ocr()로 품질 검사
    3. 품질이 나쁘다고 판단되면:
        - 해당 페이지 이미지를 이용해 pytesseract OCR 수행
        - OCR 결과가 있으면 그걸 사용, 없으면 pypdf 결과라도 사용
    4. return [{ "page": 1, "text": "..."}, ...]
    """
    log(f"=== PDF 처리 시작 → {pdf_path} ===")
    total_start = time.time()

    # ----------------------------------------------------
    # Step 1. 기본 텍스트 추출 (pypdf)
    # ----------------------------------------------------
    log("Step 1 시작: pypdf 텍스트 추출 중...")
    start_text = time.time()

    reader = pypdf.PdfReader(str(pdf_path))
    num_pages = len(reader.pages)

    base_texts: List[Tuple[int, str]] = []
    for idx, page in enumerate(reader.pages):
        page_num = idx + 1
        text = page.extract_text() or ""
        base_texts.append((page_num, text.strip()))

    log(f"Step 1 완료: pypdf 기반 텍스트 {num_pages}페이지 추출 "
        f"(경과 {time.time() - start_text:.2f}초)")

    # ----------------------------------------------------
    # Step 2. 이미지 변환 (OCR 준비)
    # ----------------------------------------------------
    log("Step 2 시작: pdf2image 이미지 변환 중...")
    start_img = time.time()

    images = None
    try:
        images = convert_from_path(
            str(pdf_path),
            poppler_path=POPPLER_PATH
        )
        log(f"Step 2 완료: 이미지 {len(images)}페이지 변환 성공 "
            f"(경과 {time.time() - start_img:.2f}초)")
    except Exception as e:
        log(f"[OCR] convert_from_path 실패 → OCR 전체 생략: {e}")
        images = None

    # ----------------------------------------------------
    # Step 3. 페이지별 OCR 판단 + 적용
    # ----------------------------------------------------
    log("Step 3 시작: 페이지별 OCR 적용 판단 중...")
    start_ocr_total = time.time()

    results: List[Dict] = []

    for idx, (page_num, base_text) in enumerate(base_texts):
        page_start = time.time()
        log(f"[Page {page_num}] 처리 시작")

        final_text = base_text

        need_ocr = should_use_ocr(base_text)

        if not need_ocr:
            log(f"[Page {page_num}] OCR 불필요 → pypdf 텍스트 사용")
            results.append({"page": page_num, "text": final_text})
            continue

        log(f"[Page {page_num}] OCR 필요 조건 충족 → OCR 실행")

        # OCR 수행
        ocr_text = ""
        if images is not None and idx < len(images):
            try:
                ocr_start = time.time()
                ocr_text = pytesseract.image_to_string(
                    images[idx],
                    lang="eng+kor"
                ).strip()
                log(f"[Page {page_num}] OCR 완료 "
                    f"(경과 {time.time() - ocr_start:.2f}초)")
            except Exception as e:
                log(f"[Page {page_num}] OCR 오류: {e}")

        # OCR 결과가 탁월하면 교체
        if ocr_text and len(ocr_text) > len(base_text):
            log(f"[Page {page_num}] OCR 텍스트가 더 품질 높음 → 교체")
            final_text = ocr_text
        else:
            log(f"[Page {page_num}] OCR 결과가 부족 → pypdf 버전 유지")

        if final_text:
            results.append({"page": page_num, "text": final_text})
        else:
            log(f"[Page {page_num}] 텍스트 없음 → 페이지 스킵")

        log(f"[Page {page_num}] 처리 종료 "
            f"(총 경과 {time.time() - page_start:.2f}초)")

    log(f"Step 3 완료: 페이지별 OCR 검사/처리 완료 "
        f"(총 경과 {time.time() - start_ocr_total:.2f}초)")

    # ----------------------------------------------------
    # 전체 완료
    # ----------------------------------------------------
    log(f"=== PDF 처리 완료 (전체 경과 {time.time() - total_start:.2f}초) ===")

    return results