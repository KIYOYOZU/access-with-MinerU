# MinerU PDF to Markdown Converter

一个简单易用的 PDF 转 Markdown 工具，基于 MinerU API 实现批量转换和翻译工作流。

> 📚 **新手？** 查看 [快速入门指南](QUICKSTART.md) 3 分钟上手！  
> 🔄 **升级用户？** 查看 [升级指南](MIGRATION_GUIDE.md) 了解 v3.0 新特性！

## ✨ 功能特点

### PDF 转换功能
- 📁 **批量转换** - 自动扫描目录下的所有 PDF 文件
- 🌐 **智能语言识别** - 根据文件名自动检测语言（支持中文、英文、日语、韩语、繁体中文）
- 🔄 **自动重试** - 网络请求失败自动重试，提高成功率
- 📊 **详细进度** - 清晰的转换进度和统计信息
- 🛡️ **健壮性强** - 完善的错误处理和输入验证
- 🎯 **零配置** - 只需配置 API Token 即可使用
- 📦 **结构化输出** - 自动解压并整理转换结果

### 翻译工作流功能 (v3.0 新增)
- 🔄 **状态持久化** - JSON 状态文件跟踪所有进度，支持暂停/恢复
- ⏸️ **优雅暂停** - Ctrl+C 安全中断，完成当前任务后保存状态
- 🔁 **智能重试** - 指数退避重试机制，自动处理临时失败
- 📦 **批量处理** - 可配置批量大小，高效处理多个文档
- 📈 **进度追踪** - 文档级和章节级详细状态跟踪
- 💾 **断点续传** - 从任意中断点恢复，跳过已完成部分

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

或者仅安装核心依赖：

```bash
pip install requests
```

### 2. 配置 API Token

复制 `.env.example` 为 `.env`，然后编辑填入你的配置：

```bash
cp .env.example .env
```

```env
# ==================== MinerU 转换配置 ====================
# MinerU API Token - 在这里填入你的 API Token
MINERU_API_TOKEN=your_api_token_here

# PDF 所在目录 - 待翻译的 PDF 文件夹路径
PDF_DIR=/path/to/your/pdf/folder

# 输出目录 - 转换结果保存路径
OUTPUT_DIR=/path/to/your/output/folder

# ==================== 翻译工作流配置 ====================
# 状态文件路径 - 用于暂停/恢复翻译进度 (可选)
# TRANSLATION_STATE_FILE=translation_state.json

# 批处理大小 - 一次处理的文档数量 (可选，默认: 5)
# TRANSLATION_BATCH_SIZE=5

# 最大重试次数 - 失败后的重试次数 (可选，默认: 3)
# TRANSLATION_MAX_RETRIES=3
```

### 3. 运行转换或翻译

#### PDF 转换为 Markdown

```bash
# 默认使用 convert 命令
python convert.py

# 或显式指定
python convert.py convert
```

#### 运行翻译工作流

```bash
python convert.py translate <input.md> [input2.md ...]
```

## 📁 项目结构

```
MinerU_trans_workflow/
├── .env                      # 配置文件（需从 .env.example 复制）
├── .env.example              # 配置文件模板
├── .gitignore                # Git 忽略文件
├── convert.py                # 主程序 - PDF 转换和翻译工作流
├── requirements.txt          # Python 依赖
├── README.md                 # 项目说明文档
├── CHANGELOG.md              # 版本更新日志
├── MIGRATION_GUIDE.md        # v3.0 升级指南
├── CLI_USAGE.md              # CLI 命令行使用指南
├── translation_prompt.md     # AI 代理翻译提示词
└── mineru_api_docs.md        # MinerU API 参考文档
```

## ⚙️ 配置说明

### .env 配置文件

#### MinerU 转换配置

| 配置项 | 说明 | 必需 | 默认值 | 示例 |
|--------|------|------|--------|------|
| `MINERU_API_TOKEN` | MinerU API Token | ✅ 是 | - | `eyJ0eXAiOiJKV1QiLCJhbGc...` |
| `PDF_DIR` | PDF 文件所在目录 | ✅ 是 | `.` | `/path/to/pdfs` |
| `OUTPUT_DIR` | 转换结果输出目录 | ✅ 是 | `.` | `/path/to/output` |

**注意**：实际输出路径为 `OUTPUT_DIR/output/`

#### 翻译工作流配置 (v3.0 新增)

| 配置项 | 说明 | 必需 | 默认值 | 示例 |
|--------|------|------|--------|------|
| `TRANSLATION_STATE_FILE` | 状态文件路径 | ⭕ 否 | `translation_state.json` | `my_state.json` |
| `TRANSLATION_BATCH_SIZE` | 批量处理文档数 | ⭕ 否 | `5` | `10` |
| `TRANSLATION_MAX_RETRIES` | 最大重试次数 | ⭕ 否 | `3` | `5` |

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

## 🌐 翻译工作流指南 (v3.0 新增)

### 概述

翻译工作流提供强大的批量 Markdown 文档翻译功能，具有状态持久化、暂停/恢复和自动重试等特性。

### 基本用法

#### 1. 开始新的翻译任务

```bash
# 翻译单个文件
python convert.py translate document.md

# 翻译多个文件
python convert.py translate doc1.md doc2.md doc3.md

# 使用自定义状态文件
python convert.py translate --state-file my_project.json document.md
```

#### 2. 暂停和恢复

翻译过程中可以随时按 `Ctrl+C` 暂停。程序会完成当前任务并安全保存状态。

```bash
# 恢复之前的翻译任务
python convert.py translate --resume --state-file translation_state.json

# 重试所有失败的章节
python convert.py translate --retry-failed --state-file translation_state.json
```

#### 3. 批量处理

```bash
# 设置批量大小为 10 个文档
python convert.py translate --batch-size 10 *.md

# 或通过环境变量
TRANSLATION_BATCH_SIZE=10 python convert.py translate *.md
```

### 命令行选项

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `--state-file FILE` | 状态文件路径 | `translation_state.json` |
| `--resume` | 从现有状态文件恢复 | - |
| `--retry-failed` | 重试所有失败的章节 | - |
| `--batch-size N` | 批量处理大小 | `5` |

### 工作流程

1. **文档分析** - 自动将文档分割为最多 6 个章节
2. **批量处理** - 按配置的批量大小处理多个文档
3. **进度追踪** - 实时显示每个章节的处理状态
4. **状态保存** - 自动保存进度到 JSON 状态文件
5. **错误处理** - 失败的章节会自动重试（指数退避）
6. **完成报告** - 显示详细的统计信息

### 状态文件

状态文件（默认 `translation_state.json`）保存所有进度信息：

```json
{
  "created_at": "2025-10-17T12:00:00.000000",
  "updated_at": "2025-10-17T12:30:00.000000",
  "batch_size": 5,
  "paused": false,
  "documents": {
    "/path/to/document.md": {
      "file_name": "document.md",
      "status": "in_progress",
      "sections": [
        {
          "section_id": 0,
          "title": "Introduction",
          "status": "completed",
          "retry_count": 0,
          "completed_at": "2025-10-17T12:15:00.000000"
        }
      ]
    }
  }
}
```

### 使用场景示例

#### 场景 1: 大批量文档翻译

```bash
# 翻译整个目录的所有 Markdown 文件
python convert.py translate output/MU-*/*.md --batch-size 10
```

#### 场景 2: 长时间任务的暂停/恢复

```bash
# 开始翻译
python convert.py translate large_doc1.md large_doc2.md

# 按 Ctrl+C 暂停...

# 稍后恢复
python convert.py translate --resume
```

#### 场景 3: 处理失败重试

```bash
# 查看状态文件，确认失败的章节
cat translation_state.json

# 仅重试失败的部分
python convert.py translate --retry-failed
```

### 翻译提示词集成

项目包含 `translation_prompt.md` 文件，提供 AI 代理翻译的详细指南：

- 三阶段翻译工作流（结构分析、分章节翻译、最终报告）
- 中英文对照格式
- 公式、图片、表格处理规则
- 质量保证检查点

这份文档可用于指导 AI 翻译工具（如 Claude、GPT）完成高质量的学术论文和技术文档双语翻译。

### 注意事项

1. **章节限制** - 每个文档最多分为 6 个章节以优化处理效率
2. **状态文件** - 定期备份状态文件以防数据丢失
3. **磁盘空间** - 确保有足够空间存储翻译输出
4. **长时间运行** - 对于大批量任务，建议使用 `nohup` 或 `screen`

```bash
# 后台运行
nohup python convert.py translate --batch-size 20 *.md > translation.log 2>&1 &
```

## 📝 更新日志

详细更新日志请查看 [CHANGELOG.md](CHANGELOG.md)

### v3.0 (翻译工作流版) - 2025-10-17
- ✨ **新增翻译工作流** - 支持批量 Markdown 文档翻译
- ✨ **状态持久化** - JSON 状态文件实现暂停/恢复功能
- ✨ **智能重试** - 指数退避和可配置重试机制
- ✨ **CLI 子命令** - 支持 `convert` 和 `translate` 命令
- ✨ **配置管理** - 统一的配置加载系统
- 📚 **文档增强** - 新增翻译提示词和工作流文档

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

## 🔗 相关链接

### 外部资源
- [MinerU 官网](https://mineru.net/)
- [MinerU API 文档](https://mineru.net/api/docs)
- [PaddleOCR 支持的语言](https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html)

### 项目文档
- [QUICKSTART.md](QUICKSTART.md) - 3 分钟快速入门指南 ⚡
- [CLI_USAGE.md](CLI_USAGE.md) - CLI 命令行完整使用指南
- [CHANGELOG.md](CHANGELOG.md) - 完整版本更新日志
- [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md) - v3.0 升级指南
- [translation_prompt.md](translation_prompt.md) - AI 代理翻译提示词
- [mineru_api_docs.md](mineru_api_docs.md) - MinerU API 参考文档

## 💬 联系方式

如有问题或建议，请通过 Issue 反馈。

---

**享受 PDF 转 Markdown 的便利吧！** 🎉
