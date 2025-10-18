#!/usr/bin/env python3
"""
MinerU PDF to Markdown Converter - Refactored CLI
Automatically scans and converts PDF files to Markdown using the MinerU service.
"""

import os
import sys
import glob
from typing import List

from config import MinerUConfig
from service import ConversionService, ConversionEvent, EventType


# ==================== Event Handler ====================

def print_event(event: ConversionEvent) -> None:
    """
    Print conversion events to console with appropriate formatting.
    
    Args:
        event: ConversionEvent to print.
    """
    emoji_map = {
        EventType.INFO: "ℹ️ ",
        EventType.SUCCESS: "✅",
        EventType.WARNING: "⚠️ ",
        EventType.ERROR: "❌",
        EventType.PROGRESS: "⏳",
    }
    
    prefix = emoji_map.get(event.event_type, "")
    print(f"{prefix} {event.message}")


# ==================== CLI Functions ====================

def find_pdf_files(pdf_dir: str) -> List[str]:
    """
    Find all PDF files in the specified directory.
    
    Args:
        pdf_dir: Directory to search for PDFs.
    
    Returns:
        List of PDF file paths.
    """
    pdf_pattern = os.path.join(pdf_dir, "*.pdf")
    pdf_files = glob.glob(pdf_pattern)
    
    # Filter out already processed files
    pdf_files = [f for f in pdf_files if not os.path.basename(f).endswith('_origin.pdf')]
    
    return pdf_files


def validate_environment(config: MinerUConfig) -> bool:
    """
    Validate the environment and configuration.
    
    Args:
        config: MinerUConfig instance to validate.
    
    Returns:
        True if valid, False otherwise.
    """
    if not config.api_token:
        print("\n❌ 错误: 未设置 API Token")
        print("请在 .env 文件中设置 MINERU_API_TOKEN")
        return False
    
    if not os.path.exists(config.pdf_dir):
        print(f"\n❌ 错误: PDF 目录不存在: {config.pdf_dir}")
        return False
    
    if not os.path.isdir(config.pdf_dir):
        print(f"\n❌ 错误: PDF 路径不是目录: {config.pdf_dir}")
        return False
    
    return True


def print_header() -> None:
    """Print CLI header."""
    print("\n" + "="*60)
    print("MinerU PDF to Markdown Converter")
    print("="*60)


def print_configuration(config: MinerUConfig, pdf_files: List[str]) -> None:
    """
    Print configuration information.
    
    Args:
        config: MinerUConfig instance.
        pdf_files: List of PDF files to process.
    """
    print(f"\n📁 PDF 目录: {config.pdf_dir}")
    print(f"📁 输出目录: {config.get_output_dir()}")
    print(f"🌐 API 端点: {config.base_url}")
    print(f"\n📄 找到 {len(pdf_files)} 个 PDF 文件:")
    for i, pdf in enumerate(pdf_files, 1):
        file_size = os.path.getsize(pdf) / 1024 / 1024
        print(f"  {i}. {os.path.basename(pdf)} ({file_size:.1f} MB)")


def print_conversion_header(idx: int, total: int, filename: str) -> None:
    """
    Print header for individual file conversion.
    
    Args:
        idx: Current file index.
        total: Total number of files.
        filename: Name of the file being converted.
    """
    print(f"\n[{idx}/{total}]")
    print(f"{'='*60}")
    print(f"🚀 开始转换: {filename}")
    print(f"{'='*60}")


def print_statistics(success_count: int, failed_count: int, total: int, failed_files: List[str]) -> None:
    """
    Print conversion statistics.
    
    Args:
        success_count: Number of successful conversions.
        failed_count: Number of failed conversions.
        total: Total number of files.
        failed_files: List of failed filenames.
    """
    print(f"\n{'='*60}")
    print("📊 转换统计")
    print(f"{'='*60}")
    print(f"✅ 成功: {success_count}")
    print(f"❌ 失败: {failed_count}")
    print(f"📄 总计: {total}")
    
    if failed_files:
        print(f"\n失败的文件:")
        for filename in failed_files:
            print(f"  - {filename}")
    
    print(f"{'='*60}\n")


def main():
    """Main CLI entrypoint."""
    print_header()
    
    # Load configuration from .env file
    try:
        config = MinerUConfig.from_env_file()
    except ValueError as e:
        print(f"\n❌ 配置错误: {e}")
        sys.exit(1)
    
    # Validate environment
    if not validate_environment(config):
        sys.exit(1)
    
    # Find PDF files
    pdf_files = find_pdf_files(config.pdf_dir)
    
    if not pdf_files:
        print(f"\n❌ 在目录中未找到 PDF 文件: {config.pdf_dir}")
        sys.exit(1)
    
    # Print configuration
    print_configuration(config, pdf_files)
    
    # Initialize conversion service
    service = ConversionService(config, event_callback=print_event)
    
    # Start conversion process
    print(f"\n{'='*60}")
    print("开始批量转换...")
    print(f"{'='*60}")
    
    service.start()
    
    success_count = 0
    failed_count = 0
    failed_files = []
    
    try:
        for idx, pdf_file in enumerate(pdf_files, 1):
            filename = os.path.basename(pdf_file)
            print_conversion_header(idx, len(pdf_files), filename)
            
            if service.convert_pdf(pdf_file):
                success_count += 1
            else:
                failed_count += 1
                failed_files.append(filename)
    
    finally:
        service.stop()
    
    # Print statistics
    print_statistics(success_count, failed_count, len(pdf_files), failed_files)
    
    sys.exit(0 if failed_count == 0 else 1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断操作")
        sys.exit(130)
    except Exception as e:
        print(f"\n\n❌ 程序异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
