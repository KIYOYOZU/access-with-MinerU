#!/usr/bin/env python3
"""
Gradio Web UI for MinerU PDF to Markdown Converter
- 提供两个标签页：
  1) 转换模式：选择 PDF → 调用 MinerU API → 下载并解压结果
  2) 翻译模式：展示中英文对照翻译工作流的提示词，辅助人工/LLM 翻译

运行: python gradio_app.py
"""
import os
import io
from pathlib import Path
from contextlib import redirect_stdout
from typing import List, Tuple

try:
    import gradio as gr
except Exception:  # pragma: no cover
    gr = None  # 延迟到运行时再报错，避免在未安装 gradio 的环境下导入失败

# 复用现有的转换实现
import convert as conv


def _ensure_output_dir(base_dir: str) -> str:
    base_dir = base_dir or conv.env_config.get('output_dir') or '.'
    try:
        os.makedirs(base_dir, exist_ok=True)
        # convert.py 里会自动在 base_dir 下创建 output 子目录
    except Exception:
        pass
    return base_dir


def _read_prompt_text() -> str:
    prompt_path = Path(__file__).parent / 'translation_prompt.md'
    try:
        return prompt_path.read_text(encoding='utf-8')
    except Exception:
        return (
            '# 找不到提示词文件\n\n'
            '未找到 translation_prompt.md，请确认仓库完整。'
        )


def perform_conversion(
    files: List[str],
    api_token: str,
    base_output_dir: str,
    is_ocr: bool,
    enable_formula: bool,
    enable_table: bool,
) -> str:
    if not files:
        return '请先选择一个或多个 PDF 文件再开始转换。'

    # 设置 Token（优先使用界面输入）
    token = (api_token or '').strip()
    if token:
        conv.API_TOKEN = token
    # 如果界面未填且 .env 中也没有，则 convert.py 的校验会在执行时给出错误提示

    # 应用选项到全局配置
    conv.CONFIG['is_ocr'] = bool(is_ocr)
    conv.CONFIG['enable_formula'] = bool(enable_formula)
    conv.CONFIG['enable_table'] = bool(enable_table)

    # 设置输出目录
    base_output_dir = _ensure_output_dir((base_output_dir or '').strip())
    conv.env_config['output_dir'] = base_output_dir
    conv.OUTPUT_DIR = os.path.join(base_output_dir, 'output')
    try:
        os.makedirs(conv.OUTPUT_DIR, exist_ok=True)
    except Exception:
        pass

    # 捕获 convert.py 的打印日志用于展示
    buf = io.StringIO()
    success, failed = 0, 0
    with redirect_stdout(buf):
        print('\n=== 开始 Web UI 转换 ===')
        print(f'📁 输出目录: {conv.OUTPUT_DIR}')
        print(f'🔧 选项: OCR={conv.CONFIG["is_ocr"]}, 公式={conv.CONFIG["enable_formula"]}, 表格={conv.CONFIG["enable_table"]}')

        for idx, fpath in enumerate(files, 1):
            print(f"\n[{idx}/{len(files)}]")
            ok = conv.convert_pdf(fpath)
            if ok:
                success += 1
            else:
                failed += 1

        print('\n=== 转换完成 ===')
        print(f'✅ 成功: {success}')
        print(f'❌ 失败: {failed}')

    return buf.getvalue()


def suggest_bilingual_name(md_path: str) -> Tuple[str, str]:
    if not md_path:
        return '', ''
    name = Path(md_path).name
    out_name = f'中英文对照-{name}'
    tips = (
        '建议将翻译输出保存为以下文件名，并与原文放在同一目录：\n'
        f'- {out_name}\n\n'
        '使用提示词分阶段翻译：\n'
        '1) 结构分析 → 2) 分节翻译 → 3) 生成最终报告\n'
        '注意保持公式/代码不变，图片避免重复，表格数字与单位保持原样。'
    )
    return out_name, tips


def build_ui():
    default_token = conv.API_TOKEN or ''
    default_out = conv.env_config.get('output_dir') or '.'
    prompt_text = _read_prompt_text()

    with gr.Blocks(title='MinerU PDF 转换与翻译助手') as demo:
        gr.Markdown(
            """
            # MinerU PDF 转换与翻译助手
            通过图形界面一键完成 PDF → Markdown 转换，并提供中英文对照翻译工作流提示词。
            """
        )

        with gr.Tab('转换'):
            with gr.Row():
                api_token_in = gr.Textbox(
                    label='MinerU API Token（可选，留空将从 .env 读取）',
                    value=default_token,
                    type='password',
                    placeholder='在此粘贴 Token，或在仓库根目录 .env 中配置 MINERU_API_TOKEN',
                )
                output_dir_in = gr.Textbox(
                    label='输出目录（基础目录，程序会在其中生成 output 子目录）',
                    value=default_out,
                    placeholder='例如：D:/docs 或 /home/user/docs',
                )
            with gr.Row():
                is_ocr_in = gr.Checkbox(value=True, label='启用 OCR')
                enable_formula_in = gr.Checkbox(value=True, label='识别公式')
                enable_table_in = gr.Checkbox(value=True, label='识别表格')
            files_in = gr.File(
                label='选择 PDF 文件（可多选）', file_count='multiple', file_types=['.pdf'], type='filepath'
            )
            run_btn = gr.Button('开始转换 ▶', variant='primary')
            logs_out = gr.Textbox(
                label='日志输出', lines=18, interactive=False, show_copy_button=True
            )

            run_btn.click(
                perform_conversion,
                inputs=[files_in, api_token_in, output_dir_in, is_ocr_in, enable_formula_in, enable_table_in],
                outputs=[logs_out],
            )

        with gr.Tab('翻译'):
            gr.Markdown(
                """
                ## 中英文对照翻译工作流
                - 推荐先通过“转换”页生成 Markdown（full.md）
                - 将下方提示词粘贴到任意大语言模型（如 GPT、豆包、Kimi），按三阶段流程完成翻译
                - 过程中保持公式/代码不变，图片在中英文部分各出现一次，避免重复
                """
            )
            with gr.Row():
                md_file_in = gr.File(label='上传 Markdown（可选，仅用于预览文件名）', file_types=['.md'], type='filepath')
                out_name = gr.Textbox(label='建议输出文件名', interactive=False)
            tips_out = gr.Textbox(label='翻译注意事项', lines=4, interactive=False)
            md_file_in.change(suggest_bilingual_name, inputs=[md_file_in], outputs=[out_name, tips_out])

            gr.Markdown('### 翻译提示词（可复制）')
            prompt_code = gr.Code(value=prompt_text, language='markdown', show_copy_button=True)

    return demo


if __name__ == '__main__':
    if gr is None:
        raise ImportError('未检测到 gradio，请先安装依赖：pip install -r requirements.txt')
    ui = build_ui()
    ui.launch()
