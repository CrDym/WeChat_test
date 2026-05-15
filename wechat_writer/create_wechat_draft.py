#!/usr/bin/env python3
"""Create a WeChat Official Account draft from a generated Markdown file."""

from __future__ import annotations

import argparse
import html
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import themes
from recommendations import load_library, parse_generated_markdown, select_recommendations
from wechat_api import create_draft, get_access_token, upload_cover_image, upload_inline_image


ROOT = Path(__file__).resolve().parent
DEFAULT_RECOMMENDATIONS = ROOT / "recommendations.json"


def parse_markdown(markdown: str) -> tuple[str, str, str]:
    return parse_generated_markdown(markdown)


def load_recommendations(path: Path | None, limit: int, title: str = "", digest: str = "", body: str = "") -> list[dict[str, str]]:
    if path is None:
        return []
    library = load_library(path)
    return select_recommendations(title, digest, body, library, limit)


def insert_inline_images_markdown(markdown: str, image_urls: list[str]) -> str:
    if not image_urls:
        return markdown

    image_iter = iter(image_urls)
    lines: list[str] = []
    inserted_any = False
    for raw_line in markdown.splitlines():
        lines.append(raw_line)
        if raw_line.strip().startswith("## "):
            try:
                image_url = next(image_iter)
            except StopIteration:
                continue
            lines.extend(["", f"![]({image_url})", ""])
            inserted_any = True

    remaining = list(image_iter)
    if remaining:
        if inserted_any:
            lines.append("")
        for image_url in remaining:
            lines.extend([f"![]({image_url})", ""])
    return "\n".join(lines).rstrip() + "\n"


def append_recommendation_markdown(markdown: str, recommendations: list[dict[str, str]]) -> str:
    if not recommendations:
        return markdown
    lines = [markdown.rstrip(), "", "---", "", "## 推荐阅读", ""]
    for item in recommendations:
        title = item.get("title", "").strip()
        url = item.get("url", "").strip()
        description = item.get("description", "").strip()
        if not title or not url:
            continue
        lines.append(f"- [{title}]({url})")
        if description:
            lines.append(f"  {description}")
    return "\n".join(lines).rstrip() + "\n"


def format_with_md2weixin(markdown: str, image_urls: list[str], theme: str, font: str, recommendations: list[dict[str, str]]) -> str:
    markdown_with_images = insert_inline_images_markdown(markdown, image_urls)
    formatted_markdown = append_recommendation_markdown(markdown_with_images, recommendations)
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False) as temp_file:
        temp_file.write(formatted_markdown)
        temp_path = Path(temp_file.name)

    try:
        result = subprocess.run(
            ["npx", "--yes", "md2weixin", str(temp_path), "--theme", theme, "--font", font],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(f"md2weixin 执行失败：{error}") from error
    finally:
        temp_path.unlink(missing_ok=True)

    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"md2weixin 排版失败：{detail}")
    html_output = result.stdout.strip()
    if not html_output:
        raise RuntimeError("md2weixin 没有输出 HTML。")
    return compress_wechat_html(html_output)


def markdown_to_wechat_html(
    markdown: str,
    image_urls: list[str],
    theme: str = "calm_editorial",
    recommendations: list[dict[str, str]] | None = None,
) -> str:
    themes.validate_theme(theme)
    image_iter = iter(image_urls)
    html_lines: list[str] = []
    list_type: str | None = None
    paragraph: list[str] = []

    def flush_paragraph() -> None:
        nonlocal paragraph
        if paragraph:
            text = "<br/>".join(format_inline(part.strip()) for part in paragraph if part.strip())
            if text:
                html_lines.append(paragraph_tag(text, theme))
        paragraph = []

    def close_list() -> None:
        nonlocal list_type
        if list_type:
            html_lines.append(f"</{list_type}>")
            list_type = None

    def open_list(kind: str) -> None:
        nonlocal list_type
        if list_type == kind:
            return
        close_list()
        html_lines.append(list_open_tag(kind, theme))
        list_type = kind

    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped:
            flush_paragraph()
            close_list()
            continue

        if stripped.startswith("## 封面图提示词") or stripped.startswith("## 适合插图的位置"):
            flush_paragraph()
            close_list()
            break
        if "图片提示词：" in stripped or stripped.startswith("位置："):
            continue

        if stripped.startswith("## "):
            flush_paragraph()
            close_list()
            html_lines.append(section_heading(stripped[3:].strip(), theme))
            maybe_insert_image(html_lines, image_iter, theme)
            continue
        if stripped.startswith("### "):
            flush_paragraph()
            close_list()
            html_lines.append(themes.h3(stripped[4:].strip(), theme))
            continue
        if stripped.startswith("- "):
            flush_paragraph()
            open_list("ul")
            html_lines.append(f"<li>{format_inline(stripped[2:].strip())}</li>")
            continue
        ordered_match = re.match(r"^\d+[.、]\s*(.+)", stripped)
        if ordered_match:
            flush_paragraph()
            open_list("ol")
            html_lines.append(f"<li>{format_inline(ordered_match.group(1).strip())}</li>")
            continue
        if stripped.startswith("> "):
            flush_paragraph()
            close_list()
            html_lines.append(blockquote_tag(format_inline(stripped[2:].strip()), theme))
            continue

        close_list()
        paragraph.append(stripped)

    flush_paragraph()
    close_list()
    for image_url in image_iter:
        html_lines.append(image_tag(image_url, theme))
    if recommendations:
        html_lines.append(themes.divider(theme))
        html_lines.append(themes.recommendation_footer(recommendations, theme))
    content = "".join(html_lines)
    return compress_wechat_html(wrap_article(content, theme))


def maybe_insert_image(html_lines: list[str], image_iter: Iterator[str], theme: str) -> None:
    try:
        image_url = next(image_iter)
    except StopIteration:
        return
    html_lines.append(image_tag(image_url, theme))


def image_tag(image_url: str, theme: str) -> str:
    return themes.image(image_url, theme)


def paragraph_tag(content: str, theme: str) -> str:
    return themes.paragraph(content, theme)


def list_open_tag(kind: str, theme: str) -> str:
    return themes.list_open(kind, theme)


def blockquote_tag(content: str, theme: str) -> str:
    return themes.blockquote(content, theme)


def section_heading(text: str, theme: str) -> str:
    return themes.h2(text, theme)


def wrap_article(content: str, theme: str) -> str:
    return themes.article(content, theme)


def compress_wechat_html(content: str) -> str:
    return re.sub(r">\s+<", "><", content.strip())


def format_inline(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    return escaped


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a WeChat Official Account draft from Markdown.")
    parser.add_argument("markdown_file", type=Path, help="generate.py 输出的 Markdown 文件")
    parser.add_argument("--cover", required=True, type=Path, help="封面图路径，上传为永久素材")
    parser.add_argument("--inline-image", action="append", default=[], type=Path, help="正文配图路径，可重复传入")
    parser.add_argument("--app-id", default=os.getenv("WECHAT_APP_ID"), help="公众号 AppID，也可用 WECHAT_APP_ID")
    parser.add_argument("--app-secret", default=os.getenv("WECHAT_APP_SECRET"), help="公众号 AppSecret，也可用 WECHAT_APP_SECRET")
    parser.add_argument("--author", default="", help="作者名")
    parser.add_argument("--source-url", default="", help="原文链接")
    parser.add_argument("--open-comment", action="store_true", help="开启留言")
    parser.add_argument("--fans-only-comment", action="store_true", help="仅粉丝可留言")
    parser.add_argument("--html-out", type=Path, help="可选：保存将提交到微信的 HTML")
    parser.add_argument("--formatter", choices=["builtin", "md2weixin"], default="md2weixin", help="HTML 排版器，默认 md2weixin")
    parser.add_argument("--theme", default="chazi", help="排版主题，md2weixin 默认 chazi；builtin 可用 calm_editorial")
    parser.add_argument("--font", default="cx", choices=["cx", "no-cx"], help="md2weixin 字体模式")
    parser.add_argument("--recommendations", type=Path, default=DEFAULT_RECOMMENDATIONS, help="推荐阅读 JSON 文件路径；默认 recommendations.json")
    parser.add_argument("--recommendation-limit", type=int, default=4, help="推荐阅读数量上限")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.app_id or not args.app_secret:
        print("缺少公众号凭据：请设置 WECHAT_APP_ID / WECHAT_APP_SECRET，或传 --app-id / --app-secret。", file=sys.stderr)
        return 1

    try:
        markdown = args.markdown_file.read_text(encoding="utf-8")
        title, digest, body_markdown = parse_markdown(markdown)
        recommendations = load_recommendations(args.recommendations, args.recommendation_limit, title, digest, body_markdown)

        access_token = get_access_token(args.app_id, args.app_secret)
        print("access_token 已获取。")

        thumb_media_id = upload_cover_image(access_token, args.cover)
        print(f"封面图已上传：{thumb_media_id}")

        inline_urls = []
        for image_path in args.inline_image:
            image_url = upload_inline_image(access_token, image_path)
            inline_urls.append(image_url)
            print(f"正文图已上传：{image_url}")

        if args.formatter == "md2weixin":
            content_html = format_with_md2weixin(body_markdown, inline_urls, args.theme, args.font, recommendations)
        else:
            content_html = markdown_to_wechat_html(body_markdown, inline_urls, args.theme, recommendations)
        if args.html_out:
            args.html_out.parent.mkdir(parents=True, exist_ok=True)
            args.html_out.write_text(content_html, encoding="utf-8")
            print(f"HTML 已保存：{args.html_out}")

        media_id = create_draft(
            access_token,
            title=title,
            content=content_html,
            thumb_media_id=thumb_media_id,
            digest=digest,
            author=args.author,
            content_source_url=args.source_url,
            need_open_comment=1 if args.open_comment else 0,
            only_fans_can_comment=1 if args.fans_only_comment else 0,
        )
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    except OSError as error:
        print(f"读取文件失败：{error}", file=sys.stderr)
        return 1

    print(f"微信草稿已创建，media_id：{media_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
