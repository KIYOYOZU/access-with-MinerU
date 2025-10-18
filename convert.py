#!/usr/bin/env python3
"""
MinerU PDF to Markdown Converter - 优化版
自动扫描指定目录的所有 PDF 文件并转换为 Markdown
"""

import os
import sys
import time
import glob
import requests
import zipfile
from pathlib import Path
from typing import Optional, Dict, List, Tuple


# ==================== 配置区域 ====================

def load_env_config() -> Dict[str, Optional[str]]:
    """从 .env 文件加载配置"""
    config = {
        'api_token': None,
        'pdf_dir': '.',
        'output_dir': '.'
    }

    env_path = os.path.join(os.path.dirname(__file__), '.env')
    if not os.path.exists(env_path):
        return config

    try:
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue

                if line.startswith('MINERU_API_TOKEN='):
                    token = line.split('=', 1)[1].strip()
                    if token:
                        config['api_token'] = token
                elif line.startswith('PDF_DIR='):
                    pdf_dir = line.split('=', 1)[1].strip()
                    if pdf_dir:
                        config['pdf_dir'] = pdf_dir
                elif line.startswith('OUTPUT_DIR='):
                    output_dir = line.split('=', 1)[1].strip()
                    if output_dir:
                        config['output_dir'] = output_dir
    except Exception as e:
        print(f"⚠️  警告: 读取 .env 文件失败: {e}")

    return config


# 加载配置
env_config = load_env_config()
API_TOKEN = env_config['api_token']
PDF_DIR = env_config['pdf_dir']
OUTPUT_DIR = os.path.join(env_config['output_dir'], 'output')

# MinerU API 配置
BASE_URL = "https://mineru.net/api/v4"

# 转换配置
CONFIG = {
    "is_ocr": True,
    "enable_formula": True,
    "enable_table": True,
    "check_interval": 3,         # 状态检查间隔（秒）- 缩短以获得更准确的时间
    "max_wait_time": 3600,
    "max_retries": 3,
    "retry_delay": 5,
}

# 供 UI/外部调用时覆盖自动语言检测
SELECTED_LANGUAGE: Optional[str] = None


# ==================== 辅助函数 ====================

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


# ==================== 主要功能函数 ====================

def upload_pdf(pdf_path: str) -> Optional[str]:
    """上传 PDF 并创建解析任务"""
    if not validate_pdf_file(pdf_path):
        return None

    file_name = os.path.basename(pdf_path)
    # 允许外部指定语言，否则自动检测
    if SELECTED_LANGUAGE and SELECTED_LANGUAGE.lower() != 'auto':
        detected_language = SELECTED_LANGUAGE
    else:
        detected_language = detect_language(file_name)

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_TOKEN}"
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


def wait_for_completion(batch_id: str) -> Optional[List[Dict]]:
    """等待解析完成"""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_TOKEN}"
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


def convert_pdf(pdf_path: str) -> bool:
    """转换单个 PDF 文件"""
    original_filename = os.path.basename(pdf_path)

    print(f"\n{'='*60}")
    print(f"🚀 开始转换: {original_filename}")
    print(f"{'='*60}")

    # 上传
    batch_id = upload_pdf(pdf_path)
    if not batch_id:
        print(f"💔 转换失败: {original_filename}")
        return False

    # 等待完成
    results = wait_for_completion(batch_id)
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

            if not download_result(zip_url, OUTPUT_DIR, original_filename):
                print(f"💔 转换失败: {original_filename}")
                return False

    print(f"🎉 转换成功: {original_filename}")
    return True


def run_conversion_for_file(
    pdf_path: str,
    api_token: str,
    output_dir: str,
    is_ocr: bool = True,
    enable_formula: bool = True,
    enable_table: bool = True,
    language: Optional[str] = None
) -> Tuple[bool, str]:
    """供 Web UI 或外部调用的单文件转换封装

    返回: (是否成功, 结果输出目录)
    """
    global API_TOKEN, OUTPUT_DIR, CONFIG, SELECTED_LANGUAGE

    # 备份原始配置
    old_token = API_TOKEN
    old_output_dir = OUTPUT_DIR
    old_config = CONFIG.copy()
    old_lang = SELECTED_LANGUAGE

    try:
        API_TOKEN = api_token
        OUTPUT_DIR = os.path.join(output_dir, 'output') if not output_dir.endswith('output') else output_dir
        CONFIG["is_ocr"] = is_ocr
        CONFIG["enable_formula"] = enable_formula
        CONFIG["enable_table"] = enable_table
        SELECTED_LANGUAGE = language

        success = convert_pdf(pdf_path)
        result_dir = os.path.join(OUTPUT_DIR, f"MU-{Path(pdf_path).stem}")
        return success, result_dir
    finally:
        # 恢复原始配置，避免影响 CLI 调用
        API_TOKEN = old_token
        OUTPUT_DIR = old_output_dir
        CONFIG = old_config
        SELECTED_LANGUAGE = old_lang


def main():
    """主函数"""
    print("\n" + "="*60)
    print("MinerU PDF to Markdown Converter")
    print("="*60)

    # 验证 API Token
    if not API_TOKEN:
        print("\n❌ 错误: 未设置 API Token")
        print("请在 .env 文件中设置 MINERU_API_TOKEN")
        sys.exit(1)

    # 验证 PDF 目录
    if not os.path.exists(PDF_DIR):
        print(f"\n❌ 错误: PDF 目录不存在: {PDF_DIR}")
        sys.exit(1)

    if not os.path.isdir(PDF_DIR):
        print(f"\n❌ 错误: PDF 路径不是目录: {PDF_DIR}")
        sys.exit(1)

    # 查找 PDF 文件
    pdf_pattern = os.path.join(PDF_DIR, "*.pdf")
    pdf_files = glob.glob(pdf_pattern)

    # 过滤掉已存在的输出文件
    pdf_files = [f for f in pdf_files if not os.path.basename(f).endswith('_origin.pdf')]

    if not pdf_files:
        print(f"\n❌ 在目录中未找到 PDF 文件: {PDF_DIR}")
        sys.exit(1)

    # 显示配置信息
    print(f"\n📁 PDF 目录: {PDF_DIR}")
    print(f"📁 输出目录: {OUTPUT_DIR}")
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
    failed_files = []

    for idx, pdf_file in enumerate(pdf_files, 1):
        print(f"\n[{idx}/{len(pdf_files)}]")

        if convert_pdf(pdf_file):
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

    sys.exit(0 if failed_count == 0 else 1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断操作")
        sys.exit(130)
    except Exception as e:
        print(f"\n\n❌ 程序异常: {e}")
        sys.exit(1)
