---
name: wechat-writer
description: Use when generating, formatting, illustrating, or uploading WeChat Official Account drafts with this repo's `wechat_writer` pipeline. Covers topic-to-draft flow, style constraints, image generation, md2weixin formatting, recommendations, and post-publish archiving.
---

# WeChat Writer Workflow

Use this skill for requests like:

- “以 X 为话题写一篇，上传草稿”
- “生成公众号文章/图片/草稿”
- “把这篇文章重新排版成公众号草稿”
- “更新推荐阅读/发布后入库”

## Safety Rules

- Never publish automatically. Only create WeChat drafts for manual review.
- Never write `WECHAT_APP_ID` / `WECHAT_APP_SECRET` into repo files, `.env`, docs, or logs.
- If credentials are already available in the session, use them only as process env/CLI args and do not echo them.
- Do not modify global OpenCode/opencode config unless the user explicitly asks and reconfirms.
- Generated output under `wechat_writer/output/` is gitignored; keep secrets out anyway.

## Defaults

- Text model: `archi-openai/gpt-5.5` via `wechat_writer/opencode_config.py`.
- Image model: `archi-openai/gpt-image-2`.
- Formatter: `md2weixin` through `npx --yes md2weixin`.
- Theme: `chazi`.
- Font: `cx`.
- Archive layout: `wechat_writer/output/YYYY-MM-DD-题目/`.

## Full Draft Flow

Run commands from repo root unless noted.

### 1. Generate article

```bash
python3 wechat_writer/generate.py "文章主题" \
  --style "像朋友认真聊一件小事，具体、克制、有生活细节" \
  --audience "目标读者" \
  --word-count 2600 \
  --max-revisions 1
```

Expected output:

```text
wechat_writer/output/YYYY-MM-DD-题目/article.md
```

Quality expectations:

- 5-7 `## 小标题` sections.
- Body length ≥ requested word count / `MIN_BODY_CHARS`.
- Avoid banned AI phrases from `wechat_writer/style/banned_phrases.txt`.
- Paragraphs should mostly be 2-4 sentences; one-sentence paragraphs should be rare and deliberate.

### 2. Extract image prompts

```bash
python3 wechat_writer/extract_image_prompts.py \
  "wechat_writer/output/YYYY-MM-DD-题目/article.md" \
  --kind cover

python3 wechat_writer/extract_image_prompts.py \
  "wechat_writer/output/YYYY-MM-DD-题目/article.md" \
  --kind inline
```

The generated article contains:

- `## 封面图提示词` — one cover prompt.
- `## 适合插图的位置` — usually 2-3 body image prompts.

### 3. Generate cover and body images

Put all images under the same archive folder:

```bash
python3 wechat_writer/generate_image.py "封面图提示词" \
  --quality high \
  --size 1536x1024 \
  --output-dir "wechat_writer/output/YYYY-MM-DD-题目/images"

python3 wechat_writer/generate_image.py "正文图提示词 1" \
  --quality high \
  --size 1536x1024 \
  --output-dir "wechat_writer/output/YYYY-MM-DD-题目/images"
```

Rename is optional but helpful:

```text
images/cover.png
images/body-1.png
images/body-2.png
images/body-3.png
```

If not renamed, use exact generated paths from command output.

### 4. Create local HTML preview

Before uploading, build a preview via the same draft command using `--html-out`; this also verifies `md2weixin` works.

```bash
python3 wechat_writer/create_wechat_draft.py \
  "wechat_writer/output/YYYY-MM-DD-题目/article.md" \
  --cover "wechat_writer/output/YYYY-MM-DD-题目/images/cover.png" \
  --inline-image "wechat_writer/output/YYYY-MM-DD-题目/images/body-1.png" \
  --inline-image "wechat_writer/output/YYYY-MM-DD-题目/images/body-2.png" \
  --formatter md2weixin \
  --theme chazi \
  --font cx \
  --html-out "wechat_writer/output/YYYY-MM-DD-题目/draft.html"
```

Note: this command creates a WeChat draft if credentials are present. For offline-only preview, use a direct Python call to `format_with_md2weixin` or run only after the user wants upload.

### 5. Upload WeChat draft

Use official API draft creation only. Required:

- `WECHAT_APP_ID`
- `WECHAT_APP_SECRET`
- Current machine public IP whitelisted in WeChat backend.

```bash
WECHAT_APP_ID="..." WECHAT_APP_SECRET="..." \
python3 wechat_writer/create_wechat_draft.py \
  "wechat_writer/output/YYYY-MM-DD-题目/article.md" \
  --cover "wechat_writer/output/YYYY-MM-DD-题目/images/cover.png" \
  --inline-image "wechat_writer/output/YYYY-MM-DD-题目/images/body-1.png" \
  --inline-image "wechat_writer/output/YYYY-MM-DD-题目/images/body-2.png" \
  --formatter md2weixin \
  --theme chazi \
  --font cx \
  --recommendations wechat_writer/recommendations.json \
  --html-out "wechat_writer/output/YYYY-MM-DD-题目/draft.html"
```

The script:

- Uploads cover via permanent material API.
- Uploads body images via `uploadimg`.
- Inserts uploaded body-image URLs into Markdown before `md2weixin` rendering.
- Auto-selects related recommendations from `recommendations.json`.
- Creates a draft and prints `media_id`.

## Recommendation Library

`wechat_writer/recommendations.json` stores published articles.

After an article is manually published, add the final URL:

```bash
python3 wechat_writer/update_recommendations.py \
  --markdown "wechat_writer/output/YYYY-MM-DD-题目/article.md" \
  --url "https://mp.weixin.qq.com/s/xxx" \
  --tags "生活,消费,普通人"
```

Draft creation automatically selects related articles by title, digest, body keywords, tags, and recency.

## Verification Checklist

For implementation changes:

```bash
python3 -m py_compile \
  wechat_writer/generate.py \
  wechat_writer/generate_image.py \
  wechat_writer/create_wechat_draft.py \
  wechat_writer/extract_image_prompts.py \
  wechat_writer/recommendations.py \
  wechat_writer/update_recommendations.py
```

For article generation:

- Confirm `quality_issues(...)` returns no issues.
- Confirm `extract_image_prompts.py --kind inline` returns 2-3 prompts.
- Confirm draft HTML contains `<img` entries for body images when `--inline-image` is used.
- Confirm WeChat draft command prints a final `media_id`.

## Common Failures

- Missing credentials: set env vars or pass `--app-id` / `--app-secret`; never persist them.
- WeChat `40164 invalid ip`: whitelist current public IP in WeChat backend.
- Body images missing: ensure body images were generated and passed with repeated `--inline-image` args.
- Bad layout: use `--formatter md2weixin --theme chazi --font cx`.
- Too many one-line paragraphs: tune `wechat_writer/prompts/article_prompt.txt`, not the formatter.

## Files to Know

- `wechat_writer/generate.py` — article generation and quality checks.
- `wechat_writer/prompts/article_prompt.txt` — core writing prompt.
- `wechat_writer/generate_image.py` — one-image generation.
- `wechat_writer/extract_image_prompts.py` — cover/body prompt extraction.
- `wechat_writer/create_wechat_draft.py` — upload, formatting, draft creation.
- `wechat_writer/wechat_api.py` — official WeChat API client.
- `wechat_writer/recommendations.py` — recommendation selection.
- `wechat_writer/update_recommendations.py` — post-publish library update.
- `wechat_writer/style/` — persistent author voice files.
