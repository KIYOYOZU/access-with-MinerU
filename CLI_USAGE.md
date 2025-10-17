# CLI Usage Guide

## Overview

The MinerU CLI tool now supports multiple subcommands for different workflows:
- `convert` - Batch convert PDFs to Markdown (default)
- `translate` - Execute translation workflow

## Basic Usage

### Convert PDFs (Default)

```bash
# These are equivalent
python3 convert.py
python3 convert.py convert
```

### Translate Markdown Files

```bash
python3 convert.py translate
```

### Get Help

```bash
# General help
python3 convert.py --help

# Subcommand-specific help
python3 convert.py convert --help
python3 convert.py translate --help
```

## Configuration

Configuration can be provided through:
1. `.env` file (for persistent settings)
2. Environment variables (for temporary overrides)

### MinerU Settings

Required for the `convert` command:

```bash
MINERU_API_TOKEN=your-api-token-here
PDF_DIR=/path/to/pdfs
OUTPUT_DIR=/path/to/output
```

### Translation Settings

Required for the `translate` command:

```bash
TRANSLATION_API_URL=https://translation-api.example.com
TRANSLATION_API_KEY=your-translation-api-key

# Optional
TRANSLATION_BATCH_SIZE=50
```

### Configuration Priority

Environment variables take precedence over `.env` file settings, allowing temporary overrides:

```bash
# Override API token for a single run
MINERU_API_TOKEN=temp-token python3 convert.py convert
```

## Examples

### Convert PDFs with Custom Settings

```bash
# Using .env file
python3 convert.py convert

# Using environment variables
MINERU_API_TOKEN=your-token PDF_DIR=/docs python3 convert.py convert
```

### Run Translation Workflow

```bash
# Using .env file
python3 convert.py translate

# Using environment variables with batch size
TRANSLATION_API_URL=https://api.example.com \
TRANSLATION_API_KEY=your-key \
TRANSLATION_BATCH_SIZE=25 \
python3 convert.py translate
```

## Backward Compatibility

The refactored CLI maintains full backward compatibility:
- Running `python3 convert.py` without arguments defaults to the convert command
- All existing `.env` settings continue to work
- The behavior of the convert command is unchanged

## Error Messages

The CLI provides helpful error messages when configuration is missing:

- **Missing API token**: Prompts to set `MINERU_API_TOKEN`
- **Missing PDF directory**: Reports the invalid or missing directory path
- **Missing translation settings**: Lists all required settings and provides examples

## Development

### Running Tests

```bash
# Install dependencies
pip install -r requirements.txt

# Run all tests
pytest test_config.py test_cli.py -v

# Run specific test file
pytest test_config.py -v
```

### Module Structure

- `config.py` - Configuration loading and validation
- `translation.py` - Translation workflow implementation
- `convert.py` - Main CLI entry point and PDF conversion logic
- `test_config.py` - Configuration loading tests
- `test_cli.py` - CLI dispatch and command routing tests
