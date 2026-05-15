#!/usr/bin/env python3
"""Extract cover and body image prompts from a generated article Markdown file."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def cover_prompt(markdown: str) -> str:
    match = re.search(r"## 封面图提示词\s+(.+?)\s+## 正文", markdown, re.S)
    if not match:
        return ""
    return " ".join(match.group(1).split())


def inline_image_prompts(markdown: str) -> list[str]:
    if "## 适合插图的位置" not in markdown:
        return []
    section = markdown.split("## 适合插图的位置", 1)[1]
    prompts: list[str] = []
    for line in section.splitlines():
        stripped = line.strip()
        if "图片提示词：" not in stripped:
            continue
        prompt = stripped.split("图片提示词：", 1)[1].strip()
        if prompt:
            prompts.append(prompt)
    if prompts:
        return prompts

    blocks = re.split(r"\n\s*\n", section)
    for block in blocks:
        prompt_match = re.search(r"图片提示词[：:]\s*(.+)", block, re.S)
        if prompt_match:
            prompt = " ".join(prompt_match.group(1).split())
            if prompt:
                prompts.append(prompt)
    return prompts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract image prompts from generated article Markdown.")
    parser.add_argument("markdown_file", type=Path, help="generate.py 输出的 Markdown 文件")
    parser.add_argument("--kind", choices=["cover", "inline", "all"], default="all", help="输出封面、正文图或全部提示词")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        markdown = args.markdown_file.read_text(encoding="utf-8")
    except OSError as error:
        print(f"读取文件失败：{error}", file=sys.stderr)
        return 1

    if args.kind in {"cover", "all"}:
        prompt = cover_prompt(markdown)
        if prompt:
            print(prompt)
    if args.kind in {"inline", "all"}:
        for prompt in inline_image_prompts(markdown):
            print(prompt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
