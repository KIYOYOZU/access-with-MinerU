#!/usr/bin/env python3
"""
Example usage of the refactored MinerU conversion service.
This demonstrates how to use the service programmatically for integration 
with web UIs or other applications.
"""

from config import MinerUConfig
from service import ConversionService, ConversionEvent, EventType


def custom_event_handler(event: ConversionEvent):
    """
    Custom event handler for conversion events.
    This can be replaced with any handler that logs to a database,
    sends websocket messages, etc.
    """
    timestamp = event.timestamp
    event_type = event.event_type.value
    message = event.message
    
    print(f"[{timestamp:.2f}] [{event_type.upper()}] {message}")
    
    if event.data:
        print(f"  Data: {event.data}")


def example_single_file_conversion():
    """Example: Convert a single PDF file."""
    print("\n" + "="*60)
    print("Example: Single File Conversion")
    print("="*60 + "\n")
    
    # Load configuration with runtime overrides
    config = MinerUConfig.from_env_file()
    config = config.with_overrides(
        pdf_dir="./test_pdfs",
        output_dir="./custom_output"
    )
    
    # Create service with custom event handler
    service = ConversionService(config, event_callback=custom_event_handler)
    
    # Start the service
    service.start()
    
    try:
        # Convert a single PDF
        pdf_path = "./test_pdfs/sample.pdf"
        success = service.convert_pdf(pdf_path)
        
        if success:
            print("\n✅ Conversion completed successfully!")
        else:
            print("\n❌ Conversion failed!")
    
    finally:
        # Always stop the service
        service.stop()


def example_batch_conversion_with_custom_config():
    """Example: Batch conversion with custom configuration."""
    print("\n" + "="*60)
    print("Example: Batch Conversion with Custom Config")
    print("="*60 + "\n")
    
    # Create configuration from scratch with custom values
    config = MinerUConfig(
        api_token="your-api-token-here",
        base_url="https://mineru.net/api/v4",
        pdf_dir="./pdfs",
        output_dir="./output",
        is_ocr=True,
        enable_formula=True,
        enable_table=True,
        check_interval=5,
        max_wait_time=7200,
        max_retries=5,
        retry_delay=10
    )
    
    # Save configuration to a custom .env file
    try:
        config.save_to_env_file("./custom.env")
        print("Configuration saved to custom.env\n")
    except Exception as e:
        print(f"Failed to save config: {e}\n")
    
    # Create service
    service = ConversionService(config, event_callback=custom_event_handler)
    
    # Start service
    service.start()
    
    try:
        # Convert multiple files
        pdf_files = ["file1.pdf", "file2.pdf", "file3.pdf"]
        results = []
        
        for pdf_file in pdf_files:
            print(f"\nProcessing: {pdf_file}")
            success = service.convert_pdf(pdf_file)
            results.append((pdf_file, success))
        
        # Print summary
        print("\n" + "="*60)
        print("Conversion Summary:")
        print("="*60)
        for pdf_file, success in results:
            status = "✅ SUCCESS" if success else "❌ FAILED"
            print(f"{status}: {pdf_file}")
    
    finally:
        service.stop()


def example_config_persistence():
    """Example: Configuration loading and persistence."""
    print("\n" + "="*60)
    print("Example: Configuration Persistence")
    print("="*60 + "\n")
    
    # Load from default .env
    print("1. Loading configuration from .env...")
    config = MinerUConfig.from_env_file()
    print(f"   API Token: {config.api_token[:20]}..." if config.api_token else "   No token found")
    print(f"   Base URL: {config.base_url}")
    print(f"   PDF Dir: {config.pdf_dir}")
    print(f"   Output Dir: {config.output_dir}")
    
    # Create override with custom base URL
    print("\n2. Creating override with custom base URL...")
    custom_config = config.with_overrides(
        base_url="https://custom-api.example.com/api/v4",
        check_interval=10
    )
    print(f"   New Base URL: {custom_config.base_url}")
    print(f"   New Check Interval: {custom_config.check_interval}")
    
    # Save to a backup file
    print("\n3. Saving configuration to backup file...")
    try:
        custom_config.save_to_env_file(".env.backup")
        print("   ✅ Configuration saved to .env.backup")
    except Exception as e:
        print(f"   ❌ Failed to save: {e}")


def example_event_filtering():
    """Example: Filter events by type."""
    print("\n" + "="*60)
    print("Example: Event Filtering")
    print("="*60 + "\n")
    
    # Only handle errors and success events
    def error_success_handler(event: ConversionEvent):
        if event.event_type in (EventType.ERROR, EventType.SUCCESS):
            prefix = "✅" if event.event_type == EventType.SUCCESS else "❌"
            print(f"{prefix} {event.message}")
    
    config = MinerUConfig.from_env_file()
    service = ConversionService(config, event_callback=error_success_handler)
    
    service.start()
    print("Service started - only errors and success messages will be shown\n")
    
    # Simulate conversion
    # In real usage: service.convert_pdf("sample.pdf")
    
    service.stop()


if __name__ == "__main__":
    print("""
╔════════════════════════════════════════════════════════════╗
║  MinerU Conversion Service - Usage Examples                ║
╚════════════════════════════════════════════════════════════╝

This script demonstrates various ways to use the refactored
MinerU conversion service programmatically.

Uncomment the examples below to run them:
""")
    
    # Uncomment to run examples:
    # example_single_file_conversion()
    # example_batch_conversion_with_custom_config()
    example_config_persistence()
    # example_event_filtering()
    
    print("\n✨ Examples completed!\n")
