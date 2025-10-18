# Quick Start Guide

## 🚀 Get Started in 3 Steps

### Option 1: Web UI (Recommended for First-Time Users)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the web interface
python web_ui.py

# 3. Configure in browser
# - Open http://localhost:7860 (opens automatically)
# - Go to "Configuration" tab
# - Enter your MinerU API token
# - Click "Save Configuration"
# - Go to "Conversion" tab and upload PDFs!
```

### Option 2: CLI (For Automation & Scripts)

```bash
# 1. Install dependencies
pip install requests

# 2. Configure .env file
cat > .env << EOF
MINERU_API_TOKEN=your_api_token_here
PDF_DIR=./pdfs
OUTPUT_DIR=./output
EOF

# 3. Add PDFs and run
mkdir -p pdfs
cp your_file.pdf pdfs/
python convert.py
```

## 📝 Where to Get Your API Token

1. Visit [https://mineru.net/](https://mineru.net/)
2. Sign up or log in
3. Go to your account settings
4. Copy your API token
5. Paste it in the Web UI or .env file

## 🎯 Common Use Cases

### Convert a Single PDF
```bash
# Web UI: Just upload the file and click "Start Conversion"
# CLI: Put PDF in pdfs/ folder and run python convert.py
```

### Convert Multiple PDFs
```bash
# Web UI: Upload multiple files at once or specify folder path
# CLI: Put all PDFs in pdfs/ folder and run python convert.py
```

### Japanese/Korean/Chinese Documents
```bash
# Web UI: Just upload - language auto-detected from filename
# CLI: Add language keywords to filename:
#   - paper_japanese.pdf (uses Japanese OCR)
#   - document_korean.pdf (uses Korean OCR)
#   - manual_繁體.pdf (uses Traditional Chinese OCR)
```

## 📂 Output Location

Converted files are saved to:
```
output/MU-{filename}/
├── full.md              # Your converted Markdown!
├── images/              # Extracted images
└── ... (other files)
```

## ❓ Need Help?

- **Web UI Guide**: See [WEB_UI_README.md](WEB_UI_README.md)
- **CLI Guide**: See [README.md](README.md)
- **Examples**: See [USAGE_EXAMPLES.md](USAGE_EXAMPLES.md)
- **Implementation Details**: See [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)

## ⚠️ Common Issues

### "API Token is required"
→ Enter your token in Configuration tab (Web UI) or .env file (CLI)

### "No PDF files found"
→ Upload files (Web UI) or check PDF_DIR path (CLI)

### "File too large"
→ Max file size is 200MB, compress your PDF first

### "Connection failed"
→ Check your internet connection and API token

## 🎉 Success Looks Like

```
✅ 解析完成 (耗时 95 秒)
📥 下载结果...
📦 解压文件...
✅ 保存至: ./output/MU-yourfile
🎉 转换成功: yourfile.pdf
```

Your Markdown file is ready at: `output/MU-yourfile/full.md`

---

**Ready to convert? Start with the Web UI for the easiest experience!**

```bash
python web_ui.py
```
