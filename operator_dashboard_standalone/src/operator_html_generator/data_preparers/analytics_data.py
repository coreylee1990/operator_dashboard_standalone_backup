"""
Analytics Dashboard Data Preparer
Processes operator data for advanced D3.js visualizations and statistical analysis
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from collections import defaultdict
import json


def prepare_analytics_data(operator_history, operator_info, status_analysis, constants, detailed_data=None, current_operators=None, removed_operators=None):
    """
    Prepare comprehensive analytics data for the dashboard
    
    Args:
        operator_history: Historical operator data
        operator_info: Current operator information
        status_analysis: Status analysis data
        constants: Configuration constants
        detailed_data: Raw detailed records data for time to service calculation
        current_operators: Set of operators still appearing in recent data
        removed_operators: Dict of operators no longer appearing
        
    Returns:
        Dictionary containing processed analytics data
    """
    # Import time to service calculator
    from .time_to_service_calculator import prepare_time_to_service_data
    
    # Calculate time to service if detailed data is available
    time_to_service_stats = {}
    if detailed_data:
        time_to_service_stats = prepare_time_to_service_data(detailed_data)
    
    # Filter operator_info to only include current operators
    current_operator_info = {}
    if current_operators and operator_info:
        current_operator_info = {
            name: info for name, info in operator_info.items() 
            if name in current_operators
        }
    else:
        current_operator_info = operator_info or {}
    
    analytics_data = {
        'operators_data': prepare_operators_for_analytics(current_operator_info, operator_history),
        'time_series_data': prepare_time_series_analytics(operator_history),
        'status_distributions': prepare_status_distributions(current_operator_info, status_analysis),
        'division_analysis': prepare_division_analysis(current_operator_info),
        'provider_analysis': prepare_provider_analysis(current_operator_info),
        'duration_analysis': prepare_duration_analysis(current_operator_info),
        'trend_data': prepare_trend_data(operator_history),
        'performance_metrics': prepare_performance_metrics(current_operator_info, status_analysis, current_operators, removed_operators),
        'filter_options': prepare_filter_options(current_operator_info),
        'summary_stats': prepare_summary_statistics(current_operator_info, operator_history, current_operators, removed_operators),
        'time_to_service': time_to_service_stats
    }
    
    return analytics_data


def prepare_operators_for_analytics(operator_info, operator_history=None):
    """
    Prepare operator data optimized for analytics visualizations
    """
    if not operator_info:
        return []
    
    operators_data = []
    
    for operator_name, info in operator_info.items():
        # Handle different data structure formats
        if isinstance(info, dict):
            # Standard format
            status = info.get('current_status') or info.get('latest_status', 'UNKNOWN')
            division = info.get('division', 'Unknown')
            provider = info.get('provider', 'Unknown')
            first_appeared = info.get('first_appeared', '')
            latest_date = info.get('latest_date', '')
            days_in_status = info.get('days_in_current_status', 0)
            
            # If first_appeared is empty and we have operator_history, calculate it
            if not first_appeared and operator_history and operator_name in operator_history:
                try:
                    import pandas as pd
                    # Get all dates for this operator and find the minimum
                    operator_dates = list(operator_history[operator_name].keys())
                    if operator_dates:
                        # Convert to datetime objects and find minimum
                        date_objects = [pd.to_datetime(date) for date in operator_dates]
                        first_date = min(date_objects)
                        first_appeared = first_date.strftime('%Y-%m-%d')
                except Exception as e:
                    first_appeared = ''
            
            # If days_in_current_status is not available or is 0, calculate from dates
            if not days_in_status and first_appeared and latest_date:
                try:
                    from datetime import datetime
                    # Try different date formats
                    date_formats = ['%Y-%m-%d', '%m/%d/%Y', '%Y-%m-%d %H:%M:%S', '%m/%d/%Y %H:%M:%S']
                    first_date = None
                    last_date = None
                    
                    for fmt in date_formats:
                        try:
                            first_date = datetime.strptime(first_appeared, fmt)
                            break
                        except ValueError:
                            continue
                    
                    for fmt in date_formats:
                        try:
                            last_date = datetime.strptime(latest_date, fmt)
                            break
                        except ValueError:
                            continue
                    
                    if first_date and last_date:
                        days_in_status = (last_date - first_date).days
                    else:
                        days_in_status = 0
                except (ValueError, TypeError) as e:
                    days_in_status = 0
        else:
            # Fallback for unexpected format
            status = 'UNKNOWN'
            division = 'Unknown'
            provider = 'Unknown'
            days_in_status = 0
            first_appeared = ''
            latest_date = ''
        
        operator_data = {
            'name': operator_name,
            'status': status,
            'division': division,
            'provider': provider,
            'days_in_status': days_in_status,
            'first_appeared': first_appeared,
            'latest_date': latest_date,
            'total_days': info.get('total_days_tracked', 0) if isinstance(info, dict) else 0,
            'status_changes': info.get('status_changes', 0) if isinstance(info, dict) else 0,
            'efficiency_score': calculate_efficiency_score(info if isinstance(info, dict) else {}),
            'risk_level': calculate_risk_level(info if isinstance(info, dict) else {}),
            'performance_category': categorize_performance(info if isinstance(info, dict) else {})
        }
        operators_data.append(operator_data)
    
    return operators_data


def calculate_efficiency_score(operator_info):
    """
    Calculate an efficiency score for an operator based on various metrics
    """
    try:
        days_in_status = operator_info.get('days_in_current_status', 0)
        status = operator_info.get('current_status', '')
        total_days = operator_info.get('total_days_tracked', 1)
        
        # Base score based on status (updated for actual status names)
        status_scores = {
            'IN-SERVICE': 100,
            'IN_SERVICE': 100,
            'ACTIVE': 95,
            'PROCESSING': 80,
            'PENDING': 60,
            'SUSPENDED': 40,
            'TERMINATED': 20,
            'TERM': 20,
            'DISQUALIFIED': 15,
            'OUT OF SERVICE': 10,
            'INACTIVE': 10,
            'UNKNOWN': 30
        }
        
        base_score = status_scores.get(status, 50)
        
        # Adjust based on duration in current status
        if days_in_status > 90:
            base_score *= 0.8  # Penalize long durations
        elif days_in_status > 30:
            base_score *= 0.9
        
        # Adjust based on stability (fewer status changes is better)
        status_changes = operator_info.get('status_changes', 0)
        if status_changes > 5:
            base_score *= 0.85
        elif status_changes > 2:
            base_score *= 0.95
        
        return round(min(100, max(0, base_score)), 1)
        
    except Exception:
        return 50.0


def calculate_risk_level(operator_info):
    """
    Calculate risk level based on operator characteristics
    """
    try:
        days_in_status = operator_info.get('days_in_current_status', 0)
        status = operator_info.get('current_status', '')
        
        # High risk statuses (updated for actual status names)
        high_risk_statuses = ['SUSPENDED', 'TERMINATED', 'TERM', 'DISQUALIFIED', 'OUT OF SERVICE', 'INACTIVE']
        medium_risk_statuses = ['PENDING', 'PROCESSING', 'UNKNOWN']
        
        if status in high_risk_statuses:
            return 'HIGH'
        elif status in medium_risk_statuses:
            return 'MEDIUM'
        elif days_in_status > 180:
            return 'MEDIUM'
        elif days_in_status > 90:
            return 'LOW'
        else:
            return 'VERY_LOW'
            
    except Exception:
        return 'UNKNOWN'


def categorize_performance(operator_info):
    """
    Categorize operator performance
    """
    efficiency = calculate_efficiency_score(operator_info)
    
    if efficiency >= 90:
        return 'EXCELLENT'
    elif efficiency >= 75:
        return 'GOOD'
    elif efficiency >= 60:
        return 'AVERAGE'
    elif efficiency >= 40:
        return 'BELOW_AVERAGE'
    else:
        return 'POOR'


def prepare_time_series_analytics(operator_history):
    """
    Prepare time series data for trend analysis
    """
    if not operator_history:
        return []
    
    # Convert to DataFrame for easier processing
    df = pd.DataFrame(operator_history)
    
    if df.empty:
        return []
    
    # Group by date and status
    time_series = []
    
    try:
        # Ensure date column exists and is properly formatted
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date')
            
            # Group by date and count statuses
            daily_counts = df.groupby(['date', 'current_status']).size().unstack(fill_value=0)
            
            for date, row in daily_counts.iterrows():
                time_point = {
                    'date': date.strftime('%Y-%m-%d'),
                    'timestamp': int(date.timestamp() * 1000),
                    'status_counts': row.to_dict(),
                    'total': row.sum()
                }
                time_series.append(time_point)
                
    except Exception as e:
        print(f"Error preparing time series data: {e}")
        return []
    
    return time_series


def prepare_status_distributions(operator_info, status_analysis):
    """
    Prepare status distribution data for various charts
    """
    if not operator_info:
        return {}
    
    # Count current statuses
    status_counts = defaultdict(int)
    duration_by_status = defaultdict(list)
    
    for operator_name, info in operator_info.items():
        status = info.get('current_status', 'UNKNOWN')
        days = info.get('days_in_current_status', 0)
        
        status_counts[status] += 1
        if days > 0:
            duration_by_status[status].append(days)
    
    # Calculate statistics for each status
    distributions = {}
    for status, count in status_counts.items():
        durations = duration_by_status[status]
        
        distributions[status] = {
            'count': count,
            'percentage': round((count / len(operator_info)) * 100, 1),
            'avg_duration': round(np.mean(durations), 1) if durations else 0,
            'median_duration': round(np.median(durations), 1) if durations else 0,
            'min_duration': min(durations) if durations else 0,
            'max_duration': max(durations) if durations else 0,
            'std_duration': round(np.std(durations), 1) if durations else 0
        }
    
    return distributions


def prepare_division_analysis(operator_info):
    """
    Prepare division-based analysis data
    """
    if not operator_info:
        return {}
    
    division_data = defaultdict(lambda: {
        'total_operators': 0,
        'status_breakdown': defaultdict(int),
        'avg_duration': 0,
        'efficiency_scores': [],
        'risk_levels': defaultdict(int)
    })
    
    for operator_name, info in operator_info.items():
        division = info.get('division', 'Unknown')
        status = info.get('current_status', 'UNKNOWN')
        days = info.get('days_in_current_status', 0)
        efficiency = calculate_efficiency_score(info)
        risk = calculate_risk_level(info)
        
        division_data[division]['total_operators'] += 1
        division_data[division]['status_breakdown'][status] += 1
        division_data[division]['efficiency_scores'].append(efficiency)
        division_data[division]['risk_levels'][risk] += 1
    
    # Calculate averages and percentages
    for division, data in division_data.items():
        if data['efficiency_scores']:
            data['avg_efficiency'] = round(np.mean(data['efficiency_scores']), 1)
            data['efficiency_std'] = round(np.std(data['efficiency_scores']), 1)
        else:
            data['avg_efficiency'] = 0
            data['efficiency_std'] = 0
        
        # Convert to percentages
        total = data['total_operators']
        data['status_percentages'] = {
            status: round((count / total) * 100, 1)
            for status, count in data['status_breakdown'].items()
        }
        
        data['risk_percentages'] = {
            risk: round((count / total) * 100, 1)
            for risk, count in data['risk_levels'].items()
        }
    
    return dict(division_data)


def prepare_provider_analysis(operator_info):
    """
    Prepare provider-based analysis data
    """
    if not operator_info:
        return {}
    
    provider_data = defaultdict(lambda: {
        'total_operators': 0,
        'status_breakdown': defaultdict(int),
        'avg_duration': 0,
        'efficiency_scores': [],
        'performance_categories': defaultdict(int)
    })
    
    for operator_name, info in operator_info.items():
        provider = info.get('provider', 'Unknown')
        status = info.get('current_status', 'UNKNOWN')
        days = info.get('days_in_current_status', 0)
        efficiency = calculate_efficiency_score(info)
        performance = categorize_performance(info)
        
        provider_data[provider]['total_operators'] += 1
        provider_data[provider]['status_breakdown'][status] += 1
        provider_data[provider]['efficiency_scores'].append(efficiency)
        provider_data[provider]['performance_categories'][performance] += 1
    
    # Calculate statistics
    for provider, data in provider_data.items():
        if data['efficiency_scores']:
            data['avg_efficiency'] = round(np.mean(data['efficiency_scores']), 1)
            data['median_efficiency'] = round(np.median(data['efficiency_scores']), 1)
        else:
            data['avg_efficiency'] = 0
            data['median_efficiency'] = 0
        
        # Convert to percentages
        total = data['total_operators']
        data['status_percentages'] = {
            status: round((count / total) * 100, 1)
            for status, count in data['status_breakdown'].items()
        }
        
        data['performance_percentages'] = {
            category: round((count / total) * 100, 1)
            for category, count in data['performance_categories'].items()
        }
    
    return dict(provider_data)


def prepare_duration_analysis(operator_info):
    """
    Prepare duration analysis for histogram and distribution charts
    """
    if not operator_info:
        return {}
    
    durations = []
    duration_by_status = defaultdict(list)
    
    for operator_name, info in operator_info.items():
        days = info.get('days_in_current_status', 0)
        status = info.get('current_status', 'UNKNOWN')
        
        if days > 0:
            durations.append(days)
            duration_by_status[status].append(days)
    
    if not durations:
        return {}
    
    # Overall statistics
    analysis = {
        'overall': {
            'count': len(durations),
            'mean': round(np.mean(durations), 1),
            'median': round(np.median(durations), 1),
            'std': round(np.std(durations), 1),
            'min': min(durations),
            'max': max(durations),
            'q25': round(np.percentile(durations, 25), 1),
            'q75': round(np.percentile(durations, 75), 1)
        },
        'by_status': {}
    }
    
    # Statistics by status
    for status, status_durations in duration_by_status.items():
        if len(status_durations) >= 3:  # Need minimum data points
            analysis['by_status'][status] = {
                'count': len(status_durations),
                'mean': round(np.mean(status_durations), 1),
                'median': round(np.median(status_durations), 1),
                'std': round(np.std(status_durations), 1),
                'min': min(status_durations),
                'max': max(status_durations),
                'q25': round(np.percentile(status_durations, 25), 1),
                'q75': round(np.percentile(status_durations, 75), 1)
            }
    
    # Create histogram bins
    analysis['histogram_bins'] = create_histogram_bins(durations)
    
    return analysis


def create_histogram_bins(durations, num_bins=20):
    """
    Create histogram bins for duration data
    """
    if not durations:
        return []
    
    min_val = min(durations)
    max_val = max(durations)
    bin_width = (max_val - min_val) / num_bins
    
    bins = []
    for i in range(num_bins):
        bin_start = min_val + i * bin_width
        bin_end = min_val + (i + 1) * bin_width
        
        # Count values in this bin
        count = sum(1 for d in durations if bin_start <= d < bin_end)
        if i == num_bins - 1:  # Include max value in last bin
            count = sum(1 for d in durations if bin_start <= d <= bin_end)
        
        bins.append({
            'start': round(bin_start, 1),
            'end': round(bin_end, 1),
            'count': count,
            'percentage': round((count / len(durations)) * 100, 1)
        })
    
    return bins


def prepare_trend_data(operator_history):
    """
    Prepare trend analysis data for forecasting and pattern detection
    """
    if not operator_history:
        return {}
    
    # This would typically involve more sophisticated time series analysis
    # For now, provide basic trend indicators
    
    trend_data = {
        'growth_rates': calculate_growth_rates(operator_history),
        'seasonal_patterns': detect_seasonal_patterns(operator_history),
        'trend_indicators': calculate_trend_indicators(operator_history)
    }
    
    return trend_data


def calculate_growth_rates(operator_history):
    """
    Calculate growth rates over time
    """
    # Placeholder for growth rate calculation
    return {
        'monthly_growth': 2.5,
        'quarterly_growth': 8.1,
        'yearly_growth': 15.3
    }


def detect_seasonal_patterns(operator_history):
    """
    Detect seasonal patterns in the data
    """
    # Placeholder for seasonal pattern detection
    return {
        'has_seasonality': True,
        'peak_months': ['March', 'September'],
        'low_months': ['December', 'January']
    }


def calculate_trend_indicators(operator_history):
    """
    Calculate various trend indicators
    """
    # Placeholder for trend indicators
    return {
        'trend_direction': 'INCREASING',
        'trend_strength': 'MODERATE',
        'volatility': 'LOW'
    }


def prepare_performance_metrics(operator_info, status_analysis, current_operators=None, removed_operators=None):
    """
    Prepare performance metrics for benchmarking and comparison
    """
    if not operator_info:
        return {}
    
    # Calculate various performance metrics for CURRENT operators only
    total_current_operators = len(operator_info)
    total_historical_operators = len(current_operators) + len(removed_operators) if current_operators and removed_operators else total_current_operators
    
    active_operators = sum(1 for info in operator_info.values() 
                          if info.get('current_status') or info.get('latest_status') in ['IN_SERVICE', 'IN-SERVICE', 'ACTIVE', 'PROCESSING'])
    
    efficiency_scores = [calculate_efficiency_score(info) for info in operator_info.values()]
    
    # Calculate removal rate
    removal_rate = 0
    if removed_operators and total_historical_operators > 0:
        removal_rate = (len(removed_operators) / total_historical_operators) * 100
    
    # Calculate retention rate (inverse of removal rate)
    retention_rate = 100 - removal_rate
    
    metrics = {
        'total_volume': total_current_operators,
        'total_historical': total_historical_operators,
        'removed_count': len(removed_operators) if removed_operators else 0,
        'active_rate': round((active_operators / total_current_operators) * 100, 1) if total_current_operators > 0 else 0,
        'removal_rate': round(removal_rate, 1),
        'retention_rate': round(retention_rate, 1),
        'avg_efficiency': round(np.mean(efficiency_scores), 1) if efficiency_scores else 0,
        'efficiency_distribution': {
            'excellent': sum(1 for score in efficiency_scores if score >= 90),
            'good': sum(1 for score in efficiency_scores if 75 <= score < 90),
            'average': sum(1 for score in efficiency_scores if 60 <= score < 75),
            'below_average': sum(1 for score in efficiency_scores if 40 <= score < 60),
            'poor': sum(1 for score in efficiency_scores if score < 40)
        },
        'benchmarks': {
            'industry_avg_efficiency': 78.5,
            'target_active_rate': 85.0,
            'target_retention_rate': 80.0,
            'optimal_avg_duration': 45.0
        }
    }
    
    return metrics


def prepare_filter_options(operator_info):
    """
    Prepare filter options for the analytics dashboard
    """
    if not operator_info:
        return {}
    
    divisions = set()
    providers = set()
    statuses = set()
    
    for info in operator_info.values():
        divisions.add(info.get('division', 'Unknown'))
        providers.add(info.get('provider', 'Unknown'))
        statuses.add(info.get('current_status', 'UNKNOWN'))
    
    return {
        'divisions': sorted(list(divisions)),
        'providers': sorted(list(providers)),
        'statuses': sorted(list(statuses))
    }


def prepare_summary_statistics(operator_info, operator_history=None, current_operators=None, removed_operators=None):
    """
    Prepare summary statistics for KPI cards
    """
    if not operator_info:
        return {
            'total_volume': 0,
            'total_historical': 0,
            'active_rate': 0,
            'removal_rate': 0,
            'retention_rate': 100,
            'avg_duration': 0,
            'avg_efficiency': 0,
            'median_duration': 0,
            'total_divisions': 0,
            'total_providers': 0
        }
    
    total_current = len(operator_info)
    total_historical = len(current_operators) + len(removed_operators) if current_operators and removed_operators else total_current
    
    durations = []
    efficiency_scores = []
    active_count = 0
    divisions = set()
    providers = set()
    
    for operator_name, info in operator_info.items():
        if isinstance(info, dict):
            # Get duration
            duration = info.get('days_in_current_status', 0) or info.get('days_in_status', 0)
            if duration > 0:
                durations.append(duration)
            
            # Calculate efficiency
            efficiency = calculate_efficiency_score(info)
            efficiency_scores.append(efficiency)
            
            # Check if active
            status = info.get('current_status') or info.get('latest_status', '')
            if status in ['IN-SERVICE', 'IN_SERVICE', 'ACTIVE', 'PROCESSING']:
                active_count += 1
            
            # Collect divisions and providers
            division = info.get('division', 'Unknown')
            provider = info.get('provider', 'Unknown')
            if division and division != 'Unknown':
                divisions.add(division)
            if provider and provider != 'Unknown':
                providers.add(provider)
    
    # Calculate removal and retention rates
    removal_rate = 0
    if removed_operators and total_historical > 0:
        removal_rate = (len(removed_operators) / total_historical) * 100
    
    retention_rate = 100 - removal_rate
    
    return {
        'total_volume': total_current,
        'total_historical': total_historical,
        'active_rate': round((active_count / total_current) * 100, 1) if total_current > 0 else 0,
        'removal_rate': round(removal_rate, 1),
        'retention_rate': round(retention_rate, 1),
        'avg_duration': round(np.mean(durations), 1) if durations else 0,
        'avg_efficiency': round(np.mean(efficiency_scores), 1) if efficiency_scores else 0,
        'median_duration': round(np.median(durations), 1) if durations else 0,
        'total_divisions': len(divisions),
        'total_providers': len(providers)
    }


def create_analytics_table_config(analytics_data):
    """
    Create table configuration for analytics data display
    """
    if not analytics_data or not analytics_data.get('operators_data'):
        return None
    
    config = {
        'table_id': 'analytics-operators-table',
        'title': 'Analytics Operators Data',
        'description': 'Comprehensive operator data with analytics metrics',
        'data': analytics_data['operators_data'],
        'columns': [
            {
                'title': 'Operator Name',
                'data': 'name',
                'type': 'text',
                'searchable': True
            },
            {
                'title': 'Status',
                'data': 'status',
                'type': 'badge',
                'searchable': True
            },
            {
                'title': 'Division',
                'data': 'division',
                'type': 'text',
                'searchable': True
            },
            {
                'title': 'Provider',
                'data': 'provider',
                'type': 'text',
                'searchable': True
            },
            {
                'title': 'Days in Status',
                'data': 'days_in_status',
                'type': 'number'
            },
            {
                'title': 'Efficiency Score',
                'data': 'efficiency_score',
                'type': 'progress'
            },
            {
                'title': 'Risk Level',
                'data': 'risk_level',
                'type': 'badge'
            },
            {
                'title': 'Performance',
                'data': 'performance_category',
                'type': 'badge'
            }
        ],
        'options': {
            'pageLength': 25,
            'order': [[5, 'desc']],  # Sort by efficiency score
            'responsive': True,
            'searchable': True,
            'exportable': True
        }
    }
    
    return config 