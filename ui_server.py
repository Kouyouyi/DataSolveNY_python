#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import io
import json
import mimetypes
import subprocess
import tempfile
import time
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from parse_tpb_wounds import (
    COLUMN,
    MARK_CURVE,
    MARK_FORK,
    MARK_QIAO,
    MARK_TUNNEL,
    ROW,
    VALID_ROW,
    W_D_SER,
    W_MAN,
    decode_b_mark,
    decode_b_point,
    decode_b_wound,
    get_block_context,
    load_tpb_layout,
    parse_tpb,
    wd_to_float,
)


PROJECT_ROOT = Path(__file__).resolve().parent
WEB_ROOT = PROJECT_ROOT / "webui"
RUNTIME_ROOT = PROJECT_ROOT / "runtime"
BUILD_SCRIPT = PROJECT_ROOT / "build.sh"
RUNNER_PATH = PROJECT_ROOT / "build" / "datasolve_runner"
DEFAULT_SAMPLE_TPB = Path("/WORK/PUBLIC/zhangcs_work/cs/kyy/rail/210511Q0823DLN_0000_PT66666.tpB").resolve()

MARK_SEW = 1 << 4
MARK_CK_KM = 1 << 9
MARK_SEW2 = 1 << 16
BIT0 = 1 << 0
BIT1 = 1 << 1

CPP_WOUND_TYPE_ORDER = [
    0,
    1,
    2,
    4,
    5,
    6,
    7,
    17,
    18,
    19,
    20,
    32,
    33,
    41,
    42,
    43,
    44,
    45,
    46,
    64,
    128,
    256,
    300,
    310,
    320,
    330,
    400,
    410,
    420,
    1000,
]

CPP_WOUND_TYPE_LABELS = {
    0: "非缺陷回波",
    1: "核伤",
    2: "鱼鳞伤",
    4: "水平裂纹",
    5: "接头伤损",
    6: "铝热焊伤损",
    7: "厂焊伤损",
    17: "螺孔一象限裂纹",
    18: "螺孔二象限裂纹",
    19: "螺孔三象限裂纹",
    20: "螺孔四象限裂纹",
    32: "螺孔右侧水平裂纹",
    33: "螺孔左侧水平裂纹",
    41: "导孔一象限裂纹",
    42: "导孔二象限裂纹",
    43: "导孔三象限裂纹",
    44: "导孔四象限裂纹",
    45: "导孔右侧水平裂纹",
    46: "导孔左侧水平裂纹",
    64: "纵向裂纹",
    128: "斜裂纹",
    256: "轨底横向裂纹",
    300: "轨头异常",
    310: "轨颚异常",
    320: "轨腰异常",
    330: "轨底异常",
    400: "螺孔套孔",
    410: "导孔套孔",
    420: "多孔",
    1000: "人工标伤",
}

CPP_WOUND_DEGREE_LABELS = {
    0: "疑似",
    1: "不到轻伤",
    2: "轻伤",
    3: "轻发",
    4: "重伤",
    5: "折断",
}

CPP_WOUND_PLACE_LABELS = {
    0: "-",
    1: "轨头踏面中",
    2: "轨头内",
    4: "轨头中",
    8: "轨头外",
    14: "轨头",
    16: "轨距角",
    32: "轨颚",
    64: "轨颚",
    128: "轨腰",
    256: "轨底",
    512: "轨底角内",
    1024: "轨底角外",
}

CHANNEL_ORDER = [0, 1, 2, 3, 4, 5, 6, 7, 15, 10, 12, 11, 13, 8, 9, 14]
CHANNEL_COLORS = [
    "#ff60ff",
    "#bd48bd",
    "#ff0050",
    "#bd003c",
    "#00ffff",
    "#00bdbd",
    "#0080ff",
    "#0060bd",
    "#00ff00",
    "#ff8000",
    "#ffff00",
    "#000000",
    "#ffffff",
    "#000000",
    "#00ffff",
    "#a0a060",
]


@dataclass
class AnalysisEntry:
    path: Path
    mtime_ns: int
    size: int
    parse_result: dict[str, Any]
    cpp_result: dict[str, Any]
    payload: dict[str, Any]
    csv_text: str
    created_at: float


ANALYSIS_CACHE: dict[str, AnalysisEntry] = {}
BLOCK_VIEW_CACHE: dict[tuple[str, int, int, int], dict[str, Any]] = {}


def resolve_tpb_path(raw_path: str) -> Path:
    if not raw_path:
        raise ValueError("tpb_path is required")

    path = Path(raw_path).expanduser()
    if not path.is_absolute():
        path = (Path.cwd() / path).resolve()
    else:
        path = path.resolve()

    if not path.exists():
        raise FileNotFoundError(f"file not found: {path}")
    if not path.is_file():
        raise ValueError(f"not a file: {path}")
    if path.suffix.lower() not in {".tpb", ".ptb"}:
        raise ValueError("tpb_path must end with .tpB or .ptB")
    return path


def discover_sample_tpbs(limit: int = 12) -> list[str]:
    candidates: dict[str, Path] = {}
    search_roots = [
        DEFAULT_SAMPLE_TPB.parent,
        PROJECT_ROOT,
        RUNTIME_ROOT,
    ]

    for root in search_roots:
        if not root.exists():
            continue
        for pattern in ("*.tpB", "*.ptB", "*.TPB", "*.PTB"):
            for path in root.glob(pattern):
                if path.is_file():
                    resolved = path.resolve()
                    candidates[str(resolved)] = resolved

    if DEFAULT_SAMPLE_TPB.exists():
        candidates[str(DEFAULT_SAMPLE_TPB)] = DEFAULT_SAMPLE_TPB

    ordered = sorted(
        candidates.values(),
        key=lambda item: (0 if item == DEFAULT_SAMPLE_TPB else 1, item.name.lower()),
    )
    return [str(path) for path in ordered[:limit]]


def ensure_cpp_runner() -> None:
    if RUNNER_PATH.exists():
        return

    result = subprocess.run(
        ["bash", str(BUILD_SCRIPT)],
        cwd=PROJECT_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        tail = "\n".join(result.stdout.splitlines()[-40:])
        raise RuntimeError(f"build datasolve_runner failed:\n{tail}")


def run_cpp_analysis(path: Path) -> dict[str, Any]:
    ensure_cpp_runner()
    RUNTIME_ROOT.mkdir(parents=True, exist_ok=True)

    output_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=RUNTIME_ROOT, suffix=".json", delete=False) as handle:
            output_path = Path(handle.name)

        result = subprocess.run(
            [str(RUNNER_PATH), str(RUNTIME_ROOT), str(path), str(output_path)],
            cwd=PROJECT_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            stdout_tail = "\n".join(result.stdout.splitlines()[-40:])
            stderr_tail = "\n".join(result.stderr.splitlines()[-40:])
            raise RuntimeError(
                "datasolve_runner failed:\n"
                + "\n".join(part for part in [stdout_tail, stderr_tail] if part)
            )

        return json.loads(output_path.read_text(encoding="utf-8"))
    finally:
        if output_path is not None:
            output_path.unlink(missing_ok=True)


def build_block_lookup(parse_result: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {int(block["block"]): block for block in parse_result["blocks"]}


def format_km_text(walk: float) -> str:
    km = int(walk)
    meter = walk * 1000.0 - km * 1000.0
    return f"K{km}+{meter:.3f}"


def simplify_cpp_wound(
    index: int,
    wound: dict[str, Any],
    block_lookup: dict[int, dict[str, Any]],
    file_name: str,
) -> dict[str, Any]:
    block = int(wound["block"])
    step_in_block = int(wound["step"])
    type_code = int(wound["type"])
    degree_code = int(wound["degree"])
    place_code = int(wound["place"])
    step2 = int(wound["step2"])
    step_left = int(wound["step_left"])
    row1 = int(wound["row1"])
    row2 = int(wound["row2"])
    walk = float(wound["walk"])
    type_label = CPP_WOUND_TYPE_LABELS.get(type_code, f"类型{type_code}")
    degree_label = CPP_WOUND_DEGREE_LABELS.get(degree_code, f"等级{degree_code}")
    place_label = CPP_WOUND_PLACE_LABELS.get(place_code, f"位置{place_code}")
    result_text = str(wound.get("result", "") or "")
    according_text = str(wound.get("according", "") or "")

    return {
        "wound_index": index,
        "progress": index + 1,
        "indexL": step2,
        "block": block,
        "block_label": str(block + 1),
        "step_in_block": step_in_block,
        "step2": step2,
        "step_left": step_left,
        "row1": row1,
        "row2": row2,
        "walk": round(walk, 6),
        "walk_display": format_km_text(walk),
        "type_code": type_code,
        "type_label": type_label,
        "degree_code": degree_code,
        "degree_label": degree_label,
        "place_code": place_code,
        "place_label": place_label,
        "result": result_text,
        "according": according_text,
        "manual": int(wound.get("manual", 0)),
        "is_bridge": bool(wound.get("is_bridge", 0)),
        "is_tunnel": bool(wound.get("is_tunnel", 0)),
        "is_curve": bool(wound.get("is_curve", 0)),
        "is_joint": bool(wound.get("is_joint", 0)),
        "is_sew": bool(wound.get("is_sew", 0)),
        "is_screw_hole": bool(wound.get("is_screw_hole", 0)),
        "is_guide_hole": bool(wound.get("is_guide_hole", 0)),
        "result_summary": (
            f"疑似{result_text}({type_label}), "
            f"IsJoint = {int(bool(wound.get('is_joint', 0)))}, "
            f"IsSew = {int(bool(wound.get('is_sew', 0)))}, "
            f"Place = {place_label}, Degree = {degree_label}"
        ),
        "detail_text": f"{according_text}\n\n{file_name}\n[{step2}, {step_left}, {row1}, {row2}]",
        "logical_begin_step": block_lookup.get(block, {}).get("indexL"),
    }


def build_type_rows(wounds: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: dict[int, int] = {}
    for wound in wounds:
        type_code = int(wound["type_code"])
        counts[type_code] = counts.get(type_code, 0) + 1

    return [
        {
            "type_code": type_code,
            "label": CPP_WOUND_TYPE_LABELS[type_code],
            "count": counts.get(type_code, 0),
        }
        for type_code in CPP_WOUND_TYPE_ORDER
    ]


def format_cpp_csv(wounds: list[dict[str, Any]]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "wound_index",
            "progress",
            "block",
            "step_in_block",
            "step2",
            "step_left",
            "row1",
            "row2",
            "walk",
            "place_code",
            "place_label",
            "type_code",
            "type_label",
            "degree_code",
            "degree_label",
            "result",
            "according",
            "is_bridge",
            "is_tunnel",
            "is_curve",
            "is_joint",
            "is_sew",
        ]
    )
    for wound in wounds:
        writer.writerow(
            [
                wound["wound_index"],
                wound["progress"],
                wound["block"],
                wound["step_in_block"],
                wound["step2"],
                wound["step_left"],
                wound["row1"],
                wound["row2"],
                wound["walk"],
                wound["place_code"],
                wound["place_label"],
                wound["type_code"],
                wound["type_label"],
                wound["degree_code"],
                wound["degree_label"],
                wound["result"],
                wound["according"],
                int(wound["is_bridge"]),
                int(wound["is_tunnel"]),
                int(wound["is_curve"]),
                int(wound["is_joint"]),
                int(wound["is_sew"]),
            ]
        )
    return output.getvalue()


def build_analysis_payload(
    path: Path,
    parse_result: dict[str, Any],
    cpp_result: dict[str, Any],
    elapsed_seconds: float,
) -> dict[str, Any]:
    raw = path.read_bytes()
    head, _, is_pt, _ = load_tpb_layout(raw)
    blocks = parse_result["blocks"]
    block_lookup = build_block_lookup(parse_result)
    wounds = [
        simplify_cpp_wound(index, wound, block_lookup, path.name)
        for index, wound in enumerate(cpp_result["wounds"])
    ]

    min_walk = blocks[0]["walk"] if blocks else 0.0
    max_walk = min_walk
    if blocks:
        last_block = blocks[-1]
        max_walk = last_block["walk"] + max(last_block["row_count"] - 1, 0) * float(parse_result["step_mm"]) * 1e-6

    return {
        "analysis_mode": "judgeex_cpp_visual",
        "file": {
            "name": path.name,
            "tpb": str(path),
            "device_num": parse_result["device_num"],
            "is_pt": bool(is_pt),
            "step_mm": parse_result["step_mm"],
            "block_count": parse_result["block_count"],
            "logical_step_count": parse_result["logical_step_count"],
            "embedded_wound_count": parse_result["embedded_wound_count"],
            "cpp_wound_count": cpp_result["wound_count"],
            "alarm_count": int(head.alarm),
            "section_label": f"K{min_walk:.3f} - K{max_walk:.3f}",
            "total_work_label": f"{0.001 * len(blocks):.3f} Km",
            "data_type_label": "ptB" if is_pt else "tpB",
            "analysis_seconds": round(elapsed_seconds, 2),
        },
        "channels": {
            "order": CHANNEL_ORDER,
            "colors": CHANNEL_COLORS,
        },
        "type_rows": build_type_rows(wounds),
        "wounds": wounds,
    }


def get_analysis_entry(path: Path) -> AnalysisEntry:
    stat = path.stat()
    cache_key = str(path.resolve())
    entry = ANALYSIS_CACHE.get(cache_key)
    if entry and entry.mtime_ns == stat.st_mtime_ns and entry.size == stat.st_size:
        return entry

    started = time.perf_counter()
    parse_result = parse_tpb(path)
    cpp_result = run_cpp_analysis(path)
    elapsed_seconds = time.perf_counter() - started
    payload = build_analysis_payload(path, parse_result, cpp_result, elapsed_seconds)
    csv_text = format_cpp_csv(payload["wounds"])

    entry = AnalysisEntry(
        path=path,
        mtime_ns=stat.st_mtime_ns,
        size=stat.st_size,
        parse_result=parse_result,
        cpp_result=cpp_result,
        payload=payload,
        csv_text=csv_text,
        created_at=time.time(),
    )
    ANALYSIS_CACHE[cache_key] = entry
    return entry


def visible_block_indices(block_count: int, target_block: int) -> list[int]:
    if block_count <= 1:
        return [0]
    if target_block <= 0:
        return [0, 1]
    if target_block >= block_count - 1:
        return [block_count - 2, block_count - 1]
    return [target_block - 1, target_block, target_block + 1]


def step_mark_label(mark_flags: int) -> str:
    if mark_flags & MARK_SEW:
        return "#"
    if mark_flags & MARK_SEW2:
        number = (mark_flags >> 20) & 0x0F
        return "*" if number == 0 else f"*{number}"
    if mark_flags & MARK_CK_KM:
        return "K"
    return ""


def fork_top_label(sw_num: int, bit_s: int) -> str:
    text = f"Y-{sw_num:04X}"
    text += "左" if bit_s & BIT0 else "右"
    text += "曲" if bit_s & BIT1 else "直"
    return text


def get_block_view(path: Path, target_block: int) -> dict[str, Any]:
    stat = path.stat()
    cache_key = (str(path.resolve()), stat.st_mtime_ns, stat.st_size, target_block)
    cached = BLOCK_VIEW_CACHE.get(cache_key)
    if cached is not None:
        return cached

    raw = path.read_bytes()
    _, device_num, is_pt, _ = load_tpb_layout(raw)
    block_count = len(get_analysis_entry(path).parse_result["blocks"])
    block_ids = visible_block_indices(block_count, target_block)
    contexts = [get_block_context(raw, block_id) for block_id in block_ids]

    draw1_bits: list[list[int]] = [[] for _ in range(VALID_ROW)]
    steps: list[dict[str, Any]] = []
    blocks: list[dict[str, Any]] = []

    for context in contexts:
        block = context["block"]
        grid = context["grid"]
        logical_begin_step = context["logical_begin_step"]
        begin_index = len(steps)

        for q in range(block.row):
            mark = decode_b_mark(grid[VALID_ROW * COLUMN + q])
            line_wound = decode_b_wound(grid[(ROW - 1) * COLUMN + q])
            for row in range(VALID_ROW):
                point = decode_b_point(grid[row * COLUMN + q])
                draw1_bits[row].append(point.draw1)

            steps.append(
                {
                    "block": context["block_index"],
                    "step_in_block": q,
                    "logical_step": logical_begin_step + q,
                    "raw_step": block.indexL + q,
                    "walk": round(wd_to_float(block.walk) + q * float(context["head"].step) * 1e-6, 6),
                    "mark_flags": int(mark.mark),
                    "mark_label": step_mark_label(int(mark.mark)),
                    "line_wound_mark_bits": int(line_wound.w_mark),
                }
            )

        blocks.append(
            {
                "block": context["block_index"],
                "label": str(context["block_index"] + 1),
                "row_count": int(block.row),
                "sw_num": int(block.swNum),
                "bit_s": int(block.BitS),
                "begin_index": begin_index,
                "end_index": len(steps),
            }
        )

    view = {
        "tpb": str(path),
        "device_num": device_num,
        "is_pt": bool(is_pt),
        "blocks": blocks,
        "row_count": VALID_ROW,
        "logical_step_start": steps[0]["logical_step"] if steps else 0,
        "logical_step_end": steps[-1]["logical_step"] if steps else 0,
        "steps": steps,
        "draw1_bits": draw1_bits,
    }
    BLOCK_VIEW_CACHE[cache_key] = view
    return view


def build_focus_payload(entry: AnalysisEntry, wound_index: int) -> dict[str, Any]:
    if wound_index < 0 or wound_index >= len(entry.payload["wounds"]):
        raise IndexError(f"wound_index out of range: {wound_index}")

    wound = entry.payload["wounds"][wound_index]
    base_view = get_block_view(entry.path, int(wound["block"]))
    selected_step_index = None
    for index, step in enumerate(base_view["steps"]):
        if step["block"] == wound["block"] and step["step_in_block"] == wound["step_in_block"]:
            selected_step_index = index
            break

    if selected_step_index is None:
        raise RuntimeError("selected wound step not found in block view")

    block_meta = next((block for block in base_view["blocks"] if block["block"] == wound["block"]), None)
    current_top_text = ""
    current_top_mode = ""
    mark_flags = int(base_view["steps"][selected_step_index]["mark_flags"])
    if mark_flags & MARK_FORK and block_meta is not None:
        current_top_mode = "fork"
        current_top_text = fork_top_label(int(block_meta["sw_num"]), int(block_meta["bit_s"]))
    elif mark_flags & MARK_CURVE:
        current_top_mode = "curve"
        current_top_text = "$"

    wounds_in_view = [
        item
        for item in entry.payload["wounds"]
        if item["step2"] <= base_view["logical_step_end"]
        and item["step_left"] >= base_view["logical_step_start"]
        and item["manual"] == 0
    ]

    return {
        **base_view,
        "selected_wound": wound,
        "selected_step_index": selected_step_index,
        "selected_step": base_view["steps"][selected_step_index],
        "current_top_text": current_top_text,
        "current_top_mode": current_top_mode,
        "wounds_in_view": wounds_in_view,
    }


class AppHandler(BaseHTTPRequestHandler):
    server_version = "DataSolveNYPythonJudgeEx/2.0"

    def log_message(self, format: str, *args: object) -> None:
        message = "%s - - [%s] %s\n" % (
            self.address_string(),
            self.log_date_time_string(),
            format % args,
        )
        print(message, end="")

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.serve_static("index.html")
            return
        if parsed.path in {"/app.js", "/app.css"}:
            self.serve_static(parsed.path.lstrip("/"))
            return
        if parsed.path == "/api/config":
            self.send_json(
                HTTPStatus.OK,
                {
                    "project_root": str(PROJECT_ROOT),
                    "default_tpb": str(DEFAULT_SAMPLE_TPB) if DEFAULT_SAMPLE_TPB.exists() else "",
                    "sample_tpbs": discover_sample_tpbs(),
                    "cpp_runner_present": RUNNER_PATH.exists(),
                },
            )
            return
        if parsed.path == "/api/export/json":
            self.handle_export_json(parsed)
            return
        if parsed.path == "/api/export/csv":
            self.handle_export_csv(parsed)
            return
        self.send_error(HTTPStatus.NOT_FOUND, "route not found")

    def do_HEAD(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.serve_static("index.html", head_only=True)
            return
        if parsed.path in {"/app.js", "/app.css"}:
            self.serve_static(parsed.path.lstrip("/"), head_only=True)
            return
        self.send_error(HTTPStatus.NOT_FOUND, "route not found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/analyze":
            self.handle_analyze()
            return
        if parsed.path == "/api/window":
            self.handle_window()
            return
        self.send_error(HTTPStatus.NOT_FOUND, "route not found")

    def read_json(self) -> dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(content_length) if content_length else b"{}"
        return json.loads(raw.decode("utf-8"))

    def send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.safe_write(body)

    def send_bytes(
        self,
        status: HTTPStatus,
        payload: bytes,
        content_type: str,
        filename: str | None = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.safe_write(payload)

    def safe_write(self, payload: bytes) -> None:
        try:
            self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def serve_static(self, relative_path: str, head_only: bool = False) -> None:
        target = (WEB_ROOT / relative_path).resolve()
        if WEB_ROOT.resolve() not in target.parents and target != WEB_ROOT.resolve():
            self.send_error(HTTPStatus.FORBIDDEN, "invalid path")
            return
        if not target.exists() or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "file not found")
            return

        payload = target.read_bytes()
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        if not head_only:
            self.safe_write(payload)

    def handle_analyze(self) -> None:
        try:
            payload = self.read_json()
            path = resolve_tpb_path(str(payload.get("tpb_path", "")))
            entry = get_analysis_entry(path)
            self.send_json(HTTPStatus.OK, entry.payload)
        except Exception as exc:  # noqa: BLE001
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def handle_window(self) -> None:
        try:
            payload = self.read_json()
            path = resolve_tpb_path(str(payload.get("tpb_path", "")))
            wound_index = int(payload.get("wound_index", -1))
            entry = get_analysis_entry(path)
            view = build_focus_payload(entry, wound_index)
            self.send_json(HTTPStatus.OK, {"view": view})
        except Exception as exc:  # noqa: BLE001
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def handle_export_json(self, parsed) -> None:
        try:
            query = parse_qs(parsed.query)
            path = resolve_tpb_path(query.get("tpb_path", [""])[0])
            entry = get_analysis_entry(path)
            filename = f"{path.stem}_judgeex_visual.json"
            payload = json.dumps(entry.payload, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_bytes(HTTPStatus.OK, payload, "application/json; charset=utf-8", filename=filename)
        except Exception as exc:  # noqa: BLE001
            if not isinstance(exc, (BrokenPipeError, ConnectionResetError)):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def handle_export_csv(self, parsed) -> None:
        try:
            query = parse_qs(parsed.query)
            path = resolve_tpb_path(query.get("tpb_path", [""])[0])
            entry = get_analysis_entry(path)
            filename = f"{path.stem}_judgeex_visual.csv"
            self.send_bytes(HTTPStatus.OK, entry.csv_text.encode("utf-8"), "text/csv; charset=utf-8", filename=filename)
        except Exception as exc:  # noqa: BLE001
            if not isinstance(exc, (BrokenPipeError, ConnectionResetError)):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the JudgeEx-style browser UI for tpB/ptB visualization.")
    parser.add_argument("--host", default="127.0.0.1", help="bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="bind port (default: 8765)")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), AppHandler)
    print(f"Serving DataSolveNY JudgeEx-style UI at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
