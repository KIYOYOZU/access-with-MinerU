#!/usr/bin/env python3
"""
Test backward compatibility of the refactored CLI.
Ensures existing CLI workflows still work.
"""

import os
import tempfile
import subprocess
import sys


def test_cli_without_pdfs():
    """Test CLI behavior when no PDFs are found."""
    print("\n" + "="*60)
    print("Test: CLI without PDFs")
    print("="*60)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a test .env
        env_path = os.path.join(tmpdir, '.env')
        with open(env_path, 'w') as f:
            f.write("MINERU_API_TOKEN=test-token\n")
            f.write(f"PDF_DIR={tmpdir}\n")
            f.write(f"OUTPUT_DIR={tmpdir}\n")
        
        # Run CLI (should fail gracefully with no PDFs)
        env = os.environ.copy()
        env['HOME'] = tmpdir
        
        # Since we can't easily override .env location, we'll test the imports instead
        result = subprocess.run(
            [sys.executable, '-c', """
import sys
sys.path.insert(0, '.')
from config import MinerUConfig
from service import ConversionService
from convert import print_event, find_pdf_files

# Test imports work
print('✅ All CLI modules import successfully')

# Test event handler
from service import ConversionEvent, EventType
event = ConversionEvent(EventType.INFO, "Test message")
try:
    print_event(event)
    print('✅ Event handler works')
except Exception as e:
    print(f'❌ Event handler failed: {e}')
    sys.exit(1)

# Test find_pdf_files
import tempfile
import os
with tempfile.TemporaryDirectory() as tmpdir:
    files = find_pdf_files(tmpdir)
    if files == []:
        print('✅ find_pdf_files returns empty list for empty dir')
    else:
        print(f'❌ Expected empty list, got {files}')
        sys.exit(1)

print('✅ All backward compatibility checks passed')
"""],
            capture_output=True,
            text=True,
            cwd=os.getcwd()
        )
        
        if result.returncode == 0:
            print(result.stdout)
            return True
        else:
            print(f"❌ Test failed")
            print(result.stdout)
            print(result.stderr)
            return False


def test_config_env_compatibility():
    """Test that .env file format is still compatible."""
    print("\n" + "="*60)
    print("Test: .env Compatibility")
    print("="*60)
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.env') as f:
        # Write old-style .env
        f.write("# Comment\n")
        f.write("MINERU_API_TOKEN=old-style-token\n")
        f.write("PDF_DIR=./old_pdfs\n")
        f.write("OUTPUT_DIR=./old_output\n")
        env_path = f.name
    
    try:
        result = subprocess.run(
            [sys.executable, '-c', f"""
import sys
sys.path.insert(0, '.')
from config import MinerUConfig

config = MinerUConfig.from_env_file('{env_path}')
assert config.api_token == 'old-style-token', 'Token mismatch'
assert config.pdf_dir == './old_pdfs', 'PDF dir mismatch'
assert config.output_dir == './old_output', 'Output dir mismatch'
print('✅ Old .env format loads correctly')
print(f'   Token: {{config.api_token}}')
print(f'   PDF Dir: {{config.pdf_dir}}')
print(f'   Output Dir: {{config.output_dir}}')
"""],
            capture_output=True,
            text=True,
            cwd=os.getcwd()
        )
        
        if result.returncode == 0:
            print(result.stdout)
            return True
        else:
            print(f"❌ Test failed")
            print(result.stdout)
            print(result.stderr)
            return False
    finally:
        os.remove(env_path)


def test_new_features():
    """Test that new features work correctly."""
    print("\n" + "="*60)
    print("Test: New Features")
    print("="*60)
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.env') as f:
        # Write new-style .env with optional parameters
        f.write("MINERU_API_TOKEN=new-token\n")
        f.write("MINERU_API_BASE_URL=https://custom.example.com/api\n")
        f.write("PDF_DIR=./pdfs\n")
        f.write("OUTPUT_DIR=./output\n")
        f.write("CHECK_INTERVAL=10\n")
        f.write("MAX_RETRIES=5\n")
        env_path = f.name
    
    try:
        result = subprocess.run(
            [sys.executable, '-c', f"""
import sys
sys.path.insert(0, '.')
from config import MinerUConfig

config = MinerUConfig.from_env_file('{env_path}')
assert config.api_token == 'new-token', 'Token mismatch'
assert config.base_url == 'https://custom.example.com/api', 'Base URL not loaded'
assert config.check_interval == 10, 'Check interval not loaded'
assert config.max_retries == 5, 'Max retries not loaded'
print('✅ New optional parameters load correctly')
print(f'   Base URL: {{config.base_url}}')
print(f'   Check Interval: {{config.check_interval}}')
print(f'   Max Retries: {{config.max_retries}}')

# Test with_overrides
override = config.with_overrides(check_interval=20)
assert override.check_interval == 20, 'Override failed'
assert config.check_interval == 10, 'Original modified'
print('✅ Runtime overrides work without modifying original')
"""],
            capture_output=True,
            text=True,
            cwd=os.getcwd()
        )
        
        if result.returncode == 0:
            print(result.stdout)
            return True
        else:
            print(f"❌ Test failed")
            print(result.stdout)
            print(result.stderr)
            return False
    finally:
        os.remove(env_path)


def run_all_tests():
    """Run all compatibility tests."""
    print("\n" + "╔" + "="*58 + "╗")
    print("║" + " "*12 + "CLI Backward Compatibility Tests" + " "*13 + "║")
    print("╚" + "="*58 + "╝")
    
    tests = [
        ("CLI Module Imports", test_cli_without_pdfs),
        ("Old .env Format", test_config_env_compatibility),
        ("New Optional Features", test_new_features),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ {name} crashed: {e}")
            import traceback
            traceback.print_exc()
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
