"""
HTML report generation functions using Jinja2 templates.
"""
import os
import json
import sys
from datetime import datetime
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path

# Add the src directory to the path so we can import from the excel generator
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from .constants import (
    OUTPUT_HTML_DIR, OUTPUT_HTML_PATH, TEMPLATES_DIR,
    BOOTSTRAP_CSS, BOOTSTRAP_JS, DATATABLES_CSS, DATATABLES_JS, DATATABLES_BOOTSTRAP_JS,
    DATATABLES_BUTTONS_CSS, DATATABLES_BUTTONS_JS, DATATABLES_BUTTONS_BOOTSTRAP_JS,
    DATATABLES_BUTTONS_HTML5_JS, DATATABLES_BUTTONS_PRINT_JS,
    DATATABLES_FIXEDCOLUMNS_CSS, DATATABLES_FIXEDCOLUMNS_JS,
    CHARTJS_JS, JQUERY_JS, FONTAWESOME_CSS, RECORDS_PER_PAGE, CHART_COLORS
)

# Import functions from the Excel generator to reuse data processing
from operator_excel_generator.constants import get_status_color
from .data_preparers.smart_table_data import create_status_analysis_table_config
from .data_preparers.transitions_data import create_transitions_table_config
from .data_preparers.happy_path_data import create_happy_path_table_config, create_happy_path_transition_matrix
from .data_preparers.time_series_data import prepare_time_series_data
from .data_preparers.analytics_data import prepare_analytics_data, create_analytics_table_config
from .utils import clean_for_json


def create_html_report(operator_history, operator_info, first_appearance, status_durations, 
                      transitions, progress_metrics, constants, status_analysis, dsa_stats, 
                      current_status_counts, removed_operators, current_operators, active_stats=None, status_risk_metrics=None,
                      web_context=False, progress_callback=None):
    """
    Create the HTML report with all the data using Jinja2 templates.
    
    Args:
        Same as create_excel_report function from excel_generator_v2.py
        web_context (bool): If True, generate paths for web app serving.
        progress_callback (function): Callback to report HTML generation progress.
        
    Returns:
        Path to the created HTML file
    """
    def update_html_progress(message, percent):
        if progress_callback:
            progress_callback(message, percent)
    
    update_html_progress("Initializing template engine", 0)
    print("Creating HTML report...")
    
    # Use provided active_stats or calculate it if not provided
    if active_stats is None:
        # Import the function directly from the statistics module
        from operator_excel_generator.statistics import calculate_stats_for_active_operators
        print("No active_stats provided, calculating...")
        active_stats = calculate_stats_for_active_operators(operator_history, status_durations, removed_operators)
    
    update_html_progress("Setting up template environment", 10)
    # Set up Jinja2 environment
    env = Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        autoescape=select_autoescape(['html', 'xml'])
    )
    
    # Add custom filters
    def strftime_filter(date_obj, format='%Y-%m-%d'):
        """Custom strftime filter for Jinja2"""
        if date_obj is None:
            return ''
        if isinstance(date_obj, str):
            try:
                from datetime import datetime
                # Try to parse the string as a date
                if len(date_obj) == 10 and date_obj.count('-') == 2:  # YYYY-MM-DD format
                    date_obj = datetime.strptime(date_obj, '%Y-%m-%d')
                else:
                    return date_obj  # Return as-is if not a recognizable date format
            except:
                return date_obj  # Return as-is if parsing fails
        
        try:
            return date_obj.strftime(format)
        except:
            return str(date_obj)  # Fallback to string representation
    
    env.filters['strftime'] = strftime_filter
    
    # Add a custom JSON filter to the environment for cleaning data
    def to_safe_json(d):
        cleaned_data = clean_for_json(d)
        return json.dumps(cleaned_data)
    
    env.filters['tojson_safe'] = to_safe_json

    update_html_progress("Preparing template data", 30)
    # Prepare data for templates
    template_data = prepare_template_data(
        operator_history, operator_info, first_appearance, status_durations,
        transitions, progress_metrics, constants, status_analysis, dsa_stats,
        current_status_counts, removed_operators, current_operators, active_stats, status_risk_metrics,
        web_context=web_context, progress_callback=update_html_progress
    )
    
    update_html_progress("Loading dashboard template", 80)
    # Load the main dashboard template
    template = env.get_template('dashboard.html')
    
    update_html_progress("Rendering HTML content", 90)
    # Render the template
    html_content = template.render(**template_data)
    
    update_html_progress("Creating output directory", 95)
    # Create output directory if it doesn't exist
    os.makedirs(OUTPUT_HTML_DIR, exist_ok=True)
    
    update_html_progress("Writing HTML file", 98)
    # Write the HTML file
    with open(OUTPUT_HTML_PATH, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    update_html_progress("HTML generation complete", 100)
    print(f"HTML report saved to: {OUTPUT_HTML_PATH}")
    return OUTPUT_HTML_PATH


def prepare_template_data(operator_history, operator_info, first_appearance, status_durations,
                         transitions, progress_metrics, constants, status_analysis, dsa_stats,
                         current_status_counts, removed_operators, current_operators, active_stats, status_risk_metrics,
                         web_context=False, progress_callback=None):
    """
    Prepare all data needed for the HTML templates.
    
    Returns:
        Dictionary with all template variables
    """
    # Define static path prefix based on context
    if web_context:
        static_path_prefix = '/static/'
    else:
        # Relative path for direct file opening
        static_path_prefix = '../../src/operator_html_generator/static/'

    # Base template variables
    template_data = {
        'static_path_prefix': static_path_prefix,
        'bootstrap_css': BOOTSTRAP_CSS,
        'bootstrap_js': BOOTSTRAP_JS,
        'datatables_css': DATATABLES_CSS,
        'datatables_js': DATATABLES_JS,
        'datatables_bootstrap_js': DATATABLES_BOOTSTRAP_JS,
        'datatables_buttons_css': DATATABLES_BUTTONS_CSS,
        'datatables_buttons_js': DATATABLES_BUTTONS_JS,
        'datatables_buttons_bootstrap_js': DATATABLES_BUTTONS_BOOTSTRAP_JS,
        'datatables_buttons_html5_js': DATATABLES_BUTTONS_HTML5_JS,
        'datatables_buttons_print_js': DATATABLES_BUTTONS_PRINT_JS,
        'datatables_fixedcolumns_css': DATATABLES_FIXEDCOLUMNS_CSS,
        'datatables_fixedcolumns_js': DATATABLES_FIXEDCOLUMNS_JS,
        'chartjs_js': CHARTJS_JS,
        'jquery_js': JQUERY_JS,
        'fontawesome_css': FONTAWESOME_CSS,
        'records_per_page': RECORDS_PER_PAGE,
        'generation_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'total_operators': len(operator_history)
    }
    
    # Prepare operators data for the main table
    operators_data = prepare_operators_data(
        operator_history, operator_info, first_appearance, status_durations, progress_metrics
    )
    
    # Prepare summary statistics
    summary_stats = prepare_summary_stats(operator_info, current_status_counts)
    
    # Prepare status analysis data
    status_analysis_data = prepare_status_analysis_data(
        current_status_counts, active_stats, status_risk_metrics, status_analysis, dsa_stats, operator_info, constants
    )
    
    # Prepare chart data
    status_chart_data = prepare_status_chart_data(current_status_counts)
    
    # Prepare enhanced smart table configurations for Status Analysis tables with histograms and division filters
    smart_table_configs = prepare_smart_table_configs(status_analysis_data, operator_info, status_analysis)
    print(f"Generated {len(smart_table_configs)} smart table configs:")
    for config_name in smart_table_configs.keys():
        print(f"  - {config_name}")
    
    # Create operators table config for the main operators sheet
    from .data_preparers import create_operators_table_config
    import pandas as pd
    
    # Convert operators_data to DataFrame for the smart table config
    operators_df = pd.DataFrame(operators_data)
    if not operators_df.empty:
        # Map the field names to match what the smart table expects
        operators_df = operators_df.rename(columns={
            'name': 'operator_name',
            'status': 'current_status',
            'days_in_status': 'days_in_current_status',
            'first_appeared': 'first_appeared',
            'latest_date': 'latest_date'
        })
        operators_table_config = create_operators_table_config(operators_df, constants)
        smart_table_configs['operators_table_config'] = operators_table_config
        print(f"  - operators_table_config")
    
    # Prepare transitions data and create its smart table config
    transitions_data = prepare_transitions_data(transitions, operator_info, removed_operators, constants)
    transitions_table_config = None
    if transitions_data:
        transitions_table_config = create_transitions_table_config(transitions_data)
        smart_table_configs['transitions_table_config'] = transitions_table_config
        print(f"  - transitions_table_config")

    # Prepare happy path data
    happy_path_data = prepare_happy_path_data(status_analysis, transitions, constants)
    happy_path_table_config = None
    happy_path_matrix = None
    if happy_path_data:
        happy_path_table_config = create_happy_path_table_config(happy_path_data)
        happy_path_groups = constants.get("HAPPY_PATH_GROUPS", [])
        if transitions and happy_path_groups:
            happy_path_matrix = create_happy_path_transition_matrix(
                transitions, happy_path_groups, get_status_color
            )
        # Clean the matrix data for JSON serialization
        if happy_path_matrix:
            happy_path_matrix['matrix'] = clean_for_json(happy_path_matrix['matrix'])
        
        smart_table_configs['happy_path_table_config'] = happy_path_table_config
        print(f"  - happy_path_table_config")
    
    # Prepare time series data
    time_series_data = prepare_time_series_data(operator_history, status_analysis, constants, get_status_color)
    
    # Prepare analytics data
    from operator_excel_generator.data_loader import load_detailed_data
    detailed_data = load_detailed_data()
    analytics_data = prepare_analytics_data(operator_history, operator_info, status_analysis, constants, detailed_data, current_operators, removed_operators)
    # Clean the analytics data for JSON serialization
    analytics_data = clean_for_json(analytics_data)

    analytics_table_config = create_analytics_table_config(analytics_data)
    smart_table_configs['analytics_table_config'] = analytics_table_config
    print(f"  - analytics_table_config")

    # Final assembly of template data
    template_data.update({
        'operators_data': operators_data,
        'summary_stats': summary_stats,
        'status_analysis_data': status_analysis_data,
        'status_chart_data': status_chart_data,
        'happy_path_data': happy_path_data,
        'happy_path_matrix': happy_path_matrix,
        'time_series_data': time_series_data,
        'analytics_data': analytics_data,
        'smart_table_configs_json': json.dumps(clean_for_json(smart_table_configs)),
        **smart_table_configs
    })
    
    print(f"Final template_data keys: {list(template_data.keys())}")
    
    return template_data


def prepare_operators_data(operator_history, operator_info, first_appearance, status_durations, progress_metrics):
    """
    Prepare operator data for the main operators table.
    """
    operators_data = []
    
    for operator_name, info in operator_info.items():
        # Get progress percentage
        progress_pct = progress_metrics.get(operator_name, {}).get('progress_percentage', 0)
        
        # Calculate days in current status
        current_status = info['latest_status']
        days_in_status = 0
        if operator_name in status_durations and current_status in status_durations[operator_name]:
            # Get the most recent period for this status
            periods = status_durations[operator_name][current_status]['periods']
            if periods:
                days_in_status = periods[-1]['days']
        
        # Get status color
        status_color = get_status_color(current_status)
        
        operators_data.append({
            'name': operator_name,
            'status': current_status,
            'status_color': status_color,
            'division': info.get('division', 'Unknown'),
            'provider': info.get('provider', 'Unknown'),
            'days_in_status': days_in_status,
            'progress_pct': progress_pct,
            'first_appeared': first_appearance.get(operator_name, ''),
            'latest_date': info.get('latest_date', '')
        })
    
    # Sort by operator name
    operators_data.sort(key=lambda x: x['name'])
    
    return operators_data


def prepare_summary_stats(operator_info, current_status_counts):
    """
    Prepare summary statistics for the dashboard cards.
    """
    total_operators = len(operator_info)
    in_service = current_status_counts.get('IN-SERVICE', 0)
    
    # Count terminated operators (TERM, DISQUALIFIED, OUT OF SERVICE)
    terminated_statuses = ['TERM', 'DISQUALIFIED', 'OUT OF SERVICE']
    terminated = sum(current_status_counts.get(status, 0) for status in terminated_statuses)
    
    # Calculate in progress (all others)
    in_progress = total_operators - in_service - terminated
    
    # Calculate average processing time from operator data
    processing_times = []
    active_operators = 0
    high_risk_count = 0
    divisions = set()
    providers = set()
    
    for operator_name, info in operator_info.items():
        if isinstance(info, dict):
            # Get days in current status for processing time calculation
            days_in_status = info.get('days_in_current_status', 0) or info.get('days_in_status', 0)
            if days_in_status > 0:
                processing_times.append(days_in_status)
            
            # Count active operators (IN-SERVICE, PROCESSING, etc.)
            status = info.get('current_status') or info.get('latest_status', '')
            if status in ['IN-SERVICE', 'IN_SERVICE', 'ACTIVE', 'PROCESSING', 'PENDING']:
                active_operators += 1
            
            # Count high risk operators (long processing times or problematic statuses)
            if (days_in_status > 90 or 
                status in ['SUSPENDED', 'TERMINATED', 'TERM', 'DISQUALIFIED', 'OUT OF SERVICE']):
                high_risk_count += 1
            
            # Collect unique divisions and providers
            division = info.get('division', '')
            provider = info.get('provider', '')
            if division and division.strip() and division != 'Unknown':
                divisions.add(division)
            if provider and provider.strip() and provider != 'Unknown':
                providers.add(provider)
    
    # Calculate derived metrics
    avg_processing_time = round(sum(processing_times) / len(processing_times), 1) if processing_times else 0
    active_rate = round((active_operators / total_operators * 100), 1) if total_operators > 0 else 0
    
    # Calculate efficiency score (simplified)
    efficiency_base = active_rate
    if avg_processing_time > 0:
        # Penalize for long processing times
        time_penalty = max(0, (avg_processing_time - 30) * 0.5)
        efficiency_score = max(0, efficiency_base - time_penalty)
    else:
        efficiency_score = efficiency_base
    
    return {
        'total_operators': total_operators,
        'in_service': in_service,
        'in_progress': max(0, in_progress),  # Ensure non-negative
        'terminated': terminated,
        'active_rate': active_rate,
        'avg_processing_time': avg_processing_time,
        'efficiency_score': round(efficiency_score, 1),
        'high_risk_count': high_risk_count,
        'total_divisions': len(divisions),
        'total_providers': len(providers),
        'active_operators': active_operators
    }


def prepare_status_analysis_data(current_status_counts, active_stats, status_risk_metrics, status_analysis=None, dsa_stats=None, operator_info=None, constants=None):
    """
    Prepare comprehensive status analysis data for all five sections from the Excel version.
    
    Returns a dictionary with five sections:
    - current: Current operators statistics
    - risk: Risk analysis metrics  
    - active: Active operators statistics
    - all: All operators statistics
    - dsa: DSA-style statistics
    """
    # Ensure we have all required data
    if not status_analysis:
        status_analysis = {}
    if not dsa_stats:
        dsa_stats = {}
    if not operator_info:
        operator_info = {}
    
    status_sections = {
        'current': [],
        'risk': [],
        'active': [],
        'all': [],
        'dsa': []
    }
    
    # Calculate totals for percentage calculations
    total_current = sum(current_status_counts.values())
    total_active = len(operator_info)
    total_dsa = sum(stats.get("count", 0) for stats in dsa_stats.values())
    
    for status, count in current_status_counts.items():
        # Get status color
        status_color = get_status_color(status)
        
        # === CURRENT OPERATORS SECTION ===
        current_data = {
            'status': status,
            'status_color': status_color,
            'count': count,
            'percent': round((count / total_current * 100), 1) if total_current > 0 else 0
        }
        
        # Get current durations for this status
        current_durations = []
        for op, info in status_analysis.items():
            if info.get("current_status") == status:
                duration = info.get("current_duration", 0)
                if duration > 0:
                    current_durations.append(duration)
        
        if current_durations:
            import numpy as np
            current_data.update({
                'avg': round(float(np.mean(current_durations)), 1),
                'min': int(np.min(current_durations)),
                'max': int(np.max(current_durations)),
                'median': round(float(np.median(current_durations)), 1),
                'std_dev': round(float(np.std(current_durations, ddof=1)), 1) if len(current_durations) > 1 else 0,
                'q1': round(float(np.percentile(current_durations, 25)), 1),
                'q3': round(float(np.percentile(current_durations, 75)), 1),
            })
            current_data['variance'] = round(current_data['std_dev'] ** 2, 1)
            current_data['cv'] = round((current_data['std_dev'] / current_data['avg'] * 100), 1) if current_data['avg'] > 0 else 0
            current_data['iqr'] = round(current_data['q3'] - current_data['q1'], 1)
            current_data['lower_bound'] = round(current_data['q1'] - 1.5 * current_data['iqr'], 1)
            current_data['upper_bound'] = round(current_data['q3'] + 1.5 * current_data['iqr'], 1)
            
            # Calculate skewness and kurtosis if we have enough data
            try:
                from scipy.stats import skew, kurtosis
                if len(current_durations) >= 3:
                    current_data['skewness'] = round(float(skew(current_durations)), 3)
                else:
                    current_data['skewness'] = None
                    
                if len(current_durations) >= 4:
                    current_data['kurtosis'] = round(float(kurtosis(current_durations)), 3)
                else:
                    current_data['kurtosis'] = None
            except ImportError:
                current_data['skewness'] = None
                current_data['kurtosis'] = None
        else:
            # Fill with default values if no current durations
            for key in ['avg', 'min', 'max', 'median', 'std_dev', 'variance', 'cv', 'q1', 'q3', 'iqr', 'lower_bound', 'upper_bound', 'skewness', 'kurtosis']:
                current_data[key] = None
        
        status_sections['current'].append(current_data)
        
        # === RISK ANALYSIS SECTION ===
        risk_data = {
            'status': status,
            'status_color': status_color,
            'operators_currently_in_status': count
        }
        
        if status_risk_metrics and status in status_risk_metrics:
            risk_metrics = status_risk_metrics[status]
            risk_data.update({
                'at_risk_threshold_days': risk_metrics.get('at_risk_threshold_days', 0),
                'at_risk_operator_count': risk_metrics.get('at_risk_operator_count', 0),
                'at_risk_operator_percentage': round(risk_metrics.get('at_risk_operator_percentage', 0), 1),
                'regression_probability': round(risk_metrics.get('regression_probability', 0), 1)
            })
        else:
            risk_data.update({
                'at_risk_threshold_days': 0,
                'at_risk_operator_count': 0,
                'at_risk_operator_percentage': 0,
                'regression_probability': 0
            })
        
        status_sections['risk'].append(risk_data)
        
        # === ACTIVE OPERATORS SECTION ===
        active_data = {
            'status': status,
            'status_color': status_color
        }
        
        if active_stats and status in active_stats:
            stats = active_stats[status]
            active_data.update({
                'count': stats.get('total_operators', 0),
                'percent': round((stats.get('total_operators', 0) / total_active * 100), 1) if total_active > 0 else 0,
                'avg': round(stats.get('mean', 0), 1),
                'min': stats.get('min', 0),
                'max': stats.get('max', 0),
                'median': round(stats.get('median', 0), 1),
                'std_dev': round(stats.get('std_dev', 0), 1),
                'variance': round(stats.get('variance', 0), 1),
                'cv': round(stats.get('cv', 0), 1),
                'q1': round(stats.get('q1', 0), 1),
                'q3': round(stats.get('q3', 0), 1),
                'iqr': round(stats.get('iqr', 0), 1),
                'lower_bound': round(stats.get('lower_bound', 0), 1),
                'upper_bound': round(stats.get('upper_bound', 0), 1),
                'skewness': round(stats.get('skewness', 0), 3) if stats.get('skewness') is not None else None,
                'kurtosis': round(stats.get('kurtosis', 0), 3) if stats.get('kurtosis') is not None else None,
                'trend': round(stats.get('trend', 0), 3) if stats.get('trend') is not None else None,
                'lcl': round(stats.get('lcl', 0), 1),
                'ucl': round(stats.get('ucl', 0), 1),
                'process_capability': round(stats.get('process_capability', 0), 3) if stats.get('process_capability') is not None else None,
                'out_of_control': stats.get('out_of_control', False)
            })
        else:
            # Fill with default values
            for key in ['count', 'percent', 'avg', 'min', 'max', 'median', 'std_dev', 'variance', 'cv', 'q1', 'q3', 'iqr', 'lower_bound', 'upper_bound', 'skewness', 'kurtosis', 'trend', 'lcl', 'ucl', 'process_capability']:
                active_data[key] = 0 if key in ['count', 'percent'] else None
            active_data['out_of_control'] = False
        
        status_sections['active'].append(active_data)
        
        # === ALL OPERATORS SECTION ===
        # For now, we'll use the same data as active since we don't have separate "all operators" stats
        # In a future enhancement, this could include removed operators
        all_data = active_data.copy()
        status_sections['all'].append(all_data)
        
        # === DSA SECTION ===
        dsa_data = {
            'status': status,
            'status_color': status_color
        }
        
        if dsa_stats and status in dsa_stats:
            stats = dsa_stats[status]
            dsa_data.update({
                'count': stats.get('count', 0),
                'percent': round((stats.get('count', 0) / total_dsa * 100), 1) if total_dsa > 0 else 0,
                'avg': round(stats.get('mean', 0), 1),
                'min': stats.get('min', 0),
                'max': stats.get('max', 0),
                'median': round(stats.get('median', 0), 1),
                'std_dev': round(stats.get('std', 0), 1),  # Note: DSA uses 'std' not 'std_dev'
                'variance': round(stats.get('variance', 0), 1),
                'cv': round(stats.get('cv', 0), 1),
                'q1': round(stats.get('q1', 0), 1),
                'q3': round(stats.get('q3', 0), 1),
                'iqr': round(stats.get('iqr', 0), 1),
                'skewness': round(stats.get('skewness', 0), 3) if stats.get('skewness') is not None else None,
                'kurtosis': round(stats.get('kurtosis', 0), 3) if stats.get('kurtosis') is not None else None
            })
        else:
            # Fill with default values
            for key in ['count', 'percent', 'avg', 'min', 'max', 'median', 'std_dev', 'variance', 'cv', 'q1', 'q3', 'iqr', 'skewness', 'kurtosis']:
                dsa_data[key] = 0 if key in ['count', 'percent'] else None
        
        status_sections['dsa'].append(dsa_data)
    
    # Get the desired status order from constants
    happy_path_groups = constants.get('HAPPY_PATH_GROUPS', []) if constants else []
    status_order = [status for group in happy_path_groups for status in group]
    status_order_map = {status: i for i, status in enumerate(status_order)}

    # Sort all sections by the order in constants, then by count for any statuses not in the list
    for section_name, section_data in status_sections.items():
        # Add a placeholder for statuses not in the happy path to ensure they are sorted correctly
        for item in section_data:
            if item.get('status') not in status_order_map:
                status_order_map[item.get('status')] = float('inf')
        
        section_data.sort(key=lambda x: status_order_map.get(x.get('status')))

    return status_sections


def prepare_status_chart_data(current_status_counts):
    """
    Prepare data for the status distribution chart.
    """
    # Sort statuses by count for better visualization
    sorted_statuses = sorted(current_status_counts.items(), key=lambda x: x[1], reverse=True)
    
    labels = []
    data = []
    colors = []
    
    for i, (status, count) in enumerate(sorted_statuses):
        labels.append(status)
        data.append(count)
        
        # Get status color or use default chart colors
        status_color = get_status_color(status)
        if status_color and status_color != 'D3D3D3':  # If not default gray
            colors.append(f'#{status_color}')
        else:
            # Use chart colors cycling through
            colors.append(CHART_COLORS[i % len(CHART_COLORS)])
    
    return {
        'labels': labels,
        'data': data,
        'colors': colors
    }


def prepare_smart_table_configs(status_analysis_data, operator_info=None, status_analysis=None):
    """
    Prepare enhanced smart table configurations for all Status Analysis tables with histogram and division filter support.
    
    Args:
        status_analysis_data: Dictionary with status analysis data for all table types
        operator_info: Dict with operator information including division
        status_analysis: Dict with current status analysis including days in status
        
    Returns:
        Dictionary with enhanced smart table configurations
    """
    configs = {}
    
    # Prepare raw operator data for histograms and division filters
    raw_operator_data = None
    if operator_info and status_analysis:
        import pandas as pd
        
        operator_records = []
        for operator_name, info in operator_info.items():
            current_analysis = status_analysis.get(operator_name, {})
            operator_records.append({
                'operator_name': operator_name,
                'current_status': current_analysis.get('current_status', 'Unknown'),
                'days_in_current_status': current_analysis.get('current_duration', 0),
                'division': info.get('division', 'Unknown'),
                'provider': info.get('provider', 'Unknown')
            })
        
        raw_operator_data = pd.DataFrame(operator_records)
    
    # Define table configurations with proper column width specifications
    table_configs = {
        'current_operators_table_config': {
            'data': status_analysis_data['current'],
            'table_id': 'currentOperatorsTable',
            'table_type': 'current',
            'header_classes': 'table-warning',
            'table_classes': 'table table-sm table-striped table-hover'
        },
        'risk_analysis_table_config': {
            'data': status_analysis_data['risk'],
            'table_id': 'riskAnalysisTable',
            'table_type': 'risk',
            'header_classes': 'table-danger',
            'table_classes': 'table table-striped table-hover'
        },
        'active_operators_table_config': {
            'data': status_analysis_data['active'],
            'table_id': 'activeOperatorsTable',
            'table_type': 'active',
            'header_classes': 'table-primary',
            'table_classes': 'table table-sm table-striped table-hover'
        },
        'all_operators_table_config': {
            'data': status_analysis_data['all'],
            'table_id': 'allOperatorsTable',
            'table_type': 'all',
            'header_classes': 'table-info',
            'table_classes': 'table table-sm table-striped table-hover'
        },
        'dsa_style_table_config': {
            'data': status_analysis_data['dsa'],
            'table_id': 'dsaStyleTable',
            'table_type': 'dsa',
            'header_classes': 'table-secondary',
            'table_classes': 'table table-sm table-striped table-hover'
        }
    }
    
    # Create enhanced smart table configuration for each table
    for config_name, config_info in table_configs.items():
        table_config = create_status_analysis_table_config(
            data=config_info['data'],
            table_id=config_info['table_id'],
            table_type=config_info['table_type'],
            raw_operator_data=raw_operator_data
        )
        
        # Add custom styling options
        table_config['header_classes'] = config_info['header_classes']
        table_config['table_classes'] = config_info['table_classes']
        
        # Let DataTables handle column widths automatically for better alignment
        table_config['options'].update({
            'autoWidth': False,
            'responsive': False,
            'scrollX': True,
            'scrollCollapse': True,
            'deferRender': True
        })
        
        configs[config_name] = table_config
    
    return configs


def prepare_transitions_data(transitions, operator_info, removed_operators, constants):
    """
    Prepare data for the status transitions table.
    """
    transitions_data = []
    happy_path = constants.get('HAPPY_PATH', [])
    happy_path_positions = {status: idx for idx, status in enumerate(happy_path)}

    for operator_name, operator_transitions in transitions.items():
        info = operator_info.get(operator_name, {})
        division = info.get("division", "Unknown")
        provider = info.get("provider", "Unknown")
        is_removed = operator_name in removed_operators

        for transition in operator_transitions:
            from_status = transition["from_status"]
            to_status = transition["to_status"]

            from_position = happy_path_positions.get(from_status, -1)
            to_position = happy_path_positions.get(to_status, -1)

            progression = 0
            if from_position != -1 and to_position != -1:
                progression = to_position - from_position
            elif from_position != -1 and to_position == -1:
                progression = -1  # Moved off happy path
            elif from_position == -1 and to_position != -1:
                progression = 1   # Moved onto happy path

            transitions_data.append({
                'operator_name': operator_name,
                'from_status': from_status,
                'from_status_color': get_status_color(from_status),
                'to_status': to_status,
                'to_status_color': get_status_color(to_status),
                'from_date': transition.get("from_date"),
                'to_date': transition.get("to_date"),
                'days_between': int(transition.get("days", 0)),
                'progression': progression,
                'division': division,
                'provider': provider,
                'removed': is_removed
            })

    # Sort by to_date descending, then operator name
    transitions_data.sort(key=lambda x: (x['to_date'], x['operator_name']), reverse=True)

    return transitions_data


def prepare_happy_path_data(status_analysis, transitions, constants):
    """
    Prepare data for the happy path analysis table.
    """
    happy_path_groups = constants.get("HAPPY_PATH_GROUPS", [])
    happy_path_statuses = []
    for position, status_group in enumerate(happy_path_groups):
        for status in status_group:
            happy_path_statuses.append((position, status))

    all_statuses = [status for pos, status in happy_path_statuses]
    status_data = {status: {
        "count": 0, "avg_days": 0, "regression_count": 0, "progression_count": 0
    } for status in all_statuses}

    status_pos_lookup = {status: pos for pos, status in happy_path_statuses}
    for operator, trans_list in transitions.items():
        for transition in trans_list:
            from_status, to_status = transition["from_status"], transition["to_status"]
            if from_status in all_statuses and to_status in all_statuses:
                from_pos = status_pos_lookup.get(from_status, -1)
                to_pos = status_pos_lookup.get(to_status, -1)
                if from_pos != -1 and to_pos > from_pos:
                    status_data[from_status]["progression_count"] += 1
                elif from_pos != -1 and to_pos != -1 and to_pos < from_pos:
                    status_data[from_status]["regression_count"] += 1
    
    status_current_durations = {}
    for op, info in status_analysis.items():
        current_status = info.get("current_status")
        if current_status in all_statuses:
            status_data[current_status]["count"] += 1
            status_current_durations.setdefault(current_status, []).append(info.get("current_duration", 0))

    for status, durations in status_current_durations.items():
        if durations:
            status_data[status]["avg_days"] = round(sum(d for d in durations if d > 0) / len([d for d in durations if d > 0]), 1) if any(d > 0 for d in durations) else 0

    table_data = []
    total_current_operators = sum(d.get('count', 0) for d in status_data.values())
    unique_positive_positions = sorted(list(set(pos for pos, status in happy_path_statuses if pos >= 0)))
    total_steps = len(unique_positive_positions)
    cumulative_operator_count = 0

    for position, status in happy_path_statuses:
        data = status_data.get(status, {})
        count = data.get("count", 0)
        cumulative_operator_count += count
        
        progress_percent = 0
        if position >= 0 and total_steps > 0:
            try:
                position_index = unique_positive_positions.index(position)
                progress_percent = ((position_index + 1) / total_steps) * 100
                if "IN-SERVICE" in status: progress_percent = 100
            except ValueError:
                progress_percent = 0

        table_data.append({
            "status_position": position + 1,
            "status": status,
            "status_color": get_status_color(status),
            "current_operators": count,
            "percent_of_current": round((count / total_current_operators * 100), 1) if total_current_operators > 0 else 0,
            "cumulative_percent": round((cumulative_operator_count / total_current_operators * 100), 1) if total_current_operators > 0 else 0,
            "progress_percent": round(progress_percent, 1),
            "avg_days_in_status": data.get("avg_days", 0),
            "regression_count": data.get("regression_count", 0),
            "progression_count": data.get("progression_count", 0),
            "net_progression": data.get("progression_count", 0) - data.get("regression_count", 0)
        })
        
    return table_data 