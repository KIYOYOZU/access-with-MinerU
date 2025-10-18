#!/usr/bin/env python3
"""
Markdown Translation CLI
Translate Markdown files using the three-phase translation workflow
"""

import os
import sys
import glob
from pathlib import Path
from typing import List

from translation_service import (
    TranslationService,
    TranslationConfig,
    TranslationEvent,
    EventType,
    load_translation_config_from_env
)


def print_event(event: TranslationEvent):
    """Print translation event to console"""
    if event.event_type == EventType.STARTED:
        print(f"\n{'='*60}")
        print(f"🚀 {event.message}")
        print(f"{'='*60}")
    
    elif event.event_type == EventType.PHASE_START:
        print(f"\n{'─'*60}")
        print(f"📋 {event.message}")
        print(f"{'─'*60}")
    
    elif event.event_type == EventType.PHASE_COMPLETE:
        print(f"\n✅ {event.message}")
    
    elif event.event_type == EventType.SECTION_START:
        print(f"\n🔄 {event.message}")
    
    elif event.event_type == EventType.SECTION_COMPLETE:
        print(f"   {event.message}")
    
    elif event.event_type == EventType.PROGRESS:
        print(f"   {event.message}")
    
    elif event.event_type == EventType.WARNING:
        print(f"\n⚠️  {event.message}")
    
    elif event.event_type == EventType.ERROR:
        print(f"\n❌ {event.message}")
    
    elif event.event_type == EventType.COMPLETED:
        print(f"\n{'='*60}")
        print(f"🎉 {event.message}")
        print(f"{'='*60}")
    
    elif event.event_type == EventType.CANCELLED:
        print(f"\n⚠️  {event.message}")


def find_markdown_files(directory: str) -> List[str]:
    """Find all Markdown files in directory"""
    md_files = []
    
    for pattern in ['*.md', '*.markdown']:
        pattern_path = os.path.join(directory, pattern)
        md_files.extend(glob.glob(pattern_path))
    
    # Filter out bilingual output files
    md_files = [f for f in md_files if not os.path.basename(f).startswith('中英文对照-')]
    
    # Filter out documentation files
    excluded = ['README.md', 'translation_prompt.md', 'mineru_api_docs.md']
    md_files = [f for f in md_files if os.path.basename(f) not in excluded]
    
    return sorted(md_files)


def main():
    """Main function"""
    print("\n" + "="*60)
    print("Markdown Translation Service")
    print("="*60)
    
    # Load configuration
    config = load_translation_config_from_env('.env')
    
    # Validate configuration
    if not config.api_key or config.api_key == 'your_api_key_here':
        print("\n❌ Error: Translation API key not configured")
        print("Please set TRANSLATION_API_KEY in .env file")
        sys.exit(1)
    
    print(f"\n⚙️  Configuration:")
    print(f"   Provider: {config.provider_type}")
    print(f"   Model: {config.model}")
    print(f"   Base URL: {config.base_url}")
    print(f"   Temperature: {config.temperature}")
    print(f"   Source Language: {config.source_language}")
    print(f"   Target Language: {config.target_language}")
    print(f"   Max Sections: {config.max_sections}")
    
    # Determine input files
    if len(sys.argv) > 1:
        # Files specified as arguments
        input_files = []
        for arg in sys.argv[1:]:
            if os.path.isfile(arg):
                input_files.append(arg)
            elif os.path.isdir(arg):
                input_files.extend(find_markdown_files(arg))
            else:
                print(f"\n⚠️  Warning: Path not found: {arg}")
        
        if not input_files:
            print("\n❌ Error: No valid Markdown files found")
            sys.exit(1)
    else:
        # Find files in current directory
        input_files = find_markdown_files('.')
        
        if not input_files:
            print("\n❌ Error: No Markdown files found in current directory")
            print("Usage: python translate.py [file1.md] [file2.md] or [directory]")
            sys.exit(1)
    
    print(f"\n📄 Found {len(input_files)} file(s) to translate:")
    for i, file_path in enumerate(input_files, 1):
        file_size = os.path.getsize(file_path) / 1024
        print(f"  {i}. {os.path.basename(file_path)} ({file_size:.1f} KB)")
    
    # Create translation service
    service = TranslationService(config, event_callback=print_event)
    
    # Translate files
    print(f"\n{'='*60}")
    print("Starting translation...")
    print(f"{'='*60}")
    
    success_count = 0
    failed_count = 0
    failed_files = []
    results = {}
    
    try:
        for idx, input_file in enumerate(input_files, 1):
            print(f"\n[{idx}/{len(input_files)}]")
            
            try:
                # Determine output directory (same as input file)
                output_dir = os.path.dirname(input_file) or '.'
                
                output_path = service.translate_file(input_file, output_dir)
                results[input_file] = output_path
                success_count += 1
                
            except KeyboardInterrupt:
                print("\n\n⚠️  Translation interrupted by user")
                service.cancel()
                break
            
            except Exception as e:
                failed_count += 1
                failed_files.append(os.path.basename(input_file))
                print(f"\n❌ Translation failed: {e}")
                results[input_file] = None
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Translation interrupted by user")
        sys.exit(130)
    
    # Display summary
    print(f"\n{'='*60}")
    print("📊 Translation Summary")
    print(f"{'='*60}")
    print(f"✅ Successful: {success_count}")
    print(f"❌ Failed: {failed_count}")
    print(f"📄 Total: {len(input_files)}")
    
    if success_count > 0:
        print(f"\n✅ Translated files:")
        for input_path, output_path in results.items():
            if output_path:
                print(f"   {os.path.basename(input_path)} → {os.path.basename(output_path)}")
    
    if failed_files:
        print(f"\n❌ Failed files:")
        for filename in failed_files:
            print(f"   - {filename}")
    
    print(f"{'='*60}\n")
    
    sys.exit(0 if failed_count == 0 else 1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  User interrupted operation")
        sys.exit(130)
    except Exception as e:
        print(f"\n\n❌ Program error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
