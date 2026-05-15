"""Inline HTML themes for WeChat article rendering."""

from __future__ import annotations

import html


THEMES = {"calm_editorial"}


def validate_theme(name: str) -> str:
    if name not in THEMES:
        choices = "、".join(sorted(THEMES))
        raise RuntimeError(f"未知排版主题：{name}。可选主题：{choices}")
    return name


def article(content: str, theme: str) -> str:
    validate_theme(theme)
    return (
        '<section style="background:#FDFBF7;padding:20px 14px;">'
        '<section style="max-width:680px;margin:0 auto;padding:0 2px;'
        "font-family:-apple-system,BlinkMacSystemFont,'Helvetica Neue','PingFang SC','Microsoft YaHei',sans-serif;"
        f'color:#2C2C2C;font-size:16px;line-height:1.8;">{content}</section></section>'
    )


def paragraph(content: str, theme: str) -> str:
    validate_theme(theme)
    return (
        '<p style="margin:0 0 24px;color:#2C2C2C;line-height:1.8;font-size:16px;'
        f'letter-spacing:0.2px;text-align:justify;">{content}</p>'
    )


def list_open(kind: str, theme: str) -> str:
    validate_theme(theme)
    return (
        f'<{kind} style="margin:8px 0 24px;padding-left:1.3em;color:#2C2C2C;'
        'line-height:1.8;font-size:16px;letter-spacing:0.2px;">'
    )


def blockquote(content: str, theme: str) -> str:
    validate_theme(theme)
    return (
        '<blockquote style="margin:32px 0;padding:22px 22px 22px 28px;background:#F3E5E0;'
        'border-left:4px solid #B45F4D;border-radius:0 8px 8px 0;color:#2C2C2C;'
        'line-height:1.8;font-size:16px;box-sizing:border-box;">'
        "<p style=\"margin:0;font-family:'Songti SC','STSong',serif;\">"
        f"{content}</p></blockquote>"
    )


def h2(text: str, theme: str) -> str:
    validate_theme(theme)
    escaped = html.escape(text)
    return (
        '<section style="margin:48px 0 24px;padding-left:16px;border-left:4px solid #B45F4D;">'
        "<h2 style=\"font-family:'Songti SC','STSong',serif;margin:0;color:#2C2C2C;"
        f'font-size:22px;line-height:1.5;font-weight:700;">{escaped}</h2></section>'
    )


def h3(text: str, theme: str) -> str:
    validate_theme(theme)
    escaped = html.escape(text)
    return (
        "<h3 style=\"font-family:'Songti SC','STSong',serif;margin:32px 0 16px;color:#2C2C2C;"
        f'font-size:18px;line-height:1.5;font-weight:600;">{escaped}</h3>'
    )


def image(url: str, theme: str) -> str:
    validate_theme(theme)
    escaped = html.escape(url, quote=True)
    return (
        '<section style="margin:32px 0;padding:14px;background:#FFFFFF;border:1px solid #E8E2D9;'
        'border-radius:8px;box-sizing:border-box;">'
        f'<img src="{escaped}" style="display:block;width:100%;height:auto;border-radius:4px;margin:0;"/>'
        "</section>"
    )


def divider(theme: str) -> str:
    validate_theme(theme)
    return (
        '<section style="text-align:center;margin:44px 0;">'
        '<span style="display:inline-block;width:48px;height:1px;background:#E8E2D9;vertical-align:middle;"></span>'
        '<span style="display:inline-block;width:6px;height:6px;background:#B45F4D;border-radius:50%;margin:0 14px;vertical-align:middle;"></span>'
        '<span style="display:inline-block;width:48px;height:1px;background:#E8E2D9;vertical-align:middle;"></span>'
        "</section>"
    )


def recommendation_footer(items: list[dict[str, str]], theme: str) -> str:
    validate_theme(theme)
    links: list[str] = []
    valid_items = [item for item in items if item.get("title", "").strip() and item.get("url", "").strip()]
    for index, item in enumerate(valid_items):
        title = html.escape(item.get("title", "").strip())
        url = html.escape(item.get("url", "").strip(), quote=True)
        description = html.escape(item.get("description", "").strip())
        border = "border-bottom:1px solid #F3E5E0;" if index < len(valid_items) - 1 else ""
        summary = (
            f'<p style="font-size:13px;color:#666666;line-height:1.5;margin:4px 0 0;">{description}</p>'
            if description
            else ""
        )
        links.append(
            f'<a href="{url}" style="display:block;text-decoration:none;padding:15px 0;{border}">'
            f'<p style="font-size:15px;color:#2C2C2C;line-height:1.5;margin:0;font-weight:600;">{title}</p>'
            f"{summary}</a>"
        )

    if not links:
        return ""
    return (
        '<section style="margin:48px 0 0;padding:30px 22px;background:#FFFFFF;border:1px solid #E8E2D9;'
        'border-radius:8px;box-sizing:border-box;">'
        "<h3 style=\"font-family:'Songti SC','STSong',serif;font-size:18px;font-weight:700;"
        'color:#2C2C2C;margin:0 0 16px;text-align:center;">推荐阅读</h3>'
        '<section style="width:30px;height:2px;background:#B45F4D;margin:0 auto 18px;"></section>'
        f'{"".join(links)}</section>'
    )
