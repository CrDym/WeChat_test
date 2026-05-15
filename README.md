# WeChat Writer

> 一个轻量级本地公众号创作流水线：生成文章、生成真实风格图片、用 `md2weixin` 排版，并通过微信公众号官方 API 创建草稿。

WeChat Writer 不是完整的发布系统，也不会自动群发文章。它更适合个人或小团队使用：本地生成内容和图片，创建微信公众号草稿，最后在公众号后台人工预览和发布。

## 项目亮点

- **稳定作者风格**：通过作者风格档案、禁用词、few-shot 样例和评分标准减少 AI 味。
- **长文生成**：读取本机 OpenCode provider 配置，默认使用 `archi-openai/gpt-5.5`。
- **真实风格图片**：默认使用 `archi-openai/gpt-image-2` 生成封面图和正文图。
- **公众号排版**：接入 `md2weixin`，默认主题 `chazi`，适配微信公众号 HTML。
- **官方草稿 API**：支持上传封面图、正文图，并创建微信公众号草稿。
- **推荐阅读**：从本地历史文章库自动选择相关文章追加到文末。
- **文章归档**：每篇文章按 `日期-题目` 独立归档，方便长期维护。
- **OpenCode Skill**：内置项目级 skill，沉淀完整工作流。

## 目录结构

```text
wechat_writer/
├── generate.py                  # 生成公众号文章 Markdown
├── generate_image.py            # 根据提示词生成单张真实风格图片
├── extract_image_prompts.py     # 从文章中提取封面图/正文图提示词
├── create_wechat_draft.py       # 上传素材并创建微信公众号草稿
├── update_recommendations.py    # 发布后把文章链接加入推荐阅读库
├── recommendations.json         # 本地推荐阅读文章库
├── prompts/article_prompt.txt   # 核心写作提示词
├── style/                       # 作者风格档案、禁用词和样例
└── output/                      # 生成结果目录，已被 gitignore 忽略
```

## 环境要求

- Python 3.8+
- Node.js / `npx`，用于运行 `md2weixin`
- 本机已有 OpenCode provider 缓存：

```text
~/.config/opencode/cache/archi-providers.json
```

如果需要创建微信公众号草稿，还需要：

- 公众号 `AppID`
- 公众号 `AppSecret`
- 当前机器公网 IP 已加入公众号后台 IP 白名单

项目不会在仓库里保存 OpenAI Key 或微信密钥。模型请求会读取本机 OpenCode provider 配置。

## 快速开始

以下命令默认在 `wechat_writer/` 目录中运行。

### 1. 生成文章

```bash
python3 generate.py "大家都在骂消费主义，但普通人为什么还是想买点好的？" \
  --style "像朋友认真聊一件小事，具体、克制、有生活细节" \
  --audience "普通微信公众号读者" \
  --word-count 2600
```

生成结果会保存到：

```text
output/YYYY-MM-DD-题目/article.md
```

### 2. 提取图片提示词

```bash
python3 extract_image_prompts.py output/YYYY-MM-DD-题目/article.md --kind cover
python3 extract_image_prompts.py output/YYYY-MM-DD-题目/article.md --kind inline
```

文章里会包含：

- `## 封面图提示词`：1 条封面图提示词
- `## 适合插图的位置`：通常 2-3 条正文图提示词

### 3. 生成封面图和正文图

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

可以按需把图片重命名为：

```text
images/cover.png
images/body-1.png
images/body-2.png
```

### 4. 创建微信公众号草稿

```bash
export WECHAT_APP_ID="你的公众号 AppID"
export WECHAT_APP_SECRET="你的公众号 AppSecret"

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

脚本会创建微信公众号草稿并输出草稿 `media_id`。最终发布仍建议在公众号后台人工确认。

## 作者风格系统

生成文章时默认加载这些长期风格文件：

```text
wechat_writer/style/author_style.md
wechat_writer/style/banned_phrases.txt
wechat_writer/style/few_shot_examples.md
wechat_writer/style/editorial_rubric.md
```

这些文件用于固定账号语气、减少 AI 腔、约束段落结构，并在生成后做基础质量检查。

## 推荐阅读

`wechat_writer/recommendations.json` 用来维护历史文章库：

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

文章正式发布后，可以把最终链接写回推荐阅读库：

```bash
python3 update_recommendations.py \
  --markdown output/YYYY-MM-DD-题目/article.md \
  --url "https://mp.weixin.qq.com/s/xxx" \
  --tags "生活,消费,普通人"
```

后续创建草稿时，脚本会根据当前文章标题、摘要、正文关键词、标签和发布时间自动选择相关旧文。

## OpenCode Skill

项目内置了一个本地 skill：

```text
.opencode/skills/wechat-writer/SKILL.md
```

它沉淀了完整的公众号创作流程，包括文章生成、图片生成、排版、推荐阅读、草稿上传和常见问题处理。

## 验证

```bash
python3 -m py_compile \
  generate.py \
  generate_image.py \
  extract_image_prompts.py \
  create_wechat_draft.py \
  recommendations.py \
  update_recommendations.py
```

## 安全说明

- 不要提交 `.env`、生成结果或微信密钥。
- `wechat_writer/output/` 已加入 `.gitignore`。
- 创建草稿使用微信公众号官方 API，但最终发布仍应人工确认。
- 如果微信接口返回 `40164 invalid ip`，需要把当前机器公网 IP 加入公众号后台白名单。

## License

暂未声明开源许可证。
