"""
Flask web application for the Operator HTML Generator.
This preserves all existing functionality while adding a web interface with loading screen.
"""
from flask import Flask, render_template, jsonify, send_from_directory, request
import os
import sys
import threading
import time
import json
from datetime import datetime
import json

# Add the src directory to the path so we can import from the excel generator
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import all the existing functionality
try:
    # Try relative imports first (for module execution)
    from .main import generate_html_report
    from .html_generator import create_html_report, prepare_template_data
    from .constants import OUTPUT_HTML_DIR, OUTPUT_HTML_PATH, TEMPLATES_DIR, STATIC_DIR
except ImportError:
    # Fall back to absolute imports (for direct execution)
    import main
    import html_generator
    import constants
    generate_html_report = main.generate_html_report
    create_html_report = html_generator.create_html_report
    prepare_template_data = html_generator.prepare_template_data
    OUTPUT_HTML_DIR = constants.OUTPUT_HTML_DIR
    OUTPUT_HTML_PATH = constants.OUTPUT_HTML_PATH
    TEMPLATES_DIR = constants.TEMPLATES_DIR
    STATIC_DIR = constants.STATIC_DIR


app = Flask(__name__, 
           template_folder=TEMPLATES_DIR,
           static_folder=STATIC_DIR)

# Add custom Jinja2 filters that are used in the dashboard template
def strftime_filter(date_obj, format='%Y-%m-%d'):
    """Custom filter for date formatting."""
    if hasattr(date_obj, 'strftime'):
        return date_obj.strftime(format)
    else:
        return str(date_obj)

def to_safe_json(d):
    """Custom filter for JSON serialization with data cleaning."""
    try:
        # Import the clean_for_json function
        from .utils import clean_for_json
        cleaned_data = clean_for_json(d)
        return json.dumps(cleaned_data)
    except ImportError:
        # Fallback if clean_for_json is not available
        return json.dumps(d, default=str)

# Register the custom filters
app.jinja_env.filters['strftime'] = strftime_filter
app.jinja_env.filters['tojson_safe'] = to_safe_json

# Global variable to track generation status
generation_status = {
    'is_running': False,
    'progress': 0,
    'message': '',
    'error': None,
    'html_path': None,
    'last_generated': None
}

def generate_dashboard_async():
    """Generate the dashboard in a background thread with real progress updates."""
    global generation_status
    
    # Callback function to update global status from the generation thread
    def progress_callback(message, percent, sub_step=None):
        generation_status['message'] = message
        generation_status['progress'] = percent
        if sub_step:
            generation_status['sub_step'] = sub_step
        elif 'sub_step' in generation_status:
            del generation_status['sub_step']

    try:
        # Reset status for a new run
        generation_status['is_running'] = True
        generation_status['progress'] = 0
        generation_status['message'] = 'Initializing...'
        generation_status['error'] = None
        generation_status['html_path'] = None
        
        # Actually generate the report, passing the callback
        success = generate_html_report(
            open_browser=False, 
            web_context=True, 
            progress_callback=progress_callback
        )
        
        if success:
            generation_status['html_path'] = OUTPUT_HTML_PATH
            generation_status['last_generated'] = datetime.now().isoformat()
            generation_status['message'] = 'Dashboard generated successfully!'
            generation_status['progress'] = 100
        else:
            generation_status['error'] = 'Failed to generate dashboard'
            generation_status['message'] = 'Generation failed'
            
    except Exception as e:
        generation_status['error'] = str(e)
        generation_status['message'] = f'Error: {str(e)}'
    finally:
        generation_status['is_running'] = False


## Removed duplicate '/' route to resolve endpoint conflict

# Homepage route
@app.route('/home')
def homepage():
    """Homepage with navigation to all dashboard features."""
    return render_template('homepage.html')

# Individual feature pages
@app.route('/operator_dashboard')
def operator_dashboard_page():
    """Operator Dashboard feature page."""
    return render_template('operator_dashboard_page.html')

@app.route('/status_flow')
def status_flow_page():
    """Status Flow Dashboard feature page."""
    return render_template('status_flow_page.html')

@app.route('/excel_reports')
def excel_reports_page():
    """Excel Reports feature page."""
    return render_template('excel_reports_page.html')

@app.route('/data_processing')
def data_processing_page():
    """Data Processing feature page."""
    return render_template('data_processing_page.html')

@app.route('/api/status')
def get_status():
    """API endpoint to get generation status."""
    return jsonify(generation_status)

@app.route('/api/generate', methods=['POST'])
def start_generation():
    """API endpoint to start dashboard generation."""
    global generation_status
    
    if generation_status['is_running']:
        return jsonify({'error': 'Generation already in progress'}), 400
    
    # Start generation in background thread
    thread = threading.Thread(target=generate_dashboard_async)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': 'Generation started'})

@app.route('/api/time_series', methods=['POST'])
def get_filtered_time_series():
    """API endpoint to get filtered time series data."""
    try:
        # Get filter parameters from request
        filters = request.get_json() or {}
        
        print(f"Time Series API: Received filters: {filters}")
        
        # Import required modules
        from operator_excel_generator.data_loader import load_detailed_data
        from operator_excel_generator.data_processor import extract_operator_data
        from .data_preparers.time_series_data import prepare_time_series_data
        from operator_excel_generator.utilities import get_status_color
        
        # Load and process the data
        detailed_data = load_detailed_data()
        if not detailed_data:
            return jsonify({'error': 'Could not load operator data'}), 500
        
        # Extract data
        operator_history, first_appearance, constants, current_operators, removed_operators = extract_operator_data(detailed_data)
        if not operator_history:
            return jsonify({'error': 'Failed to extract operator data'}), 500
        
        # Apply filters to the data
        filtered_operator_history = apply_filters_to_operator_history(operator_history, filters)
        
        # Prepare time series data with filtered data
        time_series_data = prepare_time_series_data(
            filtered_operator_history, 
            {},  # status_analysis - we'll use filtered data
            constants, 
            get_status_color
        )
        
        if time_series_data:
            return jsonify(time_series_data)
        else:
            return jsonify({'error': 'No time series data available'}), 404
            
    except Exception as e:
        import traceback
        print(f"Time Series API Error: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

@app.route('/api/consolidated_data')
def get_consolidated_data():
    """API endpoint to get consolidated dashboard data for trend analysis."""
    try:
        # Use the same data source as the main dashboard - detailed_records.json
        from operator_excel_generator.data_loader import load_detailed_data
        from operator_excel_generator.data_processor import extract_operator_data
        
        # Load the detailed data (same as dashboard)
        detailed_data = load_detailed_data()
        if not detailed_data:
            return jsonify({'error': 'Could not load detailed data'}), 404
        
        # Extract operator history for time series analysis
        operator_history, first_appearance, constants, current_operators, removed_operators = extract_operator_data(detailed_data)
        if not operator_history:
            return jsonify({'error': 'Failed to extract operator data'}), 500
        
        # Convert operator_history to time series format
        time_series_data = convert_operator_history_to_time_series(operator_history)
        
        return jsonify(time_series_data)
        
    except Exception as e:
        import traceback
        print(f"Consolidated Data API Error: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

def convert_operator_history_to_time_series(operator_history):
    """Convert operator history data to time series format for trend analysis."""
    # Group data by date
    date_groups = {}
    
    for operator_id, history in operator_history.items():
        for date, status_info in history.items():
            if date not in date_groups:
                date_groups[date] = {
                    'total': 0,
                    'status_counts': {}
                }
            
            # Count this operator
            date_groups[date]['total'] += 1
            
            # Get status (handle both string and dict formats)
            if isinstance(status_info, dict):
                status = status_info.get('status', 'Unknown')
            else:
                status = status_info
            
            # Count by status
            if status not in date_groups[date]['status_counts']:
                date_groups[date]['status_counts'][status] = 0
            date_groups[date]['status_counts'][status] += 1
    
    # Convert to time series array, sorted by date
    time_series_data = []
    for date in sorted(date_groups.keys()):
        day_data = date_groups[date]
        entry = {
            'date': date,
            'Total': day_data['total'],
            'IN-SERVICE': day_data['status_counts'].get('IN-SERVICE', 0),
            'REGISTRATION': day_data['status_counts'].get('REGISTRATION', 0)
        }
        
        # Add all other statuses
        for status, count in day_data['status_counts'].items():
            if status not in entry:  # Don't overwrite Total, IN-SERVICE, REGISTRATION
                entry[status] = count
        
        time_series_data.append(entry)
    
    print(f"DEBUG: Converted {len(operator_history)} operators to {len(time_series_data)} time series points")
    if time_series_data:
        print(f"DEBUG: First date: {time_series_data[0]['date']}, Total: {time_series_data[0]['Total']}")
        print(f"DEBUG: Last date: {time_series_data[-1]['date']}, Total: {time_series_data[-1]['Total']}")
    
    return time_series_data

def apply_filters_to_operator_history(operator_history, filters):
    """Apply global filters to operator history data."""
    if not filters:
        return operator_history
    
    filtered_history = {}
    
    for operator_name, history in operator_history.items():
        # Get the latest info for this operator
        latest_date = max(history.keys()) if history else None
        if not latest_date:
            continue
            
        latest_info = history[latest_date]
        
        # Apply division filter
        if filters.get('division') and filters['division'] != 'all':
            if latest_info.get('division') != filters['division']:
                continue
        
        # Apply provider filter  
        if filters.get('provider') and filters['provider'] != 'all':
            if latest_info.get('provider') != filters['provider']:
                continue
            
        # Apply status filter
        if filters.get('status') and filters['status'] != 'all':
            if latest_info.get('status') != filters['status']:
                continue
                
        # Apply date range filter
        if filters.get('date_from') or filters.get('date_to'):
            # Check if operator has activity within the date range
            operator_dates = list(history.keys())
            if filters.get('date_from'):
                from_date = datetime.strptime(filters['date_from'], '%Y-%m-%d').date()
                operator_dates = [d for d in operator_dates if d >= from_date]
            if filters.get('date_to'):
                to_date = datetime.strptime(filters['date_to'], '%Y-%m-%d').date()
                operator_dates = [d for d in operator_dates if d <= to_date]
            
            if not operator_dates:
                continue
        
        # If operator passes all filters, include them
        filtered_history[operator_name] = history
    
    print(f"Filtered operators: {len(filtered_history)} / {len(operator_history)}")
    return filtered_history

@app.route('/api/list_files/<directory>')
def list_files_api(directory):
    """API endpoint to list files in various directories."""
    try:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        files = []
        
        if directory == 'reports':
            scan_dir = os.path.join(base_dir, 'reports')
            files = scan_directory(scan_dir, '')
        elif directory == 'processed':
            scan_dir = os.path.join(base_dir, 'Files', 'processed')
            # Scan both operators and vehicles subdirectories
            for subdir in ['operators', 'vehicles']:
                subdir_path = os.path.join(scan_dir, subdir)
                if os.path.exists(subdir_path):
                    files.extend(scan_directory(subdir_path, subdir))
        elif directory == 'audits':
            scan_dir = os.path.join(base_dir, 'Files', 'DailyAudits')
            # Scan both operator and vehicle audit subdirectories
            for subdir in ['OperatorDailyAudits', 'VehicleDailyAudits']:
                subdir_path = os.path.join(scan_dir, subdir)
                if os.path.exists(subdir_path):
                    files.extend(scan_directory(subdir_path, subdir))
        elif directory == 'raw':
            scan_dir = os.path.join(base_dir, 'Files', 'raw_files')
            # Scan both operators and vehicles subdirectories
            for subdir in ['Operators', 'Vehicles']:
                subdir_path = os.path.join(scan_dir, subdir)
                if os.path.exists(subdir_path):
                    files.extend(scan_directory(subdir_path, subdir))
        else:
            return jsonify({'error': 'Invalid directory'}), 400
        
        return jsonify(files)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def scan_directory(directory, relative_path):
    """Helper function to scan a directory and return file information."""
    files = []
    if not os.path.exists(directory):
        return files
    
    for filename in os.listdir(directory):
        file_path = os.path.join(directory, filename)
        if os.path.isfile(file_path):
            stat = os.stat(file_path)
            files.append({
                'name': filename,
                'path': os.path.join(relative_path, filename) if relative_path else filename,
                'size': stat.st_size,
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
            })
    
    return files


# Operator HTML Dashboard
@app.route('/dashboard')
def view_dashboard():
    """Render the dashboard directly through Flask template system with proper web context."""
    try:
        # Import the data loading and processing functions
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
        
        # Load and process the data
        detailed_data = load_detailed_data()
        if not detailed_data:
            return render_template('error.html', error_message="Could not load operator data")
        
        # Extract data
        operator_history, first_appearance, constants, current_operators, removed_operators = extract_operator_data(detailed_data)
        if not operator_history:
            return render_template('error.html', error_message="Failed to extract operator data")
        
        # Get the most recent date in the data
        all_dates = []
        for operator, history in operator_history.items():
            all_dates.extend(history.keys())
        most_recent_date = max(all_dates)
        
        # Get latest operator info
        operator_info = get_latest_operator_info(detailed_data, operator_history)
        
        # Calculate durations
        status_durations = calculate_status_durations(operator_history)
        
        # Identify transitions
        transitions = identify_status_transitions(operator_history)
        
        # Calculate happy path progress
        progress_metrics = calculate_happy_path_progress(operator_history)
        
        # Analyze current and previous statuses
        status_analysis = analyze_current_previous_status(operator_history, first_appearance)
        
        # Calculate stats for active operators
        active_stats = calculate_stats_for_active_operators(operator_history, status_durations, removed_operators)
        
        # Calculate DSA-style status statistics
        dsa_stats, current_status_counts = calculate_dsa_style_status_stats(operator_history, most_recent_date)

        # Calculate risk metrics
        status_risk_metrics = calculate_status_risk_metrics(
            operator_history,
            status_analysis,
            active_stats,
            transitions,
            constants.get('happy_path_positions', {}),
            current_status_counts
        )
        
        # Generate template data with web context
        template_data = prepare_template_data(
            operator_history, operator_info, first_appearance, status_durations,
            transitions, progress_metrics, constants, status_analysis, dsa_stats,
            current_status_counts, removed_operators, current_operators, active_stats, status_risk_metrics,
            web_context=True, progress_callback=None
        )
        
        # Render the operator dashboard template with the data
        return render_template('dashboard.html', **template_data)
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        return render_template('error.html', error_message=f"Error generating dashboard: {str(e)}<br><pre>{error_details}</pre>")


# Alternative route to serve static HTML file (backup)
@app.route('/dashboard_static')
def view_static_dashboard():
    """Serve the static HTML dashboard file (backup method)."""
    if os.path.exists(OUTPUT_HTML_PATH):
        return send_from_directory(OUTPUT_HTML_DIR, 'operator_dashboard.html')
    else:
        return render_template('no_dashboard.html')

# Operator Excel Report Download
@app.route('/download_excel')
def download_excel():
    # Path to the Excel report (regenerate if needed)
    from operator_excel_generator.main import generate_excel_report
    excel_path = os.path.join('reports', 'operator_status_report.xlsx')
    if not os.path.exists(excel_path):
        generate_excel_report()
    if os.path.exists(excel_path):
        return send_from_directory('reports', 'operator_status_report.xlsx', as_attachment=True)
    else:
        return 'Excel report not found', 404

# Download individual files from reports directory
@app.route('/download_file/<filename>')
def download_file(filename):
    """Download individual files from the reports directory."""
    reports_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'reports')
    file_path = os.path.join(reports_dir, filename)
    if os.path.exists(file_path):
        return send_from_directory(reports_dir, filename, as_attachment=True)
    else:
        return f'File {filename} not found', 404

# Download files from various directories
@app.route('/download_file/<directory>/<path:filename>')
def download_file_from_dir(directory, filename):
    """Download files from various directories (reports, processed, audits, raw)."""
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    
    if directory == 'reports':
        file_dir = os.path.join(base_dir, 'reports')
    elif directory == 'processed':
        file_dir = os.path.join(base_dir, 'Files', 'processed')
    elif directory == 'audits':
        file_dir = os.path.join(base_dir, 'Files', 'DailyAudits')
    elif directory == 'raw':
        file_dir = os.path.join(base_dir, 'Files', 'raw_files')
    else:
        return 'Invalid directory', 404
    
    file_path = os.path.join(file_dir, filename)
    if os.path.exists(file_path):
        return send_from_directory(file_dir, filename, as_attachment=True)
    else:
        return f'File {filename} not found', 404

# Status Flow Dashboard
@app.route('/status_flow_dashboard')
def status_flow_dashboard():
    # Path to the new location of the dashboard
    sf_path = os.path.join(os.path.dirname(__file__), '..', 'status_flow_dashboard', 'status_flow_dashboard.html')
    sf_path = os.path.abspath(sf_path)
    if os.path.exists(sf_path):
        return send_from_directory(os.path.dirname(sf_path), 'status_flow_dashboard.html')
    else:
        return 'Status Flow Dashboard not found', 404

# Data Processing (File Upload)
@app.route('/process_data', methods=['POST'])
def process_data():
    vehicle_files = request.files.getlist('vehicle_files')
    operator_files = request.files.getlist('operator_files')
    upload_dir = os.path.join('Files', 'raw_files')
    vehicle_dir = os.path.join(upload_dir, 'Vehicles')
    operator_dir = os.path.join(upload_dir, 'Operators')
    os.makedirs(vehicle_dir, exist_ok=True)
    os.makedirs(operator_dir, exist_ok=True)
    # Save uploaded files
    for f in vehicle_files:
        f.save(os.path.join(vehicle_dir, f.filename))
    for f in operator_files:
        f.save(os.path.join(operator_dir, f.filename))
    # Run the processing script
    import subprocess
    subprocess.run([sys.executable, 'src/process_audit_files.py'])
    return render_template('processing_complete.html')

@app.route('/static/<path:filename>')
def static_files(filename):
    """Serve static files from the operator_html_generator static directory."""
    return send_from_directory(STATIC_DIR, filename)

@app.route('/logo')
def serve_logo():
    """Serve the Orion logo."""
    logo_path = os.path.join(os.path.dirname(__file__), 'orion-logo.svg')
    if os.path.exists(logo_path):
        return send_from_directory(os.path.dirname(__file__), 'orion-logo.svg')
    else:
        # Fallback to misc directory
        misc_logo_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'misc', 'orion-logo.svg')
        if os.path.exists(misc_logo_path):
            return send_from_directory(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'misc'), 'orion-logo.svg')
        else:
            return 'Logo not found', 404

if __name__ == '__main__':
    # Create output directory if it doesn't exist
    os.makedirs(OUTPUT_HTML_DIR, exist_ok=True)
    
    print("Starting Orion Tech Operator Dashboard Web Application...")
    print(f"Dashboard will be available at: http://localhost:5000")
    print(f"Generated HTML will be saved to: {OUTPUT_HTML_DIR}")
    
    app.run(debug=True, host='0.0.0.0', port=5000) 