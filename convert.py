#!/usr/bin/env python3
"""
MinerU PDF to Markdown Converter - 优化版
自动扫描指定目录的所有 PDF 文件并转换为 Markdown
"""

from __future__ import annotations

import argparse
import glob
import os
import sys
import time
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import requests

from config import AppConfig, ConfigError, load_app_config
from translation import run_translate_command


# MinerU API 配置
BASE_URL = "https://mineru.net/api/v4"

# 转换配置
CONFIG: Dict[str, int | bool] = {
    "is_ocr": True,
    "enable_formula": True,
    "enable_table": True,
    "check_interval": 3,         # 状态检查间隔（秒）- 缩短以获得更准确的时间
    "max_wait_time": 3600,
    "max_retries": 3,
    "retry_delay": 5,
}


# ==================== 辅助函数 ====================

def safe_request(func, *args, **kwargs) -> Optional[requests.Response]:
    """带重试的安全请求"""
    max_retries = kwargs.pop('max_retries', CONFIG['max_retries'])
    retry_delay = kwargs.pop('retry_delay', CONFIG['retry_delay'])

    for attempt in range(max_retries):
        try:
            response = func(*args, **kwargs)
            return response
        except requests.exceptions.Timeout:
            if attempt < max_retries - 1:
                print(f"⚠️  请求超时，{retry_delay}秒后重试 ({attempt + 1}/{max_retries})...")
                time.sleep(retry_delay)
            else:
                print(f"❌ 请求超时，已重试 {max_retries} 次")
                return None
        except requests.exceptions.ConnectionError:
            if attempt < max_retries - 1:
                print(f"⚠️  网络连接失败，{retry_delay}秒后重试 ({attempt + 1}/{max_retries})...")
                time.sleep(retry_delay)
            else:
                print(f"❌ 网络连接失败，已重试 {max_retries} 次")
                return None
        except Exception as e:
            print(f"❌ 请求异常: {e}")
            return None

    return None


def validate_pdf_file(pdf_path: str) -> bool:
    """验证 PDF 文件是否有效"""
    if not os.path.exists(pdf_path):
        print(f"❌ 文件不存在: {pdf_path}")
        return False

    if not os.path.isfile(pdf_path):
        print(f"❌ 不是有效文件: {pdf_path}")
        return False

    file_size = os.path.getsize(pdf_path)
    if file_size == 0:
        print(f"❌ 文件为空: {pdf_path}")
        return False

    if file_size > 200 * 1024 * 1024:  # 200MB
        print(f"❌ 文件过大 ({file_size / 1024 / 1024:.1f}MB): {pdf_path}")
        return False

    return True


def detect_language(filename: str) -> str:
    """根据文件名检测语言"""
    filename_lower = filename.lower()

    if any(keyword in filename_lower for keyword in ['日语', '日文', 'japanese', 'japan', 'jp', '日本']):
        return "japan"

    if any(keyword in filename_lower for keyword in ['韩语', '韩文', 'korean', 'korea', 'kr', '한국']):
        return "korean"

    if any(keyword in filename_lower for keyword in ['繁体', '繁體', 'traditional', 'cht', '台湾', '臺灣', '香港']):
        return "chinese_cht"

    return "ch"


def upload_pdf(pdf_path: str, api_token: str) -> Optional[str]:
    """上传 PDF 并创建解析任务"""
    if not validate_pdf_file(pdf_path):
        return None

    file_name = os.path.basename(pdf_path)
    detected_language = detect_language(file_name)

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_token}"
    }

    request_data = {
        "enable_formula": CONFIG["enable_formula"],
        "enable_table": CONFIG["enable_table"],
        "language": detected_language,
        "files": [{
            "name": file_name,
            "is_ocr": CONFIG["is_ocr"]
        }]
    }

    print(f"📤 上传文件: {file_name}")
    print(f"🌐 语言设置: {detected_language}")

    try:
        # 申请上传链接
        response = safe_request(
            requests.post,
            f"{BASE_URL}/file-urls/batch",
            headers=headers,
            json=request_data,
            timeout=30
        )

        if not response or response.status_code != 200:
            print(f"❌ 申请上传链接失败: HTTP {response.status_code if response else 'None'}")
            return None

        result = response.json()

        if result.get("code") != 0:
            print(f"❌ API 返回错误: {result.get('msg', '未知错误')}")
            return None

        batch_id = result["data"]["batch_id"]
        upload_url = result["data"]["file_urls"][0]

        # 上传文件
        print(f"⬆️  正在上传...")
        with open(pdf_path, 'rb') as f:
            upload_response = safe_request(
                requests.put,
                upload_url,
                data=f,
                timeout=300
            )

            if not upload_response or upload_response.status_code != 200:
                print(f"❌ 文件上传失败: HTTP {upload_response.status_code if upload_response else 'None'}")
                return None

        print(f"✅ 上传成功")
        print(f"📋 任务ID: {batch_id}")
        return batch_id

    except Exception as e:
        print(f"❌ 上传过程出错: {e}")
        return None


def wait_for_completion(batch_id: str, api_token: str) -> Optional[List[Dict]]:
    """等待解析完成"""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_token}"
    }

    start_time = time.time()
    print(f"⏳ 等待解析完成...")

    check_count = 0

    while True:
        elapsed = time.time() - start_time

        if elapsed > CONFIG["max_wait_time"]:
            print(f"❌ 解析超时 (超过 {CONFIG['max_wait_time']} 秒)")
            return None

        try:
            response = safe_request(
                requests.get,
                f"{BASE_URL}/extract-results/batch/{batch_id}",
                headers=headers,
                timeout=30
            )

            if not response or response.status_code != 200:
                print(f"❌ 查询状态失败: HTTP {response.status_code if response else 'None'}")
                return None

            result = response.json()

            if result.get("code") != 0:
                print(f"❌ API 返回错误: {result.get('msg', '未知错误')}")
                return None

            extract_results = result["data"].get("extract_result", [])

            if not extract_results:
                check_count += 1
                if check_count % 20 == 0:  # 每分钟提示一次
                    print(f"⏳ 仍在等待... (已等待 {int(elapsed)} 秒)")
                time.sleep(CONFIG["check_interval"])
                continue

            # 检查所有任务状态
            all_done = True
            has_failed = False

            for res in extract_results:
                state = res.get("state")

                if state == "done":
                    continue
                elif state == "failed":
                    err_msg = res.get("err_msg", "未知错误")
                    print(f"❌ 解析失败: {err_msg}")
                    has_failed = True
                elif state == "running" or state == "waiting":
                    all_done = False
                else:
                    all_done = False

            if has_failed:
                return None

            if all_done:
                # 重新计算最终耗时
                final_elapsed = time.time() - start_time
                print(f"✅ 解析完成 (耗时 {int(final_elapsed)} 秒)")
                return extract_results

            check_count += 1
            if check_count % 20 == 0:
                print(f"⏳ 解析中... (已等待 {int(elapsed)} 秒)")

            time.sleep(CONFIG["check_interval"])

        except Exception as e:
            print(f"❌ 查询过程出错: {e}")
            return None


def download_result(zip_url: str, output_dir: str, original_file_name: str) -> bool:
    """下载并解压结果"""
    try:
        base_name = Path(original_file_name).stem
        extract_dir = os.path.join(output_dir, f'MU-{base_name}')

        # 创建输出目录
        try:
            os.makedirs(extract_dir, exist_ok=True)
        except Exception as e:
            print(f"❌ 创建输出目录失败: {e}")
            return False

        print(f"📥 下载结果...")

        # 下载 ZIP 文件
        response = safe_request(
            requests.get,
            zip_url,
            stream=True,
            timeout=300
        )

        if not response or response.status_code != 200:
            print(f"❌ 下载失败: HTTP {response.status_code if response else 'None'}")
            return False

        zip_path = os.path.join(extract_dir, "result.zip")

        try:
            with open(zip_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
        except Exception as e:
            print(f"❌ 保存文件失败: {e}")
            return False

        print(f"📦 解压文件...")

        # 解压 ZIP 文件
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
        except zipfile.BadZipFile:
            print(f"❌ ZIP 文件损坏")
            return False
        except Exception as e:
            print(f"❌ 解压失败: {e}")
            return False

        # 删除 ZIP 文件
        try:
            os.remove(zip_path)
        except Exception:
            pass  # 删除失败不影响主流程

        print(f"✅ 保存至: {extract_dir}")
        return True

    except Exception as e:
        print(f"❌ 下载过程出错: {e}")
        return False


def convert_pdf(pdf_path: str, api_token: str, output_dir: str) -> bool:
    """转换单个 PDF 文件"""
    original_filename = os.path.basename(pdf_path)

    print(f"\n{'='*60}")
    print(f"🚀 开始转换: {original_filename}")
    print(f"{'='*60}")

    # 上传
    batch_id = upload_pdf(pdf_path, api_token)
    if not batch_id:
        print(f"💔 转换失败: {original_filename}")
        return False

    # 等待完成
    results = wait_for_completion(batch_id, api_token)
    if not results:
        print(f"💔 转换失败: {original_filename}")
        return False

    # 下载结果
    for result in results:
        if result.get("state") == "done":
            zip_url = result.get("full_zip_url")

            if not zip_url:
                print(f"❌ 未获取到下载链接")
                return False

            if not download_result(zip_url, output_dir, original_filename):
                print(f"💔 转换失败: {original_filename}")
                return False

    print(f"🎉 转换成功: {original_filename}")
    return True


# ==================== CLI 命令实现 ====================

def _normalize_path(path: str) -> str:
    return os.path.abspath(os.path.expanduser(path))


def run_convert_command(config: AppConfig, args) -> int:
    mineru_config = config.mineru

    print("\n" + "="*60)
    print("MinerU PDF to Markdown Converter")
    print("="*60)

    api_token = mineru_config.api_token
    if not api_token:
        print("\n❌ 错误: 未设置 API Token")
        print("请在 .env 文件中设置 MINERU_API_TOKEN")
        return 1

    pdf_dir = _normalize_path(mineru_config.pdf_dir or '.')
    output_root = _normalize_path(mineru_config.output_dir or '.')
    output_dir = os.path.join(output_root, 'output')

    # 验证 PDF 目录
    if not os.path.exists(pdf_dir):
        print(f"\n❌ 错误: PDF 目录不存在: {pdf_dir}")
        return 1

    if not os.path.isdir(pdf_dir):
        print(f"\n❌ 错误: PDF 路径不是目录: {pdf_dir}")
        return 1

    # 查找 PDF 文件
    pdf_pattern = os.path.join(pdf_dir, "*.pdf")
    pdf_files = glob.glob(pdf_pattern)

    # 过滤掉已存在的输出文件
    pdf_files = [f for f in pdf_files if not os.path.basename(f).endswith('_origin.pdf')]

    if not pdf_files:
        print(f"\n❌ 在目录中未找到 PDF 文件: {pdf_dir}")
        return 1

    # 显示配置信息
    print(f"\n📁 PDF 目录: {pdf_dir}")
    print(f"📁 输出目录: {output_dir}")
    print(f"\n📄 找到 {len(pdf_files)} 个 PDF 文件:")
    for i, pdf in enumerate(pdf_files, 1):
        file_size = os.path.getsize(pdf) / 1024 / 1024
        print(f"  {i}. {os.path.basename(pdf)} ({file_size:.1f} MB)")

    # 开始转换
    print(f"\n{'='*60}")
    print("开始批量转换...")
    print(f"{'='*60}")

    success_count = 0
    failed_count = 0
    failed_files: List[str] = []

    for idx, pdf_file in enumerate(pdf_files, 1):
        print(f"\n[{idx}/{len(pdf_files)}]")

        if convert_pdf(pdf_file, api_token, output_dir):
            success_count += 1
        else:
            failed_count += 1
            failed_files.append(os.path.basename(pdf_file))

    # 显示统计信息
    print(f"\n{'='*60}")
    print("📊 转换统计")
    print(f"{'='*60}")
    print(f"✅ 成功: {success_count}")
    print(f"❌ 失败: {failed_count}")
    print(f"📄 总计: {len(pdf_files)}")

    if failed_files:
        print(f"\n失败的文件:")
        for filename in failed_files:
            print(f"  - {filename}")

    print(f"{'='*60}\n")

    return 0 if failed_count == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="MinerU CLI 工具",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest="command")

    convert_parser = subparsers.add_parser(
        "convert",
        help="批量转换 PDF 到 Markdown",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    convert_parser.set_defaults(handler=run_convert_command)

    translate_parser = subparsers.add_parser(
        "translate",
        help="执行翻译工作流",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    translate_parser.set_defaults(handler=run_translate_command)

    # 默认使用 convert 命令
    parser.set_defaults(handler=run_convert_command)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = load_app_config()
    except ConfigError as exc:
        print(f"\n❌ 错误: {exc}")
        return 1

    handler = getattr(args, "handler", run_convert_command)

    try:
        return handler(config=config, args=args)
    except ConfigError as exc:
        print(f"\n❌ 错误: {exc}")
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断操作")
        sys.exit(130)
    except Exception as e:
        print(f"\n\n❌ 程序异常: {e}")
        sys.exit(1)
