"""
Conversion service module for MinerU PDF to Markdown Converter.
Provides reusable conversion logic with event-based progress reporting.
"""

import os
import time
import requests
import zipfile
from pathlib import Path
from typing import Optional, Dict, List, Callable
from enum import Enum

from config import MinerUConfig


class EventType(Enum):
    """Types of events emitted by the conversion service."""
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    PROGRESS = "progress"


class ConversionEvent:
    """Event object for structured progress/log reporting."""
    
    def __init__(self, event_type: EventType, message: str, data: Optional[Dict] = None):
        self.event_type = event_type
        self.message = message
        self.data = data or {}
        self.timestamp = time.time()
    
    def __repr__(self):
        return f"ConversionEvent(type={self.event_type.value}, message='{self.message}')"


class ConversionService:
    """
    Service class for MinerU PDF to Markdown conversion.
    Handles the upload/poll/download pipeline with event-based progress reporting.
    """
    
    def __init__(self, config: MinerUConfig, event_callback: Optional[Callable[[ConversionEvent], None]] = None):
        """
        Initialize the conversion service.
        
        Args:
            config: MinerUConfig instance with configuration.
            event_callback: Optional callback function for handling events.
        """
        self.config = config
        self.event_callback = event_callback
        self._running = False
    
    def start(self) -> None:
        """Hook called before starting conversions."""
        self._running = True
        self._emit_event(EventType.INFO, "Conversion service started")
    
    def stop(self) -> None:
        """Hook called after completing conversions."""
        self._running = False
        self._emit_event(EventType.INFO, "Conversion service stopped")
    
    def is_running(self) -> bool:
        """Check if the service is running."""
        return self._running
    
    def _emit_event(self, event_type: EventType, message: str, data: Optional[Dict] = None) -> None:
        """
        Emit a structured event.
        
        Args:
            event_type: Type of event.
            message: Event message.
            data: Optional additional data.
        """
        event = ConversionEvent(event_type, message, data)
        if self.event_callback:
            self.event_callback(event)
    
    def _validate_pdf_file(self, pdf_path: str) -> bool:
        """
        Validate PDF file.
        
        Args:
            pdf_path: Path to PDF file.
        
        Returns:
            True if file is valid, False otherwise.
        """
        if not os.path.exists(pdf_path):
            self._emit_event(EventType.ERROR, f"文件不存在: {pdf_path}")
            return False
        
        if not os.path.isfile(pdf_path):
            self._emit_event(EventType.ERROR, f"不是有效文件: {pdf_path}")
            return False
        
        file_size = os.path.getsize(pdf_path)
        if file_size == 0:
            self._emit_event(EventType.ERROR, f"文件为空: {pdf_path}")
            return False
        
        if file_size > self.config.max_file_size:
            size_mb = file_size / 1024 / 1024
            max_mb = self.config.max_file_size / 1024 / 1024
            self._emit_event(EventType.ERROR, f"文件过大 ({size_mb:.1f}MB, 最大 {max_mb:.1f}MB): {pdf_path}")
            return False
        
        return True
    
    def _detect_language(self, filename: str) -> str:
        """
        Detect language from filename.
        
        Args:
            filename: PDF filename.
        
        Returns:
            Language code for MinerU API.
        """
        filename_lower = filename.lower()
        
        if any(keyword in filename_lower for keyword in ['日语', '日文', 'japanese', 'japan', 'jp', '日本']):
            return "japan"
        
        if any(keyword in filename_lower for keyword in ['韩语', '韩文', 'korean', 'korea', 'kr', '한국']):
            return "korean"
        
        if any(keyword in filename_lower for keyword in ['繁体', '繁體', 'traditional', 'cht', '台湾', '臺灣', 'taiwan', '香港', 'hongkong', 'hk']):
            return "chinese_cht"
        
        return "ch"
    
    def _safe_request(self, func, *args, **kwargs) -> Optional[requests.Response]:
        """
        Execute request with retry logic.
        
        Args:
            func: Request function to call.
            *args: Positional arguments for request.
            **kwargs: Keyword arguments for request.
        
        Returns:
            Response object or None if all retries failed.
        """
        max_retries = kwargs.pop('max_retries', self.config.max_retries)
        retry_delay = kwargs.pop('retry_delay', self.config.retry_delay)
        
        for attempt in range(max_retries):
            try:
                response = func(*args, **kwargs)
                return response
            except requests.exceptions.Timeout:
                if attempt < max_retries - 1:
                    self._emit_event(
                        EventType.WARNING,
                        f"请求超时，{retry_delay}秒后重试 ({attempt + 1}/{max_retries})..."
                    )
                    time.sleep(retry_delay)
                else:
                    self._emit_event(EventType.ERROR, f"请求超时，已重试 {max_retries} 次")
                    return None
            except requests.exceptions.ConnectionError:
                if attempt < max_retries - 1:
                    self._emit_event(
                        EventType.WARNING,
                        f"网络连接失败，{retry_delay}秒后重试 ({attempt + 1}/{max_retries})..."
                    )
                    time.sleep(retry_delay)
                else:
                    self._emit_event(EventType.ERROR, f"网络连接失败，已重试 {max_retries} 次")
                    return None
            except Exception as e:
                self._emit_event(EventType.ERROR, f"请求异常: {e}")
                return None
        
        return None
    
    def upload_pdf(self, pdf_path: str) -> Optional[str]:
        """
        Upload PDF and create parsing task.
        
        Args:
            pdf_path: Path to PDF file.
        
        Returns:
            Batch ID if successful, None otherwise.
        """
        if not self._validate_pdf_file(pdf_path):
            return None
        
        file_name = os.path.basename(pdf_path)
        detected_language = self._detect_language(file_name)
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_token}"
        }
        
        request_data = {
            "enable_formula": self.config.enable_formula,
            "enable_table": self.config.enable_table,
            "language": detected_language,
            "files": [{
                "name": file_name,
                "is_ocr": self.config.is_ocr
            }]
        }
        
        self._emit_event(EventType.INFO, f"上传文件: {file_name}")
        self._emit_event(EventType.INFO, f"语言设置: {detected_language}")
        
        try:
            response = self._safe_request(
                requests.post,
                f"{self.config.base_url}/file-urls/batch",
                headers=headers,
                json=request_data,
                timeout=30
            )
            
            if not response or response.status_code != 200:
                self._emit_event(
                    EventType.ERROR,
                    f"申请上传链接失败: HTTP {response.status_code if response else 'None'}"
                )
                return None
            
            result = response.json()
            
            if result.get("code") != 0:
                self._emit_event(EventType.ERROR, f"API 返回错误: {result.get('msg', '未知错误')}")
                return None
            
            batch_id = result["data"]["batch_id"]
            upload_url = result["data"]["file_urls"][0]
            
            self._emit_event(EventType.INFO, "正在上传...")
            with open(pdf_path, 'rb') as f:
                upload_response = self._safe_request(
                    requests.put,
                    upload_url,
                    data=f,
                    timeout=300
                )
                
                if not upload_response or upload_response.status_code != 200:
                    self._emit_event(
                        EventType.ERROR,
                        f"文件上传失败: HTTP {upload_response.status_code if upload_response else 'None'}"
                    )
                    return None
            
            self._emit_event(EventType.SUCCESS, "上传成功")
            self._emit_event(EventType.INFO, f"任务ID: {batch_id}", {"batch_id": batch_id})
            return batch_id
        
        except Exception as e:
            self._emit_event(EventType.ERROR, f"上传过程出错: {e}")
            return None
    
    def wait_for_completion(self, batch_id: str) -> Optional[List[Dict]]:
        """
        Wait for parsing to complete.
        
        Args:
            batch_id: Batch ID from upload.
        
        Returns:
            Extract results if successful, None otherwise.
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_token}"
        }
        
        start_time = time.time()
        self._emit_event(EventType.INFO, "等待解析完成...")
        
        check_count = 0
        
        while self._running:
            elapsed = time.time() - start_time
            
            if elapsed > self.config.max_wait_time:
                self._emit_event(
                    EventType.ERROR,
                    f"解析超时 (超过 {self.config.max_wait_time} 秒)"
                )
                return None
            
            try:
                response = self._safe_request(
                    requests.get,
                    f"{self.config.base_url}/extract-results/batch/{batch_id}",
                    headers=headers,
                    timeout=30
                )
                
                if not response or response.status_code != 200:
                    self._emit_event(
                        EventType.ERROR,
                        f"查询状态失败: HTTP {response.status_code if response else 'None'}"
                    )
                    return None
                
                result = response.json()
                
                if result.get("code") != 0:
                    self._emit_event(EventType.ERROR, f"API 返回错误: {result.get('msg', '未知错误')}")
                    return None
                
                extract_results = result["data"].get("extract_result", [])
                
                if not extract_results:
                    check_count += 1
                    if check_count % 20 == 0:
                        self._emit_event(
                            EventType.PROGRESS,
                            f"仍在等待... (已等待 {int(elapsed)} 秒)",
                            {"elapsed": int(elapsed)}
                        )
                    time.sleep(self.config.check_interval)
                    continue
                
                all_done = True
                has_failed = False
                
                for res in extract_results:
                    state = res.get("state")
                    
                    if state == "done":
                        continue
                    elif state == "failed":
                        err_msg = res.get("err_msg", "未知错误")
                        self._emit_event(EventType.ERROR, f"解析失败: {err_msg}")
                        has_failed = True
                    elif state == "running" or state == "waiting":
                        all_done = False
                    else:
                        all_done = False
                
                if has_failed:
                    return None
                
                if all_done:
                    final_elapsed = time.time() - start_time
                    self._emit_event(
                        EventType.SUCCESS,
                        f"解析完成 (耗时 {int(final_elapsed)} 秒)",
                        {"elapsed": int(final_elapsed)}
                    )
                    return extract_results
                
                check_count += 1
                if check_count % 20 == 0:
                    self._emit_event(
                        EventType.PROGRESS,
                        f"解析中... (已等待 {int(elapsed)} 秒)",
                        {"elapsed": int(elapsed)}
                    )
                
                time.sleep(self.config.check_interval)
            
            except Exception as e:
                self._emit_event(EventType.ERROR, f"查询过程出错: {e}")
                return None
        
        return None
    
    def download_result(self, zip_url: str, original_file_name: str) -> bool:
        """
        Download and extract result.
        
        Args:
            zip_url: URL to download ZIP from.
            original_file_name: Original PDF filename.
        
        Returns:
            True if successful, False otherwise.
        """
        try:
            output_dir = self.config.get_output_dir()
            base_name = Path(original_file_name).stem
            extract_dir = os.path.join(output_dir, f'MU-{base_name}')
            
            try:
                os.makedirs(extract_dir, exist_ok=True)
            except Exception as e:
                self._emit_event(EventType.ERROR, f"创建输出目录失败: {e}")
                return False
            
            self._emit_event(EventType.INFO, "下载结果...")
            
            response = self._safe_request(
                requests.get,
                zip_url,
                stream=True,
                timeout=300
            )
            
            if not response or response.status_code != 200:
                self._emit_event(
                    EventType.ERROR,
                    f"下载失败: HTTP {response.status_code if response else 'None'}"
                )
                return False
            
            zip_path = os.path.join(extract_dir, "result.zip")
            
            try:
                with open(zip_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
            except Exception as e:
                self._emit_event(EventType.ERROR, f"保存文件失败: {e}")
                return False
            
            self._emit_event(EventType.INFO, "解压文件...")
            
            try:
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
            except zipfile.BadZipFile:
                self._emit_event(EventType.ERROR, "ZIP 文件损坏")
                return False
            except Exception as e:
                self._emit_event(EventType.ERROR, f"解压失败: {e}")
                return False
            
            try:
                os.remove(zip_path)
            except Exception:
                pass
            
            self._emit_event(EventType.SUCCESS, f"保存至: {extract_dir}", {"output_dir": extract_dir})
            return True
        
        except Exception as e:
            self._emit_event(EventType.ERROR, f"下载过程出错: {e}")
            return False
    
    def convert_pdf(self, pdf_path: str) -> bool:
        """
        Convert a single PDF file.
        
        Args:
            pdf_path: Path to PDF file.
        
        Returns:
            True if conversion successful, False otherwise.
        """
        original_filename = os.path.basename(pdf_path)
        
        self._emit_event(EventType.INFO, f"开始转换: {original_filename}")
        
        batch_id = self.upload_pdf(pdf_path)
        if not batch_id:
            self._emit_event(EventType.ERROR, f"转换失败: {original_filename}")
            return False
        
        results = self.wait_for_completion(batch_id)
        if not results:
            self._emit_event(EventType.ERROR, f"转换失败: {original_filename}")
            return False
        
        for result in results:
            if result.get("state") == "done":
                zip_url = result.get("full_zip_url")
                
                if not zip_url:
                    self._emit_event(EventType.ERROR, "未获取到下载链接")
                    return False
                
                if not self.download_result(zip_url, original_filename):
                    self._emit_event(EventType.ERROR, f"转换失败: {original_filename}")
                    return False
        
        self._emit_event(EventType.SUCCESS, f"转换成功: {original_filename}")
        return True
