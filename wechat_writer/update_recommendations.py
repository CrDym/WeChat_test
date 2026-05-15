#!/usr/bin/env python3
"""Add or update a published article in the recommendation library."""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

from recommendations import append_or_update_article, load_library, parse_generated_markdown, save_library


ROOT = Path(__file__).resolve().parent
DEFAULT_LIBRARY = ROOT / "recommendations.json"


def parse_tags(value: str) -> list[str]:
    return [tag.strip() for tag in value.replace("，", ",").split(",") if tag.strip()]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Add a published WeChat article URL to recommendations.json.")
    parser.add_argument("--markdown", type=Path, required=True, help="generate.py 输出的 Markdown 文件")
    parser.add_argument("--url", required=True, help="正式发布后的 mp.weixin.qq.com 文章链接")
    parser.add_argument("--tags", default="", help="逗号分隔标签，例如：生活,周末,松弛感")
    parser.add_argument("--description", default="", help="可选：覆盖 Markdown 摘要作为推荐描述")
    parser.add_argument("--published-at", default=dt.date.today().isoformat(), help="发布日期，默认今天，格式 YYYY-MM-DD")
    parser.add_argument("--library", type=Path, default=DEFAULT_LIBRARY, help="推荐阅读库路径")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        markdown = args.markdown.read_text(encoding="utf-8")
        title, digest, _ = parse_generated_markdown(markdown)
        article = {
            "title": title,
            "url": args.url.strip(),
            "description": args.description.strip() or digest,
            "tags": parse_tags(args.tags),
            "published_at": args.published_at,
        }
        library = load_library(args.library)
        updated = append_or_update_article(library, article)
        save_library(args.library, updated)
    except (RuntimeError, OSError) as error:
        print(error, file=sys.stderr)
        return 1

    print(f"已更新推荐阅读库：{args.library}")
    print(f"文章：{title}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
