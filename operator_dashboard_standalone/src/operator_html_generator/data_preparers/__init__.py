"""
Data Preparers Package for Operator HTML Dashboard

This package contains modules responsible for preparing data for each component
of the HTML dashboard. Each module handles data preparation for a specific tab/section.
"""

from .operators_data import OperatorsDataPreparer
from .status_analysis_data import StatusAnalysisDataPreparer
from .smart_table_data import (
    SmartTableDataPreparer, 
    create_operators_table_config, 
    create_status_analysis_table_config
)

# Future data preparers (placeholders for now)
# from .transitions_data import TransitionsDataPreparer
# from .happy_path_data import HappyPathDataPreparer
# from .time_series_data import TimeSeriesDataPreparer

__all__ = [
    'OperatorsDataPreparer',
    'StatusAnalysisDataPreparer',
    'SmartTableDataPreparer',
    'create_operators_table_config',
    'create_status_analysis_table_config'
] 