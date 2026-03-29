#!/usr/bin/env bash
set -euo pipefail

PYROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
DEFAULT_ROOT="$(cd -- "$PYROOT/../DataSolveNY" 2>/dev/null && pwd -P || true)"
ROOT="${DATASOLVE_ROOT:-$DEFAULT_ROOT}"

if [[ -z "$ROOT" || ! -d "$ROOT/DataSolveYLib" ]]; then
  echo "DataSolveNY root not found. Set DATASOLVE_ROOT=/path/to/DataSolveNY." >&2
  exit 1
fi

mkdir -p "$PYROOT/build"

g++ -std=c++17 -O2 \
  -finput-charset=gb18030 \
  -fexec-charset=utf-8 \
  -fno-operator-names \
  -Wno-unknown-pragmas \
  -include string \
  -I"$PYROOT/compat" \
  -I"$ROOT/DataSolveYLib" \
  "$PYROOT/src/runner.cpp" \
  "$ROOT/DataSolveYLib/stdafx.cpp" \
  "$ROOT/DataSolveYLib/DataEntities.cpp" \
  "$ROOT/DataSolveYLib/GlobalDefine.cpp" \
  "$ROOT/DataSolveYLib/PublicFunc.cpp" \
  "$ROOT/DataSolveYLib/SolveData.cpp" \
  "$ROOT/DataSolveYLib/PositionHPE.cpp" \
  "$ROOT/DataSolveYLib/CRHPE.cpp" \
  "$ROOT/DataSolveYLib/hole.cpp" \
  "$ROOT/DataSolveYLib/holeCore.cpp" \
  "$ROOT/DataSolveYLib/Judge.cpp" \
  "$ROOT/DataSolveYLib/DataQualityAnalyse.cpp" \
  "$ROOT/DataSolveYLib/DataSolveLib.cpp" \
  -o "$PYROOT/build/datasolve_runner"
