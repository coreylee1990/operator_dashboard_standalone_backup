"""
Main entry point for the Status Flow Dashboard.
"""

import os
import sys
import webbrowser
from .data.loader import load_detailed_data
from .data.analyzer import analyze_status_transitions
from .templates.html_generator import DashboardHTMLGenerator
from .utils.config import get_config_paths

def main():
    """Main function"""
    # Provide user information if run directly from command line or menu
    print("=" * 60)
    print("Operator Status Dashboard Generator")
    print("This will display a comprehensive dashboard showing operator statuses and transitions.")
    print("=" * 60)
    
    # Load detailed data
    data = load_detailed_data()
    if not data:
        print("Failed to load detailed data. Please run update_dashboard_with_historical_data.py first.")
        return False
    
    # Analyze status transitions with no filters applied initially
    sankey_data = analyze_status_transitions(data)
    
    if not sankey_data:
        print("Failed to analyze status transitions.")
        return False
    
    # Include the original operators data for filtering in the UI
    sankey_data['operators'] = data.get('operators', {})
    
    # Generate HTML file with all visualizations - default to current operators view
    html_generator = DashboardHTMLGenerator()
    html_path = html_generator.generate_dashboard(sankey_data, node_size_mode='current')
    
    # Open in browser automatically
    webbrowser.open(f"file://{os.path.abspath(html_path)}")
    print(f"Opening Operator Status Dashboard in browser...")
    print(f"Dashboard created at: {html_path}")
    print(f"Use the tabs at the top to switch between visualizations.")
    
    return True

def run_from_menu():
    """Run the script from a menu option"""
    success = main()
    # Pause for the menu
    input("\nPress Enter to return to the menu...")
    return success

if __name__ == "__main__":
    success = main()
    # Exit with appropriate code
    sys.exit(0 if success else 1) 