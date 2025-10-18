# Translation Service Documentation

## Overview

The translation service provides a robust, three-phase workflow for translating Markdown documents into bilingual side-by-side format, as described in `translation_prompt.md`. The service features pluggable language model providers, comprehensive event streaming, and support for cancellation and validation.

## Features

- **Three-Phase Workflow**: Document analysis, sectioned translation, and output generation
- **Pluggable Providers**: Support for OpenAI-compatible completion APIs
- **Event Streaming**: Real-time progress updates and logging
- **Cancellation Support**: Gracefully cancel translation operations
- **Validation**: Input file validation and error handling
- **Bilingual Output**: Creates "中英文对照-{filename}.md" files alongside originals
- **Configurable**: All settings can be configured via `.env` file

## Architecture

### Modules

1. **`translation_provider.py`**: Provider abstraction layer
   - `TranslationProvider`: Abstract base class for providers
   - `OpenAICompatibleProvider`: OpenAI-compatible API implementation
   - `create_provider()`: Factory function for creating providers

2. **`translation_service.py`**: Core translation service
   - `TranslationService`: Main service class implementing the three-phase workflow
   - `TranslationConfig`: Configuration data class
   - `TranslationEvent`: Event data structure for progress reporting
   - `EventType`: Enum for event types

3. **`translate.py`**: CLI tool for translating Markdown files

### Event System

The service uses an event-based system to stream progress updates:

```python
class EventType(Enum):
    STARTED = "started"
    PROGRESS = "progress"
    PHASE_START = "phase_start"
    PHASE_COMPLETE = "phase_complete"
    SECTION_START = "section_start"
    SECTION_COMPLETE = "section_complete"
    WARNING = "warning"
    ERROR = "error"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
```

Each event includes:
- `event_type`: Type of event
- `message`: Human-readable message
- `data`: Optional dictionary with structured data
- `timestamp`: Event timestamp

## Configuration

### Environment Variables

Add the following to your `.env` file:

```bash
# Translation Service Configuration
TRANSLATION_PROVIDER=openai
TRANSLATION_API_KEY=your_api_key_here
TRANSLATION_BASE_URL=https://api.openai.com/v1
TRANSLATION_MODEL=gpt-4
TRANSLATION_TEMPERATURE=0.3
TRANSLATION_MAX_TOKENS=
TRANSLATION_TIMEOUT=300
TRANSLATION_SOURCE_LANG=en
TRANSLATION_TARGET_LANG=zh
TRANSLATION_MAX_SECTIONS=6
```

### Configuration Options

| Variable | Description | Default |
|----------|-------------|---------|
| `TRANSLATION_PROVIDER` | Provider type (currently "openai") | openai |
| `TRANSLATION_API_KEY` | API key for authentication | (required) |
| `TRANSLATION_BASE_URL` | Base URL for API endpoint | https://api.openai.com/v1 |
| `TRANSLATION_MODEL` | Model identifier | gpt-4 |
| `TRANSLATION_TEMPERATURE` | Sampling temperature (0-2) | 0.3 |
| `TRANSLATION_MAX_TOKENS` | Max tokens to generate (optional) | None |
| `TRANSLATION_TIMEOUT` | Request timeout in seconds | 300 |
| `TRANSLATION_SOURCE_LANG` | Source language code | en |
| `TRANSLATION_TARGET_LANG` | Target language code | zh |
| `TRANSLATION_MAX_SECTIONS` | Maximum document sections | 6 |

## Usage

### Command Line Interface

```bash
# Translate a single file
python translate.py document.md

# Translate multiple files
python translate.py file1.md file2.md file3.md

# Translate all markdown files in a directory
python translate.py /path/to/markdown/files/

# Translate all markdown files in current directory
python translate.py
```

### Programmatic Usage

```python
from translation_service import (
    TranslationService,
    TranslationConfig,
    TranslationEvent,
    EventType
)

# Define event handler
def on_event(event: TranslationEvent):
    print(f"[{event.event_type.value}] {event.message}")

# Create configuration
config = TranslationConfig(
    api_key="your_api_key",
    base_url="https://api.openai.com/v1",
    model="gpt-4",
    temperature=0.3,
    source_language="en",
    target_language="zh"
)

# Create service
service = TranslationService(config, event_callback=on_event)

# Translate a file
output_path = service.translate_file("input.md", output_dir="output")
print(f"Translation saved to: {output_path}")

# Translate multiple files
results = service.translate_files(
    ["file1.md", "file2.md"],
    output_dir="output"
)

# Cancel translation (from another thread or signal handler)
service.cancel()
```

### Custom Provider Implementation

You can implement custom providers by extending the `TranslationProvider` base class:

```python
from translation_provider import TranslationProvider

class CustomProvider(TranslationProvider):
    def __init__(self, **kwargs):
        # Initialize your provider
        pass
    
    def complete(self, messages, stream=False):
        # Implement completion logic
        pass
    
    def stream_complete(self, messages):
        # Implement streaming logic
        pass
```

## Three-Phase Workflow

### Phase 1: Document Structure Analysis

1. Scans the entire document
2. Identifies sections and creates a section map (max 6 sections)
3. Merges small sections if necessary
4. Reports structure with line ranges, paragraph counts, figures, and tables
5. Estimates translation time
6. Warns if document is large (>500 paragraphs)

### Phase 2: Sectioned Translation

For each section:
1. Announces section being translated
2. Sends section content to the translation provider
3. Receives bilingual translation following the format rules
4. Verifies completeness
5. Reports section completion with statistics

### Phase 3: Output Generation

1. Creates output file: "中英文对照-{filename}.md"
2. Writes header with metadata
3. Appends all translated sections with separators
4. Reports final statistics

## Output Format

The service generates bilingual Markdown files with the following structure:

```markdown
# Bilingual Translation - original.md

_Original file: original.md_

---

# English Heading

English paragraph 1.

English paragraph 2.

# 中文标题

中文段落 1。

中文段落 2。

---

## Next Section Title
...
```

### Format Rules

- **Headings**: English first, Chinese below (same level), blank line before content
- **Paragraphs**: Groups 2-5 related English paragraphs, then Chinese translation below
- **Formulas**: LaTeX formulas 100% unchanged
- **Code**: Code blocks unchanged, only comments translated
- **Images**: Once per language section
- **Tables**: Keep structure, translate text content
- **Citations**: Keep original format

## Error Handling

The service handles various error conditions:

1. **File Errors**: Missing files, empty files, invalid UTF-8
2. **API Errors**: Network failures, timeouts, authentication errors
3. **Large Documents**: Warns if >500 paragraphs
4. **Missing Images**: Notes missing images and continues
5. **Translation Failures**: Emits error events with details

## Cancellation

Translation operations can be cancelled:

```python
# In one thread
service = TranslationService(config)

# In another thread or signal handler
service.cancel()
```

When cancelled:
- Current operation stops gracefully
- Emits `CANCELLED` event
- Raises exception in the translation thread

## Integration with Existing Folder Structure

The translation service integrates seamlessly with the existing MinerU conversion workflow:

```
project/
├── input.pdf              # Original PDF
├── MU-input/              # MinerU conversion output
│   ├── auto/
│   │   └── input.md       # Converted Markdown
│   └── images/
│       └── *.png          # Extracted images
└── 中英文对照-input.md     # Translated bilingual output
```

Workflow:
1. Convert PDF to Markdown using `convert.py`
2. Translate the Markdown using `translate.py`
3. Bilingual output appears alongside the original

## Provider Configuration Examples

### OpenAI

```bash
TRANSLATION_PROVIDER=openai
TRANSLATION_API_KEY=sk-...
TRANSLATION_BASE_URL=https://api.openai.com/v1
TRANSLATION_MODEL=gpt-4
```

### Azure OpenAI

```bash
TRANSLATION_PROVIDER=openai
TRANSLATION_API_KEY=your_azure_key
TRANSLATION_BASE_URL=https://your-resource.openai.azure.com/openai/deployments/your-deployment
TRANSLATION_MODEL=gpt-4
```

### OpenAI-Compatible Services (e.g., LocalAI, Ollama)

```bash
TRANSLATION_PROVIDER=openai
TRANSLATION_API_KEY=not-needed
TRANSLATION_BASE_URL=http://localhost:8080/v1
TRANSLATION_MODEL=llama2
```

## Best Practices

1. **API Keys**: Never commit `.env` file with real API keys
2. **Model Selection**: Use GPT-4 or equivalent for best translation quality
3. **Temperature**: Keep temperature low (0.3) for consistent translations
4. **Timeouts**: Increase timeout for large documents or slow networks
5. **Sections**: Default max_sections=6 balances completeness and API calls
6. **Batch Processing**: Process multiple files sequentially to manage API rate limits

## Troubleshooting

### API Key Error
```
❌ Error: Translation API key not configured
```
**Solution**: Set `TRANSLATION_API_KEY` in `.env` file

### Network Timeout
```
❌ Translation failed: Request timed out after 300 seconds
```
**Solution**: Increase `TRANSLATION_TIMEOUT` in `.env`

### Rate Limit Error
```
❌ Translation failed: API request failed: HTTP 429
```
**Solution**: Add delay between translations or upgrade API plan

### Empty Output
```
❌ Translation failed: File is empty
```
**Solution**: Verify input file contains content

## Future Enhancements

Possible future improvements:

1. Additional provider support (Google Translate API, DeepL, etc.)
2. Parallel section translation for faster processing
3. Translation memory/caching for repeated content
4. Custom prompt templates per language pair
5. Quality assessment and validation
6. Web UI for configuration and monitoring
7. Batch API support for more efficient processing

## API Reference

See inline documentation in `translation_service.py` and `translation_provider.py` for detailed API reference.

## License

Same as the parent project.
