"""
Main module for generating operator HTML reports.
"""
from datetime import datetime
import sys
import os
import webbrowser

# Add the src directory to the path so we can import from the excel generator
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import all data processing functions from the Excel generator
from operator_excel_generator.data_loader import load_detailed_data
from operator_excel_generator.data_processor import (
    extract_operator_data,
    get_latest_operator_info,
    calculate_status_durations,
    identify_status_transitions,
    calculate_happy_path_progress
)
from operator_excel_generator.statistics import (
    calculate_stats_for_active_operators,
    analyze_current_previous_status,
    calculate_dsa_style_status_stats,
    calculate_status_risk_metrics
)

# Import HTML generation functions
from .html_generator import create_html_report


def generate_html_report(open_browser=True, web_context=False, progress_callback=None):
    """
    Main function to generate the operator status HTML report.
    
    This function reuses all the data processing logic from the Excel generator
    and then creates an HTML report instead of an Excel file.
    
    Args:
        open_browser (bool): Whether to automatically open the report in the default browser
        web_context (bool): If True, generate paths for web app serving.
        progress_callback (function): Callback to report progress updates.
    
    Returns:
        bool: True if successful, False otherwise
    """
    def update_progress(message, percent, sub_step=None):
        print(message)
        if progress_callback:
            progress_callback(message, percent, sub_step)

    # Load data (reusing Excel generator's data loader)
    update_progress("Loading detailed data...", 10)
    data = load_detailed_data()
    if not data:
        print("Failed to load data.")
        return False
    
    # Extract data (reusing Excel generator's data processor)
    update_progress("Extracting operator data...", 20)
    operator_history, first_appearance, constants, current_operators, removed_operators = extract_operator_data(data)
    if not operator_history:
        print("Failed to extract operator data.")
        return False
    
    # Get the most recent date in the data
    update_progress("Analyzing operator history...", 30)
    all_dates = []
    for operator, history in operator_history.items():
        all_dates.extend(history.keys())
    most_recent_date = max(all_dates)
    
    # Get latest operator info
    operator_info = get_latest_operator_info(data, operator_history)
    
    # Calculate durations
    update_progress("Calculating status durations...", 40)
    status_durations = calculate_status_durations(operator_history)
    
    # Identify transitions
    update_progress("Identifying status transitions...", 50)
    transitions = identify_status_transitions(operator_history)
    
    # Calculate happy path progress
    update_progress("Calculating progress metrics...", 60)
    progress_metrics = calculate_happy_path_progress(operator_history)
    
    # Analyze current and previous statuses
    update_progress("Analyzing current and previous statuses...", 70)
    status_analysis = analyze_current_previous_status(operator_history, first_appearance)
    
    # Calculate stats for active operators
    update_progress("Calculating statistics for active operators...", 80)
    active_stats = calculate_stats_for_active_operators(operator_history, status_durations, removed_operators)
    
    # Calculate DSA-style status statistics
    update_progress("Calculating DSA-style status statistics...", 90)
    dsa_stats, current_status_counts = calculate_dsa_style_status_stats(operator_history, most_recent_date)

    # Calculate risk metrics
    update_progress("Calculating risk metrics for statuses...", 95)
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
    
    # Generate the HTML report
    update_progress("Creating HTML report...", 95)
    
    # Create a progress callback for HTML generation sub-steps
    def html_progress_callback(message, sub_progress):
        # Map sub-progress (0-100) to final 5% (95-100)
        final_progress = 95 + (sub_progress * 0.05)
        if progress_callback:
            progress_callback(message, final_progress, sub_step=f"HTML Generation: {message}")
    
    html_path = create_html_report(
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
        current_operators,
        active_stats=active_stats,
        status_risk_metrics=status_risk_metrics,
        web_context=web_context,
        progress_callback=html_progress_callback
    )
    
    if html_path:
        print(f"Success! HTML report available at: {html_path}")
        
        # Automatically open in browser if requested
        if open_browser:
            try:
                print("Opening report in your default browser...")
                webbrowser.open(f'file://{os.path.abspath(html_path)}')
                print("✓ Browser opened successfully!")
            except Exception as e:
                print(f"⚠ Could not auto-open browser: {str(e)}")
                print(f"Please manually open: {html_path}")
        
        return True
    else:
        print("Failed to create HTML report.")
        return False


def main():
    """Entry point for command line execution."""
    success = generate_html_report()
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main() 