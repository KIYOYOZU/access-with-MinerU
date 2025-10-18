# Usage Examples

This document provides practical examples for using the MinerU PDF Converter in different scenarios.

## Table of Contents
- [CLI Examples](#cli-examples)
- [Web UI Examples](#web-ui-examples)
- [Configuration Examples](#configuration-examples)

## CLI Examples

### Example 1: Basic Single Directory Conversion

```bash
# 1. Set up your .env file
cat > .env << EOF
MINERU_API_TOKEN=your_api_token_here
PDF_DIR=./pdfs
OUTPUT_DIR=./results
EOF

# 2. Create PDF directory and add files
mkdir -p pdfs
cp your_document.pdf pdfs/

# 3. Run conversion
python convert.py
```

### Example 2: Batch Processing with Different Languages

```bash
# Organize PDFs with language indicators in filenames
pdfs/
├── research_paper_japanese.pdf    # Will use Japanese OCR
├── thesis_korean.pdf               # Will use Korean OCR
├── manual_繁體.pdf                  # Will use Traditional Chinese OCR
└── report.pdf                      # Will use Chinese/English OCR

# Run conversion
python convert.py
```

### Example 3: Processing Large Batches

```bash
# For large batches, you might want to log output
python convert.py 2>&1 | tee conversion_log.txt

# Or run in background
nohup python convert.py > conversion.log 2>&1 &

# Monitor progress
tail -f conversion.log
```

## Web UI Examples

### Example 1: First Time Setup

1. **Launch the Web UI**:
   ```bash
   python web_ui.py
   ```

2. **Configure API Token**:
   - Click the "Configuration" tab
   - Enter your MinerU API token
   - Set default PDF and output directories
   - Click "Save Configuration to .env"

3. **Convert Your First PDF**:
   - Go to "Conversion" tab
   - Upload a PDF file or specify a folder
   - Enable desired features (OCR, Formula, Table recognition)
   - Click "Start Conversion"
   - Monitor progress in the logs

### Example 2: Upload Multiple Files

1. Launch Web UI: `python web_ui.py`
2. In the "Conversion" tab:
   - Click the file upload area
   - Select multiple PDF files (Ctrl+Click or Cmd+Click)
   - Adjust feature toggles as needed
   - Click "Start Conversion"

### Example 3: Process Entire Folder

1. Launch Web UI: `python web_ui.py`
2. In the "Conversion" tab:
   - Enter folder path: `/home/user/documents/pdfs`
   - Enable required features
   - Click "Start Conversion"
   - All PDFs in the folder will be processed

### Example 4: Custom Configuration per Job

1. Launch Web UI: `python web_ui.py`
2. Configure for specific job:
   - Go to "Configuration" tab
   - Adjust "Check Interval" to 5 seconds (for faster feedback)
   - Set "Max Wait Time" to 7200 for large files
   - Set "Max Retries" to 5 for unreliable connections
3. Return to "Conversion" tab and start processing

### Example 5: Cancelling Long-Running Jobs

1. Start a conversion with many files
2. Monitor progress in logs
3. If needed, click the "Cancel" button
4. The current file will complete, then processing stops
5. Check the summary for what was completed

## Configuration Examples

### Example 1: Minimal Configuration (.env)

```env
# Minimum required configuration
MINERU_API_TOKEN=eyJ0eXAiOiJKV1QiLCJhbGc...
PDF_DIR=./input
OUTPUT_DIR=./output
```

### Example 2: Production Configuration (.env)

```env
# Production environment with absolute paths
MINERU_API_TOKEN=eyJ0eXAiOiJKV1QiLCJhbGc...
PDF_DIR=/data/pdfs/incoming
OUTPUT_DIR=/data/pdfs/processed
```

### Example 3: Development Configuration (.env)

```env
# Development environment with relative paths
MINERU_API_TOKEN=eyJ0eXAiOiJKV1QiLCJhbGc...
PDF_DIR=./test_data
OUTPUT_DIR=./test_output
```

### Example 4: Programmatic Configuration

```python
# custom_convert.py
import convert

# Override configuration programmatically
convert.API_TOKEN = "your_token_here"
convert.PDF_DIR = "./custom_pdfs"
convert.OUTPUT_DIR = "./custom_output"
convert.CONFIG.update({
    'is_ocr': True,
    'enable_formula': False,  # Disable formula recognition
    'enable_table': True,
    'check_interval': 5,
    'max_retries': 5,
})

# Use the conversion function
if convert.convert_pdf("./custom_pdfs/document.pdf"):
    print("Conversion successful!")
```

## Advanced Scenarios

### Scenario 1: Automated Pipeline

```bash
#!/bin/bash
# watch_and_convert.sh - Monitor a directory and auto-convert new PDFs

WATCH_DIR="./incoming"
PROCESSED_DIR="./processed"

while true; do
    # Find new PDFs
    for pdf in "$WATCH_DIR"/*.pdf; do
        if [ -f "$pdf" ]; then
            echo "Found new PDF: $pdf"
            
            # Update .env to point to this file
            PDF_DIR=$(dirname "$pdf")
            
            # Run conversion
            python convert.py
            
            # Move processed file
            mv "$pdf" "$PROCESSED_DIR/"
        fi
    done
    
    sleep 60
done
```

### Scenario 2: Parallel Processing (Multiple Instances)

```bash
# Split PDFs into multiple directories
mkdir -p pdfs_batch_{1..4}

# Distribute files
# ... copy files to each batch directory ...

# Run multiple instances (in separate terminals or tmux)
PDF_DIR=pdfs_batch_1 python convert.py &
PDF_DIR=pdfs_batch_2 python convert.py &
PDF_DIR=pdfs_batch_3 python convert.py &
PDF_DIR=pdfs_batch_4 python convert.py &

# Wait for all to complete
wait
```

### Scenario 3: Integration with Web Application

```python
# flask_integration.py
from flask import Flask, request, jsonify
import os
import convert

app = Flask(__name__)

@app.route('/convert', methods=['POST'])
def convert_endpoint():
    """API endpoint to convert PDFs"""
    pdf_file = request.files['pdf']
    
    # Save temporarily
    temp_path = f"./temp/{pdf_file.filename}"
    pdf_file.save(temp_path)
    
    # Convert
    convert.API_TOKEN = os.environ.get('MINERU_API_TOKEN')
    success = convert.convert_pdf(temp_path)
    
    if success:
        return jsonify({'status': 'success', 'message': 'Conversion completed'})
    else:
        return jsonify({'status': 'error', 'message': 'Conversion failed'}), 500

if __name__ == '__main__':
    app.run(port=5000)
```

## Tips and Best Practices

### Organizing Files

```
project/
├── pdfs/
│   ├── japanese/          # Japanese documents
│   ├── korean/            # Korean documents
│   ├── chinese/           # Chinese documents
│   └── english/           # English documents
├── output/                # Converted results
│   ├── MU-doc1/
│   ├── MU-doc2/
│   └── ...
└── archive/               # Processed originals
    └── ...
```

### Monitoring and Logging

```bash
# CLI with detailed logging
python convert.py 2>&1 | tee -a "conversion_$(date +%Y%m%d_%H%M%S).log"

# Parse logs for errors
grep "❌" conversion.log

# Count successes
grep "🎉 转换成功" conversion.log | wc -l
```

### Error Recovery

```bash
# Find failed files from logs
grep "💔 转换失败" conversion.log | cut -d: -f2 > failed_files.txt

# Retry failed files
while read file; do
    echo "Retrying: $file"
    # Copy to retry directory
    cp "pdfs/$file" "retry/"
done < failed_files.txt

# Update .env to point to retry directory
PDF_DIR=retry python convert.py
```

## Troubleshooting Examples

### Example 1: Testing API Connection

```python
# test_api.py
import requests
import os

API_TOKEN = os.environ.get('MINERU_API_TOKEN')
headers = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}

# Test API endpoint
response = requests.get(
    "https://mineru.net/api/v4/extract-results/batch/test",
    headers=headers
)

print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")
```

### Example 2: Validating PDFs Before Conversion

```bash
# validate_pdfs.sh
for pdf in pdfs/*.pdf; do
    echo "Checking: $pdf"
    
    # Check file size
    size=$(stat -f%z "$pdf" 2>/dev/null || stat -c%s "$pdf")
    if [ $size -gt 209715200 ]; then
        echo "  ❌ Too large: $(($size / 1024 / 1024)) MB"
    fi
    
    # Check if valid PDF
    if file "$pdf" | grep -q "PDF"; then
        echo "  ✅ Valid PDF"
    else
        echo "  ❌ Invalid PDF"
    fi
done
```

---

For more information, see:
- [README.md](README.md) - Main documentation
- [WEB_UI_README.md](WEB_UI_README.md) - Web UI guide
