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
STYLE_DIR = ROOT / "style"
DEFAULT_AUTHOR_STYLE = STYLE_DIR / "author_style.md"
DEFAULT_BANNED_PHRASES = STYLE_DIR / "banned_phrases.txt"
DEFAULT_FEW_SHOT_EXAMPLES = STYLE_DIR / "few_shot_examples.md"
DEFAULT_EDITORIAL_RUBRIC = STYLE_DIR / "editorial_rubric.md"
OUTPUT_DIR = ROOT / "output"
DEFAULT_MODEL = "archi-openai/gpt-5.5"
MIN_BODY_CHARS = 2000
AI_PHRASES = [
    "首先",
    "其次",
    "总之",
    "综上",
    "值得注意的是",
    "在当今时代",
    "随着科技发展",
    "不可否认",
    "显著提升",
    "赋能",
    "闭环",
    "底层逻辑",
    "希望这篇文章对你有帮助",
    "本文由 AI 辅助生成",
]


def read_optional_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").strip()


def load_author_style(author_style: Path, banned_phrases: Path, few_shot_examples: Path, editorial_rubric: Path) -> str:
    sections: list[str] = []
    style_text = read_optional_text(author_style)
    if style_text:
        sections.append("【作者风格档案】\n" + style_text)

    banned_text = read_optional_text(banned_phrases)
    if banned_text:
        sections.append("【永久禁用表达】\n" + banned_text)

    examples_text = read_optional_text(few_shot_examples)
    if examples_text:
        sections.append("【风格改写样例】\n" + examples_text)

    rubric_text = read_optional_text(editorial_rubric)
    if rubric_text:
        sections.append("【文章质量评分标准】\n" + rubric_text)

    if not sections:
        return "- 保持像真人作者写作：具体、克制、有场景，不要像 AI 总结。"
    return "\n\n".join(sections)


def load_banned_phrases(path: Path) -> list[str]:
    phrases = AI_PHRASES.copy()
    text = read_optional_text(path)
    for line in text.splitlines():
        phrase = line.strip()
        if phrase and not phrase.startswith("#") and phrase not in phrases:
            phrases.append(phrase)
    return phrases


def slugify(value: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|\s]+", "-", value.strip())
    cleaned = cleaned.strip("-._")
    return cleaned[:80] or "wechat-article"


def build_prompt(topic: str, style: str, audience: str, word_count: int, author_style: str) -> str:
    template = PROMPT_FILE.read_text(encoding="utf-8")
    return template.format(
        topic=topic,
        style=style,
        audience=audience,
        word_count=word_count,
        author_style=author_style,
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


def body_text(markdown: str) -> str:
    if "## 正文" not in markdown:
        return markdown
    body = markdown.split("## 正文", 1)[1]
    if "## 适合插图的位置" in body:
        body = body.split("## 适合插图的位置", 1)[0]
    return body.strip()


def chinese_char_count(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def quality_issues(markdown: str, min_body_chars: int, banned_phrases: list[str]) -> list[str]:
    body = body_text(markdown)
    issues: list[str] = []
    count = chinese_char_count(body)
    if count < min_body_chars:
        issues.append(f"正文中文字符数只有 {count}，需要至少 {min_body_chars}")

    found = [phrase for phrase in banned_phrases if phrase in body]
    if found:
        issues.append("仍包含明显 AI 腔词：" + "、".join(found))

    formulaic_headers = re.findall(r"^##\s*(?:\d+[.、]|第[一二三四五六七八九十]+步|方法[一二三四五六七八九十])", body, re.M)
    if formulaic_headers:
        issues.append("正文小标题仍像模板清单")

    section_headers = re.findall(r"^##\s+\S+", body, re.M)
    if len(section_headers) < 5:
        issues.append(f"正文只有 {len(section_headers)} 个 Markdown 二级小标题，需要 5-7 个 `## 小标题`")
    return issues


def revise_article(markdown: str, issues: list[str], model: str, min_body_chars: int) -> str:
    prompt = f"""请重写下面这篇微信公众号 Markdown 草稿，解决这些问题：
{chr(10).join('- ' + issue for issue in issues)}

硬性要求：
- 保留 Markdown 结构：# 标题、> 摘要、## 封面图提示词、## 正文、## 适合插图的位置。
- 正文必须超过 {min_body_chars} 个中文字符。
- 正文必须包含 5-7 个 Markdown 二级小标题，每个小节用 `## 小标题` 开头。
- 不要写 AI 腔，不要用模板化小标题，不要写“本文由 AI 辅助生成”。
- 保留真人经验分享的语气，多写具体场景、反例、细节和取舍。
- 只输出重写后的 Markdown。

原稿：
{markdown}
"""
    return call_openai_compatible(prompt, model)


def save_outputs(topic: str, content: str) -> Path:
    date = dt.date.today().isoformat()
    archive_dir = OUTPUT_DIR / f"{date}-{slugify(topic)}"
    archive_dir.mkdir(parents=True, exist_ok=True)
    path = archive_dir / "article.md"
    path.write_text(content + "\n", encoding="utf-8")
    return path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a WeChat Official Account article draft.")
    parser.add_argument("topic", help="文章主题，例如：普通人如何用AI提高工作效率")
    parser.add_argument("--style", default="实用、轻松、有案例", help="文章风格")
    parser.add_argument("--audience", default="微信公众号读者", help="目标读者")
    parser.add_argument("--word-count", type=int, default=2400, help="目标字数，建议 2000 以上")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="opencode 模型，格式 provider/model")
    parser.add_argument("--max-revisions", type=int, default=1, help="质量检查不通过时自动重写次数")
    parser.add_argument("--author-style", type=Path, default=DEFAULT_AUTHOR_STYLE, help="作者风格档案路径")
    parser.add_argument("--banned-phrases", type=Path, default=DEFAULT_BANNED_PHRASES, help="禁用表达文件路径")
    parser.add_argument("--few-shot-examples", type=Path, default=DEFAULT_FEW_SHOT_EXAMPLES, help="风格改写样例路径")
    parser.add_argument("--editorial-rubric", type=Path, default=DEFAULT_EDITORIAL_RUBRIC, help="文章质量评分标准路径")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    author_style = load_author_style(args.author_style, args.banned_phrases, args.few_shot_examples, args.editorial_rubric)
    banned_phrases = load_banned_phrases(args.banned_phrases)
    prompt = build_prompt(args.topic, args.style, args.audience, args.word_count, author_style)

    try:
        content = call_openai_compatible(prompt, args.model)
        min_body_chars = max(MIN_BODY_CHARS, args.word_count)
        for _ in range(max(args.max_revisions, 0)):
            issues = quality_issues(content, min_body_chars, banned_phrases)
            if not issues:
                break
            print("文章质量检查未通过，自动重写：" + "；".join(issues))
            content = revise_article(content, issues, args.model, min_body_chars)

        final_issues = quality_issues(content, min_body_chars, banned_phrases)
        if final_issues:
            print("警告：文章仍有质量问题：" + "；".join(final_issues), file=sys.stderr)
        output_path = save_outputs(args.topic, content)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1

    print(f"已生成：{output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
