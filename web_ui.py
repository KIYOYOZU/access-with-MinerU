#!/usr/bin/env python3
"""
Simple Gradio Web UI for MinerU PDF -> Markdown conversion and optional bilingual translation.

Usage:
  python web_ui.py
"""
import os
import glob
from pathlib import Path
from typing import List, Tuple

import gradio as gr

import convert as conv
from translation_service import translate_file_to_bilingual


def _read_env_defaults() -> Tuple[str, str]:
    cfg = conv.load_env_config()
    token = cfg.get("api_token") or ""
    out_dir = cfg.get("output_dir") or os.getcwd()
    return token, out_dir


def _find_full_md(result_dir: str) -> str:
    # Try typical path first
    p = os.path.join(result_dir, "full.md")
    if os.path.exists(p):
        return p
    # Otherwise search
    matches = glob.glob(os.path.join(result_dir, "**", "full.md"), recursive=True)
    return matches[0] if matches else ""


def process_files(files: List[gr.File], api_token: str, output_dir: str,
                  is_ocr: bool, enable_formula: bool, enable_table: bool,
                  language: str, do_translate: bool):
    logs: List[str] = []
    downloads: List[str] = []
    preview_md = ""

    if not api_token.strip():
        return "❌ 请提供 API Token", downloads, preview_md

    if not files:
        return "❌ 请上传至少一个 PDF 文件", downloads, preview_md

    os.makedirs(output_dir, exist_ok=True)

    for f in files:
        file_path = getattr(f, "name", None) or f
        if not file_path or not os.path.exists(file_path):
            logs.append(f"⚠️ 跳过无效文件: {file_path}")
            continue

        logs.append(f"🚀 开始转换: {os.path.basename(file_path)}")
        success, res_dir = conv.run_conversion_for_file(
            pdf_path=file_path,
            api_token=api_token,
            output_dir=output_dir,
            is_ocr=is_ocr,
            enable_formula=enable_formula,
            enable_table=enable_table,
            language=language,
        )
        if not success:
            logs.append(f"💔 转换失败: {os.path.basename(file_path)}")
            continue

        logs.append(f"✅ 转换完成，结果目录: {res_dir}")
        full_md = _find_full_md(res_dir)
        if full_md:
            downloads.append(full_md)
            logs.append(f"📄 已找到 Markdown: {full_md}")
            # Only preview first successful file
            if not preview_md:
                try:
                    with open(full_md, "r", encoding="utf-8") as fh:
                        preview_md = fh.read(20000)  # preview up to 20k chars
                except Exception:
                    preview_md = ""

            if do_translate:
                try:
                    zh_bi = translate_file_to_bilingual(full_md)
                    downloads.append(zh_bi)
                    logs.append(f"🌏 已生成中英文对照: {zh_bi}")
                except Exception as e:
                    logs.append(f"⚠️ 翻译失败: {e}")
        else:
            logs.append("⚠️ 未找到 full.md")

    return "\n".join(logs), downloads, preview_md


with gr.Blocks(title="MinerU Converter") as demo:
    gr.Markdown("""
    # MinerU PDF → Markdown 转换器（带 Web UI）

    - 上传 PDF，自动完成 MinerU 转换
    - 可选：自动生成中英文对照 Markdown
    """)

    default_token, default_out = _read_env_defaults()

    with gr.Row():
        api_token = gr.Textbox(label="API Token", value=default_token, type="password")
        output_dir = gr.Textbox(label="输出目录", value=default_out)

    with gr.Row():
        language = gr.Dropdown(
            label="语言",
            choices=["auto", "ch", "japan", "korean", "chinese_cht"],
            value="auto",
        )
        is_ocr = gr.Checkbox(label="启用 OCR", value=True)
        enable_formula = gr.Checkbox(label="识别公式", value=True)
        enable_table = gr.Checkbox(label="识别表格", value=True)
        do_translate = gr.Checkbox(label="生成中英文对照", value=False)

    files = gr.Files(label="上传 PDF 文件", file_types=[".pdf"], file_count="multiple")

    run_btn = gr.Button("开始转换", variant="primary")

    with gr.Row():
        logs = gr.Textbox(label="日志", lines=12)
    with gr.Row():
        downloads = gr.Files(label="下载文件")
    with gr.Row():
        preview = gr.Markdown(label="预览（首个文件）")

    run_btn.click(
        fn=process_files,
        inputs=[files, api_token, output_dir, is_ocr, enable_formula, enable_table, language, do_translate],
        outputs=[logs, downloads, preview],
    )

if __name__ == "__main__":
    # share=False by default; users can enable if needed
    demo.launch()
