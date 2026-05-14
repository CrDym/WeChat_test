#!/usr/bin/env python3
"""Generate a WeChat article draft with the local opencode model config."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

from opencode_config import load_provider_config


ROOT = Path(__file__).resolve().parent
PROMPT_FILE = ROOT / "prompts" / "article_prompt.txt"
OUTPUT_DIR = ROOT / "output"
DEFAULT_MODEL = "archi-openai/gpt-5.5"


def slugify(value: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|\s]+", "-", value.strip())
    cleaned = cleaned.strip("-._")
    return cleaned[:80] or "wechat-article"


def build_prompt(topic: str, style: str, audience: str, word_count: int) -> str:
    template = PROMPT_FILE.read_text(encoding="utf-8")
    return template.format(
        topic=topic,
        style=style,
        audience=audience,
        word_count=word_count,
    )


def call_openai_compatible(prompt: str, model: str) -> str:
    base_url, api_key, model_id = load_provider_config(model)
    payload = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": "你是一个资深微信公众号作者，只输出用户要求的文章草稿。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.8,
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"API 请求失败：HTTP {error.code} {detail}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"API 请求失败：{error.reason}") from error

    try:
        result = json.loads(body)
        content = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"API 返回格式无法解析：{body[:500]}") from error

    if not isinstance(content, str):
        raise RuntimeError("API 返回内容不是字符串。")
    if not content:
        raise RuntimeError("API 没有返回内容。")
    return content


def save_outputs(topic: str, content: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    date = dt.date.today().isoformat()
    filename = f"{date}-{slugify(topic)}.md"
    path = OUTPUT_DIR / filename
    path.write_text(content + "\n", encoding="utf-8")
    return path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a WeChat Official Account article draft.")
    parser.add_argument("topic", help="文章主题，例如：普通人如何用AI提高工作效率")
    parser.add_argument("--style", default="实用、轻松、有案例", help="文章风格")
    parser.add_argument("--audience", default="微信公众号读者", help="目标读者")
    parser.add_argument("--word-count", type=int, default=1800, help="目标字数")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="opencode 模型，格式 provider/model")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    prompt = build_prompt(args.topic, args.style, args.audience, args.word_count)

    try:
        content = call_openai_compatible(prompt, args.model)
        output_path = save_outputs(args.topic, content)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1

    print(f"已生成：{output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
