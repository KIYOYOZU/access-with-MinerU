# MinerU PDF to Markdown Converter

一个简单易用的 PDF 转 Markdown 工具，基于 MinerU API 实现批量转换，并提供专业的 Markdown 翻译服务。

## ✨ 功能特点

### PDF 转换
- 📁 **批量转换** - 自动扫描目录下的所有 PDF 文件
- 🌐 **智能语言识别** - 根据文件名自动检测语言（支持中文、英文、日语、韩语、繁体中文）
- 🔄 **自动重试** - 网络请求失败自动重试，提高成功率
- 📊 **详细进度** - 清晰的转换进度和统计信息
- 🛡️ **健壮性强** - 完善的错误处理和输入验证
- 🎯 **零配置** - 只需配置 API Token 即可使用
- 📦 **结构化输出** - 自动解压并整理转换结果

### Markdown 翻译 (新功能)
- 🌏 **三阶段翻译工作流** - 文档分析 → 分段翻译 → 输出生成
- 📝 **双语并列格式** - 生成中英文对照的专业翻译文档
- 🔌 **可插拔提供商** - 支持 OpenAI 兼容 API 的灵活配置
- 📡 **实时进度流** - 事件驱动的进度更新和日志记录
- ⏸️ **取消支持** - 随时优雅地取消翻译操作
- ✅ **输入验证** - 完善的文件和配置验证
- 🎯 **智能分段** - 自动将文档分为最多 6 个部分进行处理

## 🔧 支持的功能

- ✅ OCR 文字识别
- ✅ 数学公式识别
- ✅ 表格识别
- ✅ 图片提取
- ✅ 布局分析
- ✅ Markdown 导出

## 📋 系统要求

- Python 3.7+
- requests 库
- MinerU API Token（在 [https://mineru.net/](https://mineru.net/) 申请）

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

或手动安装：

```bash
pip install requests openai
```

### 2. 配置 API Token

编辑 `.env` 文件，填入你的配置：

```env
# MinerU API Token - 在这里填入你的 API Token
MINERU_API_TOKEN=your_api_token_here

# PDF 所在目录 - 待翻译的 PDF 文件夹路径
PDF_DIR=D:\your\pdf\folder

# 输出目录 - 转换结果保存路径
OUTPUT_DIR=D:\your\output\folder

# 翻译服务配置（可选）
TRANSLATION_PROVIDER=openai
TRANSLATION_API_KEY=your_openai_key_here
TRANSLATION_BASE_URL=https://api.openai.com/v1
TRANSLATION_MODEL=gpt-4
```

### 3. 运行转换

**PDF 转换：**

```bash
python convert.py
```

**Markdown 翻译：**

```bash
# 翻译单个文件
python translate.py document.md

# 翻译多个文件
python translate.py file1.md file2.md

# 翻译目录中的所有文件
python translate.py /path/to/markdown/files/
```

## 📁 项目结构

```
MinerU_trans_workflow/
├── .env                        # 配置文件
├── convert.py                  # PDF 转换主程序
├── translate.py                # Markdown 翻译 CLI
├── translation_service.py      # 翻译服务核心模块
├── translation_provider.py     # 提供商抽象层
├── example_translation.py      # 翻译示例代码
├── test_translation_service.py # 单元测试
├── README.md                   # 项目说明文档
├── TRANSLATION_README.md       # 翻译服务详细文档
├── translation_prompt.md       # 翻译工作流说明
├── mineru_api_docs.md          # MinerU API 文档
└── requirements.txt            # Python 依赖
```

## ⚙️ 配置说明

### .env 配置文件

| 配置项 | 说明 | 示例 |
|--------|------|------|
| `MINERU_API_TOKEN` | MinerU API Token | `eyJ0eXAiOiJKV1QiLCJhbGc...` |
| `PDF_DIR` | PDF 文件所在目录 | `D:\documents\pdfs` |
| `OUTPUT_DIR` | 转换结果输出目录 | `D:\documents` |

**注意**：实际输出路径为 `OUTPUT_DIR/output/`

### 高级配置

如需修改转换参数，可编辑 `convert.py` 中的 `CONFIG` 字典：

```python
CONFIG = {
    "is_ocr": True,              # 启用 OCR
    "enable_formula": True,       # 启用公式识别
    "enable_table": True,         # 启用表格识别
    "check_interval": 10,         # 状态检查间隔（秒）
    "max_wait_time": 3600,        # 最大等待时间（秒）
    "max_retries": 3,             # 最大重试次数
    "retry_delay": 5,             # 重试延迟（秒）
}
```

## 📊 输出结构

转换完成后，每个 PDF 会在输出目录生成一个文件夹：

```
output/
├── MU-论文标题/
│   ├── images/                          # 提取的图片
│   │   ├── image1.png
│   │   └── image2.png
│   ├── xxx_content_list.json           # 内容列表
│   ├── xxx_model.json                  # 模型数据
│   ├── xxx_origin.pdf                  # 原始 PDF
│   ├── full.md                         # 完整 Markdown
│   └── layout.json                     # 布局信息
└── MU-Another_Document/
    └── ...
```

## 🌐 语言检测规则

程序会根据 PDF 文件名自动检测语言：

| 关键词 | 识别为 | API 参数 |
|--------|--------|----------|
| 日语、日文、japanese、japan、jp、日本 | 日语 | `japan` |
| 韩语、韩文、korean、korea、kr、한국 | 韩语 | `korean` |
| 繁体、繁體、traditional、cht、台湾、臺灣、香港 | 繁体中文 | `chinese_cht` |
| 其他（默认） | 中文/英文 | `ch` |

### 文件名示例

- `研究报告_japanese.pdf` → 识别为日语
- `论文_korean版.pdf` → 识别为韩语
- `说明书_繁体.pdf` → 识别为繁体中文
- `Deep Learning Paper.pdf` → 识别为中英文

## 💡 使用技巧

### 1. 批量转换

将所有待转换的 PDF 放在同一目录，程序会自动批量处理：

```
your_pdf_folder/
├── paper1.pdf
├── paper2.pdf
└── paper3.pdf
```

### 2. 查看转换进度

程序会显示实时进度：

```bash
[1/4]
============================================================
🚀 开始转换: example.pdf
============================================================
📤 上传文件: example.pdf
🌐 语言设置: ch
⬆️  正在上传...
✅ 上传成功
📋 任务ID: abc-123-def
⏳ 等待解析完成...
✅ 解析完成 (耗时 95 秒)
📥 下载结果...
📦 解压文件...
✅ 保存至: D:\output\MU-example
🎉 转换成功: example.pdf
```

### 3. 查看转换统计

转换完成后会显示详细统计：

```bash
============================================================
📊 转换统计
============================================================
✅ 成功: 3
❌ 失败: 1
📄 总计: 4

失败的文件:
  - corrupted_file.pdf
============================================================
```

## ⚠️ 注意事项

### 文件大小限制

- 单个 PDF 文件不超过 **200MB**
- 单个 PDF 页数不超过 **600页**

### API 配额

- 每个账号每天享有 **2000页** 最高优先级解析额度
- 超出额度后可能降低优先级或需要购买额度

### 网络要求

- 需要稳定的网络连接
- 上传大文件时可能需要较长时间
- 程序会自动重试失败的请求（最多 3 次）

### 文件过滤

程序会自动过滤掉以下文件：
- `*_origin.pdf` - API 输出的原始文件

## 🔍 常见问题

### Q: 转换失败怎么办？

A: 请检查：
1. API Token 是否正确
2. 网络连接是否稳定
3. PDF 文件是否损坏
4. 文件大小是否超过限制
5. 是否超出 API 配额

### Q: 转换速度慢怎么办？

A: 转换速度取决于：
1. PDF 文件大小和页数
2. 网络速度
3. 服务器负载
4. 是否启用 OCR、公式识别等功能

通常情况下，30页左右的文档需要 1-2 分钟。

### Q: 支持哪些语言？

A: 默认配置支持中文、英文，通过文件名可自动识别：
- 日语 (japan)
- 韩语 (korean)
- 繁体中文 (chinese_cht)

更多语言请参考 [PaddleOCR 支持的语言列表](https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html)。

### Q: 可以修改输出格式吗？

A: 目前仅支持 Markdown 格式。如需其他格式（如 HTML、LaTeX、DOCX），可以联系 MinerU 官方或手动转换 Markdown。

### Q: 转换的准确率如何？

A: 准确率取决于：
1. PDF 质量（扫描件需要 OCR）
2. 文档复杂度（表格、公式、图片等）
3. 语言识别设置

建议启用 OCR、公式识别和表格识别以获得最佳效果。

## 🛠️ 故障排查

### 错误：未设置 API Token

```bash
❌ 错误: 未设置 API Token
请在 .env 文件中设置 MINERU_API_TOKEN
```

**解决方法**：编辑 `.env` 文件，填入有效的 API Token。

### 错误：PDF 目录不存在

```bash
❌ 错误: PDF 目录不存在: D:\path\not\exist
```

**解决方法**：检查 `.env` 文件中的 `PDF_DIR` 路径是否正确。

### 错误：网络连接失败

```bash
⚠️  网络连接失败，5秒后重试 (1/3)...
```

**解决方法**：
1. 检查网络连接
2. 等待程序自动重试
3. 如果持续失败，检查防火墙或代理设置

### 错误：文件过大

```bash
❌ 文件过大 (250.5MB): example.pdf
```

**解决方法**：
1. 压缩 PDF 文件
2. 分割 PDF 为多个小文件
3. 使用在线 PDF 压缩工具

## 📈 性能优化

### 提高成功率

1. 确保网络稳定
2. 避免在高峰期使用
3. 适当增加重试次数和延迟

### 提高转换速度

1. 关闭不需要的功能（如公式识别）
2. 减少状态检查间隔
3. 使用更快的网络连接

## 📝 更新日志

### v2.0 (优化版)
- ✅ 删除不准确的进度显示
- ✅ 增加错误处理和重试机制
- ✅ 添加输入验证和边界条件处理
- ✅ 优化代码结构和日志输出
- ✅ 使用原始文件名命名输出文件夹
- ✅ 添加类型注解
- ✅ 改进用户体验

### v1.0 (初始版)
- ✅ 基本的 PDF 转换功能
- ✅ 自动语言检测
- ✅ 批量转换支持

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 🌏 Markdown 翻译服务

本项目新增了专业的 Markdown 翻译服务，实现三阶段翻译工作流，生成高质量的双语并列文档。

### 完整工作流

```bash
# 1. PDF 转换为 Markdown
python convert.py

# 2. 翻译 Markdown 为双语文档
python translate.py output/MU-document/auto/document.md

# 输出: 中英文对照-document.md
```

### 详细文档

请查看 [TRANSLATION_README.md](TRANSLATION_README.md) 获取：
- 详细的配置说明
- API 使用示例
- 自定义提供商实现
- 故障排查指南

### 翻译输出格式

```markdown
# Bilingual Translation - document.md

---

# English Heading

English paragraph 1.

English paragraph 2.

# 中文标题

中文段落 1。

中文段落 2。

---
```

### 支持的提供商

- ✅ OpenAI (GPT-4, GPT-3.5)
- ✅ Azure OpenAI
- ✅ OpenAI-compatible APIs (LocalAI, Ollama, etc.)
- 🔌 可扩展架构支持自定义提供商

## 🔗 相关链接

- [MinerU 官网](https://mineru.net/)
- [MinerU API 文档](https://mineru.net/api/docs)
- [PaddleOCR 支持的语言](https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html)
- [OpenAI API 文档](https://platform.openai.com/docs/api-reference)
- [翻译服务详细文档](TRANSLATION_README.md)

## 💬 联系方式

如有问题或建议，请通过 Issue 反馈。

---

**享受 PDF 转 Markdown 和专业翻译的便利吧！** 🎉
