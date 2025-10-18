"""
Configuration module for MinerU PDF to Markdown Converter.
Handles loading, validation, and persistence of configuration.
"""

import os
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict
from pathlib import Path


@dataclass
class MinerUConfig:
    """Configuration for MinerU conversion service."""
    
    # API Configuration
    api_token: Optional[str] = None
    base_url: str = "https://mineru.net/api/v4"
    
    # Directory Configuration
    pdf_dir: str = "."
    output_dir: str = "."
    
    # Conversion Settings
    is_ocr: bool = True
    enable_formula: bool = True
    enable_table: bool = True
    
    # Timing Configuration
    check_interval: int = 3
    max_wait_time: int = 3600
    max_retries: int = 3
    retry_delay: int = 5
    
    # Max file size in bytes (200MB default)
    max_file_size: int = 200 * 1024 * 1024
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        self.validate()
    
    def validate(self) -> None:
        """
        Validate configuration values.
        
        Raises:
            ValueError: If any configuration value is invalid.
        """
        if not self.api_token:
            raise ValueError("API token is required")
        
        if not self.base_url:
            raise ValueError("Base URL is required")
        
        if not self.base_url.startswith(("http://", "https://")):
            raise ValueError("Base URL must start with http:// or https://")
        
        if self.check_interval <= 0:
            raise ValueError("Check interval must be positive")
        
        if self.max_wait_time <= 0:
            raise ValueError("Max wait time must be positive")
        
        if self.max_retries < 0:
            raise ValueError("Max retries must be non-negative")
        
        if self.retry_delay < 0:
            raise ValueError("Retry delay must be non-negative")
        
        if self.max_file_size <= 0:
            raise ValueError("Max file size must be positive")
    
    def get_output_dir(self) -> str:
        """Get the full output directory path (output_dir/output)."""
        return os.path.join(self.output_dir, 'output')
    
    @classmethod
    def from_env_file(cls, env_path: Optional[str] = None) -> 'MinerUConfig':
        """
        Load configuration from .env file with defaults.
        
        Args:
            env_path: Path to .env file. If None, looks in the script directory.
        
        Returns:
            MinerUConfig instance with values from .env or defaults.
        """
        if env_path is None:
            env_path = os.path.join(os.path.dirname(__file__), '.env')
        
        config_dict = {
            'api_token': None,
            'base_url': "https://mineru.net/api/v4",
            'pdf_dir': '.',
            'output_dir': '.',
            'is_ocr': True,
            'enable_formula': True,
            'enable_table': True,
            'check_interval': 3,
            'max_wait_time': 3600,
            'max_retries': 3,
            'retry_delay': 5,
            'max_file_size': 200 * 1024 * 1024,
        }
        
        if not os.path.exists(env_path):
            # If no .env file exists and no token, we'll let validation catch it
            return cls(**config_dict)
        
        try:
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    if '=' not in line:
                        continue
                    
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    if not value:
                        continue
                    
                    # Map environment variable names to config attributes
                    if key == 'MINERU_API_TOKEN':
                        config_dict['api_token'] = value
                    elif key == 'MINERU_API_BASE_URL':
                        config_dict['base_url'] = value
                    elif key == 'PDF_DIR':
                        config_dict['pdf_dir'] = value
                    elif key == 'OUTPUT_DIR':
                        config_dict['output_dir'] = value
                    elif key == 'IS_OCR':
                        config_dict['is_ocr'] = value.lower() in ('true', '1', 'yes')
                    elif key == 'ENABLE_FORMULA':
                        config_dict['enable_formula'] = value.lower() in ('true', '1', 'yes')
                    elif key == 'ENABLE_TABLE':
                        config_dict['enable_table'] = value.lower() in ('true', '1', 'yes')
                    elif key == 'CHECK_INTERVAL':
                        config_dict['check_interval'] = int(value)
                    elif key == 'MAX_WAIT_TIME':
                        config_dict['max_wait_time'] = int(value)
                    elif key == 'MAX_RETRIES':
                        config_dict['max_retries'] = int(value)
                    elif key == 'RETRY_DELAY':
                        config_dict['retry_delay'] = int(value)
                    elif key == 'MAX_FILE_SIZE':
                        config_dict['max_file_size'] = int(value)
        
        except Exception as e:
            raise ValueError(f"Failed to read .env file: {e}")
        
        return cls(**config_dict)
    
    def save_to_env_file(self, env_path: Optional[str] = None) -> None:
        """
        Save configuration to .env file.
        
        Args:
            env_path: Path to .env file. If None, saves to script directory.
        """
        if env_path is None:
            env_path = os.path.join(os.path.dirname(__file__), '.env')
        
        lines = []
        lines.append("# MinerU API Token - 在这里填入你的 API Token")
        lines.append(f"MINERU_API_TOKEN={self.api_token or ''}")
        lines.append("")
        lines.append("# MinerU API Base URL - 自定义 API 端点 (可选)")
        lines.append(f"MINERU_API_BASE_URL={self.base_url}")
        lines.append("")
        lines.append("# PDF 所在目录 - 待翻译的 PDF 文件夹路径")
        lines.append(f"PDF_DIR={self.pdf_dir}")
        lines.append("")
        lines.append("# 输出目录 - 转换结果保存路径")
        lines.append(f"OUTPUT_DIR={self.output_dir}")
        lines.append("")
        lines.append("# 转换设置")
        lines.append(f"IS_OCR={self.is_ocr}")
        lines.append(f"ENABLE_FORMULA={self.enable_formula}")
        lines.append(f"ENABLE_TABLE={self.enable_table}")
        lines.append("")
        lines.append("# 性能配置")
        lines.append(f"CHECK_INTERVAL={self.check_interval}")
        lines.append(f"MAX_WAIT_TIME={self.max_wait_time}")
        lines.append(f"MAX_RETRIES={self.max_retries}")
        lines.append(f"RETRY_DELAY={self.retry_delay}")
        lines.append(f"MAX_FILE_SIZE={self.max_file_size}")
        lines.append("")
        
        try:
            with open(env_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
        except Exception as e:
            raise IOError(f"Failed to write .env file: {e}")
    
    def with_overrides(self, **kwargs) -> 'MinerUConfig':
        """
        Create a new config instance with runtime overrides.
        
        Args:
            **kwargs: Configuration values to override.
        
        Returns:
            New MinerUConfig instance with overridden values.
        """
        config_dict = asdict(self)
        config_dict.update(kwargs)
        return MinerUConfig(**config_dict)
