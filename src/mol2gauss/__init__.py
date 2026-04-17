"""
mol2gauss
===================
RDKit ETKDGv3 + MMFF94s pre-optimization 및 Gaussian 09/16 입력 자동화 패키지.

빠른 시작::

    from mol2gauss import smiles_to_mol, mol_to_gaussian_com, run_gaussian

    mol = smiles_to_mol("CCO")                   # ETKDGv3 + MMFF94s
    mol_to_gaussian_com(mol, "ethanol.com")       # Gaussian .com 생성
    out = run_gaussian("ethanol.com")             # Gaussian 실행 → .out Path 반환

    from mol2gauss import parse_log
    result = parse_log(out)                       # 결과 파싱
    print(result.opt_steps, result.cpu_seconds)
"""

from .pre_opt import mol_to_xyz, smiles_to_mol, smiles_to_xyz
from .gaussian_writer import mol_to_gaussian_com, xyz_to_gaussian_com
from .gaussian_runner import run_gaussian, run_gaussian_batch
from .log_parser import GaussianResult, parse_final_geometry, parse_input_geometry, parse_log

__all__ = [
    # pre-opt
    "smiles_to_mol",
    "mol_to_xyz",
    "smiles_to_xyz",
    # writer
    "mol_to_gaussian_com",
    "xyz_to_gaussian_com",
    # runner
    "run_gaussian",
    "run_gaussian_batch",
    # parser
    "parse_log",
    "parse_final_geometry",
    "parse_input_geometry",
    "GaussianResult",
]
