#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Process and Launch Dashboard
===========================

This script streamlines the Orion Tech Audit Processing workflow:
1. Processes raw audit files (Excel)
2. Creates daily audit Excel files
3. Generates CSV files
4. Updates the consolidated JSON data
5. Regenerates the dashboard
6. Launches the dashboard in the default browser

USAGE:
    python process_and_launch_dashboard.py [--no-browser]

Options:
    --no-browser: Don't automatically open dashboard in browser
"""

import os
import sys
import logging
import subprocess
import webbrowser
from datetime import datetime

# Set up logging
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
LOG_DIR = os.path.join(PROJECT_ROOT, "logs")
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# Create logger
logger = logging.getLogger("streamlined_processor")
logger.setLevel(logging.DEBUG)

# Create log file with timestamp
log_file = os.path.join(LOG_DIR, f"streamlined_processor_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
file_handler = logging.FileHandler(log_file)
file_handler.setLevel(logging.DEBUG)

# Create console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# Create formatters
file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
console_formatter = logging.Formatter('%(levelname)s: %(message)s')

# Add formatters to handlers
file_handler.setFormatter(file_formatter)
console_handler.setFormatter(console_formatter)

# Add handlers to logger
logger.addHandler(file_handler)
logger.addHandler(console_handler)

# Script paths
PROCESS_AUDIT_SCRIPT = os.path.join(SCRIPT_DIR, "process_audit_files.py")
UPDATE_DASHBOARD_DATA_SCRIPT = os.path.join(SCRIPT_DIR, "update_dashboard_with_historical_data.py")
ADVANCED_DASHBOARD_SCRIPT = os.path.join(SCRIPT_DIR, "advanced_dashboard.py")
DASHBOARD_HTML = os.path.join(PROJECT_ROOT, "misc", "advanced_dashboard.html")

def run_script(script_path, script_name):
    """Run a Python script and return success status"""
    logger.info(f"Running {script_name}...")
    
    try:
        # Get the appropriate Python executable (same as the one running this script)
        python_executable = sys.executable
        
        # Run the script as a subprocess and capture output
        # Use a timeout to prevent hanging
        process = subprocess.run(
            [python_executable, script_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=600  # 10 minute timeout
        )
        
        # Log the output
        for line in process.stdout.splitlines():
            logger.info(f"{script_name}: {line.strip()}")
        
        if process.returncode == 0:
            logger.info(f"{script_name} completed successfully!")
            return True
        else:
            logger.error(f"{script_name} failed with return code {process.returncode}")
            
            # Print error output
            for line in process.stderr.splitlines():
                logger.error(f"STDERR: {line.strip()}")
                
            return False
            
    except subprocess.TimeoutExpired:
        logger.error(f"{script_name} timed out after 10 minutes")
        return False
    except Exception as e:
        logger.error(f"Error running {script_name}: {str(e)}")
        return False

def process_raw_files():
    """Process raw audit files from raw_files directory"""
    return run_script(PROCESS_AUDIT_SCRIPT, "Audit Processor")

def update_dashboard_data():
    """Update the consolidated dashboard data from CSV files"""
    return run_script(UPDATE_DASHBOARD_DATA_SCRIPT, "Dashboard Data Updater")

def generate_dashboard():
    """Generate the advanced dashboard HTML"""
    return run_script(ADVANCED_DASHBOARD_SCRIPT, "Dashboard Generator")

def launch_dashboard():
    """Launch the dashboard in the default browser"""
    if os.path.exists(DASHBOARD_HTML):
        logger.info(f"Opening dashboard: {DASHBOARD_HTML}")
        try:
            webbrowser.open(f"file://{os.path.abspath(DASHBOARD_HTML)}")
            logger.info("Dashboard opened in browser")
            return True
        except Exception as e:
            logger.error(f"Error opening dashboard in browser: {str(e)}")
            logger.info(f"Please open manually: {DASHBOARD_HTML}")
            return False
    else:
        logger.error(f"Dashboard file not found: {DASHBOARD_HTML}")
        return False

def main():
    """Main function to streamline the entire workflow"""
    logger.info("Starting streamlined processing workflow...")
    success = True
    
    # Check if the raw data folders exist
    raw_operator_dir = os.path.join(PROJECT_ROOT, "Files", "raw_files", "Operators")
    raw_vehicle_dir = os.path.join(PROJECT_ROOT, "Files", "raw_files", "Vehicles")
    
    if not os.path.exists(raw_operator_dir) or not os.path.exists(raw_vehicle_dir):
        logger.warning(f"Raw data directories not found. Creating them now.")
        os.makedirs(raw_operator_dir, exist_ok=True)
        os.makedirs(raw_vehicle_dir, exist_ok=True)
        logger.info(f"Created raw data directories:")
        logger.info(f"  - {raw_operator_dir}")
        logger.info(f"  - {raw_vehicle_dir}")
        logger.info(f"Please place raw export files in these directories before running again.")
        return 1
    
    # Check if there are files in the raw data folders
    operator_files = [f for f in os.listdir(raw_operator_dir) if os.path.isfile(os.path.join(raw_operator_dir, f))]
    vehicle_files = [f for f in os.listdir(raw_vehicle_dir) if os.path.isfile(os.path.join(raw_vehicle_dir, f))]
    
    if not operator_files or not vehicle_files:
        logger.warning(f"No raw files found in one or both directories:")
        logger.warning(f"  - Operators: {len(operator_files)} files")
        logger.warning(f"  - Vehicles: {len(vehicle_files)} files")
        logger.info(f"Please place raw export files in these directories before running again.")
        return 1
    
    # Step 1: Process raw files
    logger.info("STEP 1: Processing raw audit files")
    if not process_raw_files():
        logger.error("Failed to process raw audit files")
        success = False
    
    # Step 2: Update dashboard data
    logger.info("STEP 2: Updating dashboard data")
    if not update_dashboard_data():
        logger.error("Failed to update dashboard data")
        success = False
    
    # Step 3: Generate dashboard
    logger.info("STEP 3: Generating dashboard")
    if not generate_dashboard():
        logger.error("Failed to generate dashboard")
        success = False
    
    # Step 4: Launch dashboard (unless --no-browser flag is set)
    if success and "--no-browser" not in sys.argv:
        logger.info("STEP 4: Launching dashboard")
        launch_dashboard()
    
    if success:
        logger.info("Streamlined workflow completed successfully!")
        logger.info(f"Dashboard is available at: {DASHBOARD_HTML}")
    else:
        logger.warning("Streamlined workflow completed with errors. Check the log for details.")
    
    # Log file location for reference
    logger.info(f"Full log saved to: {log_file}")
    
    return 0 if success else 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code) 