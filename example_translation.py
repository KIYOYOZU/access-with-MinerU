#!/usr/bin/env python3
"""
Example usage of the translation service
Demonstrates basic and advanced usage patterns
"""

import os
from translation_service import (
    TranslationService,
    TranslationConfig,
    TranslationEvent,
    EventType,
    load_translation_config_from_env
)


def example_basic_usage():
    """Basic usage example"""
    print("=== Basic Usage Example ===\n")
    
    # Create configuration
    config = TranslationConfig(
        api_key="your_api_key_here",
        base_url="https://api.openai.com/v1",
        model="gpt-4",
        temperature=0.3
    )
    
    # Create service
    service = TranslationService(config)
    
    # Translate a file
    try:
        output_path = service.translate_file("example.md")
        print(f"Translation saved to: {output_path}")
    except Exception as e:
        print(f"Error: {e}")


def example_with_event_handling():
    """Example with event handling"""
    print("\n=== Event Handling Example ===\n")
    
    # Define custom event handler
    def on_event(event: TranslationEvent):
        if event.event_type == EventType.STARTED:
            print(f"🚀 Started: {event.message}")
        
        elif event.event_type == EventType.PHASE_START:
            print(f"📋 Phase Start: {event.message}")
        
        elif event.event_type == EventType.SECTION_START:
            section_data = event.data or {}
            print(f"  🔄 Section {section_data.get('section_index')}: {section_data.get('section_title')}")
        
        elif event.event_type == EventType.SECTION_COMPLETE:
            print(f"  ✓ {event.message}")
        
        elif event.event_type == EventType.COMPLETED:
            data = event.data or {}
            print(f"🎉 Completed! Sections: {data.get('sections')}, Paragraphs: {data.get('paragraphs')}")
        
        elif event.event_type == EventType.ERROR:
            print(f"❌ Error: {event.message}")
    
    # Load config from .env
    config = load_translation_config_from_env('.env')
    
    # Create service with event callback
    service = TranslationService(config, event_callback=on_event)
    
    # Translate file
    try:
        output_path = service.translate_file("example.md")
        print(f"\nOutput: {output_path}")
    except Exception as e:
        print(f"Error: {e}")


def example_batch_translation():
    """Example of batch translation"""
    print("\n=== Batch Translation Example ===\n")
    
    config = load_translation_config_from_env('.env')
    
    def on_event(event: TranslationEvent):
        print(f"[{event.event_type.value}] {event.message}")
    
    service = TranslationService(config, event_callback=on_event)
    
    # Translate multiple files
    files = ["file1.md", "file2.md", "file3.md"]
    
    try:
        results = service.translate_files(files, output_dir="output")
        
        print("\nResults:")
        for input_path, output_path in results.items():
            if output_path:
                print(f"  ✓ {input_path} → {output_path}")
            else:
                print(f"  ✗ {input_path} - failed")
    
    except Exception as e:
        print(f"Error: {e}")


def example_custom_provider():
    """Example with custom provider configuration"""
    print("\n=== Custom Provider Example ===\n")
    
    # Configure for Azure OpenAI
    config = TranslationConfig(
        provider_type="openai",
        api_key="your_azure_key",
        base_url="https://your-resource.openai.azure.com/openai/deployments/your-deployment",
        model="gpt-4",
        temperature=0.3,
        timeout=600  # Longer timeout for Azure
    )
    
    service = TranslationService(config)
    
    print(f"Provider: {config.provider_type}")
    print(f"Base URL: {config.base_url}")
    print(f"Model: {config.model}")


def example_cancellation():
    """Example with cancellation support"""
    print("\n=== Cancellation Example ===\n")
    
    import threading
    import time
    
    config = load_translation_config_from_env('.env')
    service = TranslationService(config)
    
    # Function to cancel after delay
    def cancel_after_delay(service, delay):
        time.sleep(delay)
        print("\n⚠️  Cancelling translation...")
        service.cancel()
    
    # Start cancellation timer
    cancel_thread = threading.Thread(target=cancel_after_delay, args=(service, 5))
    cancel_thread.daemon = True
    cancel_thread.start()
    
    # Try to translate
    try:
        output_path = service.translate_file("large_file.md")
        print(f"Completed: {output_path}")
    except Exception as e:
        print(f"Translation interrupted: {e}")


def example_error_handling():
    """Example with comprehensive error handling"""
    print("\n=== Error Handling Example ===\n")
    
    config = TranslationConfig(
        api_key="invalid_key",
        model="gpt-4"
    )
    
    def on_event(event: TranslationEvent):
        if event.event_type == EventType.ERROR:
            print(f"Error occurred: {event.message}")
            if event.data:
                print(f"Error data: {event.data}")
        elif event.event_type == EventType.WARNING:
            print(f"Warning: {event.message}")
    
    service = TranslationService(config, event_callback=on_event)
    
    try:
        # Try to translate with invalid key
        service.translate_file("example.md")
    except FileNotFoundError as e:
        print(f"File not found: {e}")
    except ValueError as e:
        print(f"Validation error: {e}")
    except Exception as e:
        print(f"Translation failed: {e}")


if __name__ == "__main__":
    print("Translation Service Examples\n")
    print("=" * 60)
    
    # Uncomment the example you want to run:
    
    # example_basic_usage()
    # example_with_event_handling()
    # example_batch_translation()
    # example_custom_provider()
    # example_cancellation()
    # example_error_handling()
    
    print("\n" + "=" * 60)
    print("\nNote: These are examples. Configure your .env file and")
    print("provide valid API keys to run actual translations.")
