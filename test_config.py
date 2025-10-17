#!/usr/bin/env python3
"""Unit tests for config module."""

import os
import tempfile
from pathlib import Path

import pytest

from config import (
    AppConfig,
    ConfigError,
    MinerUSettings,
    TranslationSettings,
    load_app_config,
)


class TestConfigLoading:
    def test_empty_env_file_returns_defaults(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text("")

            config = load_app_config(env_path)

            assert config.mineru.api_token is None
            assert config.mineru.pdf_dir == "."
            assert config.mineru.output_dir == "."
            assert config.translation.api_url is None
            assert config.translation.api_key is None
            assert config.translation.batch_size is None

    def test_missing_env_file_returns_defaults(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / "missing.env"
            config = load_app_config(env_path)

            assert config.mineru.api_token is None
            assert config.mineru.pdf_dir == "."
            assert config.mineru.output_dir == "."

    def test_mineru_settings_loaded_correctly(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                "MINERU_API_TOKEN=test-token-123\n"
                "PDF_DIR=/pdfs\n"
                "OUTPUT_DIR=/output\n"
            )

            config = load_app_config(env_path)

            assert config.mineru.api_token == "test-token-123"
            assert config.mineru.pdf_dir == "/pdfs"
            assert config.mineru.output_dir == "/output"

    def test_translation_settings_loaded_correctly(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                "TRANSLATION_API_URL=https://api.example.com\n"
                "TRANSLATION_API_KEY=trans-key-456\n"
                "TRANSLATION_BATCH_SIZE=50\n"
            )

            config = load_app_config(env_path)

            assert config.translation.api_url == "https://api.example.com"
            assert config.translation.api_key == "trans-key-456"
            assert config.translation.batch_size == 50

    def test_ignores_empty_values(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                "MINERU_API_TOKEN=\n"
                "PDF_DIR=  \n"
                "TRANSLATION_API_URL=\n"
            )

            config = load_app_config(env_path)

            assert config.mineru.api_token is None
            assert config.mineru.pdf_dir == "."
            assert config.translation.api_url is None

    def test_ignores_comments(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                "# This is a comment\n"
                "MINERU_API_TOKEN=token123\n"
                "# Another comment\n"
                "PDF_DIR=/data\n"
            )

            config = load_app_config(env_path)

            assert config.mineru.api_token == "token123"
            assert config.mineru.pdf_dir == "/data"

    def test_strips_quotes_from_values(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                'MINERU_API_TOKEN="token-in-quotes"\n'
                "TRANSLATION_API_KEY='single-quotes'\n"
            )

            config = load_app_config(env_path)

            assert config.mineru.api_token == "token-in-quotes"
            assert config.translation.api_key == "single-quotes"

    def test_env_vars_override_env_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text("MINERU_API_TOKEN=file-token\n")

            os.environ["MINERU_API_TOKEN"] = "env-token"
            try:
                config = load_app_config(env_path)
                assert config.mineru.api_token == "env-token"
            finally:
                del os.environ["MINERU_API_TOKEN"]

    def test_invalid_batch_size_raises_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text("TRANSLATION_BATCH_SIZE=not-a-number\n")

            with pytest.raises(ConfigError, match="必须是数字"):
                load_app_config(env_path)

    def test_negative_batch_size_raises_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text("TRANSLATION_BATCH_SIZE=-5\n")

            with pytest.raises(ConfigError, match="必须为正整数"):
                load_app_config(env_path)

    def test_zero_batch_size_raises_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text("TRANSLATION_BATCH_SIZE=0\n")

            with pytest.raises(ConfigError, match="必须为正整数"):
                load_app_config(env_path)

    def test_malformed_env_line_raises_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text("INVALID_LINE_NO_EQUALS\n")

            with pytest.raises(ConfigError, match="无效的 .env 配置"):
                load_app_config(env_path)

    def test_directory_path_resolves_to_env_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_file = Path(tmpdir) / ".env"
            env_file.write_text("MINERU_API_TOKEN=dir-test\n")

            config = load_app_config(tmpdir)

            assert config.mineru.api_token == "dir-test"

    def test_complex_real_world_env(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                "# MinerU API Token\n"
                "MINERU_API_TOKEN=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9\n"
                "# PDF directory\n"
                "PDF_DIR=/home/user/documents/pdfs\n"
                "\n"
                "# Output directory\n"
                "OUTPUT_DIR=/home/user/output\n"
                "\n"
                "# Translation settings\n"
                'TRANSLATION_API_URL="https://translate.example.com/v1"\n'
                "TRANSLATION_API_KEY=sk-1234567890abcdef\n"
                "TRANSLATION_BATCH_SIZE=25\n"
            )

            config = load_app_config(env_path)

            assert config.mineru.api_token == "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
            assert config.mineru.pdf_dir == "/home/user/documents/pdfs"
            assert config.mineru.output_dir == "/home/user/output"
            assert config.translation.api_url == "https://translate.example.com/v1"
            assert config.translation.api_key == "sk-1234567890abcdef"
            assert config.translation.batch_size == 25
