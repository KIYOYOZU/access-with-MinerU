# Quick Start Guide

Get started with MinerU PDF to Markdown Converter in 3 minutes!

## Prerequisites

- Python 3.7 or higher
- MinerU API Token ([Get one here](https://mineru.net/))

## Installation

### 1. Clone/Download the Repository

```bash
cd path/to/MinerU_trans_workflow
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

Or install just the essentials:

```bash
pip install requests
```

### 3. Configure Your Settings

Copy the example configuration:

```bash
cp .env.example .env
```

Edit `.env` and add your settings:

```env
MINERU_API_TOKEN=your_actual_token_here
PDF_DIR=/path/to/your/pdfs
OUTPUT_DIR=/path/to/your/output
```

**Quick tip:** Use full absolute paths to avoid confusion!

## Usage

### Convert PDFs to Markdown

```bash
python convert.py
```

That's it! The tool will:
1. Scan your PDF directory
2. Convert all PDFs to Markdown
3. Save results to `OUTPUT_DIR/output/`

### View Results

```bash
cd output/MU-YourPDFName/
ls
# You'll see:
# - full.md (complete Markdown)
# - images/ (extracted images)
# - *.json (metadata)
```

## Example Workflow

```bash
# 1. Put PDFs in your folder
cp my_document.pdf /path/to/pdfs/

# 2. Convert
python convert.py

# 3. Check results
cat output/MU-my_document/full.md
```

## Translation Workflow (v3.0)

### Translate Converted Documents

```bash
# Translate a single Markdown file
python convert.py translate output/MU-document/full.md

# Translate multiple files
python convert.py translate output/MU-*/full.md
```

### Pause and Resume

```bash
# Start translation
python convert.py translate *.md

# Press Ctrl+C to pause safely

# Resume later
python convert.py translate --resume
```

## Common Tasks

### Convert with Language Detection

Rename your PDF to include language keywords:

```bash
my_paper_japanese.pdf    # → Detected as Japanese
document_korean.pdf      # → Detected as Korean
report_traditional.pdf   # → Detected as Traditional Chinese
paper.pdf               # → Default (Chinese/English)
```

### Batch Translation

```bash
# Process 10 files at once
python convert.py translate --batch-size 10 output/MU-*/*.md
```

### Check Progress

```bash
# View state file
cat translation_state.json

# Pretty print
cat translation_state.json | python -m json.tool
```

## Troubleshooting

### Error: API Token not set

```bash
❌ 错误: 未设置 API Token
```

**Fix:** Add your token to `.env`:
```env
MINERU_API_TOKEN=eyJhbGc...
```

### Error: PDF directory not found

```bash
❌ 错误: PDF 目录不存在
```

**Fix:** Check the path in `.env` and use absolute paths:
```env
PDF_DIR=/home/user/pdfs  # Linux/Mac
PDF_DIR=C:\Users\user\pdfs  # Windows
```

### Network timeout

```bash
⚠️ 网络连接失败，5秒后重试
```

**Fix:** The tool will auto-retry. Just wait or check your network.

## Configuration Reference

### Required Settings

| Setting | Description | Example |
|---------|-------------|---------|
| `MINERU_API_TOKEN` | Your API token | `eyJhbGc...` |
| `PDF_DIR` | Input directory | `/home/user/pdfs` |
| `OUTPUT_DIR` | Output directory | `/home/user/output` |

### Optional Settings (Translation)

| Setting | Default | Description |
|---------|---------|-------------|
| `TRANSLATION_STATE_FILE` | `translation_state.json` | State file path |
| `TRANSLATION_BATCH_SIZE` | `5` | Batch size |
| `TRANSLATION_MAX_RETRIES` | `3` | Max retries |

## Next Steps

### Learn More

1. **Full Documentation**: [README.md](README.md)
2. **CLI Reference**: [CLI_USAGE.md](CLI_USAGE.md)
3. **What's New**: [CHANGELOG.md](CHANGELOG.md)
4. **Upgrade Guide**: [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md)

### Get Help

```bash
# General help
python convert.py --help

# Convert command help
python convert.py convert --help

# Translate command help
python convert.py translate --help
```

### Advanced Features

- **Pause/Resume**: Work on translations over multiple sessions
- **Batch Processing**: Optimize for large document sets
- **State Files**: Track progress and recover from interruptions
- **Custom Retry**: Configure retry behavior

## Tips for Success

### 1. File Naming
Include language keywords in filenames for better OCR:
- `paper_japanese.pdf`
- `manual_korean.pdf`
- `report_traditional.pdf`

### 2. Batch Size
- Small files: `--batch-size 10-20`
- Large files: `--batch-size 3-5`

### 3. Long Jobs
Run in background:
```bash
nohup python convert.py translate *.md > log.txt 2>&1 &
```

### 4. Verify Results
Always check the first few conversions to ensure quality.

## Resources

- **MinerU Website**: https://mineru.net/
- **API Docs**: https://mineru.net/api/docs
- **PaddleOCR Languages**: [Supported Languages](https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html)

---

**Happy Converting!** 📄 ➡️ 📝

For detailed documentation, see [README.md](README.md).
