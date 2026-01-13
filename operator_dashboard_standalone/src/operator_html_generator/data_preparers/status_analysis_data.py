"""
Status Analysis Data Preparer

Handles data preparation for the comprehensive status analysis component with all sub-tabs.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any
from scipy import stats


class StatusAnalysisDataPreparer:
    """Prepares data for the status analysis component."""
    
    def __init__(self, df: pd.DataFrame, constants: Any):
        """
        Initialize with the main dataframe and constants.
        
        Args:
            df: The main operator dataframe
            constants: Constants object with status colors and configurations
        """
        self.df = df
        self.constants = constants
        
    def prepare_all_status_analysis_data(self) -> Dict[str, Any]:
        """
        Prepare all status analysis data for all sub-tabs.
        
        Returns:
            Dictionary containing data for all status analysis sections
        """
        return {
            'current': self._prepare_current_operators_data(),
            'risk': self._prepare_risk_analysis_data(),
            'active': self._prepare_active_operators_data(),
            'all': self._prepare_all_operators_data(),
            'dsa': self._prepare_dsa_style_data()
        }
    
    def prepare_status_chart_data(self) -> Dict[str, Any]:
        """
        Prepare chart data for the current operators visualization.
        
        Returns:
            Dictionary with chart labels, data, and colors
        """
        # Get current status distribution
        latest_df = self.df.groupby('operator_name').apply(
            lambda x: x.loc[x['snapshot_date'].idxmax()]
        ).reset_index(drop=True)
        
        status_counts = latest_df['current_status'].value_counts()
        
        labels = status_counts.index.tolist()
        data = status_counts.values.tolist()
        colors = [f"#{self._get_status_color(status)}" for status in labels]
        
        return {
            'labels': labels,
            'data': data,
            'colors': colors
        }
    
    def _prepare_current_operators_data(self) -> List[Dict[str, Any]]:
        """Prepare current operators analysis data."""
        # Get latest status for each operator
        latest_df = self.df.groupby('operator_name').apply(
            lambda x: x.loc[x['snapshot_date'].idxmax()]
        ).reset_index(drop=True)
        
        status_analysis = []
        status_groups = latest_df.groupby('current_status')
        
        for status, group in status_groups:
            days_data = group['days_in_current_status'].dropna()
            
            if len(days_data) > 0:
                analysis = self._calculate_statistical_metrics(days_data)
                analysis.update({
                    'status': status,
                    'status_color': self._get_status_color(status),
                    'count': len(group),
                    'percent': round((len(group) / len(latest_df)) * 100, 1)
                })
                status_analysis.append(analysis)
        
        return sorted(status_analysis, key=lambda x: x['count'], reverse=True)
    
    def _prepare_risk_analysis_data(self) -> List[Dict[str, Any]]:
        """Prepare risk analysis data."""
        latest_df = self.df.groupby('operator_name').apply(
            lambda x: x.loc[x['snapshot_date'].idxmax()]
        ).reset_index(drop=True)
        
        risk_analysis = []
        status_groups = latest_df.groupby('current_status')
        
        for status, group in status_groups:
            days_data = group['days_in_current_status'].dropna()
            
            if len(days_data) > 0:
                # Calculate risk threshold (e.g., 75th percentile + 1.5 * IQR)
                q75 = np.percentile(days_data, 75)
                q25 = np.percentile(days_data, 25)
                iqr = q75 - q25
                risk_threshold = q75 + (1.5 * iqr)
                
                at_risk_count = sum(days_data > risk_threshold)
                at_risk_percentage = round((at_risk_count / len(days_data)) * 100, 1)
                
                # Simple regression probability calculation
                regression_prob = min(at_risk_percentage * 0.8, 95.0)
                
                risk_analysis.append({
                    'status': status,
                    'status_color': self._get_status_color(status),
                    'operators_currently_in_status': len(group),
                    'at_risk_threshold_days': round(risk_threshold, 1),
                    'at_risk_operator_count': at_risk_count,
                    'at_risk_operator_percentage': at_risk_percentage,
                    'regression_probability': round(regression_prob, 1)
                })
        
        return sorted(risk_analysis, key=lambda x: x['at_risk_operator_percentage'], reverse=True)
    
    def _prepare_active_operators_data(self) -> List[Dict[str, Any]]:
        """Prepare active operators analysis data with SPC controls."""
        # Filter for active statuses (exclude terminated)
        active_df = self.df[self.df['current_status'] != 'Terminated']
        latest_df = active_df.groupby('operator_name').apply(
            lambda x: x.loc[x['snapshot_date'].idxmax()]
        ).reset_index(drop=True)
        
        status_analysis = []
        status_groups = latest_df.groupby('current_status')
        
        for status, group in status_groups:
            days_data = group['days_in_current_status'].dropna()
            
            if len(days_data) > 0:
                analysis = self._calculate_statistical_metrics(days_data)
                spc_metrics = self._calculate_spc_metrics(days_data)
                
                analysis.update({
                    'status': status,
                    'status_color': self._get_status_color(status),
                    'count': len(group),
                    'percent': round((len(group) / len(latest_df)) * 100, 1),
                    **spc_metrics
                })
                status_analysis.append(analysis)
        
        return sorted(status_analysis, key=lambda x: x['count'], reverse=True)
    
    def _prepare_all_operators_data(self) -> List[Dict[str, Any]]:
        """Prepare analysis for all operators (including historical)."""
        status_analysis = []
        status_groups = self.df.groupby('current_status')
        
        for status, group in status_groups:
            days_data = group['days_in_current_status'].dropna()
            
            if len(days_data) > 0:
                analysis = self._calculate_statistical_metrics(days_data)
                analysis.update({
                    'status': status,
                    'status_color': self._get_status_color(status),
                    'count': len(group),
                    'percent': round((len(group) / len(self.df)) * 100, 1),
                    'trend': self._calculate_trend(status)
                })
                status_analysis.append(analysis)
        
        return sorted(status_analysis, key=lambda x: x['count'], reverse=True)
    
    def _prepare_dsa_style_data(self) -> List[Dict[str, Any]]:
        """Prepare DSA-style analysis data."""
        # Use historical data for DSA analysis
        status_analysis = []
        
        # Group by status and calculate comprehensive statistics
        for status in self.df['current_status'].unique():
            status_data = self.df[self.df['current_status'] == status]
            days_data = status_data['days_in_current_status'].dropna()
            
            if len(days_data) > 0:
                analysis = self._calculate_statistical_metrics(days_data)
                analysis.update({
                    'status': status,
                    'status_color': self._get_status_color(status),
                    'count': len(status_data),
                    'percent': round((len(status_data) / len(self.df)) * 100, 1)
                })
                status_analysis.append(analysis)
        
        return sorted(status_analysis, key=lambda x: x['count'], reverse=True)
    
    def _calculate_statistical_metrics(self, data: pd.Series) -> Dict[str, Any]:
        """Calculate comprehensive statistical metrics for a data series."""
        if len(data) == 0:
            return {key: None for key in ['avg', 'min', 'max', 'median', 'std_dev', 'cv', 'q1', 'q3', 'iqr', 'skewness', 'kurtosis']}
        
        try:
            avg = round(data.mean(), 1)
            median = round(data.median(), 1)
            std_dev = round(data.std(), 1)
            cv = round((std_dev / avg * 100), 1) if avg != 0 else 0
            q1 = round(data.quantile(0.25), 1)
            q3 = round(data.quantile(0.75), 1)
            iqr = round(q3 - q1, 1)
            
            # Calculate skewness and kurtosis
            skewness = round(stats.skew(data), 2) if len(data) >= 3 else None
            kurtosis = round(stats.kurtosis(data), 2) if len(data) >= 4 else None
            
            return {
                'avg': avg,
                'min': int(data.min()),
                'max': int(data.max()),
                'median': median,
                'std_dev': std_dev,
                'cv': cv,
                'q1': q1,
                'q3': q3,
                'iqr': iqr,
                'skewness': skewness,
                'kurtosis': kurtosis
            }
        except Exception:
            return {key: None for key in ['avg', 'min', 'max', 'median', 'std_dev', 'cv', 'q1', 'q3', 'iqr', 'skewness', 'kurtosis']}
    
    def _calculate_spc_metrics(self, data: pd.Series) -> Dict[str, Any]:
        """Calculate Statistical Process Control metrics."""
        if len(data) < 3:
            return {'trend': None, 'lcl': None, 'ucl': None, 'process_capability': None, 'out_of_control': False}
        
        try:
            mean = data.mean()
            std_dev = data.std()
            
            # Control limits (3 sigma)
            lcl = max(0, round(mean - (3 * std_dev), 1))
            ucl = round(mean + (3 * std_dev), 1)
            
            # Process capability (simple Cp calculation)
            process_capability = round((ucl - lcl) / (6 * std_dev), 2) if std_dev > 0 else None
            
            # Check for out of control points
            out_of_control = any((data < lcl) | (data > ucl))
            
            # Simple trend calculation
            x = np.arange(len(data))
            if len(data) >= 2:
                slope, _, _, _, _ = stats.linregress(x, data)
                trend = 'Increasing' if slope > 0.1 else 'Decreasing' if slope < -0.1 else 'Stable'
            else:
                trend = 'Insufficient Data'
            
            return {
                'trend': trend,
                'lcl': lcl,
                'ucl': ucl,
                'process_capability': process_capability,
                'out_of_control': out_of_control
            }
        except Exception:
            return {'trend': None, 'lcl': None, 'ucl': None, 'process_capability': None, 'out_of_control': False}
    
    def _calculate_trend(self, status: str) -> str:
        """Calculate trend for a specific status over time."""
        try:
            status_data = self.df[self.df['current_status'] == status]
            
            # Group by snapshot date and count occurrences
            daily_counts = status_data.groupby('snapshot_date').size()
            
            if len(daily_counts) < 2:
                return 'Insufficient Data'
            
            # Calculate trend using linear regression
            x = np.arange(len(daily_counts))
            slope, _, _, _, _ = stats.linregress(x, daily_counts.values)
            
            if slope > 0.1:
                return 'Increasing'
            elif slope < -0.1:
                return 'Decreasing'
            else:
                return 'Stable'
        except Exception:
            return 'Unknown'
    
    def _get_status_color(self, status: str) -> str:
        """Get the color code for a status badge."""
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