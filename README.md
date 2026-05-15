# WeChat Writer

> A lightweight local pipeline for generating WeChat Official Account drafts with consistent author voice, realistic images, polished `md2weixin` formatting, and official WeChat draft creation.

WeChat Writer is intentionally **not** a full publishing system. It keeps the workflow local and review-first: generate the article, generate images, create a WeChat draft, then publish manually from the WeChat backend.

## Highlights

- **Consistent author voice** via reusable style files, banned phrase rules, few-shot examples, and an editorial rubric.
- **Long-form Chinese article generation** using the local OpenCode provider cache and `archi-openai/gpt-5.5`.
- **Realistic cover/body images** through `archi-openai/gpt-image-2`.
- **Beautiful WeChat formatting** through `md2weixin` with the `chazi` theme.
- **Official WeChat draft API support** for cover upload, body image upload, and draft creation.
- **Automatic recommended reading** selected from a local article library.
- **Per-article archives** under `wechat_writer/output/YYYY-MM-DD-题目/`.
- **Project-local OpenCode skill** at `.opencode/skills/wechat-writer/SKILL.md`.

## Project Structure

```text
wechat_writer/
├── generate.py                  # Generate article Markdown
├── generate_image.py            # Generate one realistic image
├── extract_image_prompts.py     # Extract cover/body image prompts from Markdown
├── create_wechat_draft.py       # Upload assets and create WeChat draft
├── update_recommendations.py    # Add published article URL to recommendation library
├── recommendations.json         # Local recommended-reading library
├── prompts/article_prompt.txt   # Main article prompt
├── style/                       # Persistent author voice assets
└── output/                      # Generated archives, gitignored
```

## Requirements

- Python 3.8+
- Node.js / `npx` for `md2weixin`
- Local OpenCode provider cache:

```text
~/.config/opencode/cache/archi-providers.json
```

- For WeChat draft upload:
  - Official Account `AppID`
  - Official Account `AppSecret`
  - Current machine public IP added to the WeChat backend whitelist

No OpenAI key is stored in this repository. The scripts read OpenCode provider configuration locally.

## Quick Start

Run commands from `wechat_writer/` unless paths are explicitly shown from the repository root.

### 1. Generate an article

```bash
python3 generate.py "大家都在骂消费主义，但普通人为什么还是想买点好的？" \
  --style "像朋友认真聊一件小事，具体、克制、有生活细节" \
  --audience "普通微信公众号读者" \
  --word-count 2600
```

Output:

```text
output/YYYY-MM-DD-题目/article.md
```

### 2. Extract image prompts

```bash
python3 extract_image_prompts.py output/YYYY-MM-DD-题目/article.md --kind cover
python3 extract_image_prompts.py output/YYYY-MM-DD-题目/article.md --kind inline
```

### 3. Generate cover and body images

```bash
python3 generate_image.py "封面图提示词" \
  --quality high \
  --size 1536x1024 \
  --output-dir output/YYYY-MM-DD-题目/images

python3 generate_image.py "正文图提示词" \
  --quality high \
  --size 1536x1024 \
  --output-dir output/YYYY-MM-DD-题目/images
```

Rename images if desired:

```text
images/cover.png
images/body-1.png
images/body-2.png
```

### 4. Create a WeChat draft

```bash
export WECHAT_APP_ID="your-app-id"
export WECHAT_APP_SECRET="your-app-secret"

python3 create_wechat_draft.py output/YYYY-MM-DD-题目/article.md \
  --cover output/YYYY-MM-DD-题目/images/cover.png \
  --inline-image output/YYYY-MM-DD-题目/images/body-1.png \
  --inline-image output/YYYY-MM-DD-题目/images/body-2.png \
  --formatter md2weixin \
  --theme chazi \
  --font cx \
  --recommendations recommendations.json \
  --html-out output/YYYY-MM-DD-题目/draft.html
```

The script creates a WeChat draft and prints its `media_id`. Publishing remains manual.

## Author Voice System

The generator loads these files by default:

```text
wechat_writer/style/author_style.md
wechat_writer/style/banned_phrases.txt
wechat_writer/style/few_shot_examples.md
wechat_writer/style/editorial_rubric.md
```

This keeps generated articles closer to a stable human voice instead of generic AI copy.

## Recommended Reading

`wechat_writer/recommendations.json` stores previously published articles:

```json
[
  {
    "title": "历史文章标题",
    "url": "https://mp.weixin.qq.com/s/xxx",
    "description": "一句话说明",
    "tags": ["生活", "消费"],
    "published_at": "2026-05-14"
  }
]
```

After publishing manually, add the final URL back into the library:

```bash
python3 update_recommendations.py \
  --markdown output/YYYY-MM-DD-题目/article.md \
  --url "https://mp.weixin.qq.com/s/xxx" \
  --tags "生活,消费,普通人"
```

Future drafts automatically select related articles by title, digest, body keywords, tags, and recency.

## Verification

```bash
python3 -m py_compile \
  generate.py \
  generate_image.py \
  extract_image_prompts.py \
  create_wechat_draft.py \
  recommendations.py \
  update_recommendations.py
```

## Safety Notes

- Do not commit `.env`, generated output, or WeChat credentials.
- `wechat_writer/output/` is ignored by Git.
- Draft creation uses official WeChat APIs, but final publish should be done manually after preview.
- If WeChat returns `40164 invalid ip`, add the current public IP to the Official Account backend whitelist.

## License

No license has been declared yet.
