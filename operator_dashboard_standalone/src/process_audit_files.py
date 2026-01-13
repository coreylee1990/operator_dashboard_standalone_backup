#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Audit File Processor - Main Processing Script
=============================================

This is the core script of the Orion Tech Audit Processing System.
It processes raw audit files and prepares them for the dashboard.

INPUTS:
- Raw operator files in Files/raw_files/Operators/ (named according to mapping)
- Raw vehicle files in Files/raw_files/Vehicles/ (named according to mapping)

OUTPUTS:
- Renamed files in downloads/ directories
- Daily audit Excel files in Files/DailyAudits/ directories
- CSV files in Files/processed/ directories
- JSON data files in reports/ directory

PROCESS FLOW:
1. Copying and renaming files from Files/raw_files to downloads
2. Combining files into Excel workbooks with proper formatting
3. Generating CSV files with common columns
4. Creating JSON data for the dashboard

USAGE:
    python3 process_audit_files.py

This script is typically called by run_audit_processor.sh
"""

import os
import sys
import shutil
import glob
import pandas as pd
import json
import logging
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows


def process_provider_data(df, data_type, formatted_date, consolidated_data):
    """Process detailed provider data for dashboard"""
    # Create provider data structure if it doesn't exist
    if "providers" not in consolidated_data:
        consolidated_data["providers"] = {}
    
    # Ensure date exists in the structure
    if formatted_date not in consolidated_data["providers"]:
        consolidated_data["providers"][formatted_date] = {}
    
    # Process each provider
    for provider in consolidated_data["metadata"]["providers"]:
        if not provider or provider == "nan":
            continue
            
        # Filter data for this provider
        provider_df = df[df["Provider"] == provider]
        
        # Skip if no data for this provider
        if len(provider_df) == 0:
            continue
            
        # Initialize provider data structure if needed
        if provider not in consolidated_data["providers"][formatted_date]:
            consolidated_data["providers"][formatted_date][provider] = {
                "operator": {
                    "total": 0,
                    "status_counts": {},
                    "divisions": {}
                },
                "vehicle": {
                    "total": 0,
                    "status_counts": {},
                    "divisions": {}
                }
            }
        
        # Update counts
        total = len(provider_df)
        consolidated_data["providers"][formatted_date][provider][data_type]["total"] = total
        
        # Get status counts
        status_field = "OperatorStatus" if data_type == "operator" else "FleetStatus"
        if status_field in provider_df.columns:
            status_counts = {str(k): int(v) for k, v in provider_df[status_field].value_counts().to_dict().items()}
            consolidated_data["providers"][formatted_date][provider][data_type]["status_counts"] = status_counts
        
        # Process divisions for this provider
        if "Division" in provider_df.columns:
            for division in provider_df["Division"].unique():
                if not division or str(division) == "nan":
                    continue
                    
                division_str = str(division)
                division_df = provider_df[provider_df["Division"] == division]
                
                # Initialize division data
                if division_str not in consolidated_data["providers"][formatted_date][provider][data_type]["divisions"]:
                    consolidated_data["providers"][formatted_date][provider][data_type]["divisions"][division_str] = {
                        "total": 0,
                        "status_counts": {}
                    }
                
                # Update division counts
                div_total = len(division_df)
                consolidated_data["providers"][formatted_date][provider][data_type]["divisions"][division_str]["total"] = div_total
                
                # Get division status counts
                if status_field in division_df.columns:
                    div_status_counts = {str(k): int(v) for k, v in division_df[status_field].value_counts().to_dict().items()}
                    consolidated_data["providers"][formatted_date][provider][data_type]["divisions"][division_str]["status_counts"] = div_status_counts
    
    return consolidated_data


# Configure logging
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# Set up logger
logger = logging.getLogger("audit_processor")
logger.setLevel(logging.DEBUG)

# Create log file with timestamp
log_file = os.path.join(LOG_DIR, f"audit_processor_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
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

# Get the project root directory (one level up from script location)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Configuration
RAW_OPERATOR_DIR = os.path.join(PROJECT_ROOT, "Files", "raw_files", "Operators")
RAW_VEHICLE_DIR = os.path.join(PROJECT_ROOT, "Files", "raw_files", "Vehicles")
DOWNLOADS_OPERATOR_DIR = os.path.join(PROJECT_ROOT, "downloads", "operator")
DOWNLOADS_VEHICLE_DIR = os.path.join(PROJECT_ROOT, "downloads", "vehicle")
PROCESSED_OPERATOR_DIR = os.path.join(PROJECT_ROOT, "Files", "processed", "operators")
PROCESSED_VEHICLE_DIR = os.path.join(PROJECT_ROOT, "Files", "processed", "vehicles")
DAILY_AUDITS_DIR = os.path.join(PROJECT_ROOT, "Files", "DailyAudits")
DAILY_OPERATOR_AUDITS_DIR = os.path.join(DAILY_AUDITS_DIR, "OperatorDailyAudits")
DAILY_VEHICLE_AUDITS_DIR = os.path.join(DAILY_AUDITS_DIR, "VehicleDailyAudits")

# Division name mappings as specified in README
OPERATOR_FILE_MAPPINGS = {
    "ExportTemplate": "IL",
    "ExportTemplate (1)": "TX",
    "ExportTemplate (2)": "CA",
    "ExportTemplate (3)": "FL", 
    "ExportTemplate (4)": "MI",
    "ExportTemplate (5)": "OH",
    "ExportTemplate (6)": "OR",
    "ExportTemplate (7)": "GA",
    "ExportTemplate (8)": "PA",
    "ExportTemplate (9)": "AutoSync-CHI"
}

VEHICLE_FILE_MAPPINGS = {
    "ExportTemplateFleet": "IL",
    "ExportTemplateFleet (1)": "TX",
    "ExportTemplateFleet (2)": "CA",
    "ExportTemplateFleet (3)": "FL",
    "ExportTemplateFleet (4)": "MI",
    "ExportTemplateFleet (5)": "OH",
    "ExportTemplateFleet (6)": "OR",
    "ExportTemplateFleet (7)": "GA",
    "ExportTemplateFleet (8)": "PA",
    "ExportTemplateFleet (9)": "AutoSync-CHI"
}

# Columns to keep based on README
OPERATOR_COMMON_COLUMNS = ["OperatorName", "OperatorStatus", "Provider"]
VEHICLE_COMMON_COLUMNS = ["FleetName", "FleetStatus", "Provider", "Annual_Insurance_Card", "Vehicle_Registration"]

# Additional columns that might be present (varies by division)
OPERATOR_ADDITIONAL_COLUMNS = [
    "Defensive_Driving", "Defensive_Driving_",
    "Drivers_License", "DRIVERS_LICENSE_w_CHAUF_ENDORSE",
    "Driver's_License_BACKSIDE", "Driver's_License_BACKSIDE_",
    "Social_Security_Card", "SOCIAL_SECURITY_CARD",
    "CTAA_Passenger_Assistance", "CTAA_PASSENGER_ASSISTANCE"
]

VEHICLE_ADDITIONAL_COLUMNS = [
    "Vehicle_Lease_Inspection", "Vehicle_Lease_Inspection_",
    "Annual_Emissions_Test",
    "WAV_Vehicle_Modification_Quality_Assurance",
    "Vehicle_State_Safety_Inspection"
]

def ensure_dir_exists(directory):
    """Ensure the specified directory exists"""
    if not os.path.exists(directory):
        os.makedirs(directory)
        logger.debug(f"Created directory: {directory}")

def clear_directory(directory):
    """Clear all files from the specified directory"""
    if os.path.exists(directory):
        file_count = 0
        for file in os.listdir(directory):
            file_path = os.path.join(directory, file)
            try:
                if os.path.isfile(file_path):
                    os.unlink(file_path)
                    file_count += 1
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
                    logger.debug(f"Removed subdirectory: {file_path}")
            except Exception as e:
                logger.error(f"Error clearing file {file_path}: {str(e)}")
        logger.info(f"Cleared {file_count} files from {directory}")
    else:
        ensure_dir_exists(directory)
        logger.info(f"Created new directory: {directory}")

def copy_and_rename_files():
    """Copy files from raw_files to downloads with proper renaming"""
    try:
        # Clear downloads directories
        logger.info("Clearing downloads directories...")
        clear_directory(DOWNLOADS_OPERATOR_DIR)
        clear_directory(DOWNLOADS_VEHICLE_DIR)
        
        # Process operator files
        logger.info("Processing operator files...")
        operator_count = 0
        operator_files_found = {}
        
        for source_name, division in OPERATOR_FILE_MAPPINGS.items():
            source_files = glob.glob(os.path.join(RAW_OPERATOR_DIR, f"{source_name}.*"))
            if source_files:
                operator_files_found[division] = source_files
                
            for source_file in source_files:
                file_ext = os.path.splitext(source_file)[1]
                target_file = os.path.join(DOWNLOADS_OPERATOR_DIR, f"{division}{file_ext}")
                shutil.copy2(source_file, target_file)
                logger.debug(f"Copied {source_file} to {target_file}")
                operator_count += 1
        
        logger.info(f"Copied {operator_count} operator files")
        
        # Check for missing divisions
        missing_divisions = set(OPERATOR_FILE_MAPPINGS.values()) - set(operator_files_found.keys())
        if missing_divisions:
            logger.warning(f"Missing operator files for divisions: {', '.join(missing_divisions)}")
        
        # Process vehicle files
        logger.info("Processing vehicle files...")
        vehicle_count = 0
        vehicle_files_found = {}
        
        for source_name, division in VEHICLE_FILE_MAPPINGS.items():
            source_files = glob.glob(os.path.join(RAW_VEHICLE_DIR, f"{source_name}.*"))
            if source_files:
                vehicle_files_found[division] = source_files
                
            for source_file in source_files:
                file_ext = os.path.splitext(source_file)[1]
                target_file = os.path.join(DOWNLOADS_VEHICLE_DIR, f"{division}{file_ext}")
                shutil.copy2(source_file, target_file)
                logger.debug(f"Copied {source_file} to {target_file}")
                vehicle_count += 1
        
        logger.info(f"Copied {vehicle_count} vehicle files")
        
        # Check for missing divisions
        missing_divisions = set(VEHICLE_FILE_MAPPINGS.values()) - set(vehicle_files_found.keys())
        if missing_divisions:
            logger.warning(f"Missing vehicle files for divisions: {', '.join(missing_divisions)}")
            
        # Log overall status
        if operator_count == 0 and vehicle_count == 0:
            logger.error("No files were found to copy. Check raw_files directories.")
            return False
        
        return True
        
    except Exception as e:
        logger.error(f"Error in copy_and_rename_files: {str(e)}")
        return False

def filter_columns(df, common_cols, additional_cols):
    """Filter DataFrame to keep only specified columns that exist"""
    try:
        # Get original column count
        original_cols = len(df.columns)
        
        # Identify which columns to keep
        keep_columns = []
        
        # Add common columns if they exist
        common_found = []
        for col in common_cols:
            if col in df.columns:
                keep_columns.append(col)
                common_found.append(col)
        
        # Check if any common columns are missing
        missing_common = set(common_cols) - set(common_found)
        if missing_common:
            logger.warning(f"Missing common columns: {', '.join(missing_common)}")
        
        # Add additional columns if they exist
        additional_found = []
        for col in additional_cols:
            if col in df.columns:
                keep_columns.append(col)
                additional_found.append(col)
        
        # Log which additional columns were found
        if additional_found:
            logger.debug(f"Found additional columns: {', '.join(additional_found)}")
        
        # Return DataFrame with only the specified columns
        filtered_df = df[keep_columns]
        logger.debug(f"Filtered from {original_cols} columns to {len(filtered_df.columns)} columns")
        return filtered_df
        
    except Exception as e:
        logger.error(f"Error in filter_columns: {str(e)}")
        return df  # Return original DataFrame if filtering fails

def create_combined_excel(source_dir, target_file, common_cols, additional_cols, is_operator=True):
    """Create a combined Excel file with sheets for each division and a summary sheet"""
    try:
        logger.info(f"Creating combined Excel file: {target_file}")
        
        # Create a new workbook
        wb = openpyxl.Workbook()
        
        # Remove the default sheet
        wb.remove(wb.active)
        
        # Status field based on file type
        status_field = "OperatorStatus" if is_operator else "FleetStatus"
        entity_type = "operator" if is_operator else "vehicle"
        
        # Track division data and providers
        division_data = {}
        division_providers = {}
        
        # Process each file in the source directory
        source_files = sorted(os.listdir(source_dir))
        logger.info(f"Found {len(source_files)} {entity_type} files to process")
        
        division_count = 0
        
        for file in source_files:
            file_path = os.path.join(source_dir, file)
            
            # Skip if it's not a file
            if not os.path.isfile(file_path):
                continue
            
            # Get division name from filename
            division = os.path.splitext(file)[0]
            logger.debug(f"Processing {entity_type} file for division: {division}")
            
            try:
                # Read the file
                try:
                    df = pd.read_excel(file_path)
                    logger.debug(f"Read {len(df)} rows from {file_path}")
                except Exception as e:
                    logger.error(f"Error reading file {file_path}: {str(e)}")
                    continue
                
                # Filter columns
                df = filter_columns(df, common_cols, additional_cols)
                
                # Skip if DataFrame is empty
                if df.empty:
                    logger.warning(f"Skipping empty DataFrame for {division}")
                    continue
                
                # Create a new sheet for this division
                ws = wb.create_sheet(division)
                logger.debug(f"Created sheet for division: {division}")
                
                # Add data from DataFrame to sheet
                rows_added = 0
                for r_idx, row in enumerate(dataframe_to_rows(df, index=False, header=True)):
                    for c_idx, value in enumerate(row):
                        cell = ws.cell(row=r_idx+1, column=c_idx+1, value=value)
                        
                        # Format header row
                        if r_idx == 0:
                            cell.font = Font(bold=True)
                            cell.alignment = Alignment(horizontal='center')
                            
                            # Freeze the top row
                            ws.freeze_panes = "A2"
                    
                    rows_added += 1
                
                logger.debug(f"Added {rows_added} rows to sheet {division}")
                
                # Auto-fit column widths
                for column in ws.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    
                    for cell in column:
                        if cell.value:
                            max_length = max(max_length, len(str(cell.value)))
                    
                    adjusted_width = max(max_length + 2, 12)  # Minimum width of 12
                    ws.column_dimensions[column_letter].width = adjusted_width
                
                # Initialize division data if needed
                if division not in division_data:
                    division_data[division] = {
                        "total_entries": 0,
                        "status_counts": {},
                    }
                
                # Store total entries
                division_data[division]["total_entries"] = len(df)
                
                # Count status values
                if status_field in df.columns:
                    status_counts = df[status_field].value_counts().to_dict()
                    division_data[division]["status_counts"] = status_counts
                    logger.debug(f"Found {len(status_counts)} unique {status_field} values for {division}")
                else:
                    logger.warning(f"'{status_field}' column not found for division {division}")
                
                # Count provider values and store by division
                if "Provider" in df.columns:
                    provider_counts = df["Provider"].value_counts().to_dict()
                    # Store providers for this division
                    division_providers[division] = provider_counts
                    logger.debug(f"Found {len(provider_counts)} unique Provider values for {division}")
                else:
                    logger.warning(f"'Provider' column not found for division {division}")
                    division_providers[division] = {}
                
                logger.info(f"Added sheet for {division} with {len(df)} rows")
                division_count += 1
                
            except Exception as e:
                logger.error(f"Error processing file {file_path}: {str(e)}")
        
        if division_count == 0:
            logger.error(f"No divisions were successfully processed for {entity_type}s")
            return False
        
        # Create summary sheet
        logger.info("Creating summary sheet...")
        summary_sheet = wb.create_sheet("Summary", 0)  # Add at the beginning
        
        # Add headers
        headers = ["Division (Sheet Name)", "Total Entries", f"{status_field} (Value)", 
                  f"{status_field} (Count)", "Provider (Value)", "Provider (Count)"]
        for col_idx, header in enumerate(headers):
            cell = summary_sheet.cell(row=1, column=col_idx+1, value=header)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal='center')
        
        # Track current row
        current_row = 2
        
        # Add data for each division
        for division in division_data:
            # Get division info
            division_info = division_data[division]
            status_counts = division_info["status_counts"]
            provider_counts = division_providers.get(division, {})
            
            # Add division name and total entries
            summary_sheet.cell(row=current_row, column=1, value=division)
            summary_sheet.cell(row=current_row, column=2, value=division_info["total_entries"])
            
            # Start row for this division's data
            start_row = current_row
            
            # Add status values and counts - sort by count in descending order
            status_items = sorted(status_counts.items(), key=lambda x: x[1], reverse=True)
            for j, (status, count) in enumerate(status_items):
                if j > 0:  # Skip first row as it's already set
                    current_row += 1
                summary_sheet.cell(row=current_row, column=3, value=status)
                summary_sheet.cell(row=current_row, column=4, value=count)
            
            # Reset row for Provider values
            current_row = start_row
            
            # Add provider values and counts for this division only - sort by count in descending order
            provider_items = sorted(provider_counts.items(), key=lambda x: x[1], reverse=True)
            for j, (provider, count) in enumerate(provider_items):
                if j > 0:  # Skip first row as it's already set
                    current_row += 1
                summary_sheet.cell(row=current_row, column=5, value=provider)
                summary_sheet.cell(row=current_row, column=6, value=count)
            
            # Move to next division (add a blank row)
            current_row = max(current_row, start_row) + 2
        
        # Auto-fit column widths in summary sheet
        for column in summary_sheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            
            for cell in column:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            
            adjusted_width = max(max_length + 2, 12)  # Minimum width of 12
            summary_sheet.column_dimensions[column_letter].width = adjusted_width
        
        # Save the workbook
        wb.save(target_file)
        logger.info(f"Saved workbook to {target_file} with {division_count} division sheets")
        return True
        
    except Exception as e:
        logger.error(f"Error creating combined Excel file: {str(e)}")
        return False

def create_csv_files():
    """Create CSV files with common columns only and add division column"""
    try:
        # Define today's date for filename
        today = datetime.now().strftime("%Y%m%d")
        
        # Ensure processed directories exist
        ensure_dir_exists(PROCESSED_OPERATOR_DIR)
        ensure_dir_exists(PROCESSED_VEHICLE_DIR)
        
        # Process operator files
        logger.info("Creating operator CSV file...")
        operator_dfs = []
        operator_division_counts = {}
        
        for file in os.listdir(DOWNLOADS_OPERATOR_DIR):
            file_path = os.path.join(DOWNLOADS_OPERATOR_DIR, file)
            division = os.path.splitext(file)[0]
            
            try:
                df = pd.read_excel(file_path)
                logger.debug(f"Read {len(df)} rows from {file_path}")
                
                # Keep only common columns that exist
                cols_to_keep = [col for col in OPERATOR_COMMON_COLUMNS if col in df.columns]
                if not cols_to_keep:
                    logger.warning(f"No common columns found in {file_path}, skipping")
                    continue
                    
                df = df[cols_to_keep]
                
                # Add division column
                df["Division"] = division
                operator_division_counts[division] = len(df)
                
                operator_dfs.append(df)
                logger.debug(f"Added {len(df)} operator rows for division {division}")
            except Exception as e:
                logger.error(f"Error processing operator file {file_path}: {str(e)}")
        
        if operator_dfs:
            # Combine all DataFrames
            combined_df = pd.concat(operator_dfs, ignore_index=True)
            
            # Save to CSV
            output_file = os.path.join(PROCESSED_OPERATOR_DIR, f"{today}_operators.csv")
            combined_df.to_csv(output_file, index=False)
            logger.info(f"Saved operator CSV to {output_file} with {len(combined_df)} total rows")
            logger.info(f"Operator division breakdown: {operator_division_counts}")
        else:
            logger.error("No operator data to save to CSV")
        
        # Process vehicle files
        logger.info("Creating vehicle CSV file...")
        vehicle_dfs = []
        vehicle_division_counts = {}
        
        for file in os.listdir(DOWNLOADS_VEHICLE_DIR):
            file_path = os.path.join(DOWNLOADS_VEHICLE_DIR, file)
            division = os.path.splitext(file)[0]
            
            try:
                df = pd.read_excel(file_path)
                logger.debug(f"Read {len(df)} rows from {file_path}")
                
                # Keep only common columns that exist
                cols_to_keep = [col for col in VEHICLE_COMMON_COLUMNS if col in df.columns]
                if not cols_to_keep:
                    logger.warning(f"No common columns found in {file_path}, skipping")
                    continue
                    
                df = df[cols_to_keep]
                
                # Add division column
                df["Division"] = division
                vehicle_division_counts[division] = len(df)
                
                vehicle_dfs.append(df)
                logger.debug(f"Added {len(df)} vehicle rows for division {division}")
            except Exception as e:
                logger.error(f"Error processing vehicle file {file_path}: {str(e)}")
        
        if vehicle_dfs:
            # Combine all DataFrames
            combined_df = pd.concat(vehicle_dfs, ignore_index=True)
            
            # Save to CSV
            output_file = os.path.join(PROCESSED_VEHICLE_DIR, f"{today}_vehicles.csv")
            combined_df.to_csv(output_file, index=False)
            logger.info(f"Saved vehicle CSV to {output_file} with {len(combined_df)} total rows")
            logger.info(f"Vehicle division breakdown: {vehicle_division_counts}")
            return True
        else:
            logger.error("No vehicle data to save to CSV")
            return False
            
    except Exception as e:
        logger.error(f"Error creating CSV files: {str(e)}")
        return False

def update_daily_audits():
    """Create or update daily audit files in the DailyAudits directory"""
    try:
        # Ensure directories exist
        ensure_dir_exists(DAILY_OPERATOR_AUDITS_DIR)
        ensure_dir_exists(DAILY_VEHICLE_AUDITS_DIR)
        
        # Define today's date for filename
        today = datetime.now().strftime("%Y%m%d")
        
        # Create operator daily audit file
        logger.info("Creating operator daily audit file...")
        operator_file = os.path.join(DAILY_OPERATOR_AUDITS_DIR, f"OperatorCertifications_{today}.xlsx")
        operator_success = create_combined_excel(
            DOWNLOADS_OPERATOR_DIR, 
            operator_file, 
            OPERATOR_COMMON_COLUMNS, 
            OPERATOR_ADDITIONAL_COLUMNS, 
            is_operator=True
        )
        
        # Create vehicle daily audit file
        logger.info("Creating vehicle daily audit file...")
        vehicle_file = os.path.join(DAILY_VEHICLE_AUDITS_DIR, f"VehicleCertifications_{today}.xlsx")
        vehicle_success = create_combined_excel(
            DOWNLOADS_VEHICLE_DIR, 
            vehicle_file, 
            VEHICLE_COMMON_COLUMNS, 
            VEHICLE_ADDITIONAL_COLUMNS, 
            is_operator=False
        )
        
        # Convert any existing .xlsm files to .xlsx
        logger.info("Converting .xlsm files to .xlsx...")
        
        # Process operator xlsm files
        operator_converted = 0
        for file in os.listdir(DAILY_OPERATOR_AUDITS_DIR):
            if file.endswith(".xlsm") and not file.endswith(f"{today}.xlsm"):  # Skip today's file if it exists
                xlsm_path = os.path.join(DAILY_OPERATOR_AUDITS_DIR, file)
                xlsx_path = os.path.join(DAILY_OPERATOR_AUDITS_DIR, file.replace(".xlsm", ".xlsx"))
                
                try:
                    # Read with openpyxl to remove any macros
                    wb = openpyxl.load_workbook(xlsm_path, keep_vba=False)
                    wb.save(xlsx_path)
                    logger.info(f"Converted {xlsm_path} to {xlsx_path}")
                    
                    # Remove the original file if conversion successful
                    os.remove(xlsm_path)
                    logger.debug(f"Removed original file {xlsm_path}")
                    operator_converted += 1
                except Exception as e:
                    logger.error(f"Error converting {xlsm_path}: {str(e)}")
        
        # Process vehicle xlsm files
        vehicle_converted = 0
        for file in os.listdir(DAILY_VEHICLE_AUDITS_DIR):
            if file.endswith(".xlsm") and not file.endswith(f"{today}.xlsm"):  # Skip today's file if it exists
                xlsm_path = os.path.join(DAILY_VEHICLE_AUDITS_DIR, file)
                xlsx_path = os.path.join(DAILY_VEHICLE_AUDITS_DIR, file.replace(".xlsm", ".xlsx"))
                
                try:
                    # Read with openpyxl to remove any macros
                    wb = openpyxl.load_workbook(xlsm_path, keep_vba=False)
                    wb.save(xlsx_path)
                    logger.info(f"Converted {xlsm_path} to {xlsx_path}")
                    
                    # Remove the original file if conversion successful
                    os.remove(xlsm_path)
                    logger.debug(f"Removed original file {xlsm_path}")
                    vehicle_converted += 1
                except Exception as e:
                    logger.error(f"Error converting {xlsm_path}: {str(e)}")
        
        logger.info(f"Converted {operator_converted} operator and {vehicle_converted} vehicle XLSM files to XLSX")
        
        return operator_success and vehicle_success
        
    except Exception as e:
        logger.error(f"Error updating daily audits: {str(e)}")
        return False

def create_json_data():
    """Create consolidated JSON data file for the dashboard"""
    try:
        # Get all processed CSV files
        vehicle_files = sorted(glob.glob(os.path.join(PROCESSED_VEHICLE_DIR, "*.csv")))
        operator_files = sorted(glob.glob(os.path.join(PROCESSED_OPERATOR_DIR, "*.csv")))
        
        if not vehicle_files or not operator_files:
            logger.error("No processed CSV files found, skipping JSON generation")
            return False
        
        # Use the most recent files
        latest_vehicle_file = vehicle_files[-1]
        latest_operator_file = operator_files[-1]
        
        logger.info(f"Using vehicle file: {latest_vehicle_file}")
        logger.info(f"Using operator file: {latest_operator_file}")
        
        try:
            # Read CSV files
            vehicle_df = pd.read_csv(latest_vehicle_file)
            operator_df = pd.read_csv(latest_operator_file)
            
            # Debug information
            logger.debug(f"Read {len(vehicle_df)} vehicle records and {len(operator_df)} operator records")
            logger.debug(f"Vehicle columns: {vehicle_df.columns.tolist()}")
            logger.debug(f"First 3 vehicle records:\n{vehicle_df.head(3)}")
            
            # Handle the case where FleetStatus column is missing
            if "FleetStatus" not in vehicle_df.columns:
                logger.error("FleetStatus column missing from vehicle data")
                # Create a placeholder
                vehicle_df["FleetStatus"] = "UNKNOWN"
                
            # Get unique divisions and providers
            # Use list comprehension with explicit string conversion to avoid type issues
            divisions = sorted([str(div) for div in set(vehicle_df["Division"].unique()) | set(operator_df["Division"].unique())])
            providers = sorted([str(prov) for prov in set(vehicle_df["Provider"].unique()) | set(operator_df["Provider"].unique())])
            
            logger.debug(f"Found {len(divisions)} unique divisions and {len(providers)} unique providers")
            
            # Extract date from filename (format: YYYYMMDD_vehicles.csv)
            date_str = os.path.basename(latest_vehicle_file).split("_")[0]
            formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
            
            # Get existing consolidated data or create new structure
            reports_dir = os.path.join(PROJECT_ROOT, "reports")
            ensure_dir_exists(reports_dir)
            consolidated_data_path = os.path.join(reports_dir, "consolidated_dashboard_data.json")
            
            if os.path.exists(consolidated_data_path):
                logger.info(f"Loading existing consolidated data from {consolidated_data_path}")
                try:
                    with open(consolidated_data_path, "r") as f:
                        consolidated_data = json.load(f)
                except Exception as e:
                    logger.warning(f"Error loading existing consolidated data: {str(e)}")
                    # Create new structure if loading fails
                    consolidated_data = {
                        "metadata": {
                            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "dates": [],
                            "divisions": divisions,
                            "providers": providers
                        },
                        "operators": {},
                        "vehicles": {}
                    }
            else:
                logger.info("Creating new consolidated data structure")
                consolidated_data = {
                    "metadata": {
                        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "dates": [],
                        "divisions": divisions,
                        "providers": providers
                    },
                    "operators": {},
                    "vehicles": {}
                }
            
            # Update metadata
            consolidated_data["metadata"]["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Add/update providers
            consolidated_data["metadata"]["providers"] = sorted(list(set(consolidated_data["metadata"]["providers"]) | set(providers)))
            
            # Add/update divisions
            consolidated_data["metadata"]["divisions"] = sorted(list(set(consolidated_data["metadata"]["divisions"]) | set(divisions)))
            
            # Add date to dates list if not already present
            if formatted_date not in consolidated_data["metadata"]["dates"]:
                consolidated_data["metadata"]["dates"].append(formatted_date)
                consolidated_data["metadata"]["dates"].sort()
            
            # Process operator data
            operator_status_counts = {str(k): int(v) for k, v in operator_df["OperatorStatus"].value_counts().to_dict().items()}
            operator_provider_counts = {str(k): int(v) for k, v in operator_df["Provider"].value_counts().to_dict().items()}
            
            consolidated_data["operators"][formatted_date] = {
                "total": int(len(operator_df)),
                "divisions": {},
                "status_counts": operator_status_counts,
                "provider_counts": operator_provider_counts
            }
            
            # Process operator data by division
            for division in divisions:
                division_df = operator_df[operator_df["Division"] == division] if "Division" in operator_df.columns else pd.DataFrame()
                
                if not division_df.empty:
                    division_status_counts = {str(k): int(v) for k, v in division_df["OperatorStatus"].value_counts().to_dict().items()}
                    division_provider_counts = {str(k): int(v) for k, v in division_df["Provider"].value_counts().to_dict().items()}
                    
                    consolidated_data["operators"][formatted_date]["divisions"][division] = {
                        "total": int(len(division_df)),
                        "status_counts": division_status_counts,
                        "provider_counts": division_provider_counts
                    }
                else:
                    consolidated_data["operators"][formatted_date]["divisions"][division] = {
                        "total": 0,
                        "status_counts": {},
                        "provider_counts": {}
                    }
            
            
            # Process detailed operator provider data
            consolidated_data = process_provider_data(operator_df, "operator", formatted_date, consolidated_data)

            # Process vehicle data
            vehicle_status_counts = {str(k): int(v) for k, v in vehicle_df["FleetStatus"].value_counts().to_dict().items()}
            vehicle_provider_counts = {str(k): int(v) for k, v in vehicle_df["Provider"].value_counts().to_dict().items()}
            
            consolidated_data["vehicles"][formatted_date] = {
                "total": int(len(vehicle_df)),
                "divisions": {},
                "status_counts": vehicle_status_counts,
                "provider_counts": vehicle_provider_counts
            }
            
            # Process vehicle data by division
            for division in divisions:
                division_df = vehicle_df[vehicle_df["Division"] == division] if "Division" in vehicle_df.columns else pd.DataFrame()
                
                if not division_df.empty:
                    division_status_counts = {str(k): int(v) for k, v in division_df["FleetStatus"].value_counts().to_dict().items()}
                    division_provider_counts = {str(k): int(v) for k, v in division_df["Provider"].value_counts().to_dict().items()}
                    
                    consolidated_data["vehicles"][formatted_date]["divisions"][division] = {
                        "total": int(len(division_df)),
                        "status_counts": division_status_counts,
                        "provider_counts": division_provider_counts
                    }
                else:
                    consolidated_data["vehicles"][formatted_date]["divisions"][division] = {
                        "total": 0,
                        "status_counts": {},
                        "provider_counts": {}
                    }
            
            # Save consolidated dashboard data
            with open(consolidated_data_path, "w") as f:
                json.dump(consolidated_data, f, indent=2)
            
            logger.info(f"Saved consolidated dashboard data to {consolidated_data_path}")
            
            # For backwards compatibility, also create legacy files
            create_legacy_dashboard_files(consolidated_data, formatted_date, reports_dir)
            
            return True
            
        except Exception as e:
            import traceback
            logger.error(f"Error processing CSV data for JSON: {str(e)}")
            logger.error(traceback.format_exc())
            return False
            
    except Exception as e:
        import traceback
        logger.error(f"Error creating JSON data: {str(e)}")
        logger.error(traceback.format_exc())
        return False
        
def create_legacy_dashboard_files(consolidated_data, current_date, reports_dir):
    """Create legacy dashboard files for backwards compatibility"""
    try:
        logger.info("Creating legacy dashboard files for backwards compatibility")
        
        # Extract data for operator_data.json
        if current_date in consolidated_data["operators"]:
            operator_data = {
                "date": current_date,
                "total_operators": consolidated_data["operators"][current_date]["total"],
                "status_counts": consolidated_data["operators"][current_date]["status_counts"],
                "division_counts": {div: data["total"] for div, data in consolidated_data["operators"][current_date]["divisions"].items()},
                "provider_counts": consolidated_data["operators"][current_date]["provider_counts"]
            }
            
            operator_json_path = os.path.join(reports_dir, "operator_data.json")
            with open(operator_json_path, "w") as f:
                json.dump(operator_data, f, indent=2)
            
            logger.info(f"Saved legacy operator data to {operator_json_path}")
        
        # Extract data for vehicle_data.json
        if current_date in consolidated_data["vehicles"]:
            vehicle_data = {
                "date": current_date,
                "total_vehicles": consolidated_data["vehicles"][current_date]["total"],
                "status_counts": consolidated_data["vehicles"][current_date]["status_counts"],
                "division_counts": {div: data["total"] for div, data in consolidated_data["vehicles"][current_date]["divisions"].items()},
                "provider_counts": consolidated_data["vehicles"][current_date]["provider_counts"]
            }
            
            vehicle_json_path = os.path.join(reports_dir, "vehicle_data.json")
            with open(vehicle_json_path, "w") as f:
                json.dump(vehicle_data, f, indent=2)
            
            logger.info(f"Saved legacy vehicle data to {vehicle_json_path}")
        
        # Create dashboard_data.json with time series data
        dashboard_data = {
            "providers": consolidated_data["metadata"]["providers"],
            "divisions": consolidated_data["metadata"]["divisions"],
            "current_stats": {
                "date": current_date,
                "total_vehicles": consolidated_data["vehicles"].get(current_date, {}).get("total", 0),
                "total_operators": consolidated_data["operators"].get(current_date, {}).get("total", 0),
                "status_counts": consolidated_data["vehicles"].get(current_date, {}).get("status_counts", {}),
                "operator_status_counts": consolidated_data["operators"].get(current_date, {}).get("status_counts", {}),
                "division_vehicle_counts": {div: data["total"] for div, data in consolidated_data["vehicles"].get(current_date, {}).get("divisions", {}).items()},
                "division_operator_counts": {div: data["total"] for div, data in consolidated_data["operators"].get(current_date, {}).get("divisions", {}).items()}
            },
            "time_series": {
                "dates": consolidated_data["metadata"]["dates"],
                "status_counts": {},
                "division_counts": {}
            }
        }
        
        # Populate time series status counts for each date
        all_statuses = set()
        for date in consolidated_data["metadata"]["dates"]:
            if date in consolidated_data["vehicles"]:
                all_statuses.update(consolidated_data["vehicles"][date]["status_counts"].keys())
        
        for status in all_statuses:
            dashboard_data["time_series"]["status_counts"][status] = []
            for date in consolidated_data["metadata"]["dates"]:
                count = 0
                if date in consolidated_data["vehicles"]:
                    count = consolidated_data["vehicles"][date]["status_counts"].get(status, 0)
                dashboard_data["time_series"]["status_counts"][status].append(count)
        
        # Populate time series division counts
        for division in consolidated_data["metadata"]["divisions"]:
            dashboard_data["time_series"]["division_counts"][division] = []
            for date in consolidated_data["metadata"]["dates"]:
                count = 0
                if date in consolidated_data["vehicles"]:
                    if division in consolidated_data["vehicles"][date]["divisions"]:
                        count = consolidated_data["vehicles"][date]["divisions"][division]["total"]
                dashboard_data["time_series"]["division_counts"][division].append(count)
        
        dashboard_json_path = os.path.join(reports_dir, "dashboard_data.json")
        with open(dashboard_json_path, "w") as f:
            json.dump(dashboard_data, f, indent=2)
        
        logger.info(f"Saved legacy dashboard data to {dashboard_json_path}")
        
        return True
        
    except Exception as e:
        import traceback
        logger.error(f"Error creating legacy dashboard files: {str(e)}")
        logger.error(traceback.format_exc())
        return False

def copy_logo_to_reports():
    """Copy the orion-logo.svg file to the reports directory"""
    try:
        logo_src = os.path.join(PROJECT_ROOT, "misc", "orion-logo.svg")
        logo_dst = os.path.join(PROJECT_ROOT, "reports", "orion-logo.svg")
        
        if os.path.exists(logo_src):
            shutil.copy2(logo_src, logo_dst)
            logger.info(f"Copied orion-logo.svg to reports directory")
        else:
            logger.warning(f"orion-logo.svg not found in {PROJECT_ROOT}/misc")
        
        # Copy PDF client JS to reports directory
        pdf_src = os.path.join(PROJECT_ROOT, "misc", "pdf_client_only.js")
        pdf_dst = os.path.join(PROJECT_ROOT, "reports", "pdf_client_only.js")
        try:
            if os.path.exists(pdf_src):
                shutil.copy2(pdf_src, pdf_dst)
                logger.info(f"Copied pdf_client_only.js to reports directory")
            else:
                logger.warning(f"pdf_client_only.js not found in {PROJECT_ROOT}/misc")
        except Exception as e:
            logger.error(f"Error copying PDF client JS: {str(e)}")
        
        return True
    except Exception as e:
        logger.error(f"Error copying logo: {str(e)}")
        return False

def main():
    """Main function to run the entire audit processing workflow"""
    logger.info("Starting audit processing workflow...")
    
    # Log system information
    logger.info(f"Python version: {sys.version}")
    logger.info(f"Running on: {os.name} platform")
    logger.info(f"Current directory: {os.getcwd()}")
    logger.info(f"Script location: {PROJECT_ROOT}")
    
    success = True
    
    # Step 1: Copy and rename files
    logger.info("STEP 1: Copy and rename files")
    if not copy_and_rename_files():
        logger.error("Failed to copy and rename files")
        success = False
    
    # Step 2: Update daily audits
    logger.info("STEP 2: Update daily audits")
    if not update_daily_audits():
        logger.error("Failed to update daily audits")
        success = False
    
    # Step 3: Create CSV files
    logger.info("STEP 3: Create CSV files")
    if not create_csv_files():
        logger.error("Failed to create CSV files")
        success = False
    
    # Step 4: Create JSON data for dashboard
    logger.info("STEP 4: Create JSON data for dashboard")
    if not create_json_data():
        logger.error("Failed to create JSON data")
        success = False
    
    # Step 4.5: Copy logo to reports directory
    logger.info("Copying logo to reports directory")
    copy_logo_to_reports()
    
    # Copy PDF client JS to reports directory
    pdf_src = os.path.join(PROJECT_ROOT, "misc", "pdf_client_only.js")
    pdf_dst = os.path.join(PROJECT_ROOT, "reports", "pdf_client_only.js")
    try:
        if os.path.exists(pdf_src):
            shutil.copy2(pdf_src, pdf_dst)
            logger.info(f"Copied pdf_client_only.js to reports directory")
        else:
            logger.warning(f"pdf_client_only.js not found in {PROJECT_ROOT}/misc")
    except Exception as e:
        logger.error(f"Error copying PDF client JS: {str(e)}")
    
    # Step 5: Note that update_dashboard_with_historical_data.py is no longer needed 
    # as we're maintaining a consolidated JSON structure directly
    logger.info("STEP 5: Consolidated JSON data has been created")
    logger.info("Historical data is now maintained directly in the consolidated_dashboard_data.json file")
    
    # For backwards compatibility, we can still run the historical data update script
    # if requested via a command-line argument
    if "--with-historical-update" in sys.argv:
        try:
            logger.info("Running update_dashboard_with_historical_data.py as requested...")
            import update_dashboard_with_historical_data
            update_dashboard_with_historical_data.main()
            logger.info("Historical data update completed successfully!")
        except Exception as e:
            import traceback
            logger.error(f"Error updating historical data: {str(e)}")
            logger.error(traceback.format_exc())
            success = False
    
    # Step 6: Generate the standalone dashboard
    logger.info("STEP 6: Generating standalone dashboard")
    try:
        # Check if the generate_standalone_dashboard.py script exists
        standalone_script = os.path.join(PROJECT_ROOT, "generate_standalone_dashboard.py")
        if os.path.exists(standalone_script):
            logger.info("Running generate_standalone_dashboard.py...")
            import generate_standalone_dashboard
            generate_result = generate_standalone_dashboard.main()
            if generate_result == 0:
                logger.info("Standalone dashboard generated successfully!")
            else:
                logger.warning("Standalone dashboard generation completed with warnings or errors.")
        else:
            logger.warning("generate_standalone_dashboard.py not found, skipping standalone dashboard generation")
    except Exception as e:
        import traceback
        logger.error(f"Error generating standalone dashboard: {str(e)}")
        logger.error(traceback.format_exc())
        # Don't fail the whole process if standalone generation fails
        
    # Skip Step 7: Don't start dashboard server (we'll handle this separately)
    logger.info("STEP 7: Skipping dashboard server start (handled separately)")
    logger.info("Dashboard is available at reports/index.html (open in your browser)")
    logger.info("Standalone dashboard is available at standalone_dashboard.html (open directly in browser, no server needed)")
    logger.info("The dashboard data files in reports/ directory:")
    
    # Print available data files
    reports_dir = os.path.join(PROJECT_ROOT, "reports")
    json_files = [f for f in os.listdir(reports_dir) if f.endswith('.json')]
    
    for file in json_files:
        file_path = os.path.join(reports_dir, file)
        file_size = os.path.getsize(file_path)
        logger.info(f" - {file}: {file_size} bytes")
    
    if success:
        logger.info("Audit processing workflow completed successfully!")
        logger.info("Dashboard files are ready in the reports/ directory")
        logger.info("To view the dashboard, open reports/index.html in your browser")
    else:
        logger.warning("Audit processing workflow completed with errors. Check the log for details.")
    
    # Log file location for reference
    logger.info(f"Full log saved to: {log_file}")
    
    return 0 if success else 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code) 