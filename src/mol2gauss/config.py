"""
Gaussian 실행 경로 설정.

우선순위:
  1. .env 파일  (python-dotenv 로 로드, 있을 때만)
  2. 환경변수
  3. 하드코딩 기본값

지원 변수:
  GAUSSIAN_EXE    — Gaussian 실행 파일 전체 경로
                    예) /usr/local/g16/g16   또는   C:\\G09W\\g09.exe
  GAUSSIAN_SCRDIR — scratch 디렉터리 (기본: GAUSSIAN_EXE 가 있는 폴더 내 Scratch/)
"""
from __future__ import annotations

import os
from pathlib import Path

# python-dotenv 가 설치된 경우 .env 자동 로드 (없어도 동작)
try:
    from dotenv import load_dotenv

    _env_file = Path(__file__).parent.parent.parent / ".env"
    if _env_file.exists():
        load_dotenv(_env_file, override=False)  # 이미 설정된 환경변수는 덮어쓰지 않음
except ImportError:
    pass


def _default_scrdir(exe: str) -> str:
    return str(Path(exe).parent / "Scratch")


GAUSSIAN_EXE: str = os.environ.get(
    "GAUSSIAN_EXE",
    r"C:\G09W\g09.exe",  # Windows 기본값; 실제 경로는 .env 또는 환경변수로 지정
)

GAUSSIAN_SCRDIR: str = os.environ.get(
    "GAUSSIAN_SCRDIR",
    _default_scrdir(GAUSSIAN_EXE),
)
