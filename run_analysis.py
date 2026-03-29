#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path


PYROOT = Path(__file__).resolve().parent
DEFAULT_RUNTIME = PYROOT / "runtime"
DEFAULT_OUTPUT = DEFAULT_RUNTIME / "wounds.json"
DEFAULT_RUNNER = PYROOT / "build" / "datasolve_runner"
DEFAULT_BUILD_SCRIPT = PYROOT / "build.sh"
DEFAULT_DATASOLVE_ROOT = (PYROOT.parent / "DataSolveNY").resolve()
DEFAULT_SAMPLE_TPB = Path("/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/210511Q0823DLN_0000_PT66666.tpB")


def resolve_default_tpb() -> Path | None:
    if DEFAULT_SAMPLE_TPB.exists():
        return DEFAULT_SAMPLE_TPB
    return None


def ensure_runner(runner: Path, build_script: Path, datasolve_root: Path | None) -> None:
    if runner.exists():
        return
    env = os.environ.copy()
    if datasolve_root is not None:
        env["DATASOLVE_ROOT"] = str(datasolve_root)
    subprocess.run(["bash", str(build_script)], check=True, env=env)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the C++ DataSolveNY wound analysis bridge.")
    parser.add_argument(
        "tpb",
        nargs="?",
        type=Path,
        default=resolve_default_tpb(),
        help="tpB/ptB file path; defaults to the local PT66666 sample when present",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"output json path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--workdir",
        type=Path,
        default=DEFAULT_RUNTIME,
        help=f"runtime work directory passed to datasolve_runner (default: {DEFAULT_RUNTIME})",
    )
    parser.add_argument(
        "--runner",
        type=Path,
        default=DEFAULT_RUNNER,
        help=f"compiled datasolve_runner path (default: {DEFAULT_RUNNER})",
    )
    parser.add_argument(
        "--build-script",
        type=Path,
        default=DEFAULT_BUILD_SCRIPT,
        help=f"build script used when runner is missing (default: {DEFAULT_BUILD_SCRIPT})",
    )
    parser.add_argument(
        "--datasolve-root",
        type=Path,
        default=DEFAULT_DATASOLVE_ROOT if DEFAULT_DATASOLVE_ROOT.exists() else None,
        help="path to the original DataSolveNY project root; passed to build.sh via DATASOLVE_ROOT",
    )
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="fail instead of auto-building when the runner binary is missing",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.tpb is None:
        parser.error("tpb is required when the default sample file is not available")

    if not args.skip_build:
        ensure_runner(args.runner, args.build_script, args.datasolve_root)
    elif not args.runner.exists():
        parser.error(f"runner not found: {args.runner}")

    args.workdir.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(args.runner), str(args.workdir), str(args.tpb), str(args.output)], check=True)
    data = json.loads(args.output.read_text(encoding="utf-8"))
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
