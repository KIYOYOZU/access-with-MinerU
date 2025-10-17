#!/usr/bin/env python3
"""Application configuration loading utilities."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

__all__ = [
    "ConfigError",
    "MinerUSettings",
    "TranslationSettings",
    "AppConfig",
    "load_app_config",
]


class ConfigError(Exception):
    """Raised when configuration values are invalid."""


@dataclass
class MinerUSettings:
    api_token: Optional[str] = None
    pdf_dir: str = "."
    output_dir: str = "."


@dataclass
class TranslationSettings:
    api_url: Optional[str] = None
    api_key: Optional[str] = None
    batch_size: Optional[int] = None


@dataclass
class AppConfig:
    mineru: MinerUSettings
    translation: TranslationSettings


_ENV_KEYS = {
    "MINERU_API_TOKEN",
    "PDF_DIR",
    "OUTPUT_DIR",
    "TRANSLATION_API_URL",
    "TRANSLATION_API_KEY",
    "TRANSLATION_BATCH_SIZE",
}


def _resolve_env_path(env_path: Optional[os.PathLike[str] | str]) -> Path:
    if env_path is None:
        return Path(__file__).resolve().parent / ".env"

    candidate = Path(env_path)
    if candidate.is_dir():
        return candidate / ".env"
    return candidate


def _read_env_file(env_file: Path) -> Dict[str, str]:
    data: Dict[str, str] = {}

    if not env_file.exists():
        return data

    try:
        with env_file.open("r", encoding="utf-8") as handle:
            for line_number, raw_line in enumerate(handle, start=1):
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue

                if "=" not in line:
                    # Ignore malformed lines but provide guidance.
                    raise ConfigError(
                        f"无效的 .env 配置（第 {line_number} 行）: '{raw_line.rstrip()}'"
                    )

                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                data[key] = value
    except OSError as exc:
        raise ConfigError(f"读取 .env 文件失败: {exc}") from exc

    return data


def load_app_config(env_path: Optional[os.PathLike[str] | str] = None) -> AppConfig:
    """Load application configuration from .env and environment variables."""

    env_file = _resolve_env_path(env_path)
    file_values = _read_env_file(env_file)

    values: Dict[str, str] = {}
    # Start with .env file values for backwards compatibility.
    values.update(file_values)

    # Allow explicit environment variables to override .env entries.
    for key in _ENV_KEYS:
        env_value = os.environ.get(key)
        if env_value is not None:
            values[key] = env_value

    mineru = MinerUSettings(
        api_token=_clean_str(values.get("MINERU_API_TOKEN")),
        pdf_dir=_clean_str(values.get("PDF_DIR"), default="."),
        output_dir=_clean_str(values.get("OUTPUT_DIR"), default="."),
    )

    translation = TranslationSettings(
        api_url=_clean_str(values.get("TRANSLATION_API_URL")),
        api_key=_clean_str(values.get("TRANSLATION_API_KEY")),
        batch_size=_parse_optional_int(values.get("TRANSLATION_BATCH_SIZE")),
    )

    return AppConfig(mineru=mineru, translation=translation)


def _clean_str(value: Optional[str], default: Optional[str] = None) -> Optional[str]:
    if value is None:
        return default
    stripped = value.strip()
    if not stripped:
        return default
    return stripped


def _parse_optional_int(raw_value: Optional[str]) -> Optional[int]:
    if raw_value is None or raw_value == "":
        return None

    cleaned = raw_value.strip()
    try:
        batch_size = int(cleaned)
    except ValueError as exc:
        raise ConfigError(
            "TRANSLATION_BATCH_SIZE 必须是数字 (int)"
        ) from exc

    if batch_size <= 0:
        raise ConfigError("TRANSLATION_BATCH_SIZE 必须为正整数")

    return batch_size
