# Release Notes - Version 3.0.0

**Release Date:** October 17, 2025

## 🎉 Major Features

### Translation Workflow System
Version 3.0 introduces a comprehensive **translation workflow** feature for batch processing Markdown documents with robust state management and resiliency.

#### Key Capabilities
- **State Persistence**: JSON-based state files track all progress
- **Pause/Resume**: Press Ctrl+C anytime - safely resume later
- **Smart Retry**: Exponential backoff for transient failures
- **Batch Processing**: Configure batch size for optimal throughput
- **Progress Tracking**: Per-document and per-section status monitoring

### CLI Enhancements
- **Subcommands**: New `convert` and `translate` commands
- **Backward Compatible**: Existing workflows work without changes
- **Enhanced Help**: Detailed help for each command

## 📚 Documentation Overhaul

### New Documentation Files
1. **CHANGELOG.md** - Comprehensive version history
2. **CLI_USAGE.md** - Complete CLI reference with examples
3. **MIGRATION_GUIDE.md** - Smooth upgrade path from v2.x
4. **RELEASE_NOTES_v3.0.md** - This file

### Enhanced Documentation
1. **README.md** - Expanded with translation workflow guide
2. **translation_prompt.md** - Enhanced with usage notes
3. **.env.example** - Template for easy configuration

## ⚙️ Configuration

### New Environment Variables
```env
TRANSLATION_STATE_FILE=translation_state.json  # State file path
TRANSLATION_BATCH_SIZE=5                       # Batch size
TRANSLATION_MAX_RETRIES=3                      # Max retry attempts
```

### Configuration System
- Centralized config loading
- Environment variable override support
- Validation with helpful error messages

## 🛠️ Development Improvements

### Repository Hygiene
- **.gitignore** - Proper Python project exclusions
- **pytest** - Added to requirements for testing
- **Type annotations** - Better code documentation

### Project Structure
```
MinerU_trans_workflow/
├── Documentation
│   ├── README.md (enhanced)
│   ├── CHANGELOG.md (new)
│   ├── MIGRATION_GUIDE.md (new)
│   ├── CLI_USAGE.md (new)
│   └── RELEASE_NOTES_v3.0.md (new)
├── Configuration
│   ├── .env.example (new)
│   └── .gitignore (new)
└── Core Files
    ├── convert.py
    ├── requirements.txt (updated)
    └── translation_prompt.md (enhanced)
```

## 🚀 Usage Examples

### Convert PDFs (Unchanged)
```bash
python convert.py
# or explicitly
python convert.py convert
```

### New Translation Workflow
```bash
# Translate files
python convert.py translate document.md

# Pause with Ctrl+C, then resume
python convert.py translate --resume

# Retry failures
python convert.py translate --retry-failed

# Custom batch size
python convert.py translate --batch-size 10 *.md
```

## 🔄 Migration from v2.0

**No migration needed!** Your existing setup continues to work:
- ✅ Existing .env files work unchanged
- ✅ `python convert.py` works as before
- ✅ All convert features unchanged

**Optional enhancements:**
1. Copy `.env.example` to see new options
2. Try `python convert.py convert` (explicit command)
3. Explore translation workflow

See [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md) for details.

## 📦 Dependencies

### Updated
```
requests>=2.31.0
pytest>=7.0         # New - for testing
```

## 🎯 Translation Workflow Details

### State File Structure
```json
{
  "created_at": "timestamp",
  "updated_at": "timestamp",
  "batch_size": 5,
  "paused": false,
  "documents": {
    "/path/to/file.md": {
      "status": "in_progress",
      "sections": [...]
    }
  }
}
```

### Command Options
- `--state-file FILE` - Custom state file path
- `--resume` - Resume from existing state
- `--retry-failed` - Retry all failed sections
- `--batch-size N` - Set batch size

### Workflow Process
1. **Document Analysis** - Split into max 6 sections
2. **Batch Processing** - Process multiple documents
3. **Progress Tracking** - Real-time status updates
4. **State Saving** - Automatic progress persistence
5. **Error Handling** - Retry with exponential backoff
6. **Completion Report** - Detailed statistics

## 🔍 Use Cases

### Large-Scale Translation
```bash
python convert.py translate output/MU-*/*.md --batch-size 20
```

### Long-Running Tasks
```bash
nohup python convert.py translate *.md > translation.log 2>&1 &
```

### Resume After Interruption
```bash
# Start
python convert.py translate large1.md large2.md
# Ctrl+C to pause
# Resume
python convert.py translate --resume
```

## 📖 Documentation Resources

| Document | Purpose |
|----------|---------|
| [README.md](README.md) | Main project documentation |
| [CLI_USAGE.md](CLI_USAGE.md) | Complete CLI reference |
| [CHANGELOG.md](CHANGELOG.md) | Version history |
| [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md) | Upgrade instructions |
| [translation_prompt.md](translation_prompt.md) | AI agent guidelines |

## 🐛 Known Issues

None at this time.

## 🙏 Acknowledgments

This release builds upon the solid foundation of v2.0 while introducing powerful new capabilities for document translation workflows.

## 📞 Support

- Review documentation files for guidance
- Check [CLI_USAGE.md](CLI_USAGE.md) for examples
- Submit issues for bugs or feature requests

---

**Enjoy Version 3.0!** 🎉

The combination of robust PDF conversion and powerful translation workflow makes this the most capable release yet.
