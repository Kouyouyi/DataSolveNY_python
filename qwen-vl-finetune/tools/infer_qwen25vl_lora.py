from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional

import torch
from peft import PeftModel
from PIL import Image
from transformers import (
    AutoProcessor,
    Qwen2VLForConditionalGeneration,
    Qwen2_5_VLForConditionalGeneration,
    Qwen3VLForConditionalGeneration,
    Qwen3VLMoeForConditionalGeneration,
)


DEFAULT_PROMPT = """请根据这三张图输出伤损结果，返回 JSON，格式为：
{"severity":"...","location":"...","type":"..."}
只返回 JSON，不要额外解释。"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run inference with a Qwen VL LoRA adapter on three rail images."
    )
    parser.add_argument(
        "--adapter_path",
        default="/home/fit/zhangcs/WORK/cs/kyy/Qwen3-VL/qwen-vl-finetune/output/rail_test_100_qwen25vl_3b_lora",
        help="Path to the LoRA adapter directory.",
    )
    parser.add_argument(
        "--model_name_or_path",
        default=None,
        help="Optional base model path. If omitted, read from adapter_config.json.",
    )
    parser.add_argument(
        "--case_dir",
        default=None,
        help="Directory containing {case_id}_vision_image.jpg, {case_id}_bscan_image.jpg, {case_id}_profile_image.png.",
    )
    parser.add_argument(
        "--case_id",
        default=None,
        help="Case id used together with --case_dir.",
    )
    parser.add_argument("--vision_image", default=None, help="Path to vision image.")
    parser.add_argument("--bscan_image", default=None, help="Path to bscan image.")
    parser.add_argument("--profile_image", default=None, help="Path to profile image.")
    parser.add_argument(
        "--prompt",
        default=DEFAULT_PROMPT,
        help="Instruction sent to the model.",
    )
    parser.add_argument(
        "--device",
        choices=["cuda", "cpu"],
        default="cuda",
        help="Device for inference.",
    )
    parser.add_argument(
        "--dtype",
        choices=["bfloat16", "float16", "float32"],
        default="bfloat16",
        help="Torch dtype for model loading.",
    )
    parser.add_argument(
        "--attn_implementation",
        choices=["flash_attention_2", "sdpa", "eager"],
        default="flash_attention_2",
        help="Attention backend for model loading.",
    )
    parser.add_argument(
        "--max_new_tokens",
        type=int,
        default=256,
        help="Maximum number of generated tokens.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Sampling temperature. Set > 0 to enable sampling.",
    )
    parser.add_argument(
        "--top_p",
        type=float,
        default=0.9,
        help="Top-p for sampling when temperature > 0.",
    )
    return parser.parse_args()


def resolve_base_model_path(adapter_path: Path, model_name_or_path: Optional[str]) -> str:
    if model_name_or_path:
        return model_name_or_path

    config_path = adapter_path / "adapter_config.json"
    if not config_path.is_file():
        raise ValueError(f"adapter_config.json not found under: {adapter_path}")

    config = json.loads(config_path.read_text(encoding="utf-8"))
    base_model = config.get("base_model_name_or_path")
    if not base_model:
        raise ValueError(
            "base_model_name_or_path is missing in adapter_config.json. "
            "Please pass --model_name_or_path explicitly."
        )
    return base_model


def resolve_image_paths(args: argparse.Namespace) -> list[Path]:
    if args.case_dir and args.case_id:
        case_dir = Path(args.case_dir).expanduser().resolve()
        case_id = str(args.case_id)
        image_paths = [
            case_dir / f"{case_id}_vision_image.jpg",
            case_dir / f"{case_id}_bscan_image.jpg",
            case_dir / f"{case_id}_profile_image.png",
        ]
    else:
        image_paths = [
            Path(args.vision_image).expanduser().resolve() if args.vision_image else None,
            Path(args.bscan_image).expanduser().resolve() if args.bscan_image else None,
            Path(args.profile_image).expanduser().resolve() if args.profile_image else None,
        ]

    missing = [str(path) for path in image_paths if path is None or not path.is_file()]
    if missing:
        raise ValueError(
            "Expected exactly three valid images. Missing paths:\n" + "\n".join(missing)
        )

    return [path for path in image_paths if path is not None]


def pick_model_class(model_name_or_path: str):
    lowered = model_name_or_path.lower()
    model_dir_name = Path(model_name_or_path.rstrip("/")).name.lower()

    if "qwen3" in lowered and "a" in model_dir_name:
        return Qwen3VLMoeForConditionalGeneration
    if "qwen3" in lowered:
        return Qwen3VLForConditionalGeneration
    if "qwen2.5" in lowered:
        return Qwen2_5_VLForConditionalGeneration
    return Qwen2VLForConditionalGeneration


def pick_torch_dtype(dtype_name: str) -> torch.dtype:
    mapping = {
        "bfloat16": torch.bfloat16,
        "float16": torch.float16,
        "float32": torch.float32,
    }
    return mapping[dtype_name]


def load_images(image_paths: list[Path]) -> list[Image.Image]:
    return [Image.open(path).convert("RGB") for path in image_paths]


def build_messages(image_paths: list[Path], prompt: str) -> list[dict]:
    content = [{"type": "image", "image": str(path)} for path in image_paths]
    content.append({"type": "text", "text": prompt})
    return [{"role": "user", "content": content}]


def main() -> None:
    args = parse_args()

    if args.device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is not available, but --device cuda was requested.")

    adapter_path = Path(args.adapter_path).expanduser().resolve()
    if not adapter_path.is_dir():
        raise ValueError(f"Adapter path does not exist: {adapter_path}")

    base_model_path = resolve_base_model_path(adapter_path, args.model_name_or_path)
    image_paths = resolve_image_paths(args)

    torch_dtype = pick_torch_dtype(args.dtype)
    device_map = "auto" if args.device == "cuda" else None

    model_class = pick_model_class(base_model_path)
    model = model_class.from_pretrained(
        base_model_path,
        torch_dtype=torch_dtype,
        device_map=device_map,
        attn_implementation=args.attn_implementation,
    )
    model = PeftModel.from_pretrained(model, adapter_path)
    model.eval()

    if device_map is None:
        model.to(args.device)

    processor = AutoProcessor.from_pretrained(adapter_path, trust_remote_code=True)
    messages = build_messages(image_paths, args.prompt)
    chat_text = processor.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )
    images = load_images(image_paths)

    inputs = processor(
        text=[chat_text],
        images=images,
        padding=True,
        return_tensors="pt",
    )
    inputs = {key: value.to(model.device) for key, value in inputs.items()}

    generate_kwargs = {"max_new_tokens": args.max_new_tokens}
    if args.temperature > 0:
        generate_kwargs.update(
            {
                "do_sample": True,
                "temperature": args.temperature,
                "top_p": args.top_p,
            }
        )
    else:
        generate_kwargs["do_sample"] = False

    with torch.inference_mode():
        generated_ids = model.generate(**inputs, **generate_kwargs)

    generated_ids_trimmed = [
        output_ids[len(input_ids) :]
        for input_ids, output_ids in zip(inputs["input_ids"], generated_ids)
    ]
    output_text = processor.batch_decode(
        generated_ids_trimmed,
        skip_special_tokens=True,
        clean_up_tokenization_spaces=False,
    )[0].strip()

    result = {
        "adapter_path": str(adapter_path),
        "base_model_path": str(base_model_path),
        "images": [str(path) for path in image_paths],
        "response": output_text,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
