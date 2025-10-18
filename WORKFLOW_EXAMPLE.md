# Complete Translation Workflow Example

This document demonstrates the complete end-to-end workflow for converting PDFs to bilingual Markdown documents.

## Prerequisites

1. MinerU API Token (from https://mineru.net/)
2. OpenAI API Key (or compatible provider)
3. Python 3.7+ with dependencies installed

## Setup

1. Configure your `.env` file:

```bash
# MinerU API Token
MINERU_API_TOKEN=your_mineru_token_here

# PDF directories
PDF_DIR=/path/to/pdfs
OUTPUT_DIR=/path/to/output

# Translation configuration
TRANSLATION_PROVIDER=openai
TRANSLATION_API_KEY=your_openai_key_here
TRANSLATION_BASE_URL=https://api.openai.com/v1
TRANSLATION_MODEL=gpt-4
TRANSLATION_TEMPERATURE=0.3
TRANSLATION_SOURCE_LANG=en
TRANSLATION_TARGET_LANG=zh
TRANSLATION_MAX_SECTIONS=6
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Step 1: Convert PDF to Markdown

Place your PDF files in the `PDF_DIR` directory specified in `.env`:

```
/path/to/pdfs/
├── research_paper.pdf
├── technical_report.pdf
└── documentation.pdf
```

Run the conversion:

```bash
python convert.py
```

Expected output:

```
============================================================
MinerU PDF to Markdown Converter
============================================================

📁 PDF 目录: /path/to/pdfs
📁 输出目录: /path/to/output/output

📄 找到 3 个 PDF 文件:
  1. research_paper.pdf (5.2 MB)
  2. technical_report.pdf (3.8 MB)
  3. documentation.pdf (2.1 MB)

============================================================
开始批量转换...
============================================================

[1/3]
============================================================
🚀 开始转换: research_paper.pdf
============================================================
📤 上传文件: research_paper.pdf
🌐 语言设置: ch
⬆️  正在上传...
✅ 上传成功
📋 任务ID: abc-123-def
⏳ 等待解析完成...
✅ 解析完成 (耗时 95 秒)
📥 下载结果...
📦 解压文件...
✅ 保存至: /path/to/output/output/MU-research_paper
🎉 转换成功: research_paper.pdf

[2/3]
...
```

Result structure:

```
/path/to/output/output/
├── MU-research_paper/
│   ├── auto/
│   │   └── research_paper.md    # Converted Markdown
│   ├── images/
│   │   ├── image_001.png
│   │   └── image_002.png
│   └── layout.json
├── MU-technical_report/
│   └── ...
└── MU-documentation/
    └── ...
```

## Step 2: Translate Markdown to Bilingual Format

Now translate the converted Markdown files:

```bash
# Translate a single file
python translate.py /path/to/output/output/MU-research_paper/auto/research_paper.md

# Or translate all files in a directory
python translate.py /path/to/output/output/MU-research_paper/auto/

# Or translate multiple specific files
python translate.py \
  /path/to/output/output/MU-research_paper/auto/research_paper.md \
  /path/to/output/output/MU-technical_report/auto/technical_report.md
```

Expected output:

```
============================================================
Markdown Translation Service
============================================================

⚙️  Configuration:
   Provider: openai
   Model: gpt-4
   Base URL: https://api.openai.com/v1
   Temperature: 0.3
   Source Language: en
   Target Language: zh
   Max Sections: 6

📄 Found 1 file(s) to translate:
  1. research_paper.md (127.5 KB)

============================================================
Starting translation...
============================================================

[1/1]
============================================================
🚀 Starting translation of research_paper.md
============================================================

────────────────────────────────────────────────────────────
📋 Phase 1: Document Structure Analysis
────────────────────────────────────────────────────────────

✅ Document: research_paper.md - Total 6 sections (max 6)
Section 1: Introduction [Lines: 0-45] - 23 para, 2 fig, 0 tables
Section 2: Related Work [Lines: 46-89] - 19 para, 0 fig, 1 tables
Section 3: Methodology [Lines: 90-156] - 35 para, 5 fig, 2 tables
Section 4: Experiments [Lines: 157-223] - 28 para, 8 fig, 3 tables
Section 5: Results and Discussion [Lines: 224-289] - 32 para, 6 fig, 2 tables
Section 6: Conclusion [Lines: 290-310] - 12 para, 0 fig, 0 tables
Est. time: 14 min

────────────────────────────────────────────────────────────
📋 Phase 2: Sectioned Translation
────────────────────────────────────────────────────────────

🔄 Translating Section 1/6: Introduction
   ✓ Section 1 done: 23 para, 2 fig, 0 tables

🔄 Translating Section 2/6: Related Work
   ✓ Section 2 done: 19 para, 0 fig, 1 tables

🔄 Translating Section 3/6: Methodology
   ✓ Section 3 done: 35 para, 5 fig, 2 tables

🔄 Translating Section 4/6: Experiments
   ✓ Section 4 done: 28 para, 8 fig, 3 tables

🔄 Translating Section 5/6: Results and Discussion
   ✓ Section 5 done: 32 para, 6 fig, 2 tables

🔄 Translating Section 6/6: Conclusion
   ✓ Section 6 done: 12 para, 0 fig, 0 tables

✅ Phase 2 complete: 6 sections translated

────────────────────────────────────────────────────────────
📋 Phase 3: Writing Output
────────────────────────────────────────────────────────────
   Written to file: /path/to/output/output/MU-research_paper/auto/中英文对照-research_paper.md

✅ Phase 3 complete: Output written to 中英文对照-research_paper.md

============================================================
🎉 Translation complete: 6 sections, 149 paragraphs, 21 figures, 8 tables
============================================================

============================================================
📊 Translation Summary
============================================================
✅ Successful: 1
❌ Failed: 0
📄 Total: 1

✅ Translated files:
   research_paper.md → 中英文对照-research_paper.md
============================================================
```

## Step 3: Review Bilingual Output

The bilingual output file will be in the same directory as the source:

```
/path/to/output/output/MU-research_paper/auto/
├── research_paper.md                    # Original
└── 中英文对照-research_paper.md          # Bilingual translation
```

The bilingual file format:

```markdown
# Bilingual Translation - research_paper.md

_Original file: research_paper.md_

---

# Abstract

This paper presents a novel approach to deep learning...

This research addresses the challenge of...

# 摘要

本文提出了一种新颖的深度学习方法...

本研究解决了...的挑战

---

# 1. Introduction

Recent advances in machine learning have...

Deep neural networks have shown...

# 1. 引言

机器学习的最新进展已经...

深度神经网络已经显示...

---

...
```

## Complete Workflow Summary

```
PDF File
   ↓
[convert.py]
   ↓
Markdown + Images
   ↓
[translate.py]
   ↓
Bilingual Markdown (中英文对照)
```

## Programmatic Usage

You can also use the services programmatically:

```python
from translation_service import (
    TranslationService,
    TranslationConfig,
    load_translation_config_from_env
)

# Load configuration from .env
config = load_translation_config_from_env()

# Or create custom configuration
config = TranslationConfig(
    api_key="your_key",
    model="gpt-4",
    temperature=0.3
)

# Create service with event callback
def on_progress(event):
    print(f"[{event.event_type.value}] {event.message}")

service = TranslationService(config, event_callback=on_progress)

# Translate file
output_path = service.translate_file(
    "input.md",
    output_dir="output"
)

print(f"Translation saved to: {output_path}")
```

## Batch Processing Script

For batch processing multiple PDFs and translating all results:

```python
#!/usr/bin/env python3
import os
import glob
from translation_service import TranslationService, load_translation_config_from_env

# Convert PDFs (assuming convert.py has run)
output_base = "/path/to/output/output"

# Find all converted markdown files
md_files = glob.glob(f"{output_base}/MU-*/auto/*.md")

# Filter out bilingual files
md_files = [f for f in md_files if not os.path.basename(f).startswith('中英文对照-')]

print(f"Found {len(md_files)} files to translate")

# Load translation config
config = load_translation_config_from_env()
service = TranslationService(config)

# Translate all files
for md_file in md_files:
    print(f"\nTranslating: {md_file}")
    try:
        output = service.translate_file(md_file)
        print(f"✅ Success: {output}")
    except Exception as e:
        print(f"❌ Failed: {e}")
```

## Tips and Best Practices

1. **Large Documents**: For documents >500 paragraphs, consider splitting them into smaller sections before translation

2. **API Costs**: Translation uses language model APIs which can be costly. Monitor your API usage and costs.

3. **Quality**: GPT-4 provides best translation quality but is more expensive. GPT-3.5 is faster and cheaper but may have lower quality.

4. **Rate Limits**: If you hit rate limits, adjust `TRANSLATION_TIMEOUT` or add delays between files.

5. **Cancellation**: Press Ctrl+C during translation to cancel gracefully.

6. **Validation**: Always review translations, especially for technical or domain-specific content.

7. **Custom Providers**: You can use Azure OpenAI, LocalAI, or Ollama by adjusting the `TRANSLATION_BASE_URL`.

## Troubleshooting

See [TRANSLATION_README.md](TRANSLATION_README.md) for detailed troubleshooting guide.

## Next Steps

- Customize translation prompts by modifying `_get_translation_system_prompt()` in `translation_service.py`
- Implement custom providers by extending `TranslationProvider` class
- Add post-processing scripts for formatting or validation
- Integrate with CI/CD pipelines for automated processing
