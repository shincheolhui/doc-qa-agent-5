# 문서 메타데이터 JSON 관리
import json
from typing import Dict
from json import JSONDecodeError
from config import METADATA_PATH

def load_metadata() -> Dict:
    # 파일이 없거나, 사이즈가 0이면 그냥 빈 딕셔너리 반환
    if not METADATA_PATH.exists() or METADATA_PATH.stat().st_size == 0:
        return {}

    try:
        with open(METADATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (JSONDecodeError, ValueError) as e:
        # 파일은 있는데 내용이 깨져 있으면 로그 찍고 초기화
        print(f"[META] metadata.json 파싱 실패, 초기화합니다: {e}")
        return {}

def save_metadata(meta: Dict):
    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)