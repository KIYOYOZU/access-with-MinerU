# Translation Workflow Implementation Guide

## Overview

This document describes the translation workflow features added to the MinerU PDF to Markdown Converter. The translation workflow provides state management, batching, and resiliency features for processing multiple Markdown files.

## Key Features

### 1. State Persistence
- **JSON-based state files** track progress for each document and section
- **Atomic writes** ensure state files are not corrupted
- **Per-section tracking** includes status, retry counts, timestamps, and error messages
- **Metadata support** for storing additional information

### 2. Resume Capability
- **Automatic recovery** from process crashes or interruptions
- **Smart resume** skips already-completed sections
- **Progress restoration** displays what was completed and what remains
- **State validation** ensures loaded state is valid

### 3. Graceful Pause
- **Signal handling** for SIGINT (Ctrl+C) and SIGTERM
- **Current task completion** before pausing
- **State preservation** saves all progress before exit
- **Clear messaging** informs user how to resume

### 4. Retry Mechanisms
- **Exponential backoff** for transient failures
- **Configurable retry limits** (default: 3 attempts)
- **Per-section retry tracking** prevents infinite loops
- **Selective retry** with `--retry-failed` flag

### 5. Batch Processing
- **Configurable batch size** for processing multiple files
- **Progress tracking** shows current position in batch
- **Efficient processing** with automatic state saves
- **Directory scanning** finds all Markdown files recursively

## Architecture

### Classes

#### `TaskStatus` (Enum)
- `PENDING`: Not yet processed
- `IN_PROGRESS`: Currently being processed
- `COMPLETED`: Successfully completed
- `FAILED`: Failed after all retries
- `PAUSED`: Paused by user

#### `SectionState`
Tracks individual section state:
- `section_id`: Unique identifier within document
- `title`: Section title
- `line_range`: (start_line, end_line) tuple
- `status`: Current TaskStatus
- `error_message`: Last error if failed
- `retry_count`: Number of attempts
- `completed_at`: Completion timestamp
- `started_at`: Start timestamp

#### `DocumentState`
Manages document-level state:
- `file_path`: Absolute path to file
- `file_name`: Base name
- `sections`: List of SectionState objects
- `status`: Current TaskStatus
- `output_path`: Path to translated output
- `metadata`: Custom metadata dictionary

#### `TranslationState`
Top-level state manager:
- `state_file`: Path to JSON state file
- `documents`: Dictionary of DocumentState objects
- `batch_size`: Number of documents to process
- `paused`: Pause flag
- `metadata`: Custom metadata dictionary

### Functions

#### Core Functions
- `analyze_document_structure()`: Splits document into sections
- `translate_section_mock()`: Placeholder for actual translation (to be implemented)
- `process_document()`: Processes all sections in a document
- `run_translation_workflow()`: Main workflow orchestrator

#### Helper Functions
- `exponential_backoff()`: Calculates delay for retries
- `find_markdown_files()`: Discovers Markdown files
- `print_translation_summary()`: Displays progress summary
- `signal_handler()`: Handles pause signals

## Configuration

### Translation Config
```python
TRANSLATION_CONFIG = {
    "max_retries": 3,              # Maximum retry attempts per section
    "base_delay": 2,               # Base delay in seconds for exponential backoff
    "max_delay": 60,               # Maximum delay in seconds
    "batch_size": 5,               # Default batch size
    "max_sections_per_doc": 6,     # Maximum sections per document
}
```

## Command Line Interface

### Commands
```bash
# Start new translation
python convert.py translate input.md [input2.md ...] [OPTIONS]

# Resume from state file
python convert.py translate --resume --state-file STATE_FILE

# Retry failed sections
python convert.py translate --retry-failed --state-file STATE_FILE
```

### Options
- `--state-file FILE`: State file path (default: `translation_state.json`)
- `--resume`: Resume from existing state file
- `--retry-failed`: Reset and retry all failed sections
- `--batch-size N`: Batch size for processing

## State File Format

```json
{
  "created_at": "2025-10-17T12:00:00.000000",
  "updated_at": "2025-10-17T12:30:00.000000",
  "batch_size": 5,
  "paused": false,
  "metadata": {},
  "documents": {
    "/absolute/path/to/document.md": {
      "file_path": "/absolute/path/to/document.md",
      "file_name": "document.md",
      "sections": [
        {
          "section_id": 0,
          "title": "Section 1",
          "line_range": [0, 100],
          "status": "completed",
          "error_message": null,
          "retry_count": 1,
          "completed_at": "2025-10-17T12:15:00.000000",
          "started_at": "2025-10-17T12:14:50.000000"
        }
      ],
      "status": "completed",
      "created_at": "2025-10-17T12:00:00.000000",
      "updated_at": "2025-10-17T12:15:00.000000",
      "output_path": null,
      "metadata": {}
    }
  }
}
```

## Usage Examples

### Example 1: Process Single File
```bash
python convert.py translate report.md --state-file report_state.json
```

### Example 2: Process Directory
```bash
python convert.py translate ./documents/ --batch-size 10 --state-file docs_state.json
```

### Example 3: Resume After Interruption
```bash
# Process interrupted by Ctrl+C or crash
python convert.py translate --resume --state-file docs_state.json
```

### Example 4: Retry Failures
```bash
# After initial run with some failures
python convert.py translate --retry-failed --state-file docs_state.json
```

## Progress Output

### During Processing
```
============================================================
📚 翻译工作流
============================================================

📁 找到 5 个 Markdown 文件
   📄 doc1.md: 6 段落
   📄 doc2.md: 4 段落
   ...

💾 状态已保存到: translation_state.json

🚀 开始处理 5 个文档 (批次大小: 5)
   提示: 按 Ctrl+C 可以优雅暂停

[1/5]
📄 处理文档: doc1.md
   待处理段落: 6, 失败段落: 0
   🔄 翻译段落 1/6: Section 1
      ✅ 段落 1 完成
   ...
```

### Summary Report
```
============================================================
📊 翻译状态摘要
============================================================
文档统计:
  ✅ 已完成: 4
  ⏳ 进行中: 0
  ❌ 失败: 1
  📄 总计: 5

段落统计:
  ✅ 已完成: 22
  ⏳ 待处理: 0
  ❌ 失败: 2
  📄 总计: 24
============================================================

失败的文档:
  - doc5.md
      段落 3: 翻译失败 (尝试 3/3)
      段落 5: 翻译失败 (尝试 3/3)

💡 提示: 使用 --retry-failed 选项重试失败的段落
```

## Error Handling

### Retry Logic
1. **First attempt**: Immediate processing
2. **Subsequent attempts**: Exponential backoff
   - Attempt 1: 0 seconds delay
   - Attempt 2: 2 seconds delay
   - Attempt 3: 4 seconds delay
   - Attempt 4: 8 seconds delay
   - Maximum: 60 seconds delay

### Failure Scenarios
- **Network errors**: Automatic retry with backoff
- **File not found**: Skip and mark as failed
- **Invalid JSON state**: Create new state
- **Process crash**: Resume from last saved state
- **User interrupt (Ctrl+C)**: Save state and exit gracefully

## Extending the Implementation

### Adding Real Translation Logic

Replace `translate_section_mock()` with actual translation:

```python
def translate_section(section: SectionState, file_path: str, retry_count: int) -> bool:
    """Translate a section using your preferred API/service"""
    try:
        # Read section content
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        start, end = section.line_range
        section_content = ''.join(lines[start:end])
        
        # Call your translation API
        translated_content = call_your_translation_api(section_content)
        
        # Save translated content
        output_path = get_output_path(file_path)
        append_to_output(output_path, translated_content)
        
        return True
    except Exception as e:
        print(f"⚠️  翻译失败: {e}")
        return False
```

### Adding Custom Metadata

```python
# Add metadata to state
state.metadata['project_name'] = 'My Project'
state.metadata['source_language'] = 'en'
state.metadata['target_language'] = 'zh'

# Add metadata to document
doc_state.metadata['original_size'] = os.path.getsize(file_path)
doc_state.metadata['last_modified'] = os.path.getmtime(file_path)
```

## Best Practices

1. **Regular backups**: Copy state files before major operations
2. **Meaningful names**: Use descriptive state file names
3. **Batch sizing**: Adjust based on file sizes and API limits
4. **Monitor failures**: Check failure patterns for systematic issues
5. **Clean exits**: Use Ctrl+C instead of kill -9
6. **State inspection**: Examine state files to debug issues

## Troubleshooting

### State File Corrupted
```bash
# Backup corrupted file
cp translation_state.json translation_state.json.bak

# Start fresh (will re-process everything)
python convert.py translate ./docs/ --state-file new_state.json
```

### High Failure Rate
1. Check network connectivity
2. Verify API credentials/quotas
3. Examine error messages in state file
4. Review document format compatibility

### Memory Issues
- Reduce batch size: `--batch-size 1`
- Process fewer files at once
- Increase system memory

## Future Enhancements

Potential improvements:
- [ ] Parallel processing for multiple documents
- [ ] Progress bar visualization
- [ ] Email notifications on completion/failure
- [ ] Integration with translation APIs (DeepL, Google Translate, etc.)
- [ ] Support for custom section detection rules
- [ ] State file compression for large projects
- [ ] Web UI for monitoring progress
- [ ] Detailed logging to file
- [ ] Resume from specific document/section
- [ ] Dry-run mode

## License

MIT License - Same as the main project
