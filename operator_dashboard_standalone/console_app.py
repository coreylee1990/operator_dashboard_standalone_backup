#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Orion Tech Audits Console Application
====================================

Cross-platform console application for running the Orion Tech Audits system.
This serves as the main entry point for the packaged executable.
"""

import os
import sys
import time
import platform
import subprocess
import importlib.util
from pathlib import Path

# Add the current directory to sys.path to ensure all modules can be imported
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Determine the base directory (works in both script and PyInstaller contexts)
if getattr(sys, 'frozen', False):
    # Running as a PyInstaller executable
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Running as a script
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Set paths
SRC_DIR = os.path.join(BASE_DIR, "src")

# Add src directory to path so we can import modules from there
sys.path.insert(0, SRC_DIR)

# Color definitions for terminal output
class Colors:
    # ANSI escape sequences for colors
    CYAN = '\033[0;36m' if platform.system() != "Windows" else ''
    GREEN = '\033[0;32m' if platform.system() != "Windows" else ''
    YELLOW = '\033[0;33m' if platform.system() != "Windows" else ''
    RED = '\033[0;31m' if platform.system() != "Windows" else ''
    NC = '\033[0m' if platform.system() != "Windows" else ''  # No Color
    
    @staticmethod
    def init_windows_colors():
        # Initialize Windows color support if on Windows
        if platform.system() == "Windows":
            try:
                import colorama
                colorama.init()
                Colors.CYAN = '\033[0;36m'
                Colors.GREEN = '\033[0;32m'
                Colors.YELLOW = '\033[0;33m'
                Colors.RED = '\033[0;31m'
                Colors.NC = '\033[0m'
            except ImportError:
                # If colorama is not available, we'll use no colors on Windows
                pass

def clear_screen():
    """Clear the terminal screen in a cross-platform way"""
    os.system('cls' if platform.system() == "Windows" else 'clear')

def show_header():
    """Display the application header"""
    clear_screen()
    print(f"{Colors.CYAN}============================================================{Colors.NC}")
    print(f"{Colors.CYAN}          ORION TECH AUDITS PROCESSING SYSTEM               {Colors.NC}")
    print(f"{Colors.CYAN}============================================================{Colors.NC}")
    print("")

def show_menu():
    """Display the main menu options"""
    print(f"{Colors.YELLOW}Please select an option:{Colors.NC}")
    print("")
    print(f"{Colors.GREEN}1) Two-Step Process (Recommended){Colors.NC}")
    print("   - Process raw files (process_audit_files.py)")
    print("   - Update and launch dashboard (launch_dashboard.py)")
    print("")
    print(f"{Colors.GREEN}2) All-in-One Process{Colors.NC}")
    print("   - Process raw files and launch dashboard (process_and_launch_dashboard.py)")
    print("")
    print(f"{Colors.GREEN}3) Launch Dashboard Only{Colors.NC}")
    print("   - Update and launch dashboard with existing CSV data")
    print("")
    print(f"{Colors.RED}4) Exit{Colors.NC}")
    print("")
    print(f"{Colors.CYAN}============================================================{Colors.NC}")

def run_python_module(module_name, description):
    """Run a Python module by direct import rather than subprocess"""
    print("")
    print(f"{Colors.YELLOW}Running {description}...{Colors.NC}")
    print("")
    
    try:
        # Import the module dynamically
        if module_name.startswith("src."):
            # For modules within the src package
            module = importlib.import_module(module_name)
        else:
            # For modules directly in the path
            spec = importlib.util.spec_from_file_location(
                module_name, 
                os.path.join(SRC_DIR, f"{module_name}.py")
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        
        # Run main function if it exists
        if hasattr(module, 'main'):
            result = module.main()
            if result == 0 or result is None:
                print("")
                print(f"{Colors.GREEN}{description} completed successfully!{Colors.NC}")
                return True
            else:
                print("")
                print(f"{Colors.RED}{description} failed with exit code {result}{Colors.NC}")
                return False
        else:
            print("")
            print(f"{Colors.RED}Error: No main function found in {module_name}{Colors.NC}")
            return False
    except Exception as e:
        print("")
        print(f"{Colors.RED}Error running {description}: {str(e)}{Colors.NC}")
        import traceback
        traceback.print_exc()
        return False

def check_raw_files():
    """Check if raw files exist in the expected directories"""
    operator_dir = os.path.join(BASE_DIR, "Files", "raw_files", "Operators")
    vehicle_dir = os.path.join(BASE_DIR, "Files", "raw_files", "Vehicles")
    
    # Check if directories exist
    if not os.path.isdir(operator_dir) or not os.path.isdir(vehicle_dir):
        print(f"{Colors.YELLOW}Warning: Raw files directories not found.{Colors.NC}")
        return False
    
    # Check if there are files in the directories
    operator_files = [f for f in os.listdir(operator_dir) if os.path.isfile(os.path.join(operator_dir, f))]
    vehicle_files = [f for f in os.listdir(vehicle_dir) if os.path.isfile(os.path.join(vehicle_dir, f))]
    
    if len(operator_files) == 0 or len(vehicle_files) == 0:
        print(f"{Colors.YELLOW}Warning: No raw files found in one or both directories:{Colors.NC}")
        print(f"{Colors.YELLOW}  - Operators: {len(operator_files)} files{Colors.NC}")
        print(f"{Colors.YELLOW}  - Vehicles: {len(vehicle_files)} files{Colors.NC}")
        return False
    
    return True

def process_raw_files():
    """Process raw files using process_audit_files.py"""
    if not check_raw_files():
        print("")
        print(f"{Colors.YELLOW}Do you want to continue anyway? (y/n){Colors.NC}")
        continue_choice = input().strip().lower()
        
        if continue_choice != "y":
            print(f"{Colors.RED}Operation cancelled.{Colors.NC}")
            return False
    
    return run_python_module("process_audit_files", "Raw files processing")

def launch_dashboard():
    """Launch dashboard using launch_dashboard.py"""
    return run_python_module("launch_dashboard", "Dashboard launch")

def run_all_in_one():
    """Run all-in-one process using process_and_launch_dashboard.py"""
    if not check_raw_files():
        print("")
        print(f"{Colors.YELLOW}Do you want to continue anyway? (y/n){Colors.NC}")
        continue_choice = input().strip().lower()
        
        if continue_choice != "y":
            print(f"{Colors.RED}Operation cancelled.{Colors.NC}")
            return False
    
    return run_python_module("process_and_launch_dashboard", "All-in-one process")

def pause():
    """Pause execution and wait for user input"""
    print("")
    print(f"{Colors.YELLOW}Press Enter to return to the menu...{Colors.NC}")
    input()

def main():
    """Main function that runs the application"""
    # Initialize colors for Windows
    Colors.init_windows_colors()
    
    # Create necessary directories
    os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)
    
    # Main menu loop
    exit_requested = False
    
    while not exit_requested:
        show_header()
        show_menu()
        
        print(f"{Colors.YELLOW}Enter your choice (1-4):{Colors.NC} ", end="")
        choice = input().strip()
        
        if choice == "1":
            show_header()
            print(f"{Colors.GREEN}You selected: Two-Step Process{Colors.NC}")
            
            if process_raw_files():
                launch_dashboard()
            
            pause()
        elif choice == "2":
            show_header()
            print(f"{Colors.GREEN}You selected: All-in-One Process{Colors.NC}")
            
            run_all_in_one()
            
            pause()
        elif choice == "3":
            show_header()
            print(f"{Colors.GREEN}You selected: Launch Dashboard Only{Colors.NC}")
            
            launch_dashboard()
            
            pause()
        elif choice == "4":
            exit_requested = True
            print("")
            print(f"{Colors.CYAN}Exiting Orion Tech Audits Processing System. Goodbye!{Colors.NC}")
        else:
            print("")
            print(f"{Colors.RED}Invalid choice. Please enter a number between 1 and 4.{Colors.NC}")
            pause()

if __name__ == "__main__":
    main() 