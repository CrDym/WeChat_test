# WeChat Writer Module Notes

> Main GitHub README: [`../README.md`](../README.md)

轻量级公众号文章生成脚本。它不单独配置 OpenAI API Key，而是读取本机 `opencode` 的 provider 缓存配置，然后直接调用 OpenAI-compatible API。

## 使用

```bash
python3 generate.py "普通人如何用AI提高工作效率"
```

生成真实风格图片：

```bash
python3 generate_image.py "真实办公室里，一位职场新人正在用电脑整理会议纪要，自然光，纪实摄影风格"
```

真实感优先时可以显式指定高质量：

```bash
python3 generate_image.py "你的图片提示词" --quality high --size 1536x1024
```

默认模型：

```text
archi-openai/gpt-5.5
```

配置来源：

```text
~/.config/opencode/cache/archi-providers.json
```

脚本会读取其中的 `archi-openai` provider，使用它的 `baseURL` 和 `apiKey`，实际请求模型为 `gpt-5.5`。

图片生成默认使用：

```text
archi-openai/gpt-image-2
```

如果本地 opencode 缓存没有列出 `gpt-image-2`，脚本仍会复用 `archi-openai` 的 provider 配置直接请求 API；如果服务端不支持该模型，会返回明确的 API 错误。

自定义参数：

```bash
python3 generate.py "你的主题" \
  --audience "职场新人" \
  --style "实用、轻松、有案例" \
  --word-count 2400
```

脚本默认会加载这些长期风格文件，让每次生成更像同一个作者：

```text
style/author_style.md
style/banned_phrases.txt
style/few_shot_examples.md
style/editorial_rubric.md
```

如需替换作者风格：

```bash
python3 generate.py "你的主题" \
  --author-style style/author_style.md \
  --banned-phrases style/banned_phrases.txt \
  --few-shot-examples style/few_shot_examples.md \
  --editorial-rubric style/editorial_rubric.md
```

输出文件在：

```text
output/YYYY-MM-DD-主题/article.md
output/YYYY-MM-DD-主题/images/
```

生成封面图时建议把图片放进同一个文章归档目录：

```bash
python3 generate_image.py "封面图提示词" \
  --quality high \
  --size 1536x1024 \
  --output-dir output/YYYY-MM-DD-主题/images
```

从文章里提取封面图和正文图提示词：

```bash
python3 extract_image_prompts.py output/YYYY-MM-DD-主题/article.md --kind cover
python3 extract_image_prompts.py output/YYYY-MM-DD-主题/article.md --kind inline
```

正文图生成后，创建草稿时用 `--inline-image` 传入；脚本会上传到微信并插入正文：

```bash
python3 create_wechat_draft.py output/YYYY-MM-DD-主题/article.md \
  --cover output/YYYY-MM-DD-主题/images/cover.png \
  --inline-image output/YYYY-MM-DD-主题/images/body-1.png \
  --inline-image output/YYYY-MM-DD-主题/images/body-2.png
```

创建微信公众号草稿：

```bash
export WECHAT_APP_ID="你的公众号 AppID"
export WECHAT_APP_SECRET="你的公众号 AppSecret"

python3 create_wechat_draft.py output/YYYY-MM-DD-主题/article.md \
  --cover output/YYYY-MM-DD-主题/images/cover.png \
  --inline-image output/YYYY-MM-DD-主题/images/body-1.png \
  --formatter md2weixin \
  --theme chazi \
  --font cx \
  --recommendations recommendations.json \
  --html-out output/YYYY-MM-DD-主题/draft.html
```

默认排版器是 `md2weixin`，会通过 `npx --yes md2weixin` 调用成熟的微信公众号 Markdown 排版工具。第一次运行需要联网下载 npm 包；如果本机没有 Node.js，或想用项目内置的简单排版器，可以改用：

```bash
python3 create_wechat_draft.py output/YYYY-MM-DD-主题/article.md \
  --cover output/YYYY-MM-DD-主题/images/cover.png \
  --formatter builtin \
  --theme calm_editorial
```

`recommendations.json` 用于维护文章底部“推荐阅读”。创建草稿时会默认读取这个文件，并根据当前文章标题、摘要、正文关键词自动选择最相关的 3-4 篇：

```json
[
  {
    "title": "历史文章标题",
    "url": "https://mp.weixin.qq.com/s/xxx",
    "description": "一句话说明",
    "tags": ["科技", "生活"],
    "published_at": "2026-05-14"
  }
]
```

文章正式发布后，把最终链接加入推荐阅读库：

```bash
python3 update_recommendations.py \
  --markdown output/YYYY-MM-DD-主题/article.md \
  --url "https://mp.weixin.qq.com/s/xxx" \
  --tags "生活,周末,松弛感"
```

注意：运行脚本机器的公网出口 IP 必须加入公众号后台 IP 白名单。正文图片会通过微信 `uploadimg` 接口上传，封面图会通过永久素材接口上传。

## 说明

第一版生成 Markdown 草稿、封面图提示词、插图建议，支持单独生成真实风格图片，并可调用微信公众号官方 API 创建草稿。发布仍建议在公众号后台人工预览后手动发布。
