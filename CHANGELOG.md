# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.0.0] - 2025-10-17

### Added

#### Translation Workflow
- **NEW: `translate` command** - Comprehensive translation workflow for batch processing Markdown files
- **State persistence** - JSON-based state files track progress for pause/resume capability
- **Robust pause/resume** - Graceful handling of interruptions (Ctrl+C) with automatic state preservation
- **Retry mechanisms** - Exponential backoff and configurable retry limits for failed sections
- **Batch processing** - Process multiple Markdown files with configurable batch sizes
- **Progress tracking** - Per-document and per-section status tracking with detailed progress reports
- **Signal handling** - Safe interrupt handling that completes current task before pausing

#### Configuration
- New environment variables for translation workflow:
  - `TRANSLATION_STATE_FILE` - Custom state file path (default: `translation_state.json`)
  - `TRANSLATION_BATCH_SIZE` - Number of documents to process in a batch (default: 5)
  - `TRANSLATION_MAX_RETRIES` - Maximum retry attempts per section (default: 3)

#### Documentation
- Added `translation_prompt.md` - Comprehensive bilingual translation workflow guide for AI agents
- Added `TRANSLATION_WORKFLOW.md` - Technical implementation guide for the translation system
- Added `CLI_USAGE.md` - Command-line interface usage documentation
- Enhanced README with translation workflow examples and configuration

#### Development
- New `config.py` module for centralized configuration management
- New `translation.py` module implementing the translation workflow
- Added pytest test suite for configuration loading and CLI routing
- Added `.gitignore` for better repository hygiene

### Changed
- **CLI refactored** - Now supports subcommands (`convert` and `translate`)
- **Configuration loading** - Unified configuration system with `.env` file and environment variable support
- **Error handling** - Enhanced error messages with user guidance
- **Backward compatibility** - Running `python convert.py` without arguments defaults to convert command

### Enhanced
- Improved status checking interval from 10s to 3s for more accurate timing
- Better progress reporting with elapsed time and detailed statistics
- Enhanced type annotations throughout the codebase

### Fixed
- Improved .env file parsing with better error handling
- Enhanced network request retry logic

## [2.0.0] - Previous Release

### Added
- Deleted inaccurate progress displays
- Enhanced error handling and retry mechanisms
- Added input validation and boundary condition handling
- Optimized code structure and logging output
- Used original filename for output folder naming
- Added type annotations
- Improved user experience

### Changed
- Improved code organization and structure

## [1.0.0] - Initial Release

### Added
- Basic PDF to Markdown conversion functionality
- Automatic language detection based on filename
- Batch conversion support
- MinerU API integration
- OCR, formula recognition, and table recognition support
- Directory scanning for PDF files
- Progress tracking and statistics
