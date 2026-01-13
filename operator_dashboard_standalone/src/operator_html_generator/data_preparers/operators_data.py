"""
Operators Data Preparer

Handles data preparation for the main operators table component.
"""

import pandas as pd
from datetime import datetime
from typing import Dict, List, Any


class OperatorsDataPreparer:
    """Prepares data for the operators table component."""
    
    def __init__(self, df: pd.DataFrame, constants: Any):
        """
        Initialize with the main dataframe and constants.
        
        Args:
            df: The main operator dataframe
            constants: Constants object with status colors and configurations
        """
        self.df = df
        self.constants = constants
        
    def prepare_operators_data(self) -> List[Dict[str, Any]]:
        """
        Prepare the operators data for the main table.
        
        Returns:
            List of dictionaries containing operator information
        """
        operators_data = []
        
        # Get the latest record for each operator
        latest_df = self.df.groupby('operator_name').apply(
            lambda x: x.loc[x['snapshot_date'].idxmax()]
        ).reset_index(drop=True)
        
        for _, row in latest_df.iterrows():
            # Calculate first appearance
            operator_history = self.df[self.df['operator_name'] == row['operator_name']]
            first_appeared = operator_history['snapshot_date'].min()
            
            # Calculate progress percentage based on status
            progress_pct = self._calculate_progress_percentage(row['current_status'])
            
            operators_data.append({
                'name': row['operator_name'],
                'status': row['current_status'],
                'status_color': self._get_status_color(row['current_status']),
                'division': row.get('division', 'N/A'),
                'provider': row.get('provider', 'N/A'),
                'days_in_status': int(row.get('days_in_current_status', 0)),
                'progress_pct': progress_pct,
                'first_appeared': first_appeared.strftime('%Y-%m-%d') if pd.notna(first_appeared) else 'N/A',
                'latest_date': row['snapshot_date'].strftime('%Y-%m-%d') if pd.notna(row['snapshot_date']) else 'N/A'
            })
        
        # Sort by operator name
        operators_data.sort(key=lambda x: x['name'])
        
        return operators_data
    
    def _calculate_progress_percentage(self, status: str) -> int:
        """
        Calculate progress percentage based on operator status.
        
        Args:
            status: Current operator status
            
        Returns:
            Progress percentage (0-100)
        """
        # Define progress mapping based on typical operator workflow
        progress_mapping = {
            'New': 10,
            'In Review': 25,
            'Approved': 40,
            'Training': 60,
            'Ready': 80,
            'In Service': 100,
            'Terminated': 0,
            'Suspended': 50,
            'On Hold': 30
        }
        
        return progress_mapping.get(status, 25)  # Default to 25% if status unknown
    
    def _get_status_color(self, status: str) -> str:
        """
        Get the color code for a status badge.
        
        Args:
            status: Status name
            
        Returns:
            Hex color code without the # prefix
        """
        # Use the constants color mapping if available
        if hasattr(self.constants, 'STATUS_COLORS') and status in self.constants.STATUS_COLORS:
            color = self.constants.STATUS_COLORS[status]
            return color.lstrip('#')  # Remove # if present
        
        # Fallback color mapping
        color_mapping = {
            'In Service': '28a745',  # Green
            'Training': 'ffc107',    # Yellow
            'Ready': '17a2b8',       # Blue
            'Terminated': 'dc3545',  # Red
            'New': '6c757d',         # Gray
            'In Review': 'fd7e14',   # Orange
            'Approved': '20c997',    # Teal
            'Suspended': 'e83e8c',   # Pink
            'On Hold': '6f42c1'      # Purple
        }
        
        return color_mapping.get(status, '6c757d')  # Default to gray
    
    def get_summary_stats(self) -> Dict[str, int]:
        """
        Calculate summary statistics for the summary cards.
        
        Returns:
            Dictionary with summary statistics
        """
        latest_df = self.df.groupby('operator_name').apply(
            lambda x: x.loc[x['snapshot_date'].idxmax()]
        ).reset_index(drop=True)
        
        total_operators = len(latest_df)
        in_service = len(latest_df[latest_df['current_status'] == 'In Service'])
        terminated = len(latest_df[latest_df['current_status'] == 'Terminated'])
        
        # Calculate "in progress" as operators not in service and not terminated
        in_progress = total_operators - in_service - terminated
        
        return {
            'total_operators': total_operators,
            'in_service': in_service,
            'in_progress': max(0, in_progress),
            'terminated': terminated
        } 