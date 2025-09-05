#!/usr/bin/env python3
"""
Simple ITPS Demo - Run without Docker
"""
import asyncio
import os
import sys
from datetime import datetime

# Add the current directory to Python path
sys.path.append('.')

# Set environment variables
os.environ['COMPANY_NAME'] = 'daniel'
os.environ['COMPANY_EMAIL'] = 'testsetcape@gmail.com'
os.environ['EMAIL_USERNAME'] = 'testsetcape@gmail.com'
os.environ['EMAIL_PASSWORD'] = 'ntec mqgm ymra gslg'
os.environ['ENABLE_EMAIL_PROCESSING'] = 'true'
os.environ['ENABLE_PERMITS_AUTOMATION'] = 'true'
os.environ['ENABLE_VENDOR_ORCHESTRATION'] = 'true'

try:
    # Import our demo
    from demo_simple_complete import run_complete_demo
    
    print("="*70)
    print("🚀 ITPS SIMPLE DEMO (No Docker Required)")
    print("   Your Complete Trip Management System")
    print("="*70)
    
    print(f"\nCompany: {os.environ['COMPANY_NAME']}")
    print(f"Email: {os.environ['EMAIL_USERNAME']}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    print("\nRunning complete system demonstration...")
    print("This shows all the automation that would run in production.\n")
    
    # Run the demo
    asyncio.run(run_complete_demo())
    
    print("\n" + "="*70)
    print("✅ DEMO COMPLETE!")
    print("\nTo run with full Docker deployment:")
    print("1. Install Docker Desktop")
    print("2. Run: .\\start_itps.bat")
    print("3. Access: http://localhost:8000")
    print("="*70)

except ImportError as e:
    print(f"❌ Import error: {e}")
    print("\nMissing dependencies. Install with:")
    print("pip install -r requirements.txt")
    
except Exception as e:
    print(f"❌ Error running demo: {e}")
    print("Check that all required files are present.")

input("\nPress Enter to exit...")
