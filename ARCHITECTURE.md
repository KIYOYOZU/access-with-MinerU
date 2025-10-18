# MinerU Converter - Architecture Documentation

## Overview

The MinerU PDF to Markdown converter has been refactored into a modular architecture that separates concerns and enables reuse across different interfaces (CLI, Web UI, API).

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     User Interfaces                          │
├─────────────────┬───────────────┬───────────────────────────┤
│   CLI (convert.py)   │   Web UI (future)   │   API (future)   │
└──────────┬───────────┴───────────┴───────────────────────────┘
           │
           │  Uses
           ▼
    ┌──────────────────────────┐
    │  ConversionService       │
    │  (service.py)            │
    │                          │
    │  - upload_pdf()          │
    │  - wait_for_completion() │
    │  - download_result()     │
    │  - convert_pdf()         │
    │  - start() / stop()      │
    └──────────┬───────────────┘
               │
               │  Uses
               ▼
        ┌──────────────────┐
        │  MinerUConfig    │
        │  (config.py)     │
        │                  │
        │  - from_env()    │
        │  - validate()    │
        │  - save_to_env() │
        │  - with_overrides()│
        └──────────────────┘
```

## Modules

### 1. `config.py` - Configuration Management

**Purpose**: Centralized configuration handling with validation and persistence.

**Key Classes**:
- `MinerUConfig`: Dataclass holding all configuration parameters

**Features**:
- Load configuration from `.env` files
- Runtime validation of all parameters
- Support for runtime overrides without modifying files
- Persistence back to disk
- Type-safe configuration with defaults

**Usage Example**:
```python
from config import MinerUConfig

# Load from .env
config = MinerUConfig.from_env_file()

# Create override for specific use case
custom_config = config.with_overrides(
    base_url="https://custom-api.example.com/api/v4",
    check_interval=10
)

# Save to file
custom_config.save_to_env_file("custom.env")
```

**Configuration Parameters**:
- `api_token`: MinerU API authentication token (required)
- `base_url`: MinerU API base URL (default: https://mineru.net/api/v4)
- `pdf_dir`: Directory containing PDF files to convert
- `output_dir`: Base directory for conversion results
- `is_ocr`: Enable OCR for scanned documents
- `enable_formula`: Enable mathematical formula recognition
- `enable_table`: Enable table extraction
- `check_interval`: Polling interval in seconds
- `max_wait_time`: Maximum time to wait for conversion
- `max_retries`: Maximum retry attempts for network requests
- `retry_delay`: Delay between retries in seconds
- `max_file_size`: Maximum allowed PDF file size in bytes

### 2. `service.py` - Conversion Service

**Purpose**: Reusable conversion logic with event-based progress reporting.

**Key Classes**:
- `ConversionService`: Main service class for PDF conversion
- `ConversionEvent`: Structured event object for progress/log reporting
- `EventType`: Enum for event types (INFO, SUCCESS, WARNING, ERROR, PROGRESS)

**Features**:
- Event-based architecture for flexible logging/reporting
- Start/stop hooks for lifecycle management
- Stateful operation tracking
- Separation of conversion logic from presentation
- Network retry logic with exponential backoff
- Language detection from filenames

**Usage Example**:
```python
from config import MinerUConfig
from service import ConversionService, ConversionEvent

def handle_event(event: ConversionEvent):
    print(f"[{event.event_type.value}] {event.message}")

config = MinerUConfig.from_env_file()
service = ConversionService(config, event_callback=handle_event)

service.start()
success = service.convert_pdf("document.pdf")
service.stop()
```

**Event Types**:
- `INFO`: Informational messages
- `SUCCESS`: Successful operations
- `WARNING`: Non-fatal issues (e.g., retries)
- `ERROR`: Fatal errors
- `PROGRESS`: Long-running operation updates

### 3. `convert.py` - CLI Interface

**Purpose**: Command-line interface for batch PDF conversion.

**Features**:
- Maintains backward compatibility with original CLI
- Automatically discovers PDF files in configured directory
- Batch processing with statistics
- Pretty-printed progress and results
- Error handling with detailed messages

**Usage**:
```bash
python convert.py
```

The CLI loads configuration from `.env` and processes all PDFs in the configured directory.

## Design Principles

### 1. Separation of Concerns
- **Configuration**: Handled by `config.py`
- **Business Logic**: Handled by `service.py`
- **Presentation**: Handled by `convert.py` (CLI) or future Web UI

### 2. Dependency Injection
The `ConversionService` accepts a `MinerUConfig` object, making it easy to:
- Test with mock configurations
- Support multiple configurations simultaneously
- Override settings at runtime

### 3. Event-Driven Architecture
Instead of direct `print()` statements, the service emits structured events:
- Enables logging to files, databases, or websockets
- Allows filtering and routing of different event types
- Makes testing easier (assert on events rather than stdout)

### 4. Immutability
The `with_overrides()` method creates new config instances rather than modifying existing ones, preventing side effects.

### 5. Validation
Configuration validation happens at initialization, providing fast feedback for misconfigurations.

## Migration Guide

### For CLI Users
No changes required! The CLI maintains full backward compatibility.

### For Developers
Old pattern:
```python
# Everything was in convert.py with global state
API_TOKEN = env_config['api_token']
def upload_pdf(pdf_path):
    print("Uploading...")
    # ... direct prints everywhere
```

New pattern:
```python
from config import MinerUConfig
from service import ConversionService

config = MinerUConfig.from_env_file()
service = ConversionService(config, event_callback=my_handler)
service.convert_pdf(pdf_path)
```

## Future Enhancements

### Web UI Integration
```python
from flask import Flask, websocket
from service import ConversionService, ConversionEvent

@app.websocket('/convert')
def convert_endpoint(ws):
    def send_progress(event):
        ws.send_json({
            'type': event.event_type.value,
            'message': event.message,
            'data': event.data
        })
    
    config = get_user_config()
    service = ConversionService(config, event_callback=send_progress)
    # ... handle conversion
```

### Async Support
Future versions could add async methods for better concurrency:
```python
async def convert_pdf_async(self, pdf_path: str) -> bool:
    # Non-blocking conversion
    pass
```

### Database Logging
```python
def db_event_handler(event: ConversionEvent):
    db.insert('conversion_logs', {
        'type': event.event_type.value,
        'message': event.message,
        'timestamp': event.timestamp,
        'data': json.dumps(event.data)
    })

service = ConversionService(config, event_callback=db_event_handler)
```

## Testing

### Unit Tests
Each module can be tested independently:

```python
# Test config
def test_config_validation():
    config = MinerUConfig(api_token=None)  # Should raise ValueError

# Test service with mock
def test_service_conversion():
    events = []
    config = MinerUConfig(api_token="test", ...)
    service = ConversionService(config, event_callback=events.append)
    # ... assert on events
```

### Integration Tests
```python
def test_cli_integration():
    # Test full CLI flow
    result = subprocess.run(['python', 'convert.py'], capture_output=True)
    assert result.returncode == 0
```

## Performance Considerations

1. **Configuration Loading**: Cached in memory, loaded once per service instance
2. **Event Callbacks**: Called synchronously; use queues for expensive operations
3. **Network Retries**: Configurable retry logic prevents unnecessary failures
4. **File Streaming**: Large files are streamed during download to manage memory

## Security

1. **API Token**: Stored in `.env` file, never hardcoded
2. **File Validation**: Size and type checks before processing
3. **Path Traversal**: Output paths are sanitized
4. **Network Timeouts**: Prevents indefinite hangs

## Contributing

When adding features:
1. Keep modules focused and single-purpose
2. Emit events rather than printing directly in `service.py`
3. Add configuration parameters to `MinerUConfig` dataclass
4. Update this documentation
5. Maintain backward compatibility for CLI users
