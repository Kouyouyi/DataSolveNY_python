#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import mimetypes
import time
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from parse_tpb_wounds import extract_wound_window, format_brief_csv, parse_tpb


PROJECT_ROOT = Path(__file__).resolve().parent
WEB_ROOT = PROJECT_ROOT / "webui"
DEFAULT_SAMPLE_TPB = Path("/home/fit/zhangcs/WORK/cs/kyy/rail/210511Q0823DLN_0000_PT66666.tpB").resolve()
RUNNER_PATH = PROJECT_ROOT / "build" / "datasolve_runner"
DEFAULT_WINDOW_RADIUS = 48


@dataclass
class AnalysisEntry:
    path: Path
    mtime_ns: int
    size: int
    result: dict[str, Any]
    payload: dict[str, Any]
    csv_text: str
    created_at: float


ANALYSIS_CACHE: dict[str, AnalysisEntry] = {}
WINDOW_CACHE: dict[tuple[str, int, int, int, int, int], dict[str, Any]] = {}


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
        PROJECT_ROOT / "runtime",
    ]

    for root in search_roots:
        if not root.exists():
            continue
        for pattern in ("*.tpB", "*.ptB", "*.TPB", "*.PTB"):
            for path in root.glob(pattern):
                if path.is_file():
                    candidates[str(path.resolve())] = path.resolve()

    if DEFAULT_SAMPLE_TPB.exists():
        candidates[str(DEFAULT_SAMPLE_TPB.resolve())] = DEFAULT_SAMPLE_TPB.resolve()

    ordered = sorted(
        candidates.values(),
        key=lambda item: (0 if item == DEFAULT_SAMPLE_TPB else 1, item.name.lower()),
    )
    return [str(path) for path in ordered[:limit]]


def simplify_wound(wound: dict[str, Any]) -> dict[str, Any]:
    export_fields = wound.get("wound_export", {})
    line_wound2 = wound.get("line_wound2") or {}
    return {
        "indexL": wound["indexL"],
        "raw_step": wound["raw_step"],
        "block": wound["block"],
        "step_in_block": wound["step_in_block"],
        "walk": round(float(wound["walk"]), 6),
        "place_label": export_fields.get("place_label", "未知"),
        "type_label": export_fields.get("type_label", ""),
        "degree_label": export_fields.get("degree_label", "未知"),
        "place_code": export_fields.get("place_code"),
        "type_code": export_fields.get("type_code"),
        "degree_code": export_fields.get("degree_code"),
        "place_source": export_fields.get("place_source", "unknown"),
        "type_source": export_fields.get("type_source", "unknown"),
        "degree_source": export_fields.get("degree_source", "unknown"),
        "is_curve": bool(wound["is_curve"]),
        "is_bridge": bool(wound["is_bridge"]),
        "is_tunnel": bool(wound["is_tunnel"]),
        "is_fork": bool(wound["is_fork"]),
        "line_wound_mark_bits": wound["line_wound"]["mark_bits"],
        "line_wound2_mark_bits": line_wound2.get("mark_bits", 0),
        "line_wound2_type_label": line_wound2.get("type_label", ""),
        "line_wound2_other": line_wound2.get("other"),
    }


def build_top_counts(values: list[str], limit: int = 10) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for value in values:
        label = value or "未标注"
        counts[label] = counts.get(label, 0) + 1
    return [
        {"label": label, "value": value}
        for label, value in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]
    ]


def build_stats(flat_wounds: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "degree_counts": build_top_counts([w["degree_label"] for w in flat_wounds], limit=8),
        "type_counts": build_top_counts([w["type_label"] for w in flat_wounds], limit=16),
        "place_counts": build_top_counts([w["place_label"] for w in flat_wounds], limit=8),
        "environment_counts": [
            {"label": "曲线", "value": sum(1 for w in flat_wounds if w["is_curve"])},
            {"label": "桥梁", "value": sum(1 for w in flat_wounds if w["is_bridge"])},
            {"label": "隧道", "value": sum(1 for w in flat_wounds if w["is_tunnel"])},
            {"label": "道岔", "value": sum(1 for w in flat_wounds if w["is_fork"])},
        ],
    }


def build_analysis_payload(path: Path, result: dict[str, Any]) -> dict[str, Any]:
    wounds = [simplify_wound(wound) for wound in result["wounds"]]
    return {
        "analysis_mode": "embedded",
        "file": {
            "name": path.name,
            "tpb": str(path),
            "device_num": result["device_num"],
            "is_pt": bool(result["is_pt"]),
            "step_mm": result["step_mm"],
            "block_count": result["block_count"],
            "logical_step_count": result["logical_step_count"],
            "embedded_wound_count": result["embedded_wound_count"],
        },
        "stats": build_stats(wounds),
        "wounds": wounds,
    }


def get_analysis_entry(path: Path) -> AnalysisEntry:
    stat = path.stat()
    cache_key = str(path.resolve())
    entry = ANALYSIS_CACHE.get(cache_key)
    if entry and entry.mtime_ns == stat.st_mtime_ns and entry.size == stat.st_size:
        return entry

    result = parse_tpb(path)
    payload = build_analysis_payload(path, result)
    csv_text = format_brief_csv(result)
    entry = AnalysisEntry(
        path=path,
        mtime_ns=stat.st_mtime_ns,
        size=stat.st_size,
        result=result,
        payload=payload,
        csv_text=csv_text,
        created_at=time.time(),
    )
    ANALYSIS_CACHE[cache_key] = entry
    return entry


def get_window_payload(path: Path, block: int, step_in_block: int, radius: int) -> dict[str, Any]:
    stat = path.stat()
    cache_key = (str(path.resolve()), stat.st_mtime_ns, stat.st_size, block, step_in_block, radius)
    cached = WINDOW_CACHE.get(cache_key)
    if cached is not None:
        return cached

    payload = extract_wound_window(path, block, step_in_block, step_radius=radius)
    WINDOW_CACHE[cache_key] = payload
    return payload


class AppHandler(BaseHTTPRequestHandler):
    server_version = "DataSolveNYPythonUI/1.0"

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
                    "default_window_radius": DEFAULT_WINDOW_RADIUS,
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
            block = int(payload.get("block"))
            step_in_block = int(payload.get("step_in_block"))
            radius = max(8, min(int(payload.get("radius", DEFAULT_WINDOW_RADIUS)), 240))
            window = get_window_payload(path, block, step_in_block, radius)
            self.send_json(HTTPStatus.OK, {"window": window})
        except Exception as exc:  # noqa: BLE001
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def handle_export_json(self, parsed) -> None:
        try:
            query = parse_qs(parsed.query)
            path = resolve_tpb_path(query.get("tpb_path", [""])[0])
            entry = get_analysis_entry(path)
            filename = f"{path.stem}_embedded_wounds.json"
            payload = json.dumps(entry.result, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_bytes(HTTPStatus.OK, payload, "application/json; charset=utf-8", filename=filename)
        except Exception as exc:  # noqa: BLE001
            if not isinstance(exc, (BrokenPipeError, ConnectionResetError)):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def handle_export_csv(self, parsed) -> None:
        try:
            query = parse_qs(parsed.query)
            path = resolve_tpb_path(query.get("tpb_path", [""])[0])
            entry = get_analysis_entry(path)
            filename = f"{path.stem}_embedded_wounds_brief.csv"
            self.send_bytes(HTTPStatus.OK, entry.csv_text.encode("utf-8"), "text/csv; charset=utf-8", filename=filename)
        except Exception as exc:  # noqa: BLE001
            if not isinstance(exc, (BrokenPipeError, ConnectionResetError)):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the browser UI for tpB/ptB visualization.")
    parser.add_argument("--host", default="127.0.0.1", help="bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="bind port (default: 8765)")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), AppHandler)
    print(f"Serving DataSolveNY_python UI at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
