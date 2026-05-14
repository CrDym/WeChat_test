# WeChat Writer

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
  --word-count 1800
```

输出文件在：

```text
output/YYYY-MM-DD-主题.md
```

## 说明

第一版生成 Markdown 草稿、封面图提示词、插图建议，并支持单独生成真实风格图片。发布仍然手动复制到微信公众号后台，不调用微信 API。
