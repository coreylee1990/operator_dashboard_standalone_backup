#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Update Dashboard with Historical Data
======================================

This script consolidates all dashboard data into a single comprehensive JSON file
that includes both operators and vehicles data, organized by date and division.

USAGE:
    python3 update_dashboard_with_historical_data.py
"""

import os
import json
import glob
import pandas as pd
from datetime import datetime

# Directory paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
PROCESSED_DIR = os.path.join(PROJECT_ROOT, "Files", "processed")
OPERATORS_DIR = os.path.join(PROCESSED_DIR, "operators")
VEHICLES_DIR = os.path.join(PROCESSED_DIR, "vehicles")
REPORTS_DIR = os.path.join(PROJECT_ROOT, "reports")
DASHBOARD_DATA_PATH = os.path.join(REPORTS_DIR, "consolidated_dashboard_data.json")

# Division name mappings (same as in process_audit_files.py)
FLEET_TO_DIVISION = {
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

OPERATOR_TO_DIVISION = {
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

def format_date(date_str):
    """Format date string (YYYYMMDD) to a more readable format (YYYY-MM-DD)"""
    if len(date_str) == 8:
        return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
    return date_str

def load_csv_data(file_path):
    """Load data from a CSV file"""
    print(f"Loading data from {os.path.basename(file_path)}")
    try:
        df = pd.read_csv(file_path)
        return df
    except Exception as e:
        print(f"Error loading {file_path}: {str(e)}")
        return None

def collect_all_dates():
    """Collect all available dates from the CSV files"""
    dates = set()
    
    # Collect dates from vehicle files
    vehicle_files = glob.glob(os.path.join(VEHICLES_DIR, "*.csv"))
    for file in vehicle_files:
        date_str = os.path.basename(file).split('_')[0]
        dates.add(format_date(date_str))
    
    # Collect dates from operator files
    operator_files = glob.glob(os.path.join(OPERATORS_DIR, "*.csv"))
    for file in operator_files:
        date_str = os.path.basename(file).split('_')[0]
        dates.add(format_date(date_str))
    
    # Sort dates
    sorted_dates = sorted(list(dates))
    print(f"Found {len(sorted_dates)} unique dates: {sorted_dates}")
    return sorted_dates

def get_all_divisions():
    """Get all unique divisions from both operators and vehicles data"""
    all_divisions = set(OPERATOR_TO_DIVISION.values()) | set(FLEET_TO_DIVISION.values())
    return sorted(list(all_divisions))

def process_data_files():
    """Process all data files and return consolidated data"""
    all_divisions = get_all_divisions()
    all_providers = set()
    all_dates = collect_all_dates()
    
    # Initialize consolidated data structure
    consolidated_data = {
        "metadata": {
            "dates": sorted(all_dates),
            "divisions": sorted(all_divisions),
            "providers": []
        },
        "operators": {},
        "vehicles": {},
        "individual_operators": {},  # New structure for individual operator data
        "individual_vehicles": {}    # New structure for individual vehicle data
    }
    
    # Create empty structure for the new detailed files
    detailed_data = {
        "metadata": {
            "dates": sorted(all_dates),
            "divisions": sorted(all_divisions),
            "providers": []
        },
        "operators": {},
        "vehicles": {}
    }
    
    print("\nProcessing operator files...")
    operator_files = glob.glob(os.path.join(OPERATORS_DIR, "*.csv"))
    operator_files.sort()
    
    for file in operator_files:
        date_str = os.path.basename(file).split('_')[0]
        formatted_date = format_date(date_str)
        
        df = load_csv_data(file)
        if df is None:
            continue
        
        if formatted_date not in consolidated_data["operators"]:
            consolidated_data["operators"][formatted_date] = {
                "total": len(df),
                "divisions": {},
                "status_counts": df["OperatorStatus"].value_counts().to_dict(),
                "provider_counts": df["Provider"].value_counts().to_dict(),
                "provider_status_counts": {} # New structure to hold status by provider
            }
        
        # Store individual operator data
        if formatted_date not in detailed_data["operators"]:
            detailed_data["operators"][formatted_date] = []
            
        # Convert DataFrame to list of dictionaries for individual operators
        operator_records = df.to_dict(orient='records')
        detailed_data["operators"][formatted_date] = operator_records
        
        # Update providers list
        if "Provider" in df.columns:
            providers = df["Provider"].dropna().unique()
            all_providers.update(providers)
            
            # Create provider-specific status breakdowns
            provider_status = {}
            for provider in providers:
                provider_df = df[df["Provider"] == provider]
                if not provider_df.empty:
                    provider_status[provider] = {
                        "total": len(provider_df),
                        "status_counts": provider_df["OperatorStatus"].value_counts().to_dict()
                    }
            consolidated_data["operators"][formatted_date]["provider_status_counts"] = provider_status
        
        # Process by division
        for division in all_divisions:
            division_df = df[df["Division"] == division] if "Division" in df.columns else pd.DataFrame()
            
            if not division_df.empty:
                consolidated_data["operators"][formatted_date]["divisions"][division] = {
                    "total": len(division_df),
                    "status_counts": division_df["OperatorStatus"].value_counts().to_dict() if "OperatorStatus" in division_df.columns else {},
                    "provider_counts": division_df["Provider"].value_counts().to_dict() if "Provider" in division_df.columns else {}
                }
            else:
                consolidated_data["operators"][formatted_date]["divisions"][division] = {
                    "total": 0,
                    "status_counts": {},
                    "provider_counts": {}
                }
    
    # Process vehicle files
    print("\nProcessing vehicle files...")
    vehicle_files = glob.glob(os.path.join(VEHICLES_DIR, "*.csv"))
    vehicle_files.sort()
    
    for file in vehicle_files:
        date_str = os.path.basename(file).split('_')[0]
        formatted_date = format_date(date_str)
        
        df = load_csv_data(file)
        if df is None:
            continue
        
        if formatted_date not in consolidated_data["vehicles"]:
            consolidated_data["vehicles"][formatted_date] = {
                "total": len(df),
                "divisions": {},
                "status_counts": df["FleetStatus"].value_counts().to_dict() if "FleetStatus" in df.columns else {},
                "provider_counts": df["Provider"].value_counts().to_dict() if "Provider" in df.columns else {},
                "provider_status_counts": {} # New structure to hold status by provider
            }
        
        # Store individual vehicle data
        if formatted_date not in detailed_data["vehicles"]:
            detailed_data["vehicles"][formatted_date] = []
            
        # Convert DataFrame to list of dictionaries for individual vehicles
        vehicle_records = df.to_dict(orient='records')
        detailed_data["vehicles"][formatted_date] = vehicle_records
        
        # Update providers list
        if "Provider" in df.columns:
            providers = df["Provider"].dropna().unique()
            all_providers.update(providers)
            
            # Create provider-specific status breakdowns
            provider_status = {}
            for provider in providers:
                provider_df = df[df["Provider"] == provider]
                if not provider_df.empty:
                    provider_status[provider] = {
                        "total": len(provider_df),
                        "status_counts": provider_df["FleetStatus"].value_counts().to_dict()
                    }
            consolidated_data["vehicles"][formatted_date]["provider_status_counts"] = provider_status
            
        # Process by division
        for division in all_divisions:
            division_df = df[df["Division"] == division] if "Division" in df.columns else pd.DataFrame()
            
            if not division_df.empty:
                consolidated_data["vehicles"][formatted_date]["divisions"][division] = {
                    "total": len(division_df),
                    "status_counts": division_df["FleetStatus"].value_counts().to_dict() if "FleetStatus" in division_df.columns else {},
                    "provider_counts": division_df["Provider"].value_counts().to_dict() if "Provider" in division_df.columns else {}
                }
            else:
                consolidated_data["vehicles"][formatted_date]["divisions"][division] = {
                    "total": 0,
                    "status_counts": {},
                    "provider_counts": {}
                }
    
    # Update metadata with providers list
    consolidated_data["metadata"]["providers"] = sorted(list(all_providers))
    detailed_data["metadata"]["providers"] = sorted(list(all_providers))
    
    # Save the detailed data with individual records
    save_detailed_data(detailed_data)
    
    return consolidated_data

def save_detailed_data(detailed_data):
    """Save the detailed data with individual operator and vehicle records"""
    DETAILED_DATA_PATH = os.path.join(REPORTS_DIR, "detailed_records.json")
    
    try:
        print("\nSaving detailed operator and vehicle data...")
        with open(DETAILED_DATA_PATH, 'w') as f:
            json.dump(detailed_data, f, indent=2)
        print(f"Saved detailed data to {DETAILED_DATA_PATH}")
        
        # Create separate files for the latest date for easier access
        latest_date = detailed_data["metadata"]["dates"][-1] if detailed_data["metadata"]["dates"] else ""
        
        if latest_date and latest_date in detailed_data["operators"]:
            LATEST_OPERATORS_PATH = os.path.join(REPORTS_DIR, "latest_operators.json")
            with open(LATEST_OPERATORS_PATH, 'w') as f:
                json.dump({
                    "date": latest_date,
                    "operators": detailed_data["operators"][latest_date]
                }, f, indent=2)
            print(f"Saved latest operators to {LATEST_OPERATORS_PATH}")
            
        if latest_date and latest_date in detailed_data["vehicles"]:
            LATEST_VEHICLES_PATH = os.path.join(REPORTS_DIR, "latest_vehicles.json")
            with open(LATEST_VEHICLES_PATH, 'w') as f:
                json.dump({
                    "date": latest_date,
                    "vehicles": detailed_data["vehicles"][latest_date]
                }, f, indent=2)
            print(f"Saved latest vehicles to {LATEST_VEHICLES_PATH}")
    
    except Exception as e:
        print(f"Error saving detailed data: {str(e)}")

def save_dashboard_data(consolidated_data):
    """Save the consolidated dashboard data to JSON file"""
    with open(DASHBOARD_DATA_PATH, "w") as f:
        json.dump(consolidated_data, f, indent=2)
    print(f"Saved consolidated dashboard data to {DASHBOARD_DATA_PATH}")
    
    # Also create legacy dashboard data files for backwards compatibility
    create_legacy_dashboard_files(consolidated_data)

def create_legacy_dashboard_files(consolidated_data):
    """Create legacy dashboard data files for backwards compatibility"""
    # For backwards compatibility, also maintain the original files
    
    # Get the latest date
    latest_date = consolidated_data["metadata"]["dates"][-1] if consolidated_data["metadata"]["dates"] else ""
    
    # Extract data for operator_data.json
    if latest_date in consolidated_data["operators"]:
        operator_data = {
            "date": latest_date,
            "total_operators": consolidated_data["operators"][latest_date]["total"],
            "status_counts": consolidated_data["operators"][latest_date]["status_counts"],
            "division_counts": {div: data["total"] for div, data in consolidated_data["operators"][latest_date]["divisions"].items()},
            "provider_counts": consolidated_data["operators"][latest_date]["provider_counts"]
        }
        
        with open(os.path.join(REPORTS_DIR, "operator_data.json"), "w") as f:
            json.dump(operator_data, f, indent=2)
        print("Created legacy operator_data.json for backwards compatibility")
    
    # Extract data for vehicle_data.json
    if latest_date in consolidated_data["vehicles"]:
        vehicle_data = {
            "date": latest_date,
            "total_vehicles": consolidated_data["vehicles"][latest_date]["total"],
            "status_counts": consolidated_data["vehicles"][latest_date]["status_counts"],
            "division_counts": {div: data["total"] for div, data in consolidated_data["vehicles"][latest_date]["divisions"].items()},
            "provider_counts": consolidated_data["vehicles"][latest_date]["provider_counts"]
        }
        
        with open(os.path.join(REPORTS_DIR, "vehicle_data.json"), "w") as f:
            json.dump(vehicle_data, f, indent=2)
        print("Created legacy vehicle_data.json for backwards compatibility")
    
    # Create dashboard_data.json with time series data
    dashboard_data = {
        "providers": consolidated_data["metadata"]["providers"],
        "divisions": consolidated_data["metadata"]["divisions"],
        "current_stats": {
            "date": latest_date,
            "total_vehicles": consolidated_data["vehicles"].get(latest_date, {}).get("total", 0),
            "total_operators": consolidated_data["operators"].get(latest_date, {}).get("total", 0),
            "status_counts": consolidated_data["vehicles"].get(latest_date, {}).get("status_counts", {}),
            "operator_status_counts": consolidated_data["operators"].get(latest_date, {}).get("status_counts", {}),
            "division_vehicle_counts": {div: data["total"] for div, data in consolidated_data["vehicles"].get(latest_date, {}).get("divisions", {}).items()},
            "division_operator_counts": {div: data["total"] for div, data in consolidated_data["operators"].get(latest_date, {}).get("divisions", {}).items()}
        },
        "time_series": {
            "dates": consolidated_data["metadata"]["dates"],
            "status_counts": {},
            "division_counts": {}
        }
    }
    
    # Populate time series status counts
    for status in set().union(*[consolidated_data["vehicles"].get(date, {}).get("status_counts", {}).keys() for date in consolidated_data["metadata"]["dates"]]):
        dashboard_data["time_series"]["status_counts"][status] = [
            consolidated_data["vehicles"].get(date, {}).get("status_counts", {}).get(status, 0) 
            for date in consolidated_data["metadata"]["dates"]
        ]
    
    # Populate time series division counts
    for division in consolidated_data["metadata"]["divisions"]:
        dashboard_data["time_series"]["division_counts"][division] = [
            consolidated_data["vehicles"].get(date, {}).get("divisions", {}).get(division, {}).get("total", 0)
            for date in consolidated_data["metadata"]["dates"]
        ]
    
    with open(os.path.join(REPORTS_DIR, "dashboard_data.json"), "w") as f:
        json.dump(dashboard_data, f, indent=2)
    print("Created legacy dashboard_data.json for backwards compatibility")

def main():
    print("Updating dashboard with consolidated historical data...")
    
    # Process all data files
    consolidated_data = process_data_files()
    
    # Save consolidated data
    save_dashboard_data(consolidated_data)
    
    print("\nDashboard data consolidated successfully!")
    print(f"- Included {len(consolidated_data['metadata']['dates'])} dates")
    print(f"- Included {len(consolidated_data['metadata']['divisions'])} divisions")
    print(f"- Included {len(consolidated_data['metadata']['providers'])} providers")
    
    print("\nYou can now view the dashboard with the consolidated data structure.")

if __name__ == "__main__":
    main()