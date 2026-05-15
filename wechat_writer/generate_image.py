#!/usr/bin/env python3
"""Generate a realistic image with the local opencode provider config."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import re
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

from opencode_config import load_provider_config


ROOT = Path(__file__).resolve().parent
IMAGE_DIR = ROOT / "output" / "images"
DEFAULT_MODEL = "archi-openai/gpt-image-2"
DEFAULT_TIMEOUT_SECONDS = 600


def slugify(value: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|\s]+", "-", value.strip())
    cleaned = cleaned.strip("-._")
    return cleaned[:80] or "wechat-image"


def realistic_prompt(prompt: str) -> str:
    return (
        f"{prompt}\n\n"
        "风格要求：尽量真实、自然、像真实摄影作品；避免塑料感、过度磨皮、夸张光效、"
        "AI 插画感、卡通感、3D 渲染感和不真实的手部细节。画面适合微信公众号封面或正文配图。"
    )


def request_image(prompt: str, model: str, size: str, quality: str, timeout: int) -> bytes:
    base_url, api_key, model_id = load_provider_config(model, validate_model=False)
    payload = {
        "model": model_id,
        "prompt": realistic_prompt(prompt),
        "size": size,
        "n": 1,
        "quality": quality,
        "output_format": "png",
        "background": "opaque",
        "thinking": "medium",
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url}/images/generations",
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"图片 API 请求失败：HTTP {error.code} {detail}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"图片 API 请求失败：{error.reason}") from error
    except TimeoutError as error:
        raise RuntimeError(f"图片 API 请求超时：超过 {timeout} 秒没有返回。") from error
    except socket.timeout as error:
        raise RuntimeError(f"图片 API 请求超时：超过 {timeout} 秒没有返回。") from error

    try:
        result = json.loads(body)
        item = result["data"][0]
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"图片 API 返回格式无法解析：{body[:500]}") from error

    if isinstance(item, dict) and isinstance(item.get("b64_json"), str):
        return base64.b64decode(item["b64_json"])

    if isinstance(item, dict) and isinstance(item.get("url"), str):
        with urllib.request.urlopen(item["url"], timeout=120) as response:
            return response.read()

    raise RuntimeError(f"图片 API 没有返回 b64_json 或 url：{json.dumps(item, ensure_ascii=False)[:500]}")


def save_image(prompt: str, content: bytes, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    date = dt.datetime.now().strftime("%Y-%m-%d-%H%M%S")
    path = output_dir / f"{date}-{slugify(prompt)}.png"
    path.write_bytes(content)
    return path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a realistic image for a WeChat article.")
    parser.add_argument("prompt", help="图片提示词，例如：真实办公室里，一位职场新人整理会议纪要")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="opencode 模型，格式 provider/model")
    parser.add_argument("--size", default="1024x1024", help="图片尺寸，例如 1024x1024、1536x1024、1024x1536")
    parser.add_argument("--quality", default="high", choices=["low", "medium", "high"], help="图片质量，真实感优先建议 high")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS, help="图片生成超时时间，单位秒")
    parser.add_argument("--output-dir", type=Path, default=IMAGE_DIR, help="图片输出目录；建议传入文章归档目录下的 images/")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        image = request_image(args.prompt, args.model, args.size, args.quality, args.timeout)
        output_path = save_image(args.prompt, image, args.output_dir)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1

    print(f"已生成：{output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
