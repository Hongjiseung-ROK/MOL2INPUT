"""
Gaussian .out / .log 파일 파서.

파싱 대상:
  - 정상 종료 여부 (Normal termination)
  - 최적화 스텝 수 (Step number ... out of ...)
  - CPU 시간 (Job cpu time:)
  - 최종 최적화 좌표 (마지막 Standard orientation:)
  - 제출 초기 좌표 (첫 번째 Input orientation:)

주의사항:
  - Gaussian 09 on Windows 는 stdout 이 아닌 .out 파일에 출력
  - opt freq 계산 시 freq 이후 추가 Berny 루프가 붙으므로
    opt_steps 는 last 값이 아닌 max 값을 사용한다
  - 최종 좌표는 Standard orientation 의 마지막 블록 사용
  - MMFF 초기 좌표는 Input orientation 의 첫 번째 블록 사용
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

# 원자번호 → 원소기호 (주요 원소 포함)
_ATOMIC_NUMBER: dict[int, str] = {
    1: "H",  2: "He",
    3: "Li", 4: "Be", 5: "B",  6: "C",  7: "N",  8: "O",  9: "F",  10: "Ne",
    11: "Na", 12: "Mg", 13: "Al", 14: "Si", 15: "P",  16: "S",  17: "Cl", 18: "Ar",
    19: "K",  20: "Ca",
    26: "Fe", 27: "Co", 28: "Ni", 29: "Cu", 30: "Zn",
    35: "Br", 36: "Kr",
    53: "I",
}


@dataclass
class GaussianResult:
    log_path: str
    normal_termination: bool
    opt_steps: int          # 실제 최적화 스텝 수 (max 값)
    cpu_seconds: float      # Job cpu time 합산


# ---------------------------------------------------------------------------
# 공개 API
# ---------------------------------------------------------------------------

def parse_log(log_path: str | Path) -> GaussianResult:
    """
    Gaussian .out/.log 에서 결과 요약을 파싱한다.

    Returns:
        GaussianResult 데이터클래스
    """
    text = _read(log_path)
    normal = "Normal termination of Gaussian" in text

    step_matches = re.findall(r"Step number\s+(\d+)\s+out of", text)
    # opt freq 시 freq 이후 추가 Berny 루프 때문에 max 사용
    opt_steps = max(int(m) for m in step_matches) if step_matches else 0

    cpu_secs = _parse_cpu_time(text)
    return GaussianResult(
        log_path=str(log_path),
        normal_termination=normal,
        opt_steps=opt_steps,
        cpu_seconds=cpu_secs,
    )


def parse_final_geometry(
    log_path: str | Path,
) -> list[tuple[str, float, float, float]]:
    """
    마지막 'Standard orientation:' 블록에서 최종 최적화 좌표를 파싱한다.

    Returns:
        [(원소기호, x, y, z), ...] (단위: Angstrom)
    """
    text = _read(log_path)
    idx = text.rfind("Standard orientation:")
    if idx == -1:
        return []
    return _parse_orientation_block(text[idx:])


def parse_input_geometry(
    log_path: str | Path,
) -> list[tuple[str, float, float, float]]:
    """
    첫 번째 'Input orientation:' 블록에서 제출 초기 좌표(MMFF 구조)를 파싱한다.

    ETKDGv3 는 stochastic 하므로 재실행하면 다른 conformer 가 생성될 수 있다.
    Gaussian .out 의 Input orientation 을 MMFF 좌표로 직접 사용하는 것이 정확하다.
    """
    text = _read(log_path)
    idx = text.find("Input orientation:")
    if idx == -1:
        return []
    return _parse_orientation_block(text[idx:])


# ---------------------------------------------------------------------------
# 내부 유틸리티
# ---------------------------------------------------------------------------

_ROW_PATTERN = re.compile(
    r"^\s+\d+\s+(\d+)\s+\d+\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)"
)


def _parse_orientation_block(
    text_from_header: str,
) -> list[tuple[str, float, float, float]]:
    """Standard/Input orientation 블록 텍스트 → (symbol, x, y, z) 리스트."""
    lines = text_from_header.splitlines()
    sep_count = 0
    in_data = False
    atoms = []
    for line in lines:
        if line.strip().startswith("-") and "---" in line:
            sep_count += 1
            if sep_count == 3:
                break
            if sep_count == 2:
                in_data = True
            continue
        if in_data:
            m = _ROW_PATTERN.match(line)
            if m:
                atomic_num = int(m.group(1))
                symbol = _ATOMIC_NUMBER.get(atomic_num, f"X{atomic_num}")
                atoms.append(
                    (symbol, float(m.group(2)), float(m.group(3)), float(m.group(4)))
                )
    return atoms


def _read(log_path: str | Path) -> str:
    """파일 읽기. .log 가 비어 있으면 동명 .out 을 시도 (G09W 동작)."""
    path = Path(log_path)
    if path.suffix == ".log" and path.exists() and path.stat().st_size == 0:
        alt = path.with_suffix(".out")
        if alt.exists():
            path = alt
    return path.read_text(encoding="utf-8", errors="replace")


def _parse_cpu_time(text: str) -> float:
    """'Job cpu time:' 패턴에서 총 초(seconds) 반환."""
    pattern = (
        r"Job cpu time:\s+"
        r"(\d+)\s+days\s+(\d+)\s+hours\s+(\d+)\s+minutes\s+([\d.]+)\s+seconds"
    )
    m = re.search(pattern, text)
    if not m:
        return 0.0
    d, h, mn, s = m.groups()
    return int(d) * 86400 + int(h) * 3600 + int(mn) * 60 + float(s)
