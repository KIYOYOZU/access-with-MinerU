# Migration Guide to v3.0

## Overview

Version 3.0 introduces a new **translation workflow** feature while maintaining full backward compatibility with existing PDF conversion functionality.

## What's New

### Translation Workflow
- Batch processing of Markdown documents
- State persistence for pause/resume capability
- Automatic retry with exponential backoff
- Per-section progress tracking
- CLI subcommands (`convert` and `translate`)

### Enhanced Documentation
- Comprehensive CLI usage guide
- Translation prompt for AI agents
- Detailed changelog
- Configuration templates

## Do I Need to Migrate?

**No migration required!** Version 3.0 is fully backward compatible:

- Existing `.env` files work without changes
- `python convert.py` continues to work as before
- All convert functionality remains unchanged

## New Features You Can Use

### 1. Explicit Commands (Optional)

```bash
# Old way (still works)
python convert.py

# New way (optional, more explicit)
python convert.py convert
```

### 2. Translation Workflow (New)

```bash
# Translate Markdown files
python convert.py translate document.md
```

### 3. Enhanced Configuration (Optional)

Add translation settings to your `.env` file:

```env
# Optional translation workflow settings
TRANSLATION_STATE_FILE=translation_state.json
TRANSLATION_BATCH_SIZE=5
TRANSLATION_MAX_RETRIES=3
```

## Quick Start with New Features

### Step 1: Update Dependencies

```bash
pip install -r requirements.txt
```

This adds `pytest>=7.0` for testing (optional).

### Step 2: Try Translation Workflow

```bash
# Convert PDFs as usual
python convert.py convert

# Translate the converted Markdown files
python convert.py translate output/MU-*/full.md
```

### Step 3: Explore Pause/Resume

```bash
# Start translation
python convert.py translate *.md

# Press Ctrl+C to pause

# Resume later
python convert.py translate --resume
```

## Configuration Changes

### Old .env (Still Works)
```env
MINERU_API_TOKEN=your-token
PDF_DIR=/path/to/pdfs
OUTPUT_DIR=/path/to/output
```

### New .env (Optional Additions)
```env
# ==================== MinerU 转换配置 ====================
MINERU_API_TOKEN=your-token
PDF_DIR=/path/to/pdfs
OUTPUT_DIR=/path/to/output

# ==================== 翻译工作流配置 ====================
# Optional settings for translation workflow
# TRANSLATION_STATE_FILE=translation_state.json
# TRANSLATION_BATCH_SIZE=5
# TRANSLATION_MAX_RETRIES=3
```

## New Files

- `.env.example` - Configuration template
- `.gitignore` - Repository hygiene
- `CHANGELOG.md` - Version history
- `CLI_USAGE.md` - Detailed CLI guide
- `MIGRATION_GUIDE.md` - This file

## Getting Help

```bash
# General help
python convert.py --help

# Convert command help
python convert.py convert --help

# Translate command help
python convert.py translate --help
```

## Documentation Resources

- [README.md](README.md) - Main documentation
- [CLI_USAGE.md](CLI_USAGE.md) - CLI reference
- [CHANGELOG.md](CHANGELOG.md) - What's changed
- [translation_prompt.md](translation_prompt.md) - Translation guidelines

## Common Questions

### Q: Do I need to change my existing workflow?
**A:** No, your existing workflow continues to work exactly as before.

### Q: What if I don't want to use translation features?
**A:** Just continue using `python convert.py` as before. The translation features are entirely optional.

### Q: Can I use both convert and translate?
**A:** Yes! They work together. Convert PDFs to Markdown, then translate the Markdown files.

### Q: What happens to my old state files?
**A:** Not applicable - v3.0 introduces state files for the first time. There's no conflict with any previous data.

## Need Help?

If you encounter any issues or have questions:

1. Check the [README.md](README.md) for detailed documentation
2. Review [CLI_USAGE.md](CLI_USAGE.md) for command examples
3. Submit an issue on the project repository

---

**Welcome to v3.0!** Enjoy the new translation workflow features while your existing PDF conversion workflows continue to work seamlessly.
