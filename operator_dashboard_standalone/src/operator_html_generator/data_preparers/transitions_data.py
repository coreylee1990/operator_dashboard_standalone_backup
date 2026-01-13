"""
Data preparer for creating smart table configurations for the Transitions table.
"""
from .smart_table_data import SmartTableDataPreparer
import pandas as pd

def create_transitions_table_config(data, table_id="transitionsTable"):
    """
    Creates a smart table configuration for the Status Transitions data.
    
    Args:
        data: List of dictionaries with transition data.
        table_id: The ID for the table element.
        
    Returns:
        A dictionary with the smart table configuration.
    """
    if not data:
        return None

    # Convert to DataFrame for processing
    df = pd.DataFrame(data)
    
    # Use SmartTableDataPreparer to automatically handle status colors
    preparer = SmartTableDataPreparer(df)

    columns = [
        {"field": "operator_name", "title": "Operator Name", "data_type": "string", "render_type": "strong", "filterable": True, "filter_type": "text"},
        {"field": "from_status", "title": "From Status", "data_type": "string", "render_type": "badge", "filterable": True, "filter_type": "multiselect"},
        {"field": "to_status", "title": "To Status", "data_type": "string", "render_type": "badge", "filterable": True, "filter_type": "multiselect"},
        {"field": "from_date", "title": "From Date", "data_type": "date", "render_type": "date", "filterable": True, "filter_type": "date"},
        {"field": "to_date", "title": "To Date", "data_type": "date", "render_type": "date", "filterable": True, "filter_type": "date"},
        {"field": "days_between", "title": "Days Between", "data_type": "number", "filterable": True, "filter_type": "number"},
        {"field": "progression", "title": "Progression", "data_type": "number", "filterable": True, "filter_type": "number"},
        {"field": "division", "title": "Division", "data_type": "string", "filterable": True, "filter_type": "multiselect"},
        {"field": "provider", "title": "Provider", "data_type": "string", "filterable": True, "filter_type": "multiselect"},
        {"field": "removed", "title": "Removed", "data_type": "boolean", "render_type": "boolean", "filterable": True, "filter_type": "boolean"}
    ]

    options = {
        "pageLength": 50,
        "order": [[3, "desc"], [0, "asc"]],
        "responsive": False,
        "scrollX": True,
        "autoWidth": False
    }

    # Use SmartTableDataPreparer to create the configuration
    table_config = preparer.create_table_config(table_id, columns, options)
    
    # Update with custom styling
    table_config['header_classes'] = "table-primary"
    table_config['table_classes'] = "table table-sm table-striped table-hover"

    return table_config 