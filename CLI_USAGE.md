# CLI Usage Guide

## Overview

The MinerU CLI tool supports multiple commands for different workflows:
- `convert` - Batch convert PDFs to Markdown (default)
- `translate` - Execute translation workflow with state management

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Configure settings in .env file
cp .env.example .env  # Edit with your settings

# Convert PDFs (default command)
python convert.py

# Translate Markdown files
python convert.py translate document.md
```

## Commands

### Convert Command

Convert PDF files to Markdown using the MinerU API.

```bash
# Basic usage (scans PDF_DIR from .env)
python convert.py
python convert.py convert

# Get help
python convert.py convert --help
```

**Configuration Required:**
- `MINERU_API_TOKEN` - Your MinerU API token
- `PDF_DIR` - Directory containing PDF files
- `OUTPUT_DIR` - Output directory for converted files

**Features:**
- Automatic language detection from filename
- Batch processing of all PDFs in directory
- OCR, formula, and table recognition
- Automatic retry on network failures
- Detailed progress tracking

### Translate Command

Process Markdown documents through a translation workflow with state persistence.

```bash
# Translate single file
python convert.py translate document.md

# Translate multiple files
python convert.py translate doc1.md doc2.md doc3.md

# Resume from existing state
python convert.py translate --resume

# Retry failed sections
python convert.py translate --retry-failed

# Custom state file
python convert.py translate --state-file my_project.json document.md

# Custom batch size
python convert.py translate --batch-size 10 *.md

# Get help
python convert.py translate --help
```

**Options:**
- `--state-file FILE` - State file path (default: `translation_state.json`)
- `--resume` - Resume from existing state file
- `--retry-failed` - Reset and retry all failed sections
- `--batch-size N` - Number of documents to process in batch (default: 5)

**Configuration (Optional):**
- `TRANSLATION_STATE_FILE` - Default state file path
- `TRANSLATION_BATCH_SIZE` - Default batch size
- `TRANSLATION_MAX_RETRIES` - Maximum retry attempts

**Features:**
- JSON-based state persistence
- Pause/resume with Ctrl+C
- Automatic section splitting (max 6 per document)
- Exponential backoff retry
- Per-section progress tracking
- Graceful error handling

## Configuration

### Configuration Priority

Configuration values are loaded in the following order (later overrides earlier):

1. Default values
2. `.env` file
3. Environment variables

### .env File Format

```env
# ==================== MinerU 转换配置 ====================
MINERU_API_TOKEN=your_api_token_here
PDF_DIR=/path/to/pdfs
OUTPUT_DIR=/path/to/output

# ==================== 翻译工作流配置 ====================
TRANSLATION_STATE_FILE=translation_state.json
TRANSLATION_BATCH_SIZE=5
TRANSLATION_MAX_RETRIES=3
```

### Environment Variable Overrides

```bash
# Temporary override for single run
MINERU_API_TOKEN=temp-token python convert.py convert

# Multiple overrides
PDF_DIR=/tmp/pdfs OUTPUT_DIR=/tmp/output python convert.py convert

# Translation with custom settings
TRANSLATION_BATCH_SIZE=10 python convert.py translate *.md
```

## Examples

### Example 1: Convert PDFs

```bash
# Setup
export MINERU_API_TOKEN="your-token"
export PDF_DIR="/path/to/pdfs"
export OUTPUT_DIR="/path/to/output"

# Run conversion
python convert.py convert
```

### Example 2: Translate with Defaults

```bash
# Create .env with settings
cat > .env << EOF
MINERU_API_TOKEN=your-token
PDF_DIR=/path/to/pdfs
OUTPUT_DIR=/path/to/output
EOF

# Translate files
python convert.py translate output/MU-*/full.md
```

### Example 3: Resume Interrupted Translation

```bash
# Start translation
python convert.py translate doc1.md doc2.md doc3.md

# ... Press Ctrl+C to pause ...

# Resume later
python convert.py translate --resume
```

### Example 4: Batch Processing with Custom Settings

```bash
# Process 20 documents at a time with custom state file
python convert.py translate \
  --batch-size 20 \
  --state-file project_translation.json \
  output/MU-*/*.md
```

### Example 5: Retry Failed Sections

```bash
# Check state file for failures
cat translation_state.json | grep "failed"

# Retry only failed sections
python convert.py translate --retry-failed
```

## Workflow Examples

### Complete PDF to Translation Workflow

```bash
# Step 1: Convert PDFs to Markdown
python convert.py convert

# Step 2: Translate all converted documents
python convert.py translate output/MU-*/full.md

# Step 3: Resume if interrupted
python convert.py translate --resume

# Step 4: Retry any failures
python convert.py translate --retry-failed
```

### Long-Running Translation

```bash
# Run in background with logging
nohup python convert.py translate --batch-size 50 *.md > translation.log 2>&1 &

# Monitor progress
tail -f translation.log

# Check state file
cat translation_state.json | jq '.documents | length'
```

## Error Handling

### Common Errors

**Missing API Token:**
```bash
❌ 错误: 未设置 API Token
请在 .env 文件中设置 MINERU_API_TOKEN
```
→ Add `MINERU_API_TOKEN` to `.env` file

**Invalid PDF Directory:**
```bash
❌ 错误: PDF 目录不存在: /path/to/pdfs
```
→ Check `PDF_DIR` path in `.env` file

**Network Failures:**
```bash
⚠️  网络连接失败，5秒后重试 (1/3)...
```
→ Check network connection; automatic retry will occur

**Translation State File Not Found:**
```bash
❌ 状态文件不存在: translation_state.json
```
→ Remove `--resume` flag to start new translation

## Advanced Usage

### Custom Configuration Module

For programmatic usage, import the configuration loader:

```python
from config import load_app_config

config = load_app_config()
print(config.mineru.api_token)
print(config.translation.batch_size)
```

### State File Inspection

```bash
# Pretty print state file
cat translation_state.json | jq '.'

# Count completed documents
cat translation_state.json | jq '[.documents[] | select(.status == "completed")] | length'

# List failed sections
cat translation_state.json | jq '.documents[].sections[] | select(.status == "failed")'
```

## Backward Compatibility

The refactored CLI maintains full backward compatibility:

- Running `python convert.py` without arguments defaults to the `convert` command
- All existing `.env` settings continue to work
- The behavior of the convert command is unchanged
- No migration required for existing users

## Help and Support

```bash
# General help
python convert.py --help

# Command-specific help
python convert.py convert --help
python convert.py translate --help
```

For more information, see:
- [README.md](README.md) - Project overview and quick start
- [CHANGELOG.md](CHANGELOG.md) - Version history
- [translation_prompt.md](translation_prompt.md) - Translation workflow guide
