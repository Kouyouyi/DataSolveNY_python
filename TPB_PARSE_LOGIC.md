# TPB Parse Logic

## Scope

This document describes the Python reproduction of the `tpB/ptB` parsing path that already exists in the original C++ project.

Current scope is:

- Read the 4 KB `F_HEAD` file header.
- Read each `BLOCK` meter block from the `tpB/ptB` file.
- Reproduce the original two-stage `RLE64_Decompress_Loop2Loop` decompression.
- Recover per-step `B_MARK`, `B_WOUND`, optional `B_WOUND2` (`PT` data), and per-row `B_POINT`.
- Output every logical step carrying embedded wound bits, using the project’s logical `IndexL2/Step2` meaning as unique `indexL`.
- Optionally export a brief CSV view for direct indexing/filtering.

This is the file-embedded wound-mark parsing path. It is not yet the full offline wound-judging path implemented by `Judge.cpp`, `hole.cpp`, `holeCore.cpp`, and `CRHPE.cpp`.

## Source Mapping

The Python parser follows these original locations:

- File/block structures:
  - `/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY/DataSolveYLib/DataEntities.h`
  - `/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY/DataSolveYLib/DataEntitiesForNode.h`
- `tpB` decompression:
  - `/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY/DataSolveYLib/SolveData.cpp`
  - Function `RLE64_Decompress_Loop2Loop`
- Export parsing path:
  - `/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY/DataSolveYLib/SolveData.cpp`
  - Functions `SolveTPB_Export`, `GetBlockBSteps`, `GetBlockBStepsPT`, `GetBBlocks`
- `W_Code` value dictionaries:
  - `/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY/DataSolveYLib/DataSolveLib.cpp`
- Step-level wound classification used by quality statistics:
  - `/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY/DataSolveYLib/DataQualityAnalyse.cpp`

## Logical `indexL`

The original project distinguishes two step notions:

- Raw block header step: `BLOCK.indexL`
- Logical non-negative global step: `BlockData_B.IndexL2`, later used as `Step2`

For wound output, the project ultimately uses the logical non-negative step (`Step2`) as the stable wound index. The Python parser does the same:

- `logical_begin_step` starts at `0`
- Each parsed block contributes `head.row` logical steps
- Each step index is `logical_begin_step + q`

This is the `indexL` written by the parser output.

## Decompression

The original `tpB` decompression has two layers:

1. Byte-level RLE expansion

- Read compressed bytes one by one.
- If byte is non-zero, copy it directly.
- If byte is zero, read the next byte `N` and expand `N` zero bytes.
- During this stage, accumulate the same checksum as the C++ code.

2. `uint64`-level repeat expansion

- Interpret the expanded byte buffer as little-endian `uint64` words.
- If the highest bit is `0`, the word is a literal data point and becomes the new current value.
- If the highest bit is `1`, the remaining low 63 bits are a repeat count for the previous literal value.
- Fill the destination grid row-major, but only across the valid step count `L = head.row`; each new band jumps by `width = 1000`.

The Python implementation intentionally keeps this behavior identical to the C++ routine.

## Grid Layout

For normal `tpB`:

- `height = 68`
- Rows `0..65`: `B_POINT`
- Row `66`: `B_MARK`
- Row `67`: `B_WOUND`

For `PT` data:

- `height = 69`
- Rows `0..65`: `B_POINT`
- Row `66`: `B_MARK`
- Row `67`: `B_WOUND`
- Row `68`: `B_WOUND2`

`PT` is detected the same way as the original code: by checking the `DeviceNum` in `F_HEAD`.

## Embedded Wound Fields

`B_WOUND` contains:

- `W_Mark`
  - Low 8 bits are wound flags
  - Bits 8-11 store manual/replay degree
- `W_Code`
  - 4 BCD nibbles:
    - length/along place
    - cross-section place
    - wound state
    - state refinement
- `Other`
  - Low 8 bits store processing/deal status

The parser decodes all of them to numeric values and Chinese labels.

## Wound Flag Meaning

Per the original `_B_WOUND_DEF`:

- `W_MAN`: manual wound mark
- `W_D_SER`: multi-channel serious wound
- `W_D_SLI`: multi-channel slight wound
- `W_SIG`: automatic single-channel wound
- `W_HOL`: screw-hole related wound
- `W_ADD`: replay-added wound

## Output Rule

A logical step is emitted into the result list when at least one of these is true:

- `line_wound.W_Mark != 0`
- `line_wound2.W_Mark != 0` for `PT`
- Any row-level `B_POINT.Wound != 0`

Each output item includes:

- `indexL`
- block index
- step index inside the block
- raw step from `BLOCK.indexL`
- line-level wound fields
- optional `line_wound2`
- `wound_export`
  - `place_code` / `place_label`
  - `type_code` / `type_label`
  - `degree_code` / `degree_label`
  - source fields showing whether the value comes from an exact rule or a conservative inference
- all row-level wound hits
- curve/bridge/tunnel/fork environment flags from `B_MARK`

## CSV Export

When `--brief-csv` is provided, the parser writes one row per emitted wound step.

The CSV now includes the three columns used by the original Windows Excel export:

- `伤损位置`
- `伤损类型`
- `伤损程度`

And it also keeps the numeric/source fields needed for traceability:

- `place_code`
- `type_code`
- `degree_code`
- `place_source`
- `type_source`
- `degree_source`
- `embedded_type_code`
- `embedded_other`

For the current `PT` embedded-wound path:

- `伤损类型` is taken directly from `Wound2.W_Code`, using the same type enum labels as `mainwindow.cpp`.
- `伤损程度` is exported from `Wound2.Other` low byte when that byte matches a `Wound4Nodejs.Degree` value.
- `伤损位置` is:
  - exact for some wound types whose final place is stable in the original code, such as hole-related waist defects and bottom transverse defects;
  - conservative/coarse for some type-name-driven cases such as `核伤`;
  - `未知` when the full `Judge.cpp` logic is required to decide the final place.

## Limitation

The original project’s final wound list (`Wound4Nodejs`) is produced by much more logic:

- connected-region extraction
- A/B-wave association
- hole/joint/seam special rules
- filtering and merging
- manual-mark correction

That part lives mainly in:

- `/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY/DataSolveYLib/Judge.cpp`
- `/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY/DataSolveYLib/hole.cpp`
- `/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY/DataSolveYLib/holeCore.cpp`
- `/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/DataSolveNY/DataSolveYLib/CRHPE.cpp`

So this parser is a faithful reproduction of the `tpB` parsing/decompression layer and the file-embedded wound-mark decoding layer, but not yet the full offline judging engine.
