# WeChat Writer

轻量级公众号文章生成脚本。它不单独配置 OpenAI API Key，而是读取本机 `opencode` 的 provider 缓存配置，然后直接调用 OpenAI-compatible API。

## 使用

```bash
python3 generate.py "普通人如何用AI提高工作效率"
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

第一版只生成 Markdown 草稿、封面图提示词和插图建议。发布仍然手动复制到微信公众号后台，不调用微信 API。
