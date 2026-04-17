"""
Gaussian 09/16 subprocess 실행 모듈.

주요 함수:
    run_gaussian(com_path)          — 단일 .com/.gjf 실행 → .out 경로 반환
    run_gaussian_batch(input_dir)   — 디렉터리 내 모든 입력 파일 배치 실행

Gaussian 실행 파일 경로는 config.GAUSSIAN_EXE 에서 읽어오며,
GAUSSIAN_EXE 환경변수 또는 .env 파일로 오버라이드 가능.

Windows G09W 동작 특성:
  - stdout 이 아닌 <name>.out 파일에 결과를 직접 기록
  - GAUSS_EXEDIR 환경변수가 없으면 l1.exe 를 찾지 못해 즉시 종료
  - cwd 를 입력 파일 디렉터리로 설정해야 .chk 경로 버그가 없음
"""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

from .config import GAUSSIAN_EXE, GAUSSIAN_SCRDIR


# ---------------------------------------------------------------------------
# 내부 유틸리티
# ---------------------------------------------------------------------------

def _build_env(exe: str) -> dict[str, str]:
    """GAUSS_EXEDIR / GAUSS_SCRDIR 이 설정된 환경 딕셔너리 반환."""
    env = os.environ.copy()
    env["GAUSS_EXEDIR"] = str(Path(exe).parent)
    env["GAUSS_SCRDIR"] = GAUSSIAN_SCRDIR
    os.makedirs(GAUSSIAN_SCRDIR, exist_ok=True)
    return env


def _normal_termination(out_path: Path) -> bool:
    """출력 파일 마지막 15줄에서 'Normal termination' 확인."""
    if not out_path.exists():
        return False
    with open(out_path, encoding="utf-8", errors="ignore") as f:
        tail = "".join(f.readlines()[-15:])
    return "Normal termination" in tail


# ---------------------------------------------------------------------------
# 단일 파일 실행
# ---------------------------------------------------------------------------

def run_gaussian(
    com_path: str | Path,
    gaussian_exe: str | None = None,
    timeout: int | None = None,
) -> Path:
    """
    .com / .gjf 파일을 Gaussian 으로 실행하고 .out 경로를 반환한다.

    Args:
        com_path:     입력 파일 경로
        gaussian_exe: 실행 파일 경로 (None → config.GAUSSIAN_EXE 사용)
        timeout:      최대 대기 시간(초). None 이면 무제한.

    Returns:
        .out 파일 Path

    Raises:
        FileNotFoundError: 실행 파일 또는 입력 파일이 없음
        RuntimeError:      .out 파일이 생성되지 않음
    """
    exe = gaussian_exe or GAUSSIAN_EXE
    com_path = Path(com_path).resolve()

    if not Path(exe).exists():
        raise FileNotFoundError(f"Gaussian executable not found: {exe}")
    if not com_path.exists():
        raise FileNotFoundError(f"Input file not found: {com_path}")

    env = _build_env(exe)
    t0 = time.time()

    subprocess.run(
        [exe, com_path.name],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
        cwd=str(com_path.parent),
        timeout=timeout,
    )

    elapsed = time.time() - t0
    out_path = com_path.with_suffix(".out")

    if not out_path.exists():
        raise RuntimeError(f"Gaussian produced no output file: {out_path}")

    status = "OK" if _normal_termination(out_path) else "WARNING: no Normal termination"
    print(f"[{elapsed:.1f}s] {com_path.name} → {out_path.name}  [{status}]")
    return out_path


# ---------------------------------------------------------------------------
# 배치 실행
# ---------------------------------------------------------------------------

def run_gaussian_batch(
    input_dir: str | Path,
    pattern: str = "*.com",
    gaussian_exe: str | None = None,
    skip_completed: bool = True,
    timeout: int | None = None,
) -> dict[str, bool]:
    """
    디렉터리 내의 모든 Gaussian 입력 파일을 순차 실행한다.

    Args:
        input_dir:       입력 파일 디렉터리
        pattern:         glob 패턴 (기본 "*.com"; gjf 는 "*.gjf")
        gaussian_exe:    실행 파일 경로 (None → config 사용)
        skip_completed:  Normal termination 된 기존 .out 가 있으면 건너뜀
        timeout:         파일 1개당 최대 대기 시간(초)

    Returns:
        {파일명: 성공여부} 딕셔너리
    """
    exe = gaussian_exe or GAUSSIAN_EXE
    if not Path(exe).exists():
        raise FileNotFoundError(f"Gaussian executable not found: {exe}")

    input_dir = Path(input_dir)
    com_files = sorted(input_dir.glob(pattern))
    if not com_files:
        print(f"No files matching '{pattern}' found in {input_dir}")
        return {}

    print(f"Found {len(com_files)} input file(s) in {input_dir}")
    results: dict[str, bool] = {}

    for com_path in com_files:
        out_path = com_path.with_suffix(".out")

        if skip_completed and _normal_termination(out_path):
            print(f"[skip] {com_path.name} — already completed")
            results[com_path.name] = True
            continue

        try:
            run_gaussian(com_path, gaussian_exe=exe, timeout=timeout)
            results[com_path.name] = _normal_termination(out_path)
        except Exception as exc:
            print(f"[error] {com_path.name}: {exc}")
            results[com_path.name] = False

    success = sum(v for v in results.values())
    print(f"\nBatch done — {success}/{len(results)} succeeded.")
    return results
