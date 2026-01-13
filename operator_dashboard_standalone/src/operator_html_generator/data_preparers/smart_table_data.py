"""
Smart Table Data Preparer

Analyzes data and creates table configurations with automatic filter type detection.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
import os
import json

# Import the status color loader
from status_flow_dashboard.utils.colors import get_status_color


class SmartTableDataPreparer:
    """
    Prepares smart table configurations with enhanced features for data tables.
    """
    
    def __init__(self, df: pd.DataFrame, constants: Any = None):
        """
        Initialize the smart table data preparer.
        
        Args:
            df: Source dataframe
            constants: Optional constants object with configurations
        """
        self.df = df
        self.constants = constants
        
        # Load status color mapping
        self._status_colors = self._load_status_colors()
        
    def _load_status_colors(self) -> Dict[str, str]:
        """Load status color mapping from constants or use defaults."""
        # Try to load from the centralized status_colors.json file
        try:
            import os
            # Get the project root directory
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.join(current_dir, '..', '..', '..')
            status_colors_path = os.path.join(project_root, 'misc', 'status_colors.json')
            
            if os.path.exists(status_colors_path):
                import json
                with open(status_colors_path, 'r', encoding='utf-8') as f:
                    status_colors_data = json.load(f)
                    return status_colors_data.get('operators', {})
        except Exception as e:
            print(f"Warning: Could not load status_colors.json: {e}")
        
        # Fallback to constants if available
        if self.constants and hasattr(self.constants, 'STATUS_COLORS'):
            return self.constants.STATUS_COLORS
        elif self.constants and hasattr(self.constants, 'status_colors'):
            return self.constants.status_colors
        else:
            # Default color mapping
            return {
                'IN-SERVICE': '61c796',
                'PENDING NEED': 'FF9966',
                'OUT OF SERVICE': 'FF6633',
                'DISQUALIFIED': 'FF3300',
                'TERM': 'CC0000',
                'REMOVED': 'ff6666',
                'NEW': 'ffff00',
                'REGISTRATION': '00b0f0',
                'ONBOARDING': 'ffe642',
                'CREDENTIALING': 'f7d600',
                'DOT SCREENING': 'e0ca02',
                'DOT SCREENING (NON)': 'e0ca02',
                'ORIENTATION- EV VIDEO ORIENTATION': 'bfbc04',
                'ORIENTATION- AutoSync Safety and Service': 'bfbc04',
                'ORIENTATION-BIG STAR SAFETY & SERVICE': 'bfbc04',
                'ORIENTATION-CLIENT HOSTED': 'bfbc04',
                'ORIENTATION-CLIENT HOSTED (Medicar)': 'bfbc04',
                'APPROVED-ORIENTATION BTW': '9c9903',
                'APPROVED-ORIENTATION BTW(Go Link)': '9c9903',
                'COMPLIANCE REVIEW': 'b668f2',
                'SBPC APPROVED FOR SERVICE': '945cbf',
                'APPROVED FOR CONTRACTING': '945cbf',
                'APPROVED FOR LEASING': '945cbf',
                'APPROVED FOR SERVICE': '7030a0',
                'Approved for CHO (Client Hosted Orientation)': '7030a0',
                'ADMIN': 'D3D3D3',
                'Unknown': 'D3D3D3',
                'UNKNOWN': 'D3D3D3'
            }
    
    def _generate_histogram_data(self, days_data: List[float], bins: int = 10) -> Dict[str, Any]:
        """
        Generate histogram data for displaying distribution charts.
        
        Args:
            days_data: List of days values for the status
            bins: Number of histogram bins
            
        Returns:
            Dictionary with histogram data
        """
        if not days_data or len(days_data) < 2:
            return {
                'bins': [],
                'counts': [],
                'bin_edges': [],
                'chart_data': []
            }
        
        # Calculate histogram
        counts, bin_edges = np.histogram(days_data, bins=bins)
        
        # Create chart data for visualization
        chart_data = []
        for i in range(len(counts)):
            chart_data.append({
                'range': f"{int(bin_edges[i])}-{int(bin_edges[i+1])}",
                'count': int(counts[i]),
                'percentage': round((counts[i] / len(days_data)) * 100, 1)
            })
        
        return {
            'bins': [f"{int(bin_edges[i])}-{int(bin_edges[i+1])}" for i in range(len(counts))],
            'counts': counts.tolist(),
            'bin_edges': bin_edges.tolist(),
            'chart_data': chart_data,
            'total_samples': len(days_data)
        }
        
    def create_table_config(self, table_id: str, columns: List[Dict[str, Any]], 
                          options: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Create a complete table configuration with smart filtering.
        
        Args:
            table_id: Unique identifier for the table
            columns: List of column configurations
            options: Optional DataTables options
            
        Returns:
            Complete table configuration dictionary
        """
        # Analyze data and enhance column configurations
        enhanced_columns = []
        for col_config in columns:
            enhanced_col = self._enhance_column_config(col_config)
            enhanced_columns.append(enhanced_col)
        
        # Prepare data rows
        table_data = self._prepare_table_data(enhanced_columns)
        
        return {
            'table_id': table_id,
            'columns': enhanced_columns,
            'data': table_data,
            'options': options or {},
            'table_classes': 'table-sm',
            'header_classes': 'table-dark'
        }
    
    def _enhance_column_config(self, col_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhance column configuration with auto-detected data types and filter types.
        
        Args:
            col_config: Basic column configuration
            
        Returns:
            Enhanced column configuration
        """
        field_name = col_config['field']
        
        # Auto-detect data type if not specified
        if 'data_type' not in col_config and field_name in self.df.columns:
            col_config['data_type'] = self._detect_data_type(field_name)
        
        # Auto-detect unique values for string columns
        if col_config.get('data_type') == 'string' and field_name in self.df.columns:
            unique_values = self.df[field_name].dropna().unique().tolist()
            col_config['unique_values'] = unique_values
        
        # Set default render type based on data type
        if 'render_type' not in col_config:
            col_config['render_type'] = self._get_default_render_type(col_config)
        
        # Set filterable default
        if 'filterable' not in col_config:
            col_config['filterable'] = col_config.get('render_type') != 'progress'
        
        return col_config
    
    def _detect_data_type(self, field_name: str) -> str:
        """
        Detect data type of a column.
        
        Args:
            field_name: Name of the column
            
        Returns:
            Detected data type string
        """
        if field_name not in self.df.columns:
            return 'string'
        
        series = self.df[field_name].dropna()
        
        if len(series) == 0:
            return 'string'
        
        # Check for datetime
        if pd.api.types.is_datetime64_any_dtype(series):
            return 'datetime'
        
        # Check for boolean
        if pd.api.types.is_bool_dtype(series) or series.dtype == 'bool':
            return 'boolean'
        
        # Check for numeric
        if pd.api.types.is_numeric_dtype(series):
            if pd.api.types.is_integer_dtype(series):
                return 'integer'
            else:
                return 'float'
        
        # Check if string contains dates
        if series.dtype == 'object':
            sample_values = series.head(10).astype(str)
            date_count = 0
            for value in sample_values:
                try:
                    pd.to_datetime(value)
                    date_count += 1
                except:
                    pass
            
            if date_count > len(sample_values) * 0.8:  # 80% look like dates
                return 'date'
        
        return 'string'
    
    def _get_default_render_type(self, col_config: Dict[str, Any]) -> str:
        """
        Get default render type based on column configuration.
        
        Args:
            col_config: Column configuration
            
        Returns:
            Default render type
        """
        field_name = col_config['field']
        data_type = col_config.get('data_type', 'string')
        
        # Check for special field patterns
        if 'status' in field_name.lower() and data_type == 'string':
            return 'badge'  # Use badge for all status fields to apply colors
        elif 'progress' in field_name.lower() or 'percent' in field_name.lower():
            return 'progress'
        elif 'amount' in field_name.lower() or 'cost' in field_name.lower() or 'price' in field_name.lower():
            return 'currency'
        elif data_type in ['date', 'datetime']:
            return 'date'
        elif data_type == 'boolean':
            return 'boolean'
        elif field_name.lower().endswith('_name') or field_name.lower() == 'name':
            return 'strong'
        else:
            return 'text'
    
    def _prepare_table_data(self, columns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Prepare table data based on column configurations.
        
        Args:
            columns: List of column configurations
            
        Returns:
            List of row dictionaries
        """
        rows = []
        
        for _, row in self.df.iterrows():
            row_data = {}
            
            for col_config in columns:
                field_name = col_config['field']
                
                if field_name in self.df.columns:
                    value = row[field_name]
                    
                    # Handle NaN/None values
                    if pd.isna(value):
                        row_data[field_name] = None
                    else:
                        row_data[field_name] = value
                    
                    # Add color information for badges and status fields
                    if col_config.get('render_type') in ['badge', 'status'] or 'status' in field_name.lower():
                        color_field = f"{field_name}_color"
                        if color_field not in row_data:
                            row_data[color_field] = self._get_status_color(str(value))
                else:
                    row_data[field_name] = None
            
            rows.append(row_data)
        
        return rows
    
    def _get_status_color(self, status: str) -> str:
        """Get color for status badges."""
        # Clean the status string
        status_clean = str(status).strip()
        
        # Try exact match first
        if status_clean in self._status_colors:
            color = self._status_colors[status_clean]
            # Remove # if present
            return color.lstrip('#')
        
        # Try case-insensitive match
        for key, color in self._status_colors.items():
            if key.upper() == status_clean.upper():
                return color.lstrip('#')
        
        # Default color for unknown statuses
        return '6c757d'  # Gray


def create_operators_table_config(df: pd.DataFrame, constants: Any = None) -> Dict[str, Any]:
    """
    Create configuration for the main operators table.
    
    Args:
        df: Operator dataframe
        constants: Optional constants object
        
    Returns:
        Table configuration dictionary
    """
    preparer = SmartTableDataPreparer(df, constants)
    
    columns = [
        {
            'field': 'operator_name',
            'title': 'Operator Name',
            'render_type': 'strong',
            'data_type': 'string'
        },
        {
            'field': 'current_status',
            'title': 'Current Status',
            'render_type': 'badge',
            'data_type': 'string'
        },
        {
            'field': 'division',
            'title': 'Division',
            'data_type': 'string'
        },
        {
            'field': 'provider',
            'title': 'Provider', 
            'data_type': 'string'
        },
        {
            'field': 'days_in_current_status',
            'title': 'Days in Status',
            'data_type': 'integer'
        },
        {
            'field': 'progress_pct',
            'title': 'Progress %',
            'render_type': 'progress',
            'data_type': 'integer',
            'filterable': False
        },
        {
            'field': 'first_appeared',
            'title': 'First Appeared',
            'data_type': 'date'
        },
        {
            'field': 'latest_date',
            'title': 'Latest Date',
            'data_type': 'date'
        }
    ]
    
    return preparer.create_table_config('operatorsSmartTable', columns)


def create_status_analysis_table_config(data: List[Dict], table_id: str, 
                                       table_type: str = 'current', 
                                       raw_operator_data: Optional[pd.DataFrame] = None) -> Dict[str, Any]:
    """
    Create enhanced configuration for status analysis tables with histogram charts.
    
    Args:
        data: Status analysis data
        table_id: Unique table identifier
        table_type: Type of analysis ('current', 'risk', 'active', 'all', 'dsa')
        raw_operator_data: Raw operator data for generating histograms and division filters
        
    Returns:
        Table configuration dictionary with enhanced features
    """
    # Convert data to DataFrame for analysis
    df = pd.DataFrame(data)
    preparer = SmartTableDataPreparer(df)
    
    # Generate histogram data for each status if we have raw operator data
    if raw_operator_data is not None and table_type != 'risk':
        for i, row in enumerate(data):
            status = row['status']
            # Get days data for this status from raw operator data
            status_data = raw_operator_data[raw_operator_data['current_status'] == status]
            if not status_data.empty and 'days_in_current_status' in status_data.columns:
                days_data = status_data['days_in_current_status'].dropna().tolist()
                histogram_data = preparer._generate_histogram_data(days_data)
                data[i]['histogram_data'] = histogram_data
            else:
                data[i]['histogram_data'] = {'bins': [], 'counts': [], 'chart_data': []}
    
    # Get available divisions for filter
    available_divisions = []
    if raw_operator_data is not None and 'division' in raw_operator_data.columns:
        available_divisions = sorted(raw_operator_data['division'].dropna().unique().tolist())
    
    # Define columns based on table type
    if table_type == 'risk':
        columns = [
            {'field': 'status', 'title': 'Status', 'render_type': 'badge', 'data_type': 'string'},
            {'field': 'operators_currently_in_status', 'title': 'Operators in Status', 'data_type': 'integer'},
            {'field': 'at_risk_threshold_days', 'title': 'At-Risk Threshold (Days)', 'data_type': 'float'},
            {'field': 'at_risk_operator_count', 'title': 'At-Risk Operators', 'data_type': 'integer'},
            {'field': 'at_risk_operator_percentage', 'title': '% At-Risk', 'data_type': 'float'},
            {'field': 'regression_probability', 'title': 'Regression Probability', 'data_type': 'float'}
        ]
    elif table_type == 'active':
        columns = [
            {'field': 'status', 'title': 'Status', 'render_type': 'badge', 'data_type': 'string'},
            {'field': 'count', 'title': 'Count', 'data_type': 'integer'},
            {'field': 'percent', 'title': '%', 'data_type': 'float'},
            {'field': 'histogram_data', 'title': 'Days Distribution', 'render_type': 'histogram', 'data_type': 'chart', 'filterable': False, 'sortable': False},
            {'field': 'avg', 'title': 'Avg', 'data_type': 'float'},
            {'field': 'min', 'title': 'Min', 'data_type': 'integer'},
            {'field': 'max', 'title': 'Max', 'data_type': 'integer'},
            {'field': 'median', 'title': 'Median', 'data_type': 'float'},
            {'field': 'std_dev', 'title': 'Std Dev', 'data_type': 'float'},
            {'field': 'variance', 'title': 'Variance', 'data_type': 'float'},
            {'field': 'cv', 'title': 'CV%', 'data_type': 'float'},
            {'field': 'q1', 'title': 'Q1', 'data_type': 'float'},
            {'field': 'q3', 'title': 'Q3', 'data_type': 'float'},
            {'field': 'iqr', 'title': 'IQR', 'data_type': 'float'},
            {'field': 'lower_bound', 'title': 'Lower Bound', 'data_type': 'float'},
            {'field': 'upper_bound', 'title': 'Upper Bound', 'data_type': 'float'},
            {'field': 'skewness', 'title': 'Skewness', 'data_type': 'float'},
            {'field': 'kurtosis', 'title': 'Kurtosis', 'data_type': 'float'},
            {'field': 'trend', 'title': 'Trend', 'data_type': 'string'},
            {'field': 'lcl', 'title': 'LCL', 'data_type': 'float'},
            {'field': 'ucl', 'title': 'UCL', 'data_type': 'float'},
            {'field': 'process_capability', 'title': 'Process Cap', 'data_type': 'float'},
            {'field': 'out_of_control', 'title': 'Out of Control', 'render_type': 'boolean', 'data_type': 'boolean'}
        ]
    else:  # current, all, dsa
        columns = [
            {'field': 'status', 'title': 'Status', 'render_type': 'badge', 'data_type': 'string'},
            {'field': 'count', 'title': 'Count', 'data_type': 'integer'},
            {'field': 'percent', 'title': '%', 'data_type': 'float'},
            {'field': 'histogram_data', 'title': 'Days Distribution', 'render_type': 'histogram', 'data_type': 'chart', 'filterable': False, 'sortable': False},
            {'field': 'avg', 'title': 'Avg Days', 'data_type': 'float'},
            {'field': 'min', 'title': 'Min', 'data_type': 'integer'},
            {'field': 'max', 'title': 'Max', 'data_type': 'integer'},
            {'field': 'median', 'title': 'Median', 'data_type': 'float'},
            {'field': 'std_dev', 'title': 'Std Dev', 'data_type': 'float'},
            {'field': 'cv', 'title': 'CV%', 'data_type': 'float'},
            {'field': 'q1', 'title': 'Q1', 'data_type': 'float'},
            {'field': 'q3', 'title': 'Q3', 'data_type': 'float'},
            {'field': 'iqr', 'title': 'IQR', 'data_type': 'float'},
            {'field': 'skewness', 'title': 'Skewness', 'data_type': 'float'},
            {'field': 'kurtosis', 'title': 'Kurtosis', 'data_type': 'float'}
        ]
        
        if table_type == 'all':
            columns.append({'field': 'trend', 'title': 'Trend', 'data_type': 'string'})
    
    options = {
        'pageLength': 15,
        'order': [[1, 'desc']],  # Order by count descending
        'scrollX': True
    }
    
    # Create the enhanced table config
    table_config = preparer.create_table_config(table_id, columns, options)
    
    # Add division filter information
    table_config['division_filter'] = {
        'enabled': len(available_divisions) > 0,
        'divisions': available_divisions,
        'raw_data': raw_operator_data.to_dict('records') if raw_operator_data is not None else []
    }
    
    # Update the data with histogram information
    table_config['data'] = data
    
    return table_config 