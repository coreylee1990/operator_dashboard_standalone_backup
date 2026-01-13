#!/usr/bin/env python3
"""
Standalone Operator Dashboard Runner
====================================

This is the main entry point for the standalone Operator Dashboard project.
Run this script to start the web application.

Usage:
    python run_dashboard.py

Features:
- ✅ Complete standalone dashboard generation
- ✅ Web interface with real-time progress
- ✅ All data processing capabilities included
- ✅ No external dependencies on original OrionTechAudits

"""

import os
import sys
import subprocess
import webbrowser
from pathlib import Path

def main():
    """Main entry point for the standalone dashboard."""
    
    print("🚀 Starting Operator Dashboard - Standalone Version")
    print("=" * 60)
    
    # Get the script directory
    script_dir = Path(__file__).parent.absolute()
    
    print(f"📂 Working Directory: {script_dir}")
    
    # Check if we have the required dependencies
    try:
        import flask
        import pandas
        import openpyxl
        import jinja2
        print("✅ All required dependencies found")
    except ImportError as e:
        print(f"❌ Missing required dependency: {e}")
        print("📦 Installing requirements...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Requirements installed successfully")
    
    # Change to the project directory
    os.chdir(script_dir)
    
    print("\n🎯 Starting Dashboard Options:")
    print("1. 🌐 Web Application (Recommended)")
    print("2. 📊 Generate HTML Dashboard Only") 
    print("3. 🔧 Process Raw Data + Update Dashboard + Launch")
    print("4. 📋 Interactive Console Menu")
    
    choice = input("\nSelect option (1-4) [1]: ").strip() or "1"
    
    if choice == "1":
        print("\n🌐 Starting Web Application...")
        print("Dashboard will be available at: http://localhost:5000")
        try:
            # Start the web app
            subprocess.run([sys.executable, "-m", "src.operator_html_generator.web_app"])
        except KeyboardInterrupt:
            print("\n👋 Web application stopped")
            
    elif choice == "2":
        print("\n📊 Generating HTML Dashboard...")
        try:
            subprocess.run([sys.executable, "-m", "src.operator_html_generator.main"])
        except Exception as e:
            print(f"❌ Error generating dashboard: {e}")
            
    elif choice == "3":
        print("\n🔧 Processing Raw Data & Updating Dashboard...")
        print("This will:")
        print("  • Process raw audit files from Files/raw_files/")
        print("  • Generate daily audit Excel files")
        print("  • Create CSV files")
        print("  • Update consolidated JSON data")
        print("  • Launch the updated dashboard")
        print()
        
        try:
            # Step 1: Process raw audit files
            print("📋 Step 1: Processing raw audit files...")
            result1 = subprocess.run([sys.executable, "src/process_audit_files.py"], 
                                   capture_output=True, text=True)
            if result1.returncode == 0:
                print("✅ Raw audit files processed successfully")
            else:
                print("⚠️  Warning: Raw audit processing had issues")
                print(result1.stderr)
            
            # Step 2: Update dashboard data
            print("📊 Step 2: Updating consolidated dashboard data...")
            result2 = subprocess.run([sys.executable, "src/update_dashboard_with_historical_data.py"], 
                                   capture_output=True, text=True)
            if result2.returncode == 0:
                print("✅ Dashboard data updated successfully")
            else:
                print("❌ Error updating dashboard data")
                print(result2.stderr)
                return
            
            # Step 3: Launch web application with updated data
            print("🌐 Step 3: Launching web application with updated data...")
            print("Dashboard will be available at: http://localhost:5000")
            subprocess.run([sys.executable, "-m", "src.operator_html_generator.web_app"])
            
        except Exception as e:
            print(f"❌ Error in processing workflow: {e}")
            print("You can try running individual components manually:")
            
    elif choice == "4":
        print("\n📋 Starting Interactive Console...")
        try:
            subprocess.run([sys.executable, "console_app.py"])
        except Exception as e:
            print(f"❌ Error starting console: {e}")
    
    else:
        print("❌ Invalid choice. Starting web application by default...")
        subprocess.run([sys.executable, "-m", "src.operator_html_generator.web_app"])

if __name__ == "__main__":
    main()
