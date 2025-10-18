# MinerU PDF to Markdown Converter

一个简单易用的 PDF 转 Markdown 工具，基于 MinerU API 实现批量转换。

## ✨ 功能特点

- 📁 **批量转换** - 自动扫描目录下的所有 PDF 文件
- 🌐 **智能语言识别** - 根据文件名自动检测语言（支持中文、英文、日语、韩语、繁体中文）
- 🔄 **自动重试** - 网络请求失败自动重试，提高成功率
- 📊 **详细进度** - 清晰的转换进度和统计信息
- 🛡️ **健壮性强** - 完善的错误处理和输入验证
- 🎯 **零配置** - 只需配置 API Token 即可使用
- 📦 **结构化输出** - 自动解压并整理转换结果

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

### 3. 运行转换

```bash
python convert.py
```

## 📁 项目结构

```
MinerU_trans_workflow/
├── .env                   # 配置文件
├── config.py              # 配置管理模块
├── service.py             # 转换服务模块
├── convert.py             # CLI 主程序
├── example_usage.py       # 编程使用示例
├── test_refactor.py       # 单元测试
├── ARCHITECTURE.md        # 架构文档
└── README.md              # 说明文档
```

### 模块说明

- **config.py** - 配置管理模块，支持从 .env 加载、验证、运行时覆盖和持久化
- **service.py** - 可复用的转换服务，基于事件的进度报告
- **convert.py** - 命令行界面，保持向后兼容
- **example_usage.py** - 演示如何在代码中使用转换服务（适合 Web UI 集成）
- **test_refactor.py** - 单元测试套件

详细架构文档请参考 [ARCHITECTURE.md](ARCHITECTURE.md)

## ⚙️ 配置说明

### .env 配置文件

| 配置项 | 说明 | 示例 |
|--------|------|------|
| `MINERU_API_TOKEN` | MinerU API Token | `eyJ0eXAiOiJKV1QiLCJhbGc...` |
| `MINERU_API_BASE_URL` | 自定义 API 端点（可选） | `https://mineru.net/api/v4` |
| `PDF_DIR` | PDF 文件所在目录 | `D:\documents\pdfs` |
| `OUTPUT_DIR` | 转换结果输出目录 | `D:\documents` |
| `IS_OCR` | 启用 OCR（可选） | `True` |
| `ENABLE_FORMULA` | 启用公式识别（可选） | `True` |
| `ENABLE_TABLE` | 启用表格识别（可选） | `True` |
| `CHECK_INTERVAL` | 状态检查间隔秒数（可选） | `3` |
| `MAX_WAIT_TIME` | 最大等待时间秒数（可选） | `3600` |
| `MAX_RETRIES` | 最大重试次数（可选） | `3` |
| `RETRY_DELAY` | 重试延迟秒数（可选） | `5` |
| `MAX_FILE_SIZE` | 最大文件大小字节数（可选） | `209715200` |

**注意**：实际输出路径为 `OUTPUT_DIR/output/`

### 高级配置

所有配置参数现在都可以直接在 `.env` 文件中设置。也可以通过代码动态覆盖：

```python
from config import MinerUConfig

# 加载配置
config = MinerUConfig.from_env_file()

# 运行时覆盖特定参数
custom_config = config.with_overrides(
    check_interval=10,
    max_wait_time=7200
)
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
| 繁体、繁體、traditional、cht、台湾、臺灣、taiwan、香港、hongkong、hk | 繁体中文 | `chinese_cht` |
| 其他（默认） | 中文/英文 | `ch` |

### 文件名示例

- `研究报告_japanese.pdf` → 识别为日语
- `论文_korean版.pdf` → 识别为韩语
- `说明书_繁体.pdf` → 识别为繁体中文
- `Deep Learning Paper.pdf` → 识别为中英文

## 💡 使用技巧

### 1. 命令行批量转换

将所有待转换的 PDF 放在同一目录，程序会自动批量处理：

```
your_pdf_folder/
├── paper1.pdf
├── paper2.pdf
└── paper3.pdf
```

### 2. 编程方式使用（适合 Web UI 集成）

新的模块化架构支持在 Python 代码中直接使用：

```python
from config import MinerUConfig
from service import ConversionService, ConversionEvent

# 自定义事件处理器
def handle_event(event: ConversionEvent):
    print(f"[{event.event_type.value}] {event.message}")
    # 可以发送到 WebSocket、写入数据库等

# 加载或创建配置
config = MinerUConfig.from_env_file()
# 运行时覆盖配置
config = config.with_overrides(
    pdf_dir="./custom_pdfs",
    output_dir="./custom_output"
)

# 创建服务
service = ConversionService(config, event_callback=handle_event)

# 转换文件
service.start()
success = service.convert_pdf("document.pdf")
service.stop()
```

更多示例请参考 `example_usage.py`

### 3. 查看转换进度

程序会显示实时进度：

```bash
[1/4]
============================================================
🚀 开始转换: example.pdf
============================================================
ℹ️  上传文件: example.pdf
ℹ️  语言设置: ch
ℹ️  正在上传...
✅ 上传成功
ℹ️  任务ID: abc-123-def
ℹ️  等待解析完成...
✅ 解析完成 (耗时 95 秒)
ℹ️  下载结果...
ℹ️  解压文件...
✅ 保存至: D:\output\MU-example
✅ 转换成功: example.pdf
```

### 4. 查看转换统计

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

### v3.0 (模块化重构版)
- ✅ 模块化架构，分离配置、服务和 CLI
- ✅ 配置管理模块支持加载、验证、运行时覆盖和持久化
- ✅ 可复用的转换服务类，支持事件驱动的进度报告
- ✅ 支持自定义 MinerU API 基础 URL
- ✅ 完整的单元测试套件
- ✅ 编程接口支持 Web UI 集成
- ✅ 保持 CLI 向后兼容
- ✅ 详细的架构文档和使用示例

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
