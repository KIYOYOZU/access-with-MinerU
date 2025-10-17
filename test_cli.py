#!/usr/bin/env python3
"""Unit tests for CLI dispatch and command routing."""

import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from config import AppConfig, MinerUSettings, TranslationSettings
from convert import build_parser, main, run_convert_command
from translation import run_translate_command


class TestCLIParser:
    def test_parser_defaults_to_convert_command(self):
        parser = build_parser()
        args = parser.parse_args([])

        assert hasattr(args, "handler")
        assert args.handler == run_convert_command

    def test_explicit_convert_subcommand(self):
        parser = build_parser()
        args = parser.parse_args(["convert"])

        assert args.command == "convert"
        assert args.handler == run_convert_command

    def test_translate_subcommand(self):
        parser = build_parser()
        args = parser.parse_args(["translate"])

        assert args.command == "translate"
        assert args.handler == run_translate_command


class TestCLIDispatch:
    def test_main_dispatches_to_convert_by_default(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text("MINERU_API_TOKEN=test\n")

            with patch("convert.load_app_config") as mock_config:
                with patch("convert.run_convert_command") as mock_handler:
                    mock_config.return_value = AppConfig(
                        mineru=MinerUSettings(api_token="test"),
                        translation=TranslationSettings(),
                    )
                    mock_handler.return_value = 0

                    exit_code = main([])

                    mock_handler.assert_called_once()
                    assert exit_code == 0

    def test_main_dispatches_to_convert_explicitly(self):
        with patch("convert.load_app_config") as mock_config:
            with patch("convert.run_convert_command") as mock_handler:
                mock_config.return_value = AppConfig(
                    mineru=MinerUSettings(api_token="test"),
                    translation=TranslationSettings(),
                )
                mock_handler.return_value = 0

                exit_code = main(["convert"])

                mock_handler.assert_called_once()
                assert exit_code == 0

    def test_main_dispatches_to_translate(self):
        with patch("convert.load_app_config") as mock_config:
            with patch("convert.run_translate_command") as mock_handler:
                mock_config.return_value = AppConfig(
                    mineru=MinerUSettings(),
                    translation=TranslationSettings(
                        api_url="https://api.test.com",
                        api_key="test-key",
                    ),
                )
                mock_handler.return_value = 0

                exit_code = main(["translate"])

                mock_handler.assert_called_once()
                assert exit_code == 0


class TestConvertCommand:
    def test_convert_requires_api_token(self, capsys):
        config = AppConfig(
            mineru=MinerUSettings(api_token=None),
            translation=TranslationSettings(),
        )
        args = Mock()

        exit_code = run_convert_command(config, args)

        captured = capsys.readouterr()
        assert exit_code == 1
        assert "未设置 API Token" in captured.out

    def test_convert_requires_valid_pdf_dir(self, capsys):
        with tempfile.TemporaryDirectory() as tmpdir:
            nonexistent_dir = Path(tmpdir) / "nonexistent"

            config = AppConfig(
                mineru=MinerUSettings(
                    api_token="test-token",
                    pdf_dir=str(nonexistent_dir),
                ),
                translation=TranslationSettings(),
            )
            args = Mock()

            exit_code = run_convert_command(config, args)

            captured = capsys.readouterr()
            assert exit_code == 1
            assert "PDF 目录不存在" in captured.out

    def test_convert_requires_pdf_files(self, capsys):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = AppConfig(
                mineru=MinerUSettings(
                    api_token="test-token",
                    pdf_dir=tmpdir,
                ),
                translation=TranslationSettings(),
            )
            args = Mock()

            exit_code = run_convert_command(config, args)

            captured = capsys.readouterr()
            assert exit_code == 1
            assert "未找到 PDF 文件" in captured.out


class TestTranslateCommand:
    def test_translate_requires_api_url(self, capsys):
        config = AppConfig(
            mineru=MinerUSettings(),
            translation=TranslationSettings(
                api_url=None,
                api_key="test-key",
            ),
        )
        args = Mock()

        exit_code = run_translate_command(config, args)

        captured = capsys.readouterr()
        assert exit_code == 1
        assert "缺少翻译配置" in captured.out
        assert "TRANSLATION_API_URL" in captured.out

    def test_translate_requires_api_key(self, capsys):
        config = AppConfig(
            mineru=MinerUSettings(),
            translation=TranslationSettings(
                api_url="https://api.test.com",
                api_key=None,
            ),
        )
        args = Mock()

        exit_code = run_translate_command(config, args)

        captured = capsys.readouterr()
        assert exit_code == 1
        assert "缺少翻译配置" in captured.out
        assert "TRANSLATION_API_KEY" in captured.out

    def test_translate_stub_succeeds_with_valid_config(self, capsys):
        config = AppConfig(
            mineru=MinerUSettings(),
            translation=TranslationSettings(
                api_url="https://api.test.com",
                api_key="test-key",
                batch_size=10,
            ),
        )
        args = Mock()

        exit_code = run_translate_command(config, args)

        captured = capsys.readouterr()
        assert exit_code == 0
        assert "MinerU Translation Workflow" in captured.out
        assert "占位实现" in captured.out


class TestBackwardCompatibility:
    def test_default_behavior_preserved(self):
        parser = build_parser()

        args_old_style = parser.parse_args([])
        args_new_style = parser.parse_args(["convert"])

        assert args_old_style.handler == args_new_style.handler
        assert args_old_style.handler == run_convert_command

    def test_config_loads_old_mineru_settings(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text(
                "MINERU_API_TOKEN=eyJ...\n"
                "PDF_DIR=/pdfs\n"
                "OUTPUT_DIR=/output\n"
            )

            from config import load_app_config

            config = load_app_config(env_path)

            assert config.mineru.api_token == "eyJ..."
            assert config.mineru.pdf_dir == "/pdfs"
            assert config.mineru.output_dir == "/output"
