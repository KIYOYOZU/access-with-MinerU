# Changelog

All notable changes to this project will be documented in this file.

## [2.1.0] - 2025-10-18

Highlights:
- New Gradio Web UI (web_ui.py) for one-click PDF → Markdown conversion
- Optional bilingual translation workflow to generate 中文-英文对照 Markdown
- CLI enhancements and modularization hooks for external callers
- Documentation updates with Web UI instructions and translation workflow

Details:
- feat(ui): add Gradio-based web interface to upload PDFs, configure OCR/Formula/Table, select language, and start conversion
- feat(trans): introduce translation_service.py with a simple translator (googletrans-backed, graceful fallback) and bilingual MD generator
- feat(cli): expose run_conversion_for_file(...) in convert.py for programmatic use; allow overriding language and config at runtime
- docs: add Web UI usage section, screenshots placeholders, and update quickstart
- deps: add gradio and googletrans; extra requirements file requirements-ui.txt

Breaking changes:
- None. Existing CLI usage (python convert.py) remains fully compatible.

Migration notes:
- If you prefer not to install UI-related packages, you can continue using only requests by installing from requirements.txt and ignoring requirements-ui.txt.

## [2.0.0]
- Optimization release: improved error handling, retries, structure, user experience, original filename for output folder, types, etc.

## [1.0.0]
- Initial release: basic PDF conversion with auto language detection and batch processing.
