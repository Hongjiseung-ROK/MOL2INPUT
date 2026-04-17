"""
SMILES → RDKit ETKDGv3 → MMFF94s pre-optimization

주요 함수:
    smiles_to_mol(smiles, seed)   -> rdkit.Chem.Mol  (conformer 포함)
    mol_to_xyz(mol, path, title)  -> None            (XYZ 파일 저장)
    smiles_to_xyz(smiles, path)   -> Mol             (한 번에)
"""
from __future__ import annotations

import warnings
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import AllChem


# ---------------------------------------------------------------------------
# 3D 생성 + MMFF94s 최적화
# ---------------------------------------------------------------------------

def smiles_to_mol(smiles: str, random_seed: int = 42) -> Chem.Mol:
    """
    SMILES → 수소 추가 → ETKDGv3 embed → MMFF94s 최적화 → Mol 반환.

    Args:
        smiles:       입력 SMILES 문자열
        random_seed:  ETKDGv3 난수 시드 (재현성 보장, 기본 42)

    Returns:
        3D conformer 가 포함된 RDKit Mol 객체

    Raises:
        ValueError:   SMILES 파싱 실패
        RuntimeError: ETKDGv3 embed 실패 또는 MMFF94s 설정 불가
    """
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles!r}")

    mol = Chem.AddHs(mol)

    params = AllChem.ETKDGv3()
    params.randomSeed = random_seed

    if AllChem.EmbedMolecule(mol, params) == -1:
        raise RuntimeError(
            f"ETKDGv3 failed to generate 3D coordinates for: {smiles!r}"
        )

    # MMFF94s: 비수소 결합 기술 정확도가 개선된 variant
    result = AllChem.MMFFOptimizeMolecule(mol, mmffVariant="MMFF94s")
    if result == -1:
        raise RuntimeError(
            f"MMFF94s setup failed (no force field available) for: {smiles!r}"
        )
    if result == 1:
        warnings.warn(
            f"MMFF94s did not fully converge for: {smiles!r}. "
            "Proceeding with current geometry.",
            RuntimeWarning,
            stacklevel=2,
        )

    return mol


# ---------------------------------------------------------------------------
# XYZ 파일 I/O
# ---------------------------------------------------------------------------

def mol_to_xyz(mol: Chem.Mol, xyz_path: str | Path, title: str = "molecule") -> None:
    """
    RDKit Mol (conformer 포함) → XYZ 파일 저장.

    Args:
        mol:      conformer 가 있는 Mol 객체
        xyz_path: 출력 XYZ 파일 경로
        title:    XYZ 두 번째 줄 (comment line)
    """
    conf = mol.GetConformer()
    with open(xyz_path, "w") as f:
        f.write(f"{mol.GetNumAtoms()}\n{title}\n")
        for i in range(mol.GetNumAtoms()):
            atom = mol.GetAtomWithIdx(i)
            pos = conf.GetAtomPosition(i)
            f.write(
                f"{atom.GetSymbol():2s}  {pos.x:12.6f}  {pos.y:12.6f}  {pos.z:12.6f}\n"
            )


def smiles_to_xyz(
    smiles: str,
    xyz_path: str | Path,
    mol_name: str = "molecule",
    random_seed: int = 42,
) -> Chem.Mol:
    """
    SMILES → ETKDGv3 + MMFF94s → XYZ 파일 저장.

    Returns:
        최적화된 Mol 객체 (downstream 활용 가능)
    """
    mol = smiles_to_mol(smiles, random_seed=random_seed)
    mol_to_xyz(mol, xyz_path, title=mol_name)
    return mol
