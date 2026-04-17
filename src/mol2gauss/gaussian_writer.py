"""
XYZ 파일 또는 RDKit Mol → Gaussian 입력 파일 (.com / .gjf) 생성.

주요 함수:
    xyz_to_gaussian_com(xyz_path, com_path, ...)
    mol_to_gaussian_com(mol, com_path, ...)
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from rdkit.Chem import Mol


# ---------------------------------------------------------------------------
# 내부 유틸리티
# ---------------------------------------------------------------------------

def _parse_xyz(xyz_path: str | Path) -> list[tuple[str, float, float, float]]:
    """XYZ 파일 → (symbol, x, y, z) 리스트."""
    lines = Path(xyz_path).read_text().splitlines()
    n_atoms = int(lines[0].strip())
    atoms = []
    for line in lines[2 : 2 + n_atoms]:
        parts = line.split()
        if len(parts) >= 4:
            atoms.append(
                (parts[0], float(parts[1]), float(parts[2]), float(parts[3]))
            )
    return atoms


def _write_com_body(
    f,
    atoms: list[tuple[str, float, float, float]],
    chk_stem: str,
    route: str,
    title: str,
    charge: int,
    multiplicity: int,
    nproc: int,
    mem: str,
) -> None:
    f.write(f"%NProcShared={nproc}\n")
    f.write(f"%Mem={mem}\n")
    f.write(f"%Chk={chk_stem}.chk\n")
    f.write(f"{route}\n")
    f.write("\n")
    f.write(f"{title}\n")
    f.write("\n")
    f.write(f"{charge} {multiplicity}\n")
    for symbol, x, y, z in atoms:
        f.write(f"{symbol:2s}  {x:14.8f}  {y:14.8f}  {z:14.8f}\n")
    f.write("\n")


# ---------------------------------------------------------------------------
# 공개 API
# ---------------------------------------------------------------------------

def xyz_to_gaussian_com(
    xyz_path: str | Path,
    com_path: str | Path,
    route: str = "#p opt freq B3LYP/6-31G(d)",
    title: str = "Optimization",
    charge: int = 0,
    multiplicity: int = 1,
    nproc: int = 4,
    mem: str = "4GB",
) -> None:
    """
    XYZ 파일 → Gaussian .com 입력 파일.

    Args:
        xyz_path:     입력 XYZ 파일 경로
        com_path:     출력 .com 파일 경로
        route:        Gaussian route section (# 로 시작)
        title:        job 제목 (comment block)
        charge:       분자 전하
        multiplicity: 스핀 다중도
        nproc:        %NProcShared
        mem:          %Mem
    """
    atoms = _parse_xyz(xyz_path)
    com_path = Path(com_path)
    with open(com_path, "w") as f:
        _write_com_body(
            f, atoms, com_path.stem, route, title, charge, multiplicity, nproc, mem
        )


def mol_to_gaussian_com(
    mol: "Mol",
    com_path: str | Path,
    route: str = "#p opt freq B3LYP/6-31G(d)",
    title: str = "Optimization",
    charge: int = 0,
    multiplicity: int = 1,
    nproc: int = 4,
    mem: str = "4GB",
) -> None:
    """
    RDKit Mol (conformer 포함) → Gaussian .com 입력 파일.

    XYZ 임시 파일 없이 메모리에서 직접 변환.
    """
    conf = mol.GetConformer()
    atoms = []
    for i in range(mol.GetNumAtoms()):
        atom = mol.GetAtomWithIdx(i)
        pos = conf.GetAtomPosition(i)
        atoms.append((atom.GetSymbol(), pos.x, pos.y, pos.z))

    com_path = Path(com_path)
    with open(com_path, "w") as f:
        _write_com_body(
            f, atoms, com_path.stem, route, title, charge, multiplicity, nproc, mem
        )
