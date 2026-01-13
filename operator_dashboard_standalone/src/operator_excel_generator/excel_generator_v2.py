"""
Excel report generation functions.
"""
import os
from datetime import datetime
from openpyxl import Workbook

from .constants import OUTPUT_EXCEL_PATH, HAPPY_PATH_GROUPS
from .sheets import (
    # ConstantsSheet,
    OperatorsSheet,
    StatusTransitionsSheet,
    StatusAnalysisSheet,
    HappyPathAnalysisSheet,
    TimeSeriesSheet,
    # ChartsSheet
)

def create_excel_report(operator_history, operator_info, first_appearance, status_durations, 
                       transitions, progress_metrics, constants, status_analysis, dsa_stats, 
                       current_status_counts, removed_operators, active_stats=None, status_risk_metrics=None):
    """
    Create the Excel report with all the data.
    
    Args:
        operator_history: Dictionary of operator history
        operator_info: Dictionary with the latest info for each operator
        first_appearance: Dictionary with the first appearance date for each operator
        status_durations: Dictionary with duration information for each operator
        transitions: Dictionary with transition information for each operator
        progress_metrics: Dictionary with happy path progress metrics
        constants: Dictionary with constants (statuses, divisions, providers)
        status_analysis: Dictionary with current/previous status analysis
        dsa_stats: Dictionary with DSA-style status statistics
        current_status_counts: Dictionary with counts of operators currently in each status
        removed_operators: Dictionary with operators that were removed from the most recent data
        active_stats: Dictionary with statistics for active operators (optional, will be calculated if not provided)
        status_risk_metrics: Dictionary with status risk metrics (optional, will be passed to sheets)
        
    Returns:
        Path to the created Excel file
    """
    print("Creating Excel report...")
    # Create a new workbook and remove default sheet
    wb = Workbook()
    default_sheet = wb.active
    wb.remove(default_sheet)
    
    # Use provided active_stats or calculate it if not provided
    if active_stats is None:
        # Import the function directly from the statistics module
        from .statistics import calculate_stats_for_active_operators
        print("No active_stats provided, calculating...")
        active_stats = calculate_stats_for_active_operators(operator_history, status_durations, removed_operators)
    
    # Prepare data for each sheet
    sheet_data = {
        "operator_history": operator_history,
        "operator_info": operator_info,
        "first_appearance": first_appearance,
        "status_durations": status_durations,
        "transitions": transitions,
        "progress_metrics": progress_metrics,
        "constants": constants,
        "status_analysis": status_analysis,
        "active_stats": active_stats,
        "dsa_stats": dsa_stats,
        "current_status_counts": current_status_counts,
        "removed_operators": removed_operators,
        "status_risk_metrics": status_risk_metrics,
        "use_manual_formatting": False,  # Use Excel tables with filters instead of manual formatting
        "remove_gridlines_outside_table": True  # Remove grid lines for all cells outside tables
    }
    
    # First, create the Happy Path Analysis sheet to calculate status progress percentages
    happy_path_sheet_gen = HappyPathAnalysisSheet(wb, sheet_data)
    happy_path_sheet = happy_path_sheet_gen.generate()
    
    # Extract status progress percentages from the Happy Path Analysis sheet
    status_progress_map = {}
    
    # Read the Happy Path Analysis sheet to extract progress percentages by status
    for row in range(2, happy_path_sheet.max_row + 1):
        status_cell = happy_path_sheet.cell(row=row, column=2)
        progress_cell = happy_path_sheet.cell(row=row, column=6)
        
        if status_cell.value and progress_cell.value not in ["", None]:
            status = status_cell.value
            progress = progress_cell.value
            status_progress_map[status] = progress
    
    # Ensure all statuses have a progress value, with 0% for statuses not in the Happy Path
    for status in constants["statuses"]:
        if status not in status_progress_map:
            status_progress_map[status] = 0.0  # Set to 0% for statuses without a progress value
    
    # Add the status progress map to the sheet data
    sheet_data["status_progress_map"] = status_progress_map
    
    # Define sheet tab colors (using standard openpyxl hex colors)
    tab_colors = {
        "Operators": "0070C0",  # Blue
        "Status Transitions": "00B050",  # Green
        "Status Analysis": "7030A0",  # Purple
        "Happy Path Analysis": "FFC000",  # Gold
        "Time Series Analysis": "00B0F0",  # Light Blue
        # "Charts": "795548",     # Brown
        # "Constants": "FF0000"   # Red
    }
    
    # Generate each sheet using the appropriate module (reordered to put Constants last)
    # 1. Operators sheet
    operators_sheet_gen = OperatorsSheet(wb, sheet_data)
    operators_sheet = operators_sheet_gen.generate()
    operators_sheet.sheet_properties.tabColor = tab_colors["Operators"]
    
    # 2. Status Transitions sheet
    transitions_sheet_gen = StatusTransitionsSheet(wb, sheet_data)
    transitions_sheet = transitions_sheet_gen.generate()
    transitions_sheet.sheet_properties.tabColor = tab_colors["Status Transitions"]
    
    # 3. Status Analysis sheet
    status_sheet_gen = StatusAnalysisSheet(wb, sheet_data)
    status_sheet = status_sheet_gen.generate()
    status_sheet.sheet_properties.tabColor = tab_colors["Status Analysis"]
    
    # 4. Happy Path Analysis sheet (already created)
    happy_path_sheet.sheet_properties.tabColor = tab_colors["Happy Path Analysis"]
    
    # 5. Time Series Analysis sheet
    # Create a separate data dict with use_manual_formatting set to true for this sheet
    time_series_data = sheet_data.copy()
    time_series_data["use_manual_formatting"] = True  # Force manual formatting for Time Series sheet to avoid XML corruption
    
    # Get the raw data from data_loader
    from .data_loader import load_detailed_data
    raw_data = load_detailed_data()
    if raw_data:
        time_series_data["raw_data"] = raw_data
        print("Added raw data to time_series_data for direct operator counts")
    else:
        print("Warning: Failed to load raw data for time_series_data")
    
    time_series_sheet_gen = TimeSeriesSheet(wb, time_series_data)
    time_series_sheet = time_series_sheet_gen.generate()
    time_series_sheet.sheet_properties.tabColor = tab_colors["Time Series Analysis"]
    
    # 6. Charts sheet
    # charts_sheet_gen = ChartsSheet(wb, sheet_data)
    # charts_sheet = charts_sheet_gen.generate()
    # charts_sheet.sheet_properties.tabColor = tab_colors["Charts"]
    
    # 7. Constants sheet (last)
    # constants_sheet_gen = ConstantsSheet(wb, sheet_data)
    # constants_sheet = constants_sheet_gen.generate()
    # constants_sheet.sheet_properties.tabColor = tab_colors["Constants"]
    
    # Set global workbook properties to hide gridlines when opened
    for sheet in wb.worksheets:
        sheet.sheet_view.showGridLines = False
    
    # Save the workbook
    os.makedirs(os.path.dirname(OUTPUT_EXCEL_PATH), exist_ok=True)
    wb.save(OUTPUT_EXCEL_PATH)
    
    print(f"Excel report saved to: {OUTPUT_EXCEL_PATH}")
    return OUTPUT_EXCEL_PATH 