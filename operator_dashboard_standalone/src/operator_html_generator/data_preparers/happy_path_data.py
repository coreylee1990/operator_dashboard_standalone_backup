"""
Data preparer for creating smart table configurations for the Happy Path Analysis table.
"""
from .smart_table_data import SmartTableDataPreparer

def create_happy_path_table_config(data, table_id="happyPathTable"):
    """
    Creates a smart table configuration for the Happy Path Analysis data.
    
    Args:
        data: List of dictionaries with happy path data.
        table_id: The ID for the table element.
        
    Returns:
        A dictionary with the smart table configuration.
    """
    if not data:
        return None

    # Prepare the data ensuring status colors are included
    enhanced_data = []
    for item in data:
        row_data = {
            "status_position": item.get("status_position"),
            "status": item.get("status"),
            "status_color": item.get("status_color", "6c757d"),  # Ensure color is included
            "current_operators": item.get("current_operators"),
            "percent_of_current": item.get("percent_of_current"),
            "cumulative_percent": item.get("cumulative_percent"),
            "progress_percent": item.get("progress_percent"),
            "avg_days_in_status": item.get("avg_days_in_status"),
            "regression_count": item.get("regression_count"),
            "progression_count": item.get("progression_count"),
            "net_progression": item.get("net_progression")
        }
        enhanced_data.append(row_data)

    columns = [
        {"field": "status_position", "title": "Position", "data_type": "number"},
        {"field": "status", "title": "Status", "data_type": "string", "render_type": "badge", "filterable": True, "filter_type": "multiselect"},
        {"field": "current_operators", "title": "Current Operators", "data_type": "number"},
        {"field": "percent_of_current", "title": "% of Current", "data_type": "number", "render_type": "progress"},
        {"field": "cumulative_percent", "title": "Cumulative %", "data_type": "number", "render_type": "progress"},
        {"field": "progress_percent", "title": "Progress %", "data_type": "number", "render_type": "progress"},
        {"field": "avg_days_in_status", "title": "Avg Days", "data_type": "number", "filterable": True, "filter_type": "number"},
        {"field": "regression_count", "title": "Regressions", "data_type": "number"},
        {"field": "progression_count", "title": "Progressions", "data_type": "number"},
        {"field": "net_progression", "title": "Net Progression", "data_type": "number", "render_type": "comparison_colors"}
    ]

    return {
        "table_id": table_id,
        "columns": columns,
        "data": enhanced_data,
        "options": {
            "pageLength": 25,
            "order": [[0, "asc"]],
            "responsive": False,
            "scrollX": True,
            "autoWidth": False,
            "paging": False,
            "searching": False,
            "info": False
        },
        "header_classes": "table-success",
        "table_classes": "table table-sm table-striped table-hover"
    }

def create_happy_path_transition_matrix(transitions, happy_path_groups, get_status_color_func):
    """
    Creates a status transition probability matrix.

    Args:
        transitions: Dictionary of status transitions for each operator.
        happy_path_groups: List of lists defining the happy path status groups.
        get_status_color_func: Function to retrieve the color for a status.

    Returns:
        A dictionary with matrix data (header, from_statuses, matrix).
    """
    if not transitions or not happy_path_groups:
        return None

    # Get a unique, ordered list of statuses with their colors
    status_order_with_colors = []
    seen_statuses = set()
    for group in happy_path_groups:
        for status in group:
            if status not in seen_statuses:
                status_order_with_colors.append({
                    "name": status,
                    "color": get_status_color_func(status)
                })
                seen_statuses.add(status)
    
    status_order = [s['name'] for s in status_order_with_colors]

    if not status_order:
        return None

    # Calculate transition counts
    transition_counts = {}
    for operator, trans_list in transitions.items():
        for transition in trans_list:
            from_status = transition.get("from_status")
            to_status = transition.get("to_status")

            if from_status in seen_statuses and to_status in seen_statuses:
                if from_status not in transition_counts:
                    transition_counts[from_status] = {}
                
                transition_counts[from_status][to_status] = transition_counts[from_status].get(to_status, 0) + 1

    # Calculate probability matrix
    probability_matrix = []
    for from_status in status_order:
        row = []
        total_from_status = sum(transition_counts.get(from_status, {}).values())

        for to_status in status_order:
            probability = 0
            if total_from_status > 0 and from_status in transition_counts and to_status in transition_counts[from_status]:
                probability = transition_counts[from_status][to_status] / total_from_status
            row.append(probability)
        probability_matrix.append(row)

    return {
        'header': status_order_with_colors,
        'from_statuses': status_order_with_colors,
        'matrix': probability_matrix
    } 