"""Recommendation library helpers for WeChat articles."""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any, Dict


Article = Dict[str, Any]


STOP_WORDS = {
    "一个",
    "一种",
    "不是",
    "没有",
    "可以",
    "自己",
    "我们",
    "他们",
    "这个",
    "那个",
    "什么",
    "怎么",
    "如果",
    "因为",
    "所以",
    "其实",
    "普通人",
}


def parse_generated_markdown(markdown: str) -> tuple[str, str, str]:
    lines = markdown.splitlines()
    title = ""
    digest = ""
    body_lines: list[str] = []
    in_body = False

    for line in lines:
        if not title and line.startswith("# "):
            title = line[2:].strip()
            continue
        if not digest and line.startswith("> 摘要："):
            digest = line[len("> 摘要：") :].strip()
            continue
        if line.strip() == "## 正文":
            in_body = True
            continue
        if line.strip().startswith("## 适合插图的位置"):
            break
        if in_body:
            body_lines.append(line)

    if not title:
        raise RuntimeError("Markdown 中没有找到一级标题：# 标题")
    return title, digest, "\n".join(body_lines).strip()


def load_library(path: Path | None) -> list[Article]:
    if path is None or not path.exists():
        return []
    try:
        raw_items = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise RuntimeError(f"推荐阅读 JSON 无法解析：{error}") from error
    if not isinstance(raw_items, list):
        raise RuntimeError("推荐阅读 JSON 顶层必须是数组。")
    return [normalize_article(item) for item in raw_items if isinstance(item, dict)]


def save_library(path: Path, items: list[Article]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def normalize_article(raw_item: dict[str, Any]) -> Article:
    tags = raw_item.get("tags", [])
    if isinstance(tags, str):
        tags = [tag.strip() for tag in tags.split(",") if tag.strip()]
    if not isinstance(tags, list):
        tags = []
    return {
        "title": str(raw_item.get("title", "")).strip(),
        "url": str(raw_item.get("url", "")).strip(),
        "description": str(raw_item.get("description", "")).strip(),
        "tags": [str(tag).strip() for tag in tags if str(tag).strip()],
        "published_at": str(raw_item.get("published_at", "")).strip(),
    }


def append_or_update_article(items: list[Article], article: Article) -> list[Article]:
    normalized = normalize_article(article)
    if not normalized["title"] or not normalized["url"]:
        raise RuntimeError("入库文章必须包含 title 和 url。")
    updated: list[Article] = []
    inserted = False
    for item in items:
        if item.get("url") == normalized["url"]:
            updated.append(normalized)
            inserted = True
        else:
            updated.append(item)
    if not inserted:
        updated.insert(0, normalized)
    return updated


def keywords(text: str, limit: int = 40) -> set[str]:
    words = re.findall(r"[\u4e00-\u9fff]{2,}|[A-Za-z][A-Za-z0-9+-]{1,}", text)
    result: list[str] = []
    for word in words:
        normalized = word.lower()
        if normalized in STOP_WORDS:
            continue
        if normalized not in result:
            result.append(normalized)
        if len(result) >= limit:
            break
    return set(result)


def score_article(current_title: str, current_digest: str, current_body: str, item: Article) -> int:
    haystack = " ".join(
        [
            str(item.get("title", "")),
            str(item.get("description", "")),
            " ".join(str(tag) for tag in item.get("tags", [])),
        ]
    )
    current_tags = keywords(current_title + " " + current_digest, 20)
    body_tags = keywords(current_body, 80)
    item_tags = set(str(tag).lower() for tag in item.get("tags", []))
    item_words = keywords(haystack, 50)

    score = 0
    score += len(current_tags & item_tags) * 12
    score += len(current_tags & item_words) * 8
    score += len(body_tags & item_tags) * 5
    score += len(body_tags & item_words) * 2

    published_at = str(item.get("published_at", ""))
    if published_at:
        try:
            published_date = dt.date.fromisoformat(published_at)
        except ValueError:
            published_date = None
        if published_date:
            days = (dt.date.today() - published_date).days
            if days <= 90:
                score += 6
            elif days <= 365:
                score += 3
    return score


def select_recommendations(
    title: str,
    digest: str,
    body: str,
    library: list[Article],
    limit: int,
) -> list[dict[str, str]]:
    if limit <= 0:
        return []
    scored: list[tuple[int, int, Article]] = []
    for index, item in enumerate(library):
        if not item.get("title") or not item.get("url"):
            continue
        if item.get("title") == title:
            continue
        scored.append((score_article(title, digest, body, item), -index, item))
    scored.sort(reverse=True)
    selected = [item for score, _, item in scored if score > 0][:limit]
    if len(selected) < limit:
        selected_urls = {item["url"] for item in selected}
        for item in library:
            if len(selected) >= limit:
                break
            if not item.get("title") or not item.get("url") or item["url"] in selected_urls or item.get("title") == title:
                continue
            selected.append(item)
            selected_urls.add(item["url"])
    return [
        {
            "title": str(item.get("title", "")),
            "url": str(item.get("url", "")),
            "description": str(item.get("description", "")),
        }
        for item in selected
    ]
