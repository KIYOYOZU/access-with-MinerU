#!/usr/bin/env python3
"""
Verification script for MinerU PDF Converter installation
"""

import sys
import os

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 7:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor} (requires 3.7+)")
        return False

def check_dependencies():
    """Check if required packages are installed"""
    required = {
        'requests': 'requests',
        'gradio': 'gradio',
    }
    
    all_ok = True
    for display_name, import_name in required.items():
        try:
            __import__(import_name)
            print(f"✅ {display_name}")
        except ImportError:
            print(f"❌ {display_name} (not installed)")
            all_ok = False
    
    return all_ok

def check_files():
    """Check if required files exist"""
    required_files = [
        'convert.py',
        'web_ui.py',
        'requirements.txt',
        'README.md',
        'WEB_UI_README.md',
        '.env',
    ]
    
    all_ok = True
    for filename in required_files:
        if os.path.exists(filename):
            print(f"✅ {filename}")
        else:
            print(f"❌ {filename} (missing)")
            all_ok = False
    
    return all_ok

def check_imports():
    """Check if modules can be imported"""
    modules = ['convert', 'web_ui']
    
    all_ok = True
    for module_name in modules:
        try:
            __import__(module_name)
            print(f"✅ {module_name}.py imports successfully")
        except Exception as e:
            print(f"❌ {module_name}.py import failed: {e}")
            all_ok = False
    
    return all_ok

def main():
    """Run all checks"""
    print("="*60)
    print("MinerU PDF Converter - Installation Verification")
    print("="*60)
    
    print("\n📦 Checking Python version:")
    python_ok = check_python_version()
    
    print("\n📚 Checking dependencies:")
    deps_ok = check_dependencies()
    
    print("\n📁 Checking required files:")
    files_ok = check_files()
    
    print("\n🔧 Checking module imports:")
    imports_ok = check_imports()
    
    print("\n" + "="*60)
    if python_ok and deps_ok and files_ok and imports_ok:
        print("✅ All checks passed! Installation is complete.")
        print("\nYou can now:")
        print("  - Run CLI: python convert.py")
        print("  - Run Web UI: python web_ui.py")
    else:
        print("❌ Some checks failed. Please review the errors above.")
        print("\nTo install dependencies:")
        print("  pip install -r requirements.txt")
    print("="*60)
    
    return 0 if (python_ok and deps_ok and files_ok and imports_ok) else 1

if __name__ == "__main__":
    sys.exit(main())
