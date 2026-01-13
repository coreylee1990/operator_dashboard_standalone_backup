"""
Main module for generating operator Excel reports.
"""
from datetime import datetime
import sys
from .data_loader import load_detailed_data
from .data_processor import (
    extract_operator_data,
    get_latest_operator_info,
    calculate_status_durations,
    identify_status_transitions,
    calculate_happy_path_progress
)
from .statistics import (
    calculate_stats_for_active_operators,
    analyze_current_previous_status,
    calculate_dsa_style_status_stats,
    calculate_status_risk_metrics
)
from .excel_generator_v2 import create_excel_report
from .constants import OUTPUT_EXCEL_PATH

def generate_excel_report():
    """
    Main function to generate the operator status Excel report.
    
    Returns:
        bool: True if successful, False otherwise
    """
    # Load data
    print("Loading detailed data...")
    data = load_detailed_data()
    if not data:
        print("Failed to load data.")
        return False
    
    # Extract data
    print("Extracting operator data...")
    operator_history, first_appearance, constants, current_operators, removed_operators = extract_operator_data(data)
    if not operator_history:
        print("Failed to extract operator data.")
        return False
    
    # Get the most recent date in the data
    print("Analyzing operator history...")
    all_dates = []
    for operator, history in operator_history.items():
        all_dates.extend(history.keys())
    most_recent_date = max(all_dates)
    
    # Get latest operator info
    operator_info = get_latest_operator_info(data, operator_history)
    
    # Calculate durations
    print("Calculating status durations...")
    status_durations = calculate_status_durations(operator_history)
    
    # Identify transitions
    print("Identifying status transitions...")
    transitions = identify_status_transitions(operator_history)
    
    # Calculate happy path progress
    print("Calculating progress metrics...")
    progress_metrics = calculate_happy_path_progress(operator_history)
    
    # Analyze current and previous statuses
    print("Analyzing current and previous statuses...")
    status_analysis = analyze_current_previous_status(operator_history, first_appearance)
    
    # Calculate stats for active operators
    print("Calculating statistics for active operators...")
    active_stats = calculate_stats_for_active_operators(operator_history, status_durations, removed_operators)
    
    # Calculate DSA-style status statistics
    print("Calculating DSA-style status statistics...")
    dsa_stats, current_status_counts = calculate_dsa_style_status_stats(operator_history, most_recent_date)

    # Calculate risk metrics
    print("Calculating risk metrics for statuses...")
    status_risk_metrics = calculate_status_risk_metrics(
        operator_history,
        status_analysis,
        active_stats,
        transitions,
        constants.get('happy_path_positions', {}),
        current_status_counts
    )
    
    # For debugging
    print("Checking skewness/kurtosis/trend values in active stats:")
    for status, stats in active_stats.items():
        if "skewness" in stats and stats["skewness"] is not None:
            print(f"  Status {status}: skewness={stats['skewness']:.2f}, kurtosis={stats.get('kurtosis', 'N/A')}, trend={stats.get('trend', 0):.2f}")
    
    # Generate the Excel report
    print("Creating Excel report...")
    excel_path = create_excel_report(
        operator_history, 
        operator_info, 
        first_appearance,
        status_durations, 
        transitions, 
        progress_metrics, 
        constants, 
        status_analysis, 
        dsa_stats, 
        current_status_counts, 
        removed_operators,
        active_stats=active_stats,
        status_risk_metrics=status_risk_metrics
    )
    
    if excel_path:
        print(f"Success! Excel report available at: {excel_path}")
        return True
    else:
        print("Failed to create Excel report.")
        return False

def main():
    """Entry point for command line execution."""
    success = generate_excel_report()
    # Exit with appropriate code
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main() 