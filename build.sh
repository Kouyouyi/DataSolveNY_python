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
PATCHED_DIR="$PYROOT/build/_patched_sources"
mkdir -p "$PATCHED_DIR"

patch_source() {
  local source_path="$1"
  local target_path="$PATCHED_DIR/$(basename "$source_path")"
  cp "$source_path" "$target_path"

  perl -0pi -e 's/^[ \t]*#pragma\s+region[^\n]*\n//mg; s/^[ \t]*#pragma\s+endregion[^\n]*\n//mg;' "$target_path"

  if [[ "$(basename "$source_path")" == "CRHPE.cpp" ]]; then
    perl -0pi -e 's/int dRow = cr\.Row2 - cr\.Row1;\R([ \t]*)double ra1 = 0, ra2 = 0;/int dRow;\n$1double ra1, ra2;\n$1dRow = cr.Row2 - cr.Row1;\n$1ra1 = 0;\n$1ra2 = 0;/g' "$target_path"
  fi

  if [[ "$(basename "$source_path")" == "DataSolveLib.cpp" ]]; then
    perl -0pi -e 's/auto& itr = g_mapWoundTypeCount\.begin\(\);/auto itr = g_mapWoundTypeCount.begin();/g' "$target_path"
  fi

  printf '%s' "$target_path"
}

CRHPE_SRC="$(patch_source "$ROOT/DataSolveYLib/CRHPE.cpp")"
HOLE_SRC="$(patch_source "$ROOT/DataSolveYLib/hole.cpp")"
DQA_SRC="$(patch_source "$ROOT/DataSolveYLib/DataQualityAnalyse.cpp")"
DSLIB_SRC="$(patch_source "$ROOT/DataSolveYLib/DataSolveLib.cpp")"

g++ -std=c++17 -O2 \
  -finput-charset=utf-8 \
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
  "$CRHPE_SRC" \
  "$HOLE_SRC" \
  "$ROOT/DataSolveYLib/holeCore.cpp" \
  "$ROOT/DataSolveYLib/Judge.cpp" \
  "$DQA_SRC" \
  "$DSLIB_SRC" \
  -o "$PYROOT/build/datasolve_runner"
