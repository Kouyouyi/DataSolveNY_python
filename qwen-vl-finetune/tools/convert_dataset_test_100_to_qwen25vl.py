import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path


PROMPT_TEMPLATE = """<image>
<image>
<image>
请根据这三张图输出伤损结果，返回 JSON，格式为：
{"severity":"...","location":"...","type":"..."}
只返回 JSON，不要额外解释。"""

LABEL_KEY_MAP = {
    "伤损程度": "severity",
    "伤损位置": "location",
    "伤损类型": "type",
}

FILENAME_PATTERNS = {
    "vision": re.compile(r"^(?P<case_id>\d+)_vision_image\.jpg$"),
    "bscan": re.compile(r"^(?P<case_id>\d+)_bscan_image\.jpg$"),
    "profile": re.compile(r"^(?P<case_id>\d+)_profile_image\.png$"),
    "label": re.compile(r"^(?P<case_id>\d+)_label\.txt$"),
}


@dataclass
class CaseFiles:
    vision: Path | None = None
    bscan: Path | None = None
    profile: Path | None = None
    label: Path | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert dataset_test_100 into Qwen2.5-VL multi-image SFT JSON."
    )
    parser.add_argument(
        "--input_dir",
        required=True,
        help="Directory containing *_vision_image.jpg, *_bscan_image.jpg, *_profile_image.png, *_label.txt files.",
    )
    parser.add_argument(
        "--output_json",
        required=True,
        help="Output JSON path for Qwen2.5-VL training.",
    )
    return parser.parse_args()


def scan_cases(input_dir: Path) -> dict[str, CaseFiles]:
    if not input_dir.is_dir():
        raise ValueError(f"Input directory does not exist: {input_dir}")

    cases: dict[str, CaseFiles] = {}
    unmatched_files: list[str] = []

    for path in sorted(input_dir.iterdir()):
        if not path.is_file():
            continue

        matched = False
        for file_type, pattern in FILENAME_PATTERNS.items():
            result = pattern.match(path.name)
            if result is None:
                continue

            matched = True
            case_id = result.group("case_id")
            case_files = cases.setdefault(case_id, CaseFiles())
            if getattr(case_files, file_type) is not None:
                raise ValueError(
                    f"Duplicate file for case {case_id} and type {file_type}: {path}"
                )
            setattr(case_files, file_type, path.resolve())
            break

        if not matched:
            unmatched_files.append(path.name)

    if unmatched_files:
        print(
            "Warning: ignored files that do not match the expected naming convention:",
            ", ".join(unmatched_files),
        )

    return cases


def parse_label_text(label_text: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for segment in re.split(r"[；;]", label_text.strip()):
        segment = segment.strip()
        if not segment:
            continue

        if "：" in segment:
            key, value = segment.split("：", 1)
        elif ":" in segment:
            key, value = segment.split(":", 1)
        else:
            raise ValueError(f"Cannot parse label segment without colon: {segment!r}")

        key = key.strip()
        value = value.strip()
        if key not in LABEL_KEY_MAP:
            raise ValueError(f"Unexpected label field: {key!r}")
        parsed[LABEL_KEY_MAP[key]] = value

    missing = [mapped for mapped in LABEL_KEY_MAP.values() if mapped not in parsed]
    if missing:
        raise ValueError(f"Missing label fields: {missing}. Raw label: {label_text!r}")

    return {
        "severity": parsed["severity"],
        "location": parsed["location"],
        "type": parsed["type"],
    }


def validate_cases(cases: dict[str, CaseFiles]) -> None:
    if not cases:
        raise ValueError("No valid samples found in the input directory.")

    missing_details: list[str] = []
    for case_id, case_files in sorted(cases.items(), key=lambda item: int(item[0])):
        missing = [
            field_name
            for field_name in ("vision", "bscan", "profile", "label")
            if getattr(case_files, field_name) is None
        ]
        if missing:
            missing_details.append(f"{case_id}: missing {', '.join(missing)}")

    if missing_details:
        raise ValueError(
            "Found incomplete samples:\n" + "\n".join(missing_details[:20])
        )


def build_records(cases: dict[str, CaseFiles]) -> list[dict]:
    records: list[dict] = []

    for case_id, case_files in sorted(cases.items(), key=lambda item: int(item[0])):
        assert case_files.vision is not None
        assert case_files.bscan is not None
        assert case_files.profile is not None
        assert case_files.label is not None

        label_text = case_files.label.read_text(encoding="utf-8").strip()
        label_payload = parse_label_text(label_text)
        answer = json.dumps(label_payload, ensure_ascii=False, separators=(",", ":"))

        records.append(
            {
                "id": case_id,
                "image": [
                    str(case_files.vision),
                    str(case_files.bscan),
                    str(case_files.profile),
                ],
                "conversations": [
                    {
                        "from": "human",
                        "value": PROMPT_TEMPLATE,
                    },
                    {
                        "from": "gpt",
                        "value": answer,
                    },
                ],
            }
        )

    return records


def main() -> None:
    args = parse_args()
    input_dir = Path(args.input_dir).expanduser().resolve()
    output_json = Path(args.output_json).expanduser().resolve()

    cases = scan_cases(input_dir)
    validate_cases(cases)
    records = build_records(cases)

    output_json.parent.mkdir(parents=True, exist_ok=True)
    with output_json.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
        f.write("\n")

    unique_answers = sorted({record["conversations"][1]["value"] for record in records})
    print(f"Converted {len(records)} samples from {input_dir}")
    print(f"Wrote annotation file to {output_json}")
    print(f"Unique answers: {len(unique_answers)}")
    if unique_answers:
        print(f"Example answer: {unique_answers[0]}")


if __name__ == "__main__":
    main()
