#!/usr/bin/env python3
"""
Unit tests for translation service
"""

import os
import tempfile
import unittest
from unittest.mock import Mock, patch, MagicMock
from typing import List

from translation_service import (
    TranslationService,
    TranslationConfig,
    TranslationEvent,
    EventType,
    DocumentSection
)
from translation_provider import TranslationProvider, OpenAICompatibleProvider


class MockProvider(TranslationProvider):
    """Mock provider for testing"""
    
    def __init__(self):
        self.complete_calls = []
        self.stream_calls = []
    
    def complete(self, messages, stream=False):
        self.complete_calls.append(messages)
        # Return a simple bilingual translation
        return """# Test Heading

This is test content.

# 测试标题

这是测试内容。"""
    
    def stream_complete(self, messages):
        self.stream_calls.append(messages)
        yield "# Test"
        yield " Heading\n\n"
        yield "Content"


class TestTranslationConfig(unittest.TestCase):
    """Test TranslationConfig"""
    
    def test_default_config(self):
        config = TranslationConfig()
        self.assertEqual(config.source_language, "en")
        self.assertEqual(config.target_language, "zh")
        self.assertEqual(config.max_sections, 6)
        self.assertEqual(config.provider_type, "openai")
        self.assertEqual(config.temperature, 0.3)
    
    def test_custom_config(self):
        config = TranslationConfig(
            api_key="test_key",
            model="gpt-4-turbo",
            temperature=0.5,
            max_sections=10
        )
        self.assertEqual(config.api_key, "test_key")
        self.assertEqual(config.model, "gpt-4-turbo")
        self.assertEqual(config.temperature, 0.5)
        self.assertEqual(config.max_sections, 10)


class TestDocumentSection(unittest.TestCase):
    """Test DocumentSection"""
    
    def test_section_creation(self):
        section = DocumentSection(
            index=1,
            title="Introduction",
            start_line=0,
            end_line=10,
            content="Test content",
            para_count=5,
            fig_count=2,
            table_count=1
        )
        self.assertEqual(section.index, 1)
        self.assertEqual(section.title, "Introduction")
        self.assertEqual(section.para_count, 5)


class TestTranslationService(unittest.TestCase):
    """Test TranslationService"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = TranslationConfig(
            api_key="test_key",
            model="gpt-4"
        )
        self.events = []
        
        def event_callback(event):
            self.events.append(event)
        
        self.event_callback = event_callback
    
    def test_service_initialization(self):
        """Test service initialization"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config, self.event_callback)
            self.assertIsNotNone(service.provider)
            self.assertEqual(service.config, self.config)
    
    def test_event_emission(self):
        """Test event emission"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config, self.event_callback)
            
            event = TranslationEvent(
                event_type=EventType.STARTED,
                message="Test message"
            )
            service._emit_event(event)
            
            self.assertEqual(len(self.events), 1)
            self.assertEqual(self.events[0].message, "Test message")
    
    def test_cancellation(self):
        """Test cancellation"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config, self.event_callback)
            
            self.assertFalse(service._cancelled)
            service.cancel()
            self.assertTrue(service._cancelled)
            
            # Check cancel event was emitted
            cancel_events = [e for e in self.events if e.event_type == EventType.CANCELLED]
            self.assertEqual(len(cancel_events), 1)
    
    def test_check_cancelled(self):
        """Test check cancelled raises exception"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config, self.event_callback)
            
            service.cancel()
            
            with self.assertRaises(Exception) as context:
                service._check_cancelled()
            
            self.assertIn("cancelled", str(context.exception).lower())
    
    def test_read_markdown_file(self):
        """Test reading Markdown files"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config)
            
            # Create temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
                f.write("# Test\n\nContent")
                temp_path = f.name
            
            try:
                content = service._read_markdown_file(temp_path)
                self.assertEqual(content, "# Test\n\nContent")
            finally:
                os.unlink(temp_path)
    
    def test_read_nonexistent_file(self):
        """Test reading non-existent file raises error"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config)
            
            with self.assertRaises(FileNotFoundError):
                service._read_markdown_file("/nonexistent/file.md")
    
    def test_count_paragraphs(self):
        """Test paragraph counting"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config)
            
            content = """# Heading

Paragraph 1.

Paragraph 2.

Paragraph 3."""
            
            count = service._count_paragraphs(content)
            self.assertEqual(count, 3)
    
    def test_count_figures(self):
        """Test figure counting"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config)
            
            content = """
![Figure 1](image1.png)

Some text.

![Figure 2](image2.png)
"""
            
            count = service._count_figures(content)
            self.assertEqual(count, 2)
    
    def test_count_tables(self):
        """Test table counting"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config)
            
            content = """
| Header 1 | Header 2 |
|----------|----------|
| Cell 1   | Cell 2   |

Some text.

| Another | Table |
|---------|-------|
| Data    | More  |
"""
            
            count = service._count_tables(content)
            self.assertEqual(count, 2)
    
    def test_analyze_document_structure(self):
        """Test document structure analysis"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config, self.event_callback)
            
            content = """# Introduction

Some intro text.

## Background

Background information.

# Methods

Methods description."""
            
            sections = service._analyze_document_structure(content, "test.md")
            
            self.assertGreater(len(sections), 0)
            self.assertLessEqual(len(sections), self.config.max_sections)
            
            # Check events were emitted
            phase_start_events = [e for e in self.events if e.event_type == EventType.PHASE_START]
            self.assertEqual(len(phase_start_events), 1)
    
    def test_merge_sections(self):
        """Test section merging"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config)
            
            sections = [
                DocumentSection(i, f"Section {i}", i*10, i*10+9, f"Content {i}", para_count=5)
                for i in range(1, 11)  # 10 sections
            ]
            
            merged = service._merge_sections(sections, max_count=6)
            self.assertEqual(len(merged), 6)
    
    def test_estimate_time(self):
        """Test time estimation"""
        with patch('translation_service.create_provider') as mock_create:
            mock_create.return_value = MockProvider()
            service = TranslationService(self.config)
            
            # 10 paragraphs per minute
            time_50 = service._estimate_time(50)
            self.assertEqual(time_50, 5)
            
            time_5 = service._estimate_time(5)
            self.assertEqual(time_5, 1)  # Minimum 1 minute
    
    def test_translate_file_integration(self):
        """Test full file translation"""
        with patch('translation_service.create_provider') as mock_create:
            mock_provider = MockProvider()
            mock_create.return_value = mock_provider
            service = TranslationService(self.config, self.event_callback)
            
            # Create temporary input file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
                f.write("# Test Document\n\nTest content for translation.")
                temp_input = f.name
            
            # Create temporary output directory
            temp_output_dir = tempfile.mkdtemp()
            
            try:
                output_path = service.translate_file(temp_input, temp_output_dir)
                
                # Check output file was created
                self.assertTrue(os.path.exists(output_path))
                self.assertTrue(output_path.startswith(temp_output_dir))
                self.assertIn("中英文对照", output_path)
                
                # Check events were emitted
                started_events = [e for e in self.events if e.event_type == EventType.STARTED]
                completed_events = [e for e in self.events if e.event_type == EventType.COMPLETED]
                self.assertEqual(len(started_events), 1)
                self.assertEqual(len(completed_events), 1)
                
                # Check provider was called
                self.assertGreater(len(mock_provider.complete_calls), 0)
                
            finally:
                # Cleanup
                if os.path.exists(temp_input):
                    os.unlink(temp_input)
                if os.path.exists(output_path):
                    os.unlink(output_path)
                if os.path.exists(temp_output_dir):
                    os.rmdir(temp_output_dir)


class TestOpenAICompatibleProvider(unittest.TestCase):
    """Test OpenAICompatibleProvider"""
    
    def test_provider_initialization(self):
        """Test provider initialization"""
        provider = OpenAICompatibleProvider(
            api_key="test_key",
            base_url="https://api.openai.com/v1",
            model="gpt-4",
            temperature=0.3
        )
        
        self.assertEqual(provider.api_key, "test_key")
        self.assertEqual(provider.base_url, "https://api.openai.com/v1")
        self.assertEqual(provider.model, "gpt-4")
        self.assertEqual(provider.temperature, 0.3)
    
    def test_get_headers(self):
        """Test header generation"""
        provider = OpenAICompatibleProvider(api_key="test_key")
        headers = provider._get_headers()
        
        self.assertEqual(headers["Content-Type"], "application/json")
        self.assertEqual(headers["Authorization"], "Bearer test_key")
    
    @patch('translation_provider.requests.post')
    def test_complete_success(self, mock_post):
        """Test successful completion"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": "Translated content"
                }
            }]
        }
        mock_post.return_value = mock_response
        
        provider = OpenAICompatibleProvider(api_key="test_key")
        messages = [{"role": "user", "content": "Test"}]
        
        result = provider.complete(messages)
        self.assertEqual(result, "Translated content")
        
        # Verify request was made correctly
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args[1]
        self.assertEqual(call_kwargs['json']['model'], "gpt-4")
        self.assertEqual(call_kwargs['json']['messages'], messages)
    
    @patch('translation_provider.requests.post')
    def test_complete_error(self, mock_post):
        """Test completion error handling"""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        mock_post.return_value = mock_response
        
        provider = OpenAICompatibleProvider(api_key="invalid_key")
        messages = [{"role": "user", "content": "Test"}]
        
        with self.assertRaises(Exception) as context:
            provider.complete(messages)
        
        self.assertIn("401", str(context.exception))


if __name__ == '__main__':
    unittest.main()
