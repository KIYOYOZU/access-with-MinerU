#!/usr/bin/env python3
"""
MinerU PDF to Markdown Converter - 优化版
自动扫描指定目录的所有 PDF 文件并转换为 Markdown
支持翻译工作流的状态管理、批处理和恢复能力
"""

import os
import sys
import time
import glob
import json
import signal
import argparse
import requests
import zipfile
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Set
from enum import Enum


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

# 翻译配置
TRANSLATION_CONFIG = {
    "max_retries": 3,
    "base_delay": 2,              # 基础延迟（秒）用于指数退避
    "max_delay": 60,              # 最大延迟（秒）
    "batch_size": 5,              # 默认批处理大小
    "max_sections_per_doc": 6,    # 每个文档最大段落数
}


# ==================== 状态管理类 ====================

class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"


class SectionState:
    """文档段落状态"""
    def __init__(self, section_id: int, title: str, line_range: tuple):
        self.section_id = section_id
        self.title = title
        self.line_range = line_range
        self.status = TaskStatus.PENDING
        self.error_message = None
        self.retry_count = 0
        self.completed_at = None
        self.started_at = None
    
    def to_dict(self) -> Dict:
        return {
            "section_id": self.section_id,
            "title": self.title,
            "line_range": list(self.line_range),
            "status": self.status.value,
            "error_message": self.error_message,
            "retry_count": self.retry_count,
            "completed_at": self.completed_at,
            "started_at": self.started_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        section = cls(
            data["section_id"],
            data["title"],
            tuple(data["line_range"])
        )
        section.status = TaskStatus(data["status"])
        section.error_message = data.get("error_message")
        section.retry_count = data.get("retry_count", 0)
        section.completed_at = data.get("completed_at")
        section.started_at = data.get("started_at")
        return section


class DocumentState:
    """文档状态"""
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.file_name = os.path.basename(file_path)
        self.sections: List[SectionState] = []
        self.status = TaskStatus.PENDING
        self.created_at = datetime.now().isoformat()
        self.updated_at = self.created_at
        self.output_path = None
        self.metadata = {}
    
    def add_section(self, section: SectionState):
        self.sections.append(section)
    
    def get_pending_sections(self) -> List[SectionState]:
        return [s for s in self.sections if s.status == TaskStatus.PENDING]
    
    def get_failed_sections(self) -> List[SectionState]:
        return [s for s in self.sections if s.status == TaskStatus.FAILED]
    
    def get_completed_sections(self) -> List[SectionState]:
        return [s for s in self.sections if s.status == TaskStatus.COMPLETED]
    
    def is_complete(self) -> bool:
        return all(s.status == TaskStatus.COMPLETED for s in self.sections)
    
    def has_failures(self) -> bool:
        return any(s.status == TaskStatus.FAILED for s in self.sections)
    
    def to_dict(self) -> Dict:
        return {
            "file_path": self.file_path,
            "file_name": self.file_name,
            "sections": [s.to_dict() for s in self.sections],
            "status": self.status.value,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "output_path": self.output_path,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        doc = cls(data["file_path"])
        doc.file_name = data["file_name"]
        doc.sections = [SectionState.from_dict(s) for s in data["sections"]]
        doc.status = TaskStatus(data["status"])
        doc.created_at = data["created_at"]
        doc.updated_at = data["updated_at"]
        doc.output_path = data.get("output_path")
        doc.metadata = data.get("metadata", {})
        return doc


class TranslationState:
    """翻译工作流状态管理"""
    def __init__(self, state_file: str):
        self.state_file = state_file
        self.documents: Dict[str, DocumentState] = {}
        self.batch_size = TRANSLATION_CONFIG["batch_size"]
        self.created_at = datetime.now().isoformat()
        self.updated_at = self.created_at
        self.paused = False
        self.metadata = {}
    
    def add_document(self, doc_state: DocumentState):
        self.documents[doc_state.file_path] = doc_state
    
    def get_pending_documents(self) -> List[DocumentState]:
        return [d for d in self.documents.values() if not d.is_complete()]
    
    def get_failed_documents(self) -> List[DocumentState]:
        return [d for d in self.documents.values() if d.has_failures()]
    
    def save(self):
        """保存状态到文件"""
        self.updated_at = datetime.now().isoformat()
        state_data = {
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "batch_size": self.batch_size,
            "paused": self.paused,
            "metadata": self.metadata,
            "documents": {path: doc.to_dict() for path, doc in self.documents.items()}
        }
        
        # 确保目录存在
        os.makedirs(os.path.dirname(self.state_file) if os.path.dirname(self.state_file) else '.', exist_ok=True)
        
        # 原子写入：先写临时文件，再重命名
        temp_file = f"{self.state_file}.tmp"
        try:
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(state_data, f, indent=2, ensure_ascii=False)
            os.replace(temp_file, self.state_file)
        except Exception as e:
            if os.path.exists(temp_file):
                os.remove(temp_file)
            raise e
    
    @classmethod
    def load(cls, state_file: str):
        """从文件加载状态"""
        if not os.path.exists(state_file):
            return None
        
        try:
            with open(state_file, 'r', encoding='utf-8') as f:
                state_data = json.load(f)
            
            state = cls(state_file)
            state.created_at = state_data.get("created_at", state.created_at)
            state.updated_at = state_data.get("updated_at", state.updated_at)
            state.batch_size = state_data.get("batch_size", state.batch_size)
            state.paused = state_data.get("paused", False)
            state.metadata = state_data.get("metadata", {})
            
            for path, doc_data in state_data.get("documents", {}).items():
                state.documents[path] = DocumentState.from_dict(doc_data)
            
            return state
        except Exception as e:
            print(f"⚠️  加载状态文件失败: {e}")
            return None
    
    def get_summary(self) -> Dict:
        """获取状态摘要"""
        total_docs = len(self.documents)
        completed_docs = sum(1 for d in self.documents.values() if d.is_complete())
        failed_docs = sum(1 for d in self.documents.values() if d.has_failures())
        
        total_sections = sum(len(d.sections) for d in self.documents.values())
        completed_sections = sum(len(d.get_completed_sections()) for d in self.documents.values())
        failed_sections = sum(len(d.get_failed_sections()) for d in self.documents.values())
        
        return {
            "total_documents": total_docs,
            "completed_documents": completed_docs,
            "failed_documents": failed_docs,
            "pending_documents": total_docs - completed_docs - failed_docs,
            "total_sections": total_sections,
            "completed_sections": completed_sections,
            "failed_sections": failed_sections,
            "pending_sections": total_sections - completed_sections - failed_sections,
            "paused": self.paused
        }


# 全局暂停标志
_pause_requested = False


def signal_handler(signum, frame):
    """信号处理器，用于优雅暂停"""
    global _pause_requested
    _pause_requested = True
    print("\n⚠️  收到暂停信号，将在当前任务完成后暂停...")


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


def exponential_backoff(attempt: int, base_delay: float = None, max_delay: float = None) -> float:
    """计算指数退避延迟时间"""
    if base_delay is None:
        base_delay = TRANSLATION_CONFIG["base_delay"]
    if max_delay is None:
        max_delay = TRANSLATION_CONFIG["max_delay"]
    
    delay = min(base_delay * (2 ** attempt), max_delay)
    return delay


def find_markdown_files(path: str) -> List[str]:
    """查找 Markdown 文件"""
    md_files = []
    
    if os.path.isfile(path):
        if path.endswith('.md'):
            md_files.append(os.path.abspath(path))
    elif os.path.isdir(path):
        for root, dirs, files in os.walk(path):
            for file in files:
                if file.endswith('.md') and not file.startswith('中英文对照-'):
                    md_files.append(os.path.abspath(os.path.join(root, file)))
    
    return sorted(md_files)


def analyze_document_structure(file_path: str, max_sections: int = None) -> List[SectionState]:
    """分析文档结构，创建段落状态"""
    if max_sections is None:
        max_sections = TRANSLATION_CONFIG["max_sections_per_doc"]
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        sections = []
        current_section_start = 0
        section_id = 0
        
        # 简单的段落划分：按标题或固定行数
        for i, line in enumerate(lines):
            if line.startswith('#'):
                if i > current_section_start:
                    title = f"Section {section_id + 1}"
                    section = SectionState(section_id, title, (current_section_start, i))
                    sections.append(section)
                    section_id += 1
                    current_section_start = i
        
        # 添加最后一个段落
        if current_section_start < len(lines):
            title = f"Section {section_id + 1}"
            section = SectionState(section_id, title, (current_section_start, len(lines)))
            sections.append(section)
        
        # 如果段落太多，合并它们
        if len(sections) > max_sections:
            merged_sections = []
            chunk_size = len(sections) // max_sections + 1
            
            for i in range(0, len(sections), chunk_size):
                chunk = sections[i:i + chunk_size]
                start_line = chunk[0].line_range[0]
                end_line = chunk[-1].line_range[1]
                title = f"Section {len(merged_sections) + 1}"
                merged_section = SectionState(len(merged_sections), title, (start_line, end_line))
                merged_sections.append(merged_section)
            
            sections = merged_sections
        
        return sections
    
    except Exception as e:
        print(f"❌ 分析文档结构失败: {file_path}: {e}")
        return []


def translate_section_mock(section: SectionState, file_path: str, retry_count: int) -> bool:
    """模拟翻译段落（实际应用中，这里会调用翻译 API 或 AI 服务）"""
    global _pause_requested
    
    if _pause_requested:
        return False
    
    try:
        # 读取段落内容
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        start, end = section.line_range
        section_content = ''.join(lines[start:end])
        
        # 模拟处理时间
        time.sleep(0.5)
        
        # 模拟失败（用于测试重试机制）
        # if retry_count == 0 and section.section_id % 10 == 0:
        #     raise Exception("模拟翻译失败")
        
        # 在实际实现中，这里应该调用翻译服务
        # translated_content = call_translation_api(section_content)
        
        return True
    
    except Exception as e:
        print(f"⚠️  翻译段落 {section.section_id} 失败: {e}")
        return False


# ==================== 主要功能函数 ====================

def upload_pdf(pdf_path: str) -> Optional[str]:
    """上传 PDF 并创建解析任务"""
    if not validate_pdf_file(pdf_path):
        return None

    file_name = os.path.basename(pdf_path)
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


# ==================== 翻译工作流函数 ====================

def process_document(doc_state: DocumentState, state: TranslationState) -> bool:
    """处理单个文档的翻译"""
    global _pause_requested
    
    print(f"\n📄 处理文档: {doc_state.file_name}")
    
    pending_sections = doc_state.get_pending_sections()
    failed_sections = doc_state.get_failed_sections()
    
    # 处理待处理和失败的段落
    sections_to_process = pending_sections + failed_sections
    
    if not sections_to_process:
        print(f"✅ 文档已完成: {doc_state.file_name}")
        doc_state.status = TaskStatus.COMPLETED
        return True
    
    print(f"   待处理段落: {len(pending_sections)}, 失败段落: {len(failed_sections)}")
    
    for section in sections_to_process:
        if _pause_requested:
            state.paused = True
            state.save()
            return False
        
        max_retries = TRANSLATION_CONFIG["max_retries"]
        
        # 如果已经有重试记录，继续重试
        attempts_remaining = max_retries - section.retry_count
        
        if attempts_remaining <= 0:
            print(f"   ⏭️  跳过段落 {section.section_id + 1} (已达最大重试次数)")
            continue
        
        section.status = TaskStatus.IN_PROGRESS
        section.started_at = datetime.now().isoformat()
        
        print(f"   🔄 翻译段落 {section.section_id + 1}/{len(doc_state.sections)}: {section.title}")
        
        success = False
        for attempt in range(attempts_remaining):
            if _pause_requested:
                state.paused = True
                state.save()
                return False
            
            # 指数退避
            if attempt > 0:
                delay = exponential_backoff(attempt)
                print(f"      ⏳ 等待 {delay:.1f} 秒后重试...")
                time.sleep(delay)
            
            success = translate_section_mock(section, doc_state.file_path, section.retry_count + attempt)
            section.retry_count += 1
            
            if success:
                section.status = TaskStatus.COMPLETED
                section.completed_at = datetime.now().isoformat()
                section.error_message = None
                print(f"      ✅ 段落 {section.section_id + 1} 完成")
                break
            else:
                section.error_message = f"翻译失败 (尝试 {section.retry_count}/{max_retries})"
        
        if not success:
            section.status = TaskStatus.FAILED
            print(f"      ❌ 段落 {section.section_id + 1} 失败 (已重试 {section.retry_count} 次)")
        
        # 定期保存状态
        state.save()
    
    # 检查文档是否完成
    if doc_state.is_complete():
        doc_state.status = TaskStatus.COMPLETED
        print(f"✅ 文档完成: {doc_state.file_name}")
        return True
    elif doc_state.has_failures():
        doc_state.status = TaskStatus.FAILED
        print(f"❌ 文档有失败段落: {doc_state.file_name}")
        return False
    
    return True


def print_translation_summary(state: TranslationState):
    """打印翻译摘要"""
    summary = state.get_summary()
    
    print("\n" + "="*60)
    print("📊 翻译状态摘要")
    print("="*60)
    print(f"文档统计:")
    print(f"  ✅ 已完成: {summary['completed_documents']}")
    print(f"  ⏳ 进行中: {summary['pending_documents']}")
    print(f"  ❌ 失败: {summary['failed_documents']}")
    print(f"  📄 总计: {summary['total_documents']}")
    
    print(f"\n段落统计:")
    print(f"  ✅ 已完成: {summary['completed_sections']}")
    print(f"  ⏳ 待处理: {summary['pending_sections']}")
    print(f"  ❌ 失败: {summary['failed_sections']}")
    print(f"  📄 总计: {summary['total_sections']}")
    
    if summary['paused']:
        print(f"\n⚠️  工作流已暂停")
    
    print("="*60)
    
    # 显示失败的文档详情
    failed_docs = state.get_failed_documents()
    if failed_docs:
        print(f"\n失败的文档:")
        for doc in failed_docs:
            print(f"  - {doc.file_name}")
            failed_sections = doc.get_failed_sections()
            for section in failed_sections:
                print(f"      段落 {section.section_id + 1}: {section.error_message}")


def run_translation_workflow(
    input_paths: List[str],
    state_file: str,
    resume: bool = False,
    retry_failed: bool = False,
    batch_size: int = None
) -> int:
    """运行翻译工作流"""
    global _pause_requested
    
    # 设置信号处理器
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("\n" + "="*60)
    print("📚 翻译工作流")
    print("="*60)
    
    # 尝试加载现有状态
    state = None
    if resume:
        state = TranslationState.load(state_file)
        if state:
            print(f"✅ 从状态文件恢复: {state_file}")
            print(f"   创建时间: {state.created_at}")
            print(f"   更新时间: {state.updated_at}")
            
            if state.paused:
                print(f"   ⚠️  上次工作流已暂停")
                state.paused = False
            
            # 显示恢复的状态摘要
            summary = state.get_summary()
            print(f"   已完成: {summary['completed_documents']}/{summary['total_documents']} 文档, "
                  f"{summary['completed_sections']}/{summary['total_sections']} 段落")
        else:
            print(f"⚠️  无法加载状态文件，将创建新状态")
    
    # 如果没有加载状态，创建新状态
    if state is None:
        state = TranslationState(state_file)
        
        if batch_size is not None:
            state.batch_size = batch_size
        
        # 查找所有 Markdown 文件
        all_md_files = []
        for path in input_paths:
            md_files = find_markdown_files(path)
            all_md_files.extend(md_files)
        
        if not all_md_files:
            print(f"❌ 未找到 Markdown 文件")
            return 1
        
        print(f"\n📁 找到 {len(all_md_files)} 个 Markdown 文件")
        
        # 初始化文档状态
        for md_file in all_md_files:
            doc_state = DocumentState(md_file)
            sections = analyze_document_structure(md_file)
            
            if not sections:
                print(f"⚠️  跳过无法分析的文档: {doc_state.file_name}")
                continue
            
            for section in sections:
                doc_state.add_section(section)
            
            state.add_document(doc_state)
            print(f"   📄 {doc_state.file_name}: {len(sections)} 段落")
        
        state.save()
        print(f"\n💾 状态已保存到: {state_file}")
    
    # 处理重试失败选项
    if retry_failed:
        print(f"\n🔄 重置所有失败段落...")
        reset_count = 0
        for doc in state.documents.values():
            for section in doc.sections:
                if section.status == TaskStatus.FAILED:
                    section.status = TaskStatus.PENDING
                    section.retry_count = 0
                    section.error_message = None
                    reset_count += 1
        print(f"   已重置 {reset_count} 个失败段落")
        state.save()
    
    # 批量处理文档
    pending_docs = state.get_pending_documents()
    
    if not pending_docs:
        print(f"\n✅ 所有文档都已完成!")
        print_translation_summary(state)
        return 0
    
    print(f"\n🚀 开始处理 {len(pending_docs)} 个文档 (批次大小: {state.batch_size})")
    print(f"   提示: 按 Ctrl+C 可以优雅暂停\n")
    
    # 批量处理
    for i, doc_state in enumerate(pending_docs, 1):
        if _pause_requested:
            print(f"\n⏸️  工作流已暂停")
            state.paused = True
            state.save()
            print(f"💾 状态已保存到: {state_file}")
            print(f"   使用 --resume 选项可以继续")
            return 2
        
        print(f"\n[{i}/{len(pending_docs)}]")
        doc_state.status = TaskStatus.IN_PROGRESS
        
        success = process_document(doc_state, state)
        
        if not success and _pause_requested:
            break
    
    # 最终保存
    state.save()
    
    # 显示最终摘要
    print_translation_summary(state)
    
    summary = state.get_summary()
    if summary['failed_documents'] > 0:
        print(f"\n💡 提示: 使用 --retry-failed 选项重试失败的段落")
        return 1
    
    return 0


def main_convert():
    """PDF 转换主函数"""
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


def main():
    """主函数 - 支持多个命令"""
    parser = argparse.ArgumentParser(
        description="MinerU PDF to Markdown Converter with Translation Workflow",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # PDF 转换（原有功能）
  python convert.py convert
  
  # 翻译工作流
  python convert.py translate input.md --state-file state.json
  python convert.py translate ./docs/ --batch-size 10
  python convert.py translate --resume --state-file state.json
  python convert.py translate --retry-failed --state-file state.json
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # Convert 命令
    convert_parser = subparsers.add_parser('convert', help='PDF 转 Markdown')
    
    # Translate 命令
    translate_parser = subparsers.add_parser('translate', help='翻译工作流')
    translate_parser.add_argument(
        'input',
        nargs='*',
        help='输入文件或目录 (Markdown 文件)'
    )
    translate_parser.add_argument(
        '--state-file',
        default='translation_state.json',
        help='状态文件路径 (默认: translation_state.json)'
    )
    translate_parser.add_argument(
        '--resume',
        action='store_true',
        help='从现有状态文件恢复'
    )
    translate_parser.add_argument(
        '--retry-failed',
        action='store_true',
        help='重试所有失败的段落'
    )
    translate_parser.add_argument(
        '--batch-size',
        type=int,
        default=None,
        help=f'批处理大小 (默认: {TRANSLATION_CONFIG["batch_size"]})'
    )
    
    args = parser.parse_args()
    
    # 如果没有命令，默认使用 convert
    if not args.command:
        args.command = 'convert'
    
    if args.command == 'convert':
        main_convert()
    elif args.command == 'translate':
        if not args.resume and not args.input:
            print("❌ 错误: 需要指定输入文件或目录，或使用 --resume 选项")
            sys.exit(1)
        
        exit_code = run_translation_workflow(
            input_paths=args.input or [],
            state_file=args.state_file,
            resume=args.resume,
            retry_failed=args.retry_failed,
            batch_size=args.batch_size
        )
        sys.exit(exit_code)
    else:
        parser.print_help()
        sys.exit(1)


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
