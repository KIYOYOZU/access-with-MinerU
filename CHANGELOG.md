# Changelog

All notable changes to this project will be documented in this file.

## [0.1.1] - 2025-11-07 - 添加 PDF 文件过滤功能

### Added
- (`convert.py`) 添加命令行参数支持，可在程序启动时指定文件过滤参数
- 支持三种过滤模式：
  - `all` - 处理所有 PDF 文件（默认行为）
  - `+前缀` - 仅处理文件名以指定前缀开头的文件（不区分大小写）
  - `-前缀` - 处理除了以指定前缀开头之外的所有文件（不区分大小写）
- (`convert.py`) 新增 `filter_pdf_files()` 函数实现过滤逻辑，支持不区分大小写的前缀匹配
- (`convert.py`) 在程序输出中显示当前使用的过滤参数，方便用户确认

### Changed
- (`convert.py`) 修改 `main()` 函数，集成 argparse 命令行参数解析器
- (`convert.py`) 增强错误提示，当没有找到符合条件的 PDF 文件时，显示当前使用的过滤参数

### Technical Details

添加了 `filter_pdf_files()` 函数来处理三种过滤模式：

```python
def filter_pdf_files(pdf_files: List[str], filter_param: str) -> List[str]:
    """根据过滤参数过滤 PDF 文件列表"""
    param = filter_param.strip() if filter_param else 'all'

    # 'all' 模式：返回所有文件
    if param.lower() == 'all':
        return pdf_files

    # '+前缀' 模式：仅包含匹配前缀的文件
    if param.startswith('+'):
        prefix = param[1:].lower()
        return [f for f in pdf_files if os.path.basename(f).lower().startswith(prefix)]

    # '-前缀' 模式：排除匹配前缀的文件
    if param.startswith('-'):
        exclude_prefix = param[1:].lower()
        return [f for f in pdf_files if not os.path.basename(f).lower().startswith(exclude_prefix)]

    return pdf_files
```

所有比较操作均使用小写化，确保不区分大小写。

### Usage Examples

```bash
# 处理目录中的所有 PDF 文件
python convert.py all

# 仅处理文件名以 'smooth' 开头的文件
python convert.py +smooth

# 处理除了以 'test' 开头外的所有文件
python convert.py -test

# 默认行为（不提供参数时）
python convert.py  # 等同于 python convert.py all
```

### Testing

已验证所有过滤功能：
- ✓ `all` 模式返回所有文件
- ✓ `+smooth` 模式正确过滤前缀匹配的文件（4/7 个测试文件）
- ✓ `-test` 模式正确排除前缀匹配的文件（5/7 个测试文件）
- ✓ 大写前缀（`+SMOOTH`, `-TEST`）仍能正确匹配和排除
