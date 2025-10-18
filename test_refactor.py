#!/usr/bin/env python3
"""
Unit tests for the refactored MinerU conversion modules.
Tests configuration, service, and integration.
"""

import os
import tempfile
from typing import List

from config import MinerUConfig
from service import ConversionService, ConversionEvent, EventType


def test_config_loading():
    """Test configuration loading from .env file."""
    print("\n" + "="*60)
    print("Test: Config Loading from .env")
    print("="*60)
    
    try:
        config = MinerUConfig.from_env_file()
        assert config.api_token is not None, "API token should be loaded"
        assert config.base_url.startswith("http"), "Base URL should be valid"
        print("✅ Config loaded successfully")
        print(f"   API Token present: {bool(config.api_token)}")
        print(f"   Base URL: {config.base_url}")
        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


def test_config_validation():
    """Test configuration validation."""
    print("\n" + "="*60)
    print("Test: Config Validation")
    print("="*60)
    
    # Test missing API token
    try:
        config = MinerUConfig(
            api_token=None,
            base_url="https://example.com",
            pdf_dir=".",
            output_dir="."
        )
        print("❌ Should have raised ValueError for missing token")
        return False
    except ValueError as e:
        print(f"✅ Correctly rejected missing token: {e}")
    
    # Test invalid URL
    try:
        config = MinerUConfig(
            api_token="test",
            base_url="invalid-url",
            pdf_dir=".",
            output_dir="."
        )
        print("❌ Should have raised ValueError for invalid URL")
        return False
    except ValueError as e:
        print(f"✅ Correctly rejected invalid URL: {e}")
    
    # Test negative values
    try:
        config = MinerUConfig(
            api_token="test",
            base_url="https://example.com",
            pdf_dir=".",
            output_dir=".",
            check_interval=-1
        )
        print("❌ Should have raised ValueError for negative interval")
        return False
    except ValueError as e:
        print(f"✅ Correctly rejected negative interval: {e}")
    
    print("✅ All validation tests passed")
    return True


def test_config_overrides():
    """Test configuration overrides."""
    print("\n" + "="*60)
    print("Test: Config Overrides")
    print("="*60)
    
    try:
        original = MinerUConfig(
            api_token="test",
            base_url="https://original.com",
            pdf_dir=".",
            output_dir=".",
            check_interval=3
        )
        
        overridden = original.with_overrides(
            base_url="https://new.com",
            check_interval=10
        )
        
        # Verify original unchanged
        assert original.base_url == "https://original.com", "Original should be unchanged"
        assert original.check_interval == 3, "Original interval should be unchanged"
        
        # Verify override applied
        assert overridden.base_url == "https://new.com", "Override should be applied"
        assert overridden.check_interval == 10, "Override interval should be applied"
        
        # Verify other fields copied
        assert overridden.api_token == original.api_token, "Other fields should be copied"
        
        print("✅ Overrides work correctly")
        print(f"   Original URL: {original.base_url}")
        print(f"   Overridden URL: {overridden.base_url}")
        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


def test_config_persistence():
    """Test configuration persistence to file."""
    print("\n" + "="*60)
    print("Test: Config Persistence")
    print("="*60)
    
    try:
        # Create temp file
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.env') as f:
            temp_path = f.name
        
        try:
            # Save config
            config = MinerUConfig(
                api_token="test-token-123",
                base_url="https://test.com/api",
                pdf_dir="./test_pdfs",
                output_dir="./test_output",
                check_interval=5
            )
            config.save_to_env_file(temp_path)
            
            # Load config back
            loaded = MinerUConfig.from_env_file(temp_path)
            
            # Verify
            assert loaded.api_token == config.api_token, "Token should match"
            assert loaded.base_url == config.base_url, "URL should match"
            assert loaded.check_interval == config.check_interval, "Interval should match"
            
            print("✅ Config persistence works")
            print(f"   Saved and loaded from: {temp_path}")
            return True
        finally:
            os.remove(temp_path)
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


def test_service_initialization():
    """Test service initialization."""
    print("\n" + "="*60)
    print("Test: Service Initialization")
    print("="*60)
    
    try:
        config = MinerUConfig(
            api_token="test",
            base_url="https://example.com",
            pdf_dir=".",
            output_dir="."
        )
        
        events: List[ConversionEvent] = []
        
        def capture_events(event):
            events.append(event)
        
        service = ConversionService(config, event_callback=capture_events)
        
        assert not service.is_running(), "Service should not be running initially"
        
        service.start()
        assert service.is_running(), "Service should be running after start"
        assert len(events) == 1, "Should have received start event"
        assert events[0].event_type == EventType.INFO, "Start event should be INFO"
        
        service.stop()
        assert not service.is_running(), "Service should not be running after stop"
        assert len(events) == 2, "Should have received stop event"
        
        print("✅ Service initialization works")
        print(f"   Events captured: {len(events)}")
        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


def test_event_emission():
    """Test event emission."""
    print("\n" + "="*60)
    print("Test: Event Emission")
    print("="*60)
    
    try:
        config = MinerUConfig(
            api_token="test",
            base_url="https://example.com",
            pdf_dir=".",
            output_dir="."
        )
        
        events: List[ConversionEvent] = []
        
        def capture_events(event):
            events.append(event)
        
        service = ConversionService(config, event_callback=capture_events)
        
        # Emit various event types
        service._emit_event(EventType.INFO, "Test info")
        service._emit_event(EventType.SUCCESS, "Test success")
        service._emit_event(EventType.WARNING, "Test warning")
        service._emit_event(EventType.ERROR, "Test error")
        service._emit_event(EventType.PROGRESS, "Test progress", {"percent": 50})
        
        assert len(events) == 5, "Should have 5 events"
        
        # Verify event types
        assert events[0].event_type == EventType.INFO
        assert events[1].event_type == EventType.SUCCESS
        assert events[2].event_type == EventType.WARNING
        assert events[3].event_type == EventType.ERROR
        assert events[4].event_type == EventType.PROGRESS
        
        # Verify data
        assert events[4].data.get("percent") == 50, "Progress data should be preserved"
        
        print("✅ Event emission works")
        print(f"   All event types handled: {len(events)}")
        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


def test_language_detection():
    """Test language detection from filename."""
    print("\n" + "="*60)
    print("Test: Language Detection")
    print("="*60)
    
    try:
        config = MinerUConfig(
            api_token="test",
            base_url="https://example.com",
            pdf_dir=".",
            output_dir="."
        )
        
        service = ConversionService(config)
        
        # Test various filenames
        tests = [
            ("document_日语.pdf", "japan"),
            ("korean_file.pdf", "korean"),
            ("繁体文档.pdf", "chinese_cht"),
            ("regular_document.pdf", "ch"),
            ("日本語.pdf", "japan"),
            ("한국어.pdf", "korean"),
            ("Taiwan_doc.pdf", "chinese_cht"),
        ]
        
        all_passed = True
        for filename, expected_lang in tests:
            detected = service._detect_language(filename)
            if detected == expected_lang:
                print(f"✅ {filename} -> {detected}")
            else:
                print(f"❌ {filename} -> {detected} (expected {expected_lang})")
                all_passed = False
        
        if all_passed:
            print("✅ All language detection tests passed")
            return True
        else:
            print("❌ Some language detection tests failed")
            return False
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


def run_all_tests():
    """Run all tests."""
    print("\n" + "╔" + "="*58 + "╗")
    print("║" + " "*15 + "MinerU Refactor Test Suite" + " "*16 + "║")
    print("╚" + "="*58 + "╝")
    
    tests = [
        ("Config Loading", test_config_loading),
        ("Config Validation", test_config_validation),
        ("Config Overrides", test_config_overrides),
        ("Config Persistence", test_config_persistence),
        ("Service Initialization", test_service_initialization),
        ("Event Emission", test_event_emission),
        ("Language Detection", test_language_detection),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ {name} crashed: {e}")
            results.append((name, False))
    
    # Print summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
    
    print("\n" + "="*60)
    print(f"Results: {passed}/{total} tests passed")
    print("="*60 + "\n")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
