# MinerU PDF to Markdown Converter

一个简单易用的 PDF 转 Markdown 工具，基于 MinerU API 实现批量转换，并支持翻译工作流的状态管理和批处理。

## ✨ 功能特点

### PDF 转换功能
- 📁 **批量转换** - 自动扫描目录下的所有 PDF 文件
- 🌐 **智能语言识别** - 根据文件名自动检测语言（支持中文、英文、日语、韩语、繁体中文）
- 🔄 **自动重试** - 网络请求失败自动重试，提高成功率
- 📊 **详细进度** - 清晰的转换进度和统计信息
- 🛡️ **健壮性强** - 完善的错误处理和输入验证
- 🎯 **零配置** - 只需配置 API Token 即可使用
- 📦 **结构化输出** - 自动解压并整理转换结果

### 翻译工作流功能 (NEW!)
- 💾 **状态持久化** - JSON 文件记录每个文档和段落的进度
- 🔄 **恢复能力** - 进程重启后可以从上次中断处继续
- ⏸️ **优雅暂停** - 支持 Ctrl+C 优雅暂停，保存当前状态
- 🔁 **智能重试** - 失败项目支持选择性或批量重试
- 📦 **批处理控制** - 可指定批次大小高效处理多个文件
- ⏱️ **指数退避** - API 调用失败时自动指数退避重试
- 📈 **进度报告** - 实时显示批次进度和失败详情

## 🔧 支持的功能

### PDF 转换
- ✅ OCR 文字识别
- ✅ 数学公式识别
- ✅ 表格识别
- ✅ 图片提取
- ✅ 布局分析
- ✅ Markdown 导出

### 翻译工作流
- ✅ 文档结构分析
- ✅ 段落级别跟踪
- ✅ 失败恢复机制
- ✅ 批量处理
- ✅ 状态管理

## 📋 系统要求

- Python 3.7+
- requests 库
- MinerU API Token（在 [https://mineru.net/](https://mineru.net/) 申请）

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install requests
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
```

### 3. 运行程序

#### PDF 转换（原有功能）

```bash
# 默认使用 convert 命令
python convert.py

# 或显式指定 convert 命令
python convert.py convert
```

#### 翻译工作流（新功能）

```bash
# 处理单个文件
python convert.py translate document.md

# 处理多个文件
python convert.py translate file1.md file2.md file3.md

# 处理整个目录
python convert.py translate ./docs/

# 指定批次大小
python convert.py translate ./docs/ --batch-size 10

# 从状态文件恢复
python convert.py translate --resume --state-file translation_state.json

# 重试所有失败的段落
python convert.py translate --retry-failed --state-file translation_state.json
```

## 📁 项目结构

```
MinerU_trans_workflow/
├── .env                       # 配置文件
├── .gitignore                 # Git 忽略文件
├── convert.py                 # 主程序
├── README.md                  # 说明文档
├── translation_prompt.md      # 翻译工作流指南
├── mineru_api_docs.md         # MinerU API 文档
└── translation_state.json     # 翻译状态文件（自动生成）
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

## 📚 翻译工作流详解

### 什么是翻译工作流？

翻译工作流是一个强大的状态管理系统，用于处理大规模 Markdown 文档的翻译任务。它可以：
- 跟踪每个文档的每个段落的处理状态
- 在进程中断后恢复工作
- 自动重试失败的任务
- 批量处理多个文档

### 状态文件结构

翻译工作流使用 JSON 文件保存状态，包含：

```json
{
  "created_at": "2025-10-17T12:00:00",
  "updated_at": "2025-10-17T12:30:00",
  "batch_size": 5,
  "paused": false,
  "documents": {
    "/path/to/document.md": {
      "file_name": "document.md",
      "status": "in_progress",
      "sections": [
        {
          "section_id": 0,
          "title": "Section 1",
          "line_range": [0, 100],
          "status": "completed",
          "retry_count": 1,
          "completed_at": "2025-10-17T12:15:00"
        }
      ]
    }
  }
}
```

### 使用场景

#### 场景 1: 新的翻译任务

```bash
# 开始一个新的翻译任务
python convert.py translate ./documents/ --state-file my_translation.json --batch-size 10
```

#### 场景 2: 进程意外中断

如果处理过程中程序崩溃或被中断：

```bash
# 从上次保存的状态恢复
python convert.py translate --resume --state-file my_translation.json
```

程序会：
- 跳过已完成的文档和段落
- 继续处理未完成的工作
- 显示恢复进度信息

#### 场景 3: 优雅暂停

处理过程中按 `Ctrl+C`:

```
⚠️  收到暂停信号，将在当前任务完成后暂停...
⏸️  工作流已暂停
💾 状态已保存到: my_translation.json
   使用 --resume 选项可以继续
```

之后可以使用 `--resume` 继续。

#### 场景 4: 重试失败项

如果有些段落翻译失败：

```bash
# 重置所有失败段落并重试
python convert.py translate --retry-failed --state-file my_translation.json
```

### 重试机制

翻译工作流实现了智能重试机制：

1. **指数退避**: 每次重试的等待时间会指数增长
   - 第 1 次重试: 等待 2 秒
   - 第 2 次重试: 等待 4 秒
   - 第 3 次重试: 等待 8 秒
   - 最大等待: 60 秒

2. **最大重试次数**: 默认每个段落最多重试 3 次

3. **自动保存**: 每个段落完成后自动保存状态

### 配置选项

在 `convert.py` 中可以修改翻译配置：

```python
TRANSLATION_CONFIG = {
    "max_retries": 3,              # 最大重试次数
    "base_delay": 2,               # 基础延迟（秒）
    "max_delay": 60,               # 最大延迟（秒）
    "batch_size": 5,               # 默认批处理大小
    "max_sections_per_doc": 6,     # 每个文档最大段落数
}
```

### 命令行选项

```
python convert.py translate [options] [input_files...]

选项:
  --state-file FILE      状态文件路径 (默认: translation_state.json)
  --resume               从现有状态文件恢复
  --retry-failed         重试所有失败的段落
  --batch-size N         批处理大小
  -h, --help             显示帮助信息
```

### 进度报告

工作流会实时显示详细的进度信息：

```
============================================================
📊 翻译状态摘要
============================================================
文档统计:
  ✅ 已完成: 5
  ⏳ 进行中: 2
  ❌ 失败: 1
  📄 总计: 8

段落统计:
  ✅ 已完成: 45
  ⏳ 待处理: 10
  ❌ 失败: 3
  📄 总计: 58
============================================================

失败的文档:
  - document3.md
      段落 2: 翻译失败 (尝试 3/3)
```

### 最佳实践

1. **使用有意义的状态文件名**: 
   ```bash
   python convert.py translate docs/ --state-file project_name_translation.json
   ```

2. **定期备份状态文件**: 状态文件包含所有进度信息，建议备份

3. **合理设置批次大小**: 
   - 小文件多: 使用较大的批次大小 (10-20)
   - 大文件少: 使用较小的批次大小 (3-5)

4. **监控失败项**: 如果失败率较高，检查：
   - 网络连接是否稳定
   - API 配额是否充足
   - 文档格式是否正确

## 📝 更新日志

### v3.0 (翻译工作流版)
- ✅ 新增翻译工作流功能
- ✅ 实现状态持久化和恢复
- ✅ 添加批处理支持
- ✅ 实现指数退避重试机制
- ✅ 支持优雅暂停和恢复
- ✅ 添加详细的进度报告
- ✅ 支持命令行参数解析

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

- [MinerU 官网](https://mineru.net/)
- [MinerU API 文档](https://mineru.net/api/docs)
- [PaddleOCR 支持的语言](https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html)

## 💬 联系方式

如有问题或建议，请通过 Issue 反馈。

---

**享受 PDF 转 Markdown 的便利吧！** 🎉
