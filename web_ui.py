#!/usr/bin/env python3
"""
MinerU PDF to Markdown Converter - Web UI
Gradio-based web interface for the conversion tool
"""

import os
import sys
import glob
import threading
import time
from pathlib import Path
from typing import Optional, Dict, List, Tuple
import gradio as gr
from io import StringIO
import contextlib

# Import functions from convert.py
from convert import (
    load_env_config,
    validate_pdf_file,
    detect_language,
    upload_pdf,
    download_result,
    BASE_URL,
    CONFIG as DEFAULT_CONFIG,
    safe_request
)
import requests


# Global state for cancellation
class ConversionState:
    def __init__(self):
        self.cancel_flag = False
        self.is_running = False
        self.log_buffer = StringIO()
    
    def reset(self):
        self.cancel_flag = False
        self.is_running = False
        self.log_buffer = StringIO()


state = ConversionState()


# ==================== Configuration Management ====================

def load_ui_config() -> Dict:
    """Load configuration for UI with all default values"""
    env_config = load_env_config()
    
    return {
        'api_token': env_config.get('api_token', ''),
        'pdf_dir': env_config.get('pdf_dir', '.'),
        'output_dir': env_config.get('output_dir', '.'),
        'is_ocr': DEFAULT_CONFIG.get('is_ocr', True),
        'enable_formula': DEFAULT_CONFIG.get('enable_formula', True),
        'enable_table': DEFAULT_CONFIG.get('enable_table', True),
        'check_interval': DEFAULT_CONFIG.get('check_interval', 3),
        'max_wait_time': DEFAULT_CONFIG.get('max_wait_time', 3600),
        'max_retries': DEFAULT_CONFIG.get('max_retries', 3),
        'retry_delay': DEFAULT_CONFIG.get('retry_delay', 5),
    }


def save_config_to_env(api_token: str, pdf_dir: str, output_dir: str) -> Tuple[str, str]:
    """Save configuration back to .env file"""
    try:
        env_path = os.path.join(os.path.dirname(__file__), '.env')
        
        # Read existing content
        existing_lines = []
        if os.path.exists(env_path):
            with open(env_path, 'r', encoding='utf-8') as f:
                existing_lines = f.readlines()
        
        # Update or add configuration
        updated = {
            'MINERU_API_TOKEN': False,
            'PDF_DIR': False,
            'OUTPUT_DIR': False
        }
        
        new_lines = []
        for line in existing_lines:
            stripped = line.strip()
            if stripped.startswith('MINERU_API_TOKEN='):
                new_lines.append(f'MINERU_API_TOKEN={api_token}\n')
                updated['MINERU_API_TOKEN'] = True
            elif stripped.startswith('PDF_DIR='):
                new_lines.append(f'PDF_DIR={pdf_dir}\n')
                updated['PDF_DIR'] = True
            elif stripped.startswith('OUTPUT_DIR='):
                new_lines.append(f'OUTPUT_DIR={output_dir}\n')
                updated['OUTPUT_DIR'] = True
            else:
                new_lines.append(line)
        
        # Add missing configurations
        if not updated['MINERU_API_TOKEN']:
            new_lines.append(f'MINERU_API_TOKEN={api_token}\n')
        if not updated['PDF_DIR']:
            new_lines.append(f'PDF_DIR={pdf_dir}\n')
        if not updated['OUTPUT_DIR']:
            new_lines.append(f'OUTPUT_DIR={output_dir}\n')
        
        # Write back to file
        with open(env_path, 'w', encoding='utf-8') as f:
            f.writelines(new_lines)
        
        return "✅ Configuration saved successfully!", ""
    
    except Exception as e:
        return "", f"❌ Failed to save configuration: {e}"


# ==================== Logging Utilities ====================

class LogCapture:
    """Context manager to capture print output"""
    def __init__(self, buffer: StringIO):
        self.buffer = buffer
        self.old_stdout = None
    
    def write(self, text):
        self.buffer.write(text)
        self.old_stdout.write(text)
    
    def flush(self):
        self.buffer.flush()
        self.old_stdout.flush()
    
    def __enter__(self):
        self.old_stdout = sys.stdout
        sys.stdout = self
        return self
    
    def __exit__(self, *args):
        sys.stdout = self.old_stdout


def log_message(message: str):
    """Add a message to the log buffer"""
    state.log_buffer.write(message + "\n")
    print(message)


def wait_for_completion_cancellable(batch_id: str, api_token: str, config: Dict) -> Optional[List[Dict]]:
    """Wait for conversion completion with cancellation support"""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_token}"
    }
    
    start_time = time.time()
    log_message(f"⏳ 等待解析完成...")
    
    check_count = 0
    
    while True:
        if state.cancel_flag:
            log_message("⚠️  操作已取消")
            return None
        
        elapsed = time.time() - start_time
        
        if elapsed > config["max_wait_time"]:
            log_message(f"❌ 解析超时 (超过 {config['max_wait_time']} 秒)")
            return None
        
        try:
            response = safe_request(
                requests.get,
                f"{BASE_URL}/extract-results/batch/{batch_id}",
                headers=headers,
                timeout=30
            )
            
            if not response or response.status_code != 200:
                log_message(f"❌ 查询状态失败: HTTP {response.status_code if response else 'None'}")
                return None
            
            result = response.json()
            
            if result.get("code") != 0:
                log_message(f"❌ API 返回错误: {result.get('msg', '未知错误')}")
                return None
            
            extract_results = result["data"].get("extract_result", [])
            
            if not extract_results:
                check_count += 1
                if check_count % 20 == 0:
                    log_message(f"⏳ 仍在等待... (已等待 {int(elapsed)} 秒)")
                time.sleep(config["check_interval"])
                continue
            
            # Check all task statuses
            all_done = True
            has_failed = False
            
            for res in extract_results:
                state_val = res.get("state")
                
                if state_val == "done":
                    continue
                elif state_val == "failed":
                    err_msg = res.get("err_msg", "未知错误")
                    log_message(f"❌ 解析失败: {err_msg}")
                    has_failed = True
                elif state_val == "running" or state_val == "waiting":
                    all_done = False
                else:
                    all_done = False
            
            if has_failed:
                return None
            
            if all_done:
                final_elapsed = time.time() - start_time
                log_message(f"✅ 解析完成 (耗时 {int(final_elapsed)} 秒)")
                return extract_results
            
            check_count += 1
            if check_count % 20 == 0:
                log_message(f"⏳ 解析中... (已等待 {int(elapsed)} 秒)")
            
            time.sleep(config["check_interval"])
        
        except Exception as e:
            log_message(f"❌ 查询过程出错: {e}")
            return None


# ==================== Conversion Logic ====================

def convert_single_pdf(
    pdf_path: str,
    api_token: str,
    output_dir: str,
    is_ocr: bool,
    enable_formula: bool,
    enable_table: bool,
    check_interval: int,
    max_wait_time: int,
    max_retries: int,
    retry_delay: int,
    progress_callback=None
) -> bool:
    """Convert a single PDF with custom configuration"""
    if state.cancel_flag:
        return False
    
    # Set up temporary configuration
    import convert
    original_token = convert.API_TOKEN
    original_output = convert.OUTPUT_DIR
    original_config = convert.CONFIG.copy()
    
    try:
        # Update configuration
        convert.API_TOKEN = api_token
        convert.OUTPUT_DIR = os.path.join(output_dir, 'output')
        convert.CONFIG.update({
            'is_ocr': is_ocr,
            'enable_formula': enable_formula,
            'enable_table': enable_table,
            'check_interval': check_interval,
            'max_wait_time': max_wait_time,
            'max_retries': max_retries,
            'retry_delay': retry_delay,
        })
        
        original_filename = os.path.basename(pdf_path)
        
        log_message(f"\n{'='*60}")
        log_message(f"🚀 开始转换: {original_filename}")
        log_message(f"{'='*60}")
        
        if progress_callback:
            progress_callback(0.1, f"Uploading {original_filename}...")
        
        # Upload
        batch_id = upload_pdf(pdf_path)
        if not batch_id or state.cancel_flag:
            log_message(f"💔 转换失败: {original_filename}")
            return False
        
        if progress_callback:
            progress_callback(0.3, f"Processing {original_filename}...")
        
        # Wait for completion with cancellation support
        results = wait_for_completion_cancellable(batch_id, api_token, convert.CONFIG)
        if not results or state.cancel_flag:
            log_message(f"💔 转换失败: {original_filename}")
            return False
        
        if progress_callback:
            progress_callback(0.7, f"Downloading {original_filename}...")
        
        # Download result
        for result in results:
            if state.cancel_flag:
                return False
            
            if result.get("state") == "done":
                zip_url = result.get("full_zip_url")
                
                if not zip_url:
                    log_message(f"❌ 未获取到下载链接")
                    return False
                
                if not download_result(zip_url, convert.OUTPUT_DIR, original_filename):
                    log_message(f"💔 转换失败: {original_filename}")
                    return False
        
        if progress_callback:
            progress_callback(1.0, f"Completed {original_filename}")
        
        log_message(f"🎉 转换成功: {original_filename}")
        return True
    
    finally:
        # Restore original configuration
        convert.API_TOKEN = original_token
        convert.OUTPUT_DIR = original_output
        convert.CONFIG = original_config


def run_conversion(
    files,
    folder_path: str,
    api_token: str,
    pdf_dir: str,
    output_dir: str,
    is_ocr: bool,
    enable_formula: bool,
    enable_table: bool,
    check_interval: int,
    max_wait_time: int,
    max_retries: int,
    retry_delay: int,
    progress=gr.Progress()
) -> Tuple[str, str, str]:
    """Main conversion function that runs in background thread"""
    
    # Reset state
    state.reset()
    state.is_running = True
    
    try:
        # Validate API token
        if not api_token or not api_token.strip():
            return "", "❌ Error: API Token is required!", "Validation failed"
        
        # Collect PDF files
        pdf_files = []
        
        # From file upload
        if files:
            for file in files:
                if file.name.lower().endswith('.pdf'):
                    pdf_files.append(file.name)
        
        # From folder path
        if folder_path and folder_path.strip():
            folder = folder_path.strip()
            if os.path.exists(folder) and os.path.isdir(folder):
                pdf_pattern = os.path.join(folder, "*.pdf")
                folder_pdfs = glob.glob(pdf_pattern)
                # Filter out already processed files
                folder_pdfs = [f for f in folder_pdfs if not os.path.basename(f).endswith('_origin.pdf')]
                pdf_files.extend(folder_pdfs)
            else:
                log_message(f"⚠️  Warning: Folder path does not exist: {folder}")
        
        # From PDF_DIR config if no files specified
        if not pdf_files and pdf_dir and pdf_dir.strip():
            if os.path.exists(pdf_dir) and os.path.isdir(pdf_dir):
                pdf_pattern = os.path.join(pdf_dir, "*.pdf")
                dir_pdfs = glob.glob(pdf_pattern)
                dir_pdfs = [f for f in dir_pdfs if not os.path.basename(f).endswith('_origin.pdf')]
                pdf_files.extend(dir_pdfs)
        
        if not pdf_files:
            return "", "❌ Error: No PDF files found!", "No files to process"
        
        # Remove duplicates
        pdf_files = list(set(pdf_files))
        
        log_message(f"\n{'='*60}")
        log_message(f"MinerU PDF to Markdown Converter - Web UI")
        log_message(f"{'='*60}")
        log_message(f"\n📁 Output directory: {output_dir}")
        log_message(f"\n📄 Found {len(pdf_files)} PDF file(s):")
        for i, pdf in enumerate(pdf_files, 1):
            file_size = os.path.getsize(pdf) / 1024 / 1024
            log_message(f"  {i}. {os.path.basename(pdf)} ({file_size:.1f} MB)")
        
        log_message(f"\n{'='*60}")
        log_message("Starting batch conversion...")
        log_message(f"{'='*60}")
        
        success_count = 0
        failed_count = 0
        failed_files = []
        
        for idx, pdf_file in enumerate(pdf_files, 1):
            if state.cancel_flag:
                log_message("\n⚠️  Conversion cancelled by user")
                break
            
            log_message(f"\n[{idx}/{len(pdf_files)}]")
            
            # Update progress
            progress((idx - 1) / len(pdf_files), desc=f"Processing {idx}/{len(pdf_files)}")
            
            success = convert_single_pdf(
                pdf_file,
                api_token,
                output_dir,
                is_ocr,
                enable_formula,
                enable_table,
                check_interval,
                max_wait_time,
                max_retries,
                retry_delay,
                progress_callback=lambda p, d: progress((idx - 1 + p) / len(pdf_files), desc=d)
            )
            
            if success:
                success_count += 1
            else:
                failed_count += 1
                failed_files.append(os.path.basename(pdf_file))
        
        # Generate summary
        log_message(f"\n{'='*60}")
        log_message("📊 Conversion Statistics")
        log_message(f"{'='*60}")
        log_message(f"✅ Success: {success_count}")
        log_message(f"❌ Failed: {failed_count}")
        log_message(f"📄 Total: {len(pdf_files)}")
        
        if failed_files:
            log_message(f"\nFailed files:")
            for filename in failed_files:
                log_message(f"  - {filename}")
        
        log_message(f"{'='*60}\n")
        
        # Get logs
        logs = state.log_buffer.getvalue()
        
        # Generate summary
        if state.cancel_flag:
            summary = "⚠️  Conversion cancelled"
        elif failed_count == 0:
            summary = f"✅ All {success_count} file(s) converted successfully!"
        else:
            summary = f"⚠️  {success_count} succeeded, {failed_count} failed"
        
        return logs, "", summary
    
    except Exception as e:
        error_msg = f"❌ Error: {e}"
        log_message(f"\n{error_msg}")
        return state.log_buffer.getvalue(), error_msg, "Conversion failed"
    
    finally:
        state.is_running = False


def cancel_conversion():
    """Cancel the ongoing conversion"""
    if state.is_running:
        state.cancel_flag = True
        return "🛑 Cancellation requested..."
    return "No conversion running"


# ==================== Gradio Interface ====================

def create_ui():
    """Create Gradio web interface"""
    
    # Load initial configuration
    config = load_ui_config()
    
    with gr.Blocks(title="MinerU PDF Converter", theme=gr.themes.Soft()) as app:
        gr.Markdown("""
        # 🚀 MinerU PDF to Markdown Converter
        
        Convert PDF files to Markdown using the MinerU API
        """)
        
        with gr.Tabs():
            # Main Conversion Tab
            with gr.Tab("📄 Conversion"):
                with gr.Row():
                    with gr.Column(scale=1):
                        gr.Markdown("### 📁 File Selection")
                        
                        file_input = gr.File(
                            label="Upload PDF Files",
                            file_count="multiple",
                            file_types=[".pdf"],
                            type="filepath"
                        )
                        
                        folder_input = gr.Textbox(
                            label="Or specify folder path",
                            placeholder="e.g., /path/to/pdf/folder",
                            value=""
                        )
                        
                        gr.Markdown("### ⚙️ Feature Toggles")
                        
                        is_ocr_checkbox = gr.Checkbox(
                            label="Enable OCR",
                            value=config['is_ocr'],
                            info="Enable optical character recognition"
                        )
                        
                        enable_formula_checkbox = gr.Checkbox(
                            label="Enable Formula Recognition",
                            value=config['enable_formula'],
                            info="Recognize mathematical formulas"
                        )
                        
                        enable_table_checkbox = gr.Checkbox(
                            label="Enable Table Recognition",
                            value=config['enable_table'],
                            info="Recognize and extract tables"
                        )
                        
                        gr.Markdown("### 🎮 Controls")
                        
                        with gr.Row():
                            start_btn = gr.Button("▶️ Start Conversion", variant="primary", scale=2)
                            cancel_btn = gr.Button("🛑 Cancel", variant="stop", scale=1)
                    
                    with gr.Column(scale=2):
                        gr.Markdown("### 📊 Progress & Logs")
                        
                        status_output = gr.Textbox(
                            label="Status",
                            value="Ready to start",
                            interactive=False,
                            max_lines=2
                        )
                        
                        log_output = gr.Textbox(
                            label="Conversion Logs",
                            value="",
                            interactive=False,
                            lines=20,
                            max_lines=30
                        )
                        
                        error_output = gr.Textbox(
                            label="Errors",
                            value="",
                            interactive=False,
                            visible=False
                        )
            
            # Configuration Tab
            with gr.Tab("⚙️ Configuration"):
                with gr.Row():
                    with gr.Column():
                        gr.Markdown("### 🔑 API Configuration")
                        
                        api_token_input = gr.Textbox(
                            label="MinerU API Token",
                            value=config['api_token'],
                            placeholder="Enter your API token",
                            type="password",
                            info="Required - Get your token from mineru.net"
                        )
                        
                        pdf_dir_input = gr.Textbox(
                            label="Default PDF Directory",
                            value=config['pdf_dir'],
                            placeholder="e.g., ./pdfs",
                            info="Default directory to scan for PDFs"
                        )
                        
                        output_dir_input = gr.Textbox(
                            label="Output Directory",
                            value=config['output_dir'],
                            placeholder="e.g., ./output",
                            info="Where to save converted files"
                        )
                        
                        save_config_btn = gr.Button("💾 Save Configuration to .env", variant="primary")
                        save_config_status = gr.Textbox(label="Save Status", interactive=False, visible=False)
                        save_config_error = gr.Textbox(label="Save Error", interactive=False, visible=False)
                    
                    with gr.Column():
                        gr.Markdown("### 🔧 Advanced Settings")
                        
                        check_interval_input = gr.Number(
                            label="Check Interval (seconds)",
                            value=config['check_interval'],
                            minimum=1,
                            maximum=60,
                            info="How often to check conversion status"
                        )
                        
                        max_wait_time_input = gr.Number(
                            label="Max Wait Time (seconds)",
                            value=config['max_wait_time'],
                            minimum=60,
                            maximum=7200,
                            info="Maximum time to wait for conversion"
                        )
                        
                        max_retries_input = gr.Number(
                            label="Max Retries",
                            value=config['max_retries'],
                            minimum=1,
                            maximum=10,
                            info="Number of retry attempts for failed requests"
                        )
                        
                        retry_delay_input = gr.Number(
                            label="Retry Delay (seconds)",
                            value=config['retry_delay'],
                            minimum=1,
                            maximum=30,
                            info="Delay between retry attempts"
                        )
            
            # Help Tab
            with gr.Tab("ℹ️ Help"):
                gr.Markdown("""
                ## 📖 How to Use
                
                ### 1️⃣ Configure API Token
                - Go to the **Configuration** tab
                - Enter your MinerU API token
                - Click **Save Configuration** to persist settings
                
                ### 2️⃣ Select PDF Files
                - **Option A**: Upload files directly using the file picker
                - **Option B**: Enter a folder path containing PDFs
                - **Option C**: Use the default PDF directory from configuration
                
                ### 3️⃣ Adjust Settings
                - Toggle OCR, formula, and table recognition as needed
                - Modify advanced settings in the Configuration tab if needed
                
                ### 4️⃣ Start Conversion
                - Click **Start Conversion** to begin
                - Monitor progress in the logs section
                - Use **Cancel** to stop conversion at any time
                
                ## 🌐 Language Detection
                
                The tool automatically detects language from filenames:
                - **Japanese**: 日語, 日文, japanese, japan, jp
                - **Korean**: 韓語, 韓文, korean, korea, kr
                - **Traditional Chinese**: 繁體, traditional, cht, 台灣, 香港
                - **Default**: Chinese/English
                
                ## ⚠️ Limitations
                
                - Maximum file size: **200 MB**
                - Maximum pages: **600 pages**
                - Daily quota: **2000 pages** (high priority)
                
                ## 📂 Output Structure
                
                Each PDF generates a folder: `output/MU-{filename}/`
                - `full.md` - Complete Markdown output
                - `images/` - Extracted images
                - `*_origin.pdf` - Original PDF
                - Layout and metadata files
                
                ## 🔗 Links
                
                - [MinerU Website](https://mineru.net/)
                - [API Documentation](https://mineru.net/api/docs)
                """)
        
        # Event handlers
        def handle_start(*args):
            if state.is_running:
                return {
                    log_output: "",
                    error_output: gr.update(value="⚠️  Conversion already running!", visible=True),
                    status_output: "Already running"
                }
            
            result = run_conversion(*args)
            return {
                log_output: result[0],
                error_output: gr.update(value=result[1], visible=bool(result[1])),
                status_output: result[2]
            }
        
        def handle_cancel():
            msg = cancel_conversion()
            return gr.update(value=msg)
        
        def handle_save_config(api_token, pdf_dir, output_dir):
            success, error = save_config_to_env(api_token, pdf_dir, output_dir)
            return {
                save_config_status: gr.update(value=success, visible=bool(success)),
                save_config_error: gr.update(value=error, visible=bool(error))
            }
        
        start_btn.click(
            fn=handle_start,
            inputs=[
                file_input,
                folder_input,
                api_token_input,
                pdf_dir_input,
                output_dir_input,
                is_ocr_checkbox,
                enable_formula_checkbox,
                enable_table_checkbox,
                check_interval_input,
                max_wait_time_input,
                max_retries_input,
                retry_delay_input,
            ],
            outputs=[log_output, error_output, status_output]
        )
        
        cancel_btn.click(
            fn=handle_cancel,
            outputs=[status_output]
        )
        
        save_config_btn.click(
            fn=handle_save_config,
            inputs=[api_token_input, pdf_dir_input, output_dir_input],
            outputs=[save_config_status, save_config_error]
        )
    
    return app


# ==================== Main Entry Point ====================

def main():
    """Launch the web UI"""
    app = create_ui()
    
    print("\n" + "="*60)
    print("🚀 Starting MinerU Web UI")
    print("="*60)
    print("\nWeb interface will open in your browser...")
    print("Press Ctrl+C to stop the server\n")
    
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        show_error=True,
        inbrowser=True
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Server stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ Error starting server: {e}")
        sys.exit(1)
