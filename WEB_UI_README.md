# MinerU PDF Converter - Web UI

A Gradio-based web interface for the MinerU PDF to Markdown converter.

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Launch Web UI

```bash
python web_ui.py
```

The web interface will automatically open in your default browser at `http://localhost:7860`

## ✨ Features

### 📁 File Selection
- **Upload Files**: Drag and drop or select PDF files directly
- **Folder Path**: Enter a folder path to process all PDFs in that directory
- **Default Directory**: Uses the PDF_DIR from .env if no files specified

### ⚙️ Feature Toggles
- **OCR**: Enable optical character recognition for scanned documents
- **Formula Recognition**: Extract and convert mathematical formulas
- **Table Recognition**: Identify and preserve table structures

### 🔧 Configuration
- **API Token**: Your MinerU API token (required)
- **PDF Directory**: Default directory to scan for PDFs
- **Output Directory**: Where converted files are saved
- **Advanced Settings**: Fine-tune timing, retries, and intervals

### 🎮 Execution Controls
- **Start Conversion**: Begin processing selected PDFs
- **Cancel**: Stop the conversion at any time
- **Real-time Logs**: See detailed progress and status messages
- **Success/Failure Summary**: Get a complete report when finished

### 💾 Configuration Management
- **Auto-fill from .env**: Configuration fields are automatically populated
- **Save to .env**: Persist your settings for future use
- **Validation**: Required fields are checked before conversion starts

## 📖 Usage Guide

### Basic Workflow

1. **Configure API Token** (First Time)
   - Go to the **Configuration** tab
   - Enter your MinerU API token
   - Click **Save Configuration to .env**

2. **Select Files**
   - Go to the **Conversion** tab
   - Upload PDFs or enter a folder path
   - Adjust feature toggles as needed

3. **Start Conversion**
   - Click **Start Conversion**
   - Monitor progress in the logs section
   - Wait for completion or cancel if needed

4. **Check Results**
   - View the success/failure summary
   - Find converted files in `output/MU-{filename}/`

### Advanced Configuration

#### Timing Settings
- **Check Interval**: How often to poll for conversion status (default: 3s)
- **Max Wait Time**: Maximum time to wait for a conversion (default: 3600s)

#### Retry Settings
- **Max Retries**: Number of attempts for failed network requests (default: 3)
- **Retry Delay**: Wait time between retry attempts (default: 5s)

## 🌐 Language Detection

Files are automatically detected based on filename keywords:

| Keywords | Language | API Parameter |
|----------|----------|---------------|
| 日語, 日文, japanese, japan, jp | Japanese | `japan` |
| 韓語, 韓文, korean, korea, kr | Korean | `korean` |
| 繁體, traditional, cht, 台灣, 香港 | Traditional Chinese | `chinese_cht` |
| *default* | Chinese/English | `ch` |

## ⚠️ Important Notes

### API Limitations
- Maximum file size: **200 MB**
- Maximum pages: **600 pages per PDF**
- Daily quota: **2000 pages** at high priority

### Network Requirements
- Stable internet connection required
- Large files may take several minutes to upload
- Automatic retry on network failures (up to 3 times)

### Output Structure
Each PDF generates a folder: `output/MU-{filename}/`
```
MU-filename/
├── full.md              # Complete Markdown output
├── images/              # Extracted images
│   ├── image1.png
│   └── image2.png
├── *_origin.pdf         # Original PDF copy
├── *_content_list.json  # Content structure
├── *_model.json         # Processing metadata
└── layout.json          # Layout information
```

## 🔄 Background Processing

The web UI runs conversions in background threads with:
- **Non-blocking UI**: Continue using the interface while converting
- **Cancellation Support**: Stop processing at any time
- **Progress Updates**: Real-time status and progress bars
- **Error Handling**: Graceful handling of failures with detailed logs

## 🆚 CLI vs Web UI

Both interfaces share the same core functionality:

| Feature | CLI (`convert.py`) | Web UI (`web_ui.py`) |
|---------|-------------------|---------------------|
| Batch Processing | ✅ | ✅ |
| Configuration from .env | ✅ | ✅ |
| Real-time Logs | ✅ | ✅ |
| File Upload | ❌ | ✅ |
| Graphical Interface | ❌ | ✅ |
| Cancellation | Ctrl+C only | ✅ Button |
| Configuration Saving | Manual edit | ✅ UI button |
| Progress Bar | Text-based | ✅ Visual |

**Use CLI when**: Running automated scripts, batch processing, server environments

**Use Web UI when**: Interactive use, visual feedback needed, testing configurations

## 🛠️ Troubleshooting

### Port Already in Use
If port 7860 is already in use, edit `web_ui.py`:
```python
app.launch(
    server_port=7860,  # Change this to another port
    ...
)
```

### Import Errors
Make sure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Configuration Not Saving
Check that `.env` file has write permissions:
```bash
chmod 644 .env
```

### Conversion Fails
1. Verify API token is valid
2. Check network connection
3. Ensure PDF file is not corrupted
4. Confirm file size is under 200MB

## 🔗 Related Links

- [Main README](README.md) - CLI usage and detailed documentation
- [MinerU Website](https://mineru.net/)
- [MinerU API Documentation](https://mineru.net/api/docs)
- [Gradio Documentation](https://gradio.app/docs/)

## 💡 Tips

1. **Save Configuration**: Always save your API token to .env for convenience
2. **Monitor Logs**: Watch the logs for any warnings or errors
3. **Cancel Gracefully**: Use the Cancel button instead of closing the browser
4. **Check Output**: Verify converted files in the output directory after completion

---

**Enjoy converting PDFs with the intuitive web interface!** 🎉
