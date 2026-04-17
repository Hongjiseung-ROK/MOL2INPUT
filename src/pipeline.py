"""
SMILES → RDKit ETKDGv3+MMFF94s → Gaussian .com 생성 파이프라인.

사용법:
    python src/pipeline.py "CCO" --name ethanol
    python src/pipeline.py "CCO" --name ethanol --run      # .com 생성 후 Gaussian 실행까지
    python src/pipeline.py "c1ccccc1" --name benzene --nproc 8 --mem 8GB
"""
from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

from mol2gauss.pre_opt import smiles_to_xyz
from mol2gauss.gaussian_writer import xyz_to_gaussian_com
from mol2gauss.gaussian_runner import run_gaussian
from mol2gauss.log_parser import parse_log


def run_pipeline(
    smiles: str,
    name: str,
    output_dir: str = ".",
    charge: int = 0,
    multiplicity: int = 1,
    route: str = "#p opt freq B3LYP/6-31G(d)",
    nproc: int = 4,
    mem: str = "4GB",
    random_seed: int = 42,
    run_gaussian_flag: bool = False,
) -> Path:
    """
    SMILES 한 개를 받아 Gaussian .com 파일을 생성한다.

    Args:
        smiles:            입력 SMILES
        name:              분자 이름 (파일명 stem)
        output_dir:        출력 디렉터리
        charge:            분자 전하
        multiplicity:      스핀 다중도
        route:             Gaussian route section
        nproc:             %NProcShared
        mem:               %Mem
        random_seed:       ETKDGv3 시드 (재현성)
        run_gaussian_flag: True 이면 .com 생성 후 Gaussian 도 실행

    Returns:
        생성된 .com 파일 Path
    """
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        xyz_path = os.path.join(tmpdir, f"{name}.xyz")

        print(f"[1] ETKDGv3 + MMFF94s  SMILES={smiles}", flush=True)
        smiles_to_xyz(smiles, xyz_path, mol_name=name, random_seed=random_seed)

        com_path = out_dir / f"{name}.com"
        print(f"[2] Gaussian .com → {com_path}", flush=True)
        xyz_to_gaussian_com(
            xyz_path, str(com_path),
            route=route, title=f"{name} | {smiles}",
            charge=charge, multiplicity=multiplicity,
            nproc=nproc, mem=mem,
        )

    if run_gaussian_flag:
        print(f"[3] Gaussian 실행 ...", flush=True)
        out_path = run_gaussian(str(com_path))
        res = parse_log(str(out_path))
        status = "정상 종료" if res.normal_termination else "비정상 종료"
        print(f"    steps={res.opt_steps}  cpu={res.cpu_seconds:.1f}s  {status}")

    print(f"\n완료: {com_path}")
    return com_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SMILES → ETKDGv3+MMFF94s → Gaussian .com"
    )
    parser.add_argument("smiles", help="입력 SMILES")
    parser.add_argument("--name", default="molecule", help="분자 이름 (파일명 stem)")
    parser.add_argument("--output-dir", default=".", help="출력 디렉터리")
    parser.add_argument("--charge", type=int, default=0)
    parser.add_argument("--mult", type=int, default=1)
    parser.add_argument("--route", default="#p opt freq B3LYP/6-31G(d)")
    parser.add_argument("--nproc", type=int, default=4)
    parser.add_argument("--mem", default="4GB")
    parser.add_argument("--seed", type=int, default=42, help="ETKDGv3 random seed")
    parser.add_argument(
        "--run", dest="run_gaussian", action="store_true",
        help="Gaussian 도 연이어 실행"
    )
    args = parser.parse_args()

    run_pipeline(
        smiles=args.smiles,
        name=args.name,
        output_dir=args.output_dir,
        charge=args.charge,
        multiplicity=args.mult,
        route=args.route,
        nproc=args.nproc,
        mem=args.mem,
        random_seed=args.seed,
        run_gaussian_flag=args.run_gaussian,
    )


if __name__ == "__main__":
    main()
