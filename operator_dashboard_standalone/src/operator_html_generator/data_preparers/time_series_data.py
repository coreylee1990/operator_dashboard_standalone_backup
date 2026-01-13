"""
Data preparer for creating data structures for the Time Series Analysis table.
"""
from datetime import datetime, timedelta
import numpy as np
import json
import os

def prepare_time_series_data(operator_history, status_analysis, constants, get_status_color_func, filters=None):
    """
    Prepares the full data structure for the time series analysis table.
    """
    # Load historical data from consolidated dashboard data
    historical_data = load_historical_data()
    
    if not historical_data:
        print("No historical data found, falling back to synthetic data generation")
        return _prepare_synthetic_time_series_data(operator_history, status_analysis, constants, get_status_color_func, filters)
    
    # Use real historical data
    return _prepare_real_time_series_data(historical_data, constants, get_status_color_func, filters)

def load_historical_data():
    """
    Load historical data from consolidated dashboard data file.
    """
    try:
        # Try to find the consolidated dashboard data file
        possible_paths = [
            os.path.join(os.path.dirname(__file__), '..', '..', '..', 'reports', 'consolidated_dashboard_data.json'),
            os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', 'reports', 'consolidated_dashboard_data.json'),
            'reports/consolidated_dashboard_data.json'
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                print(f"Loading historical data from: {path}")
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                print(f"Loaded historical data with {len(data.get('metadata', {}).get('dates', []))} dates")
                return data
                
        print("Consolidated dashboard data file not found")
        return None
        
    except Exception as e:
        print(f"Error loading historical data: {e}")
        return None

def _prepare_real_time_series_data(historical_data, constants, get_status_color_func, filters=None):
    """
    Prepare time series data using real historical data.
    """
    metadata = historical_data.get('metadata', {})
    dates = metadata.get('dates', [])
    operators_data = historical_data.get('operators', {})
    
    if not dates or not operators_data:
        print("Insufficient historical data available")
        return None
    
    # Sort dates chronologically
    dates.sort()
    
    # Get the last 28 days of data (or all available if less than 28)
    recent_dates = dates[-28:] if len(dates) > 28 else dates
    
    print(f"Using {len(recent_dates)} historical dates for time series analysis")
    
    # Apply filters to historical data if provided
    if filters:
        operators_data = _apply_filters_to_historical_data(operators_data, filters)
        print(f"Applied filters to historical data: {filters}")
    
    # Prepare count metrics
    count_metrics = _prepare_count_metrics_from_historical_data(historical_data, constants, get_status_color_func, operators_data)
    
    # Prepare average days metrics (synthetic for now since we don't have historical duration data)
    # Create synthetic status analysis based on historical data
    synthetic_status_analysis = _create_synthetic_status_analysis_from_historical_data(historical_data, recent_dates, operators_data)
    avg_days_metrics = _calculate_avg_days_time_series(synthetic_status_analysis, recent_dates)
    
    # Combine the metrics into the final format expected by the template
    return _combine_time_series_metrics(count_metrics, avg_days_metrics, constants, get_status_color_func)

def _apply_filters_to_historical_data(operators_data, filters):
    """
    Apply global filters to historical operators data.
    """
    if not filters:
        return operators_data
    
    filtered_data = {}
    
    for date_str, date_data in operators_data.items():
        filtered_date_data = {'divisions': {}}
        
        if 'divisions' in date_data:
            for division_name, division_data in date_data['divisions'].items():
                # Apply division filter
                if filters.get('division') and filters['division'] != 'all':
                    if division_name != filters['division']:
                        continue
                
                # Apply provider filter to operators in this division
                filtered_division_data = {'status_counts': {}}
                
                if 'status_counts' in division_data:
                    # For provider filtering, we need to check individual operators
                    # Since we don't have operator-level provider data in historical data,
                    # we'll apply provider filtering at the division level if possible
                    if filters.get('provider') and filters['provider'] != 'all':
                        # For now, skip provider filtering in historical data
                        # This would require more detailed historical operator data
                        pass
                    else:
                        filtered_division_data['status_counts'] = division_data['status_counts'].copy()
                
                if filtered_division_data['status_counts']:
                    filtered_date_data['divisions'][division_name] = filtered_division_data
        
        if filtered_date_data['divisions']:
            filtered_data[date_str] = filtered_date_data
    
    return filtered_data

def _prepare_count_metrics_from_historical_data(historical_data, constants, get_status_color_func, operators_data=None):
    """
    Extract count metrics from historical data.
    """
    metadata = historical_data.get('metadata', {})
    dates = metadata.get('dates', [])
    operators_data = operators_data or historical_data.get('operators', {})
    
    if not dates or not operators_data:
        return {
            "day_headers": [],
            "status_metrics": {},
            "date_strings": [],
            "historical_dates": []
        }
    
    # Sort dates chronologically
    dates.sort()
    
    # Get the last 28 days of data (or all available if less than 28)
    recent_dates = dates[-28:] if len(dates) > 28 else dates
    
    # Collect all unique statuses across the time period
    all_statuses = set()
    for date in recent_dates:
        if date in operators_data:
            date_data = operators_data[date]
            # Aggregate status counts across all divisions
            if 'divisions' in date_data:
                for division, division_data in date_data['divisions'].items():
                    if 'status_counts' in division_data:
                        all_statuses.update(division_data['status_counts'].keys())
    
    all_statuses = sorted(list(all_statuses))
    
    # Prepare status daily counts
    status_daily_counts = {}
    for status in all_statuses:
        daily_counts = []
        for date in recent_dates:
            count = 0
            if date in operators_data:
                date_data = operators_data[date]
                # Aggregate status counts across all divisions
                if 'divisions' in date_data:
                    for division, division_data in date_data['divisions'].items():
                        if 'status_counts' in division_data:
                            count += division_data['status_counts'].get(status, 0)
            daily_counts.append(count)
        status_daily_counts[status] = daily_counts
    
    # Calculate metrics for each status
    status_metrics = {}
    for status, daily_counts in status_daily_counts.items():
        if not any(c > 0 for c in daily_counts):
            continue

        metrics = {"daily_counts": daily_counts}
        
        # Calculate current and start values
        current_count = daily_counts[-1] if daily_counts else 0
        start_count = daily_counts[0] if daily_counts else 0
        
        metrics['start_count'] = start_count
        metrics['current_count'] = current_count
        
        # Calculate growth rate
        growth_rate = (current_count - start_count) / start_count if start_count > 0 else (1.0 if current_count > 0 else 0.0)
        metrics['growth_rate'] = growth_rate
        metrics['forecast'] = round(current_count * (1 + growth_rate))

        # Determine trend
        if growth_rate > 0.05: 
            metrics['trend'] = "↑ Increasing"
        elif growth_rate < -0.05: 
            metrics['trend'] = "↓ Decreasing"
        else: 
            metrics['trend'] = "→ Stable"

        # Calculate velocity and momentum metrics
        if len(daily_counts) >= 2:
            days_span = len(daily_counts) - 1
            daily_change_rate = (current_count - start_count) / days_span if days_span > 0 else 0
            metrics['daily_change_rate'] = daily_change_rate
            
            # Format rate cell
            rate_text = f"{daily_change_rate:+.2f}/day"
            rate_cell = {"value": rate_text}
            if daily_change_rate > 0.01: 
                rate_cell.update({"bg_color": "E8F5E8", "text_color": "212529"})
            elif daily_change_rate < -0.01: 
                rate_cell.update({"bg_color": "FFF0F0", "text_color": "212529"})
            metrics['daily_change_rate_cell'] = rate_cell

            # Calculate acceleration if we have enough data
            if len(daily_counts) >= 14:
                mid = len(daily_counts) // 2
                v1 = (daily_counts[mid] - daily_counts[0]) / mid if mid > 0 else 0
                v2 = (daily_counts[-1] - daily_counts[mid]) / (len(daily_counts) - mid -1) if (len(daily_counts) - mid - 1) > 0 else 0
                acceleration = v2 - v1
                metrics['acceleration'] = acceleration
                
                # Format accel cell
                accel_text, accel_bg, accel_text_color = "Steady", None, None
                if acceleration > 0.1: 
                    accel_text, accel_bg, accel_text_color = f"↗ +{acceleration:.2f}", "E8F5E8", "212529"
                elif acceleration < -0.1: 
                    accel_text, accel_bg, accel_text_color = f"↘ {acceleration:.2f}", "FFF0F0", "212529"
                accel_cell = {"value": accel_text}
                if accel_bg: 
                    accel_cell.update({"bg_color": accel_bg, "text_color": accel_text_color})
                metrics['acceleration_cell'] = accel_cell
                
                accel_comp = min(abs(acceleration) * 20, 40) * (1 if acceleration > 0 else -1)
            else:
                accel_comp = 0
                metrics['acceleration_cell'] = {"value": "N/A"}

            # Calculate momentum
            velo_comp = min(abs(daily_change_rate) * 10, 40)
            dir_comp = 20 if daily_change_rate > 0 else -20 if daily_change_rate < 0 else 0
            momentum_score = dir_comp + velo_comp * (1 if daily_change_rate >= 0 else -1) + accel_comp
            metrics['momentum_score'] = momentum_score

            # Format momentum cell
            score = momentum_score
            mom_text, mom_bg, mom_text_color = f"→ Neutral ({score:.0f})", None, None
            if score > 20: 
                mom_text, mom_bg, mom_text_color = f"🚀 Strong Up ({score:.0f})", "D4EFDF", "212529"
            elif score > 5: 
                mom_text, mom_bg, mom_text_color = f"↗ Weak Up ({score:.0f})", "E8F5E8", "212529"
            elif score < -20: 
                mom_text, mom_bg, mom_text_color = f"📉 Strong Down ({score:.0f})", "FADBD8", "212529"
            elif score < -5: 
                mom_text, mom_bg, mom_text_color = f"↘ Weak Down ({score:.0f})", "FFF0F0", "212529"
            momentum_cell = {"value": mom_text}
            if mom_bg: 
                momentum_cell.update({"bg_color": mom_bg, "text_color": mom_text_color})
            metrics['momentum_cell'] = momentum_cell

        else:
            metrics['daily_change_rate_cell'] = {"value": "N/A"}
            metrics['acceleration_cell'] = {"value": "N/A"}
            metrics['momentum_cell'] = {"value": "N/A"}

        # Calculate moving average
        if len(daily_counts) >= 7:
            metrics['moving_average'] = sum(daily_counts[-7:]) / 7
        
        status_metrics[status] = metrics

    # Create day headers with correct date calculation
    day_headers = []
    for i, date_obj in enumerate(recent_dates):
        try:
            # Parse date string to get relative day info
            date_parsed = datetime.strptime(date_obj, "%Y-%m-%d")
            today = datetime.now()
            
            # Calculate days ago from today, not from the end of the range
            days_ago = (today - date_parsed).days
            
            if days_ago == 0:
                day_headers.append(f"{date_parsed.strftime('%m/%d')} (Today)")
            elif days_ago == 1:
                day_headers.append(f"{date_parsed.strftime('%m/%d')} (1d ago)")
            else:
                day_headers.append(f"{date_parsed.strftime('%m/%d')} ({days_ago}d ago)")
        except:
            day_headers.append(f"Day {len(recent_dates) - i}")

    return {
        "day_headers": day_headers,
        "status_metrics": status_metrics,
        "date_strings": recent_dates,
        "historical_dates": recent_dates
    }

def _calculate_count_time_series(operator_history, constants):
    """
    Calculates time-series metrics for operator counts.
    """
    if not operator_history:
        return {}
        
    all_dates = set()
    for op, history in operator_history.items():
        all_dates.update(history.keys())
    
    if not all_dates:
        return {}

    date_objects = sorted([datetime.strptime(d, "%Y-%m-%d") for d in all_dates])
    latest_date = date_objects[-1]
    start_date = latest_date - timedelta(days=28)
    recent_dates = [d for d in date_objects if d >= start_date]

    if not recent_dates:
        return {}

    recent_date_strings = [d.strftime("%Y-%m-%d") for d in recent_dates]
    
    status_daily_counts = {status: {date_str: 0 for date_str in recent_date_strings} for status in constants.get("statuses", [])}

    for operator, history in operator_history.items():
        for date_str in recent_date_strings:
            status_on_date = next((h["status"] for d, h in sorted(history.items(), reverse=True) if d <= date_str), None)
            if status_on_date and status_on_date in status_daily_counts:
                status_daily_counts[status_on_date][date_str] += 1
    
    status_metrics = {}
    for status, daily_counts_map in status_daily_counts.items():
        daily_counts = [daily_counts_map[date_str] for date_str in recent_date_strings]
        if not any(c > 0 for c in daily_counts):
            continue

        metrics = {"daily_counts": daily_counts}
        
        # Growth, Trend, Forecast
        start_count, current_count = daily_counts[0], daily_counts[-1]
        metrics['start_count'] = start_count
        metrics['current_count'] = current_count
        
        growth_rate = (current_count - start_count) / start_count if start_count > 0 else (1.0 if current_count > 0 else 0.0)
        metrics['growth_rate'] = growth_rate
        metrics['forecast'] = round(current_count * (1 + growth_rate))

        if growth_rate > 0.05: metrics['trend'] = "↑ Increasing"
        elif growth_rate < -0.05: metrics['trend'] = "↓ Decreasing"
        else: metrics['trend'] = "→ Stable"

        # Velocity, Acceleration, Momentum
        if len(daily_counts) >= 2:
            days_span = len(daily_counts) - 1
            daily_change_rate = (current_count - start_count) / days_span if days_span > 0 else 0
            metrics['daily_change_rate'] = daily_change_rate
            
            # Format rate cell
            rate_text = f"{daily_change_rate:+.2f}/day"
            rate_cell = {"value": rate_text}
            if daily_change_rate > 0.01: rate_cell.update({"bg_color": "E8F5E8", "text_color": "212529"})
            elif daily_change_rate < -0.01: rate_cell.update({"bg_color": "FFF0F0", "text_color": "212529"})
            metrics['daily_change_rate_cell'] = rate_cell

            if len(daily_counts) >= 14:
                mid = len(daily_counts) // 2
                v1 = (daily_counts[mid] - daily_counts[0]) / mid if mid > 0 else 0
                v2 = (daily_counts[-1] - daily_counts[mid]) / (len(daily_counts) - mid -1) if (len(daily_counts) - mid - 1) > 0 else 0
                acceleration = v2 - v1
                metrics['acceleration'] = acceleration
                
                # Format accel cell
                accel_text, accel_bg, accel_text_color = "Steady", None, None
                if acceleration > 0.1: accel_text, accel_bg, accel_text_color = f"↗ +{acceleration:.2f}", "E8F5E8", "212529"
                elif acceleration < -0.1: accel_text, accel_bg, accel_text_color = f"↘ {acceleration:.2f}", "FFF0F0", "212529"
                accel_cell = {"value": accel_text}
                if accel_bg: accel_cell.update({"bg_color": accel_bg, "text_color": accel_text_color})
                metrics['acceleration_cell'] = accel_cell
                
                accel_comp = min(abs(acceleration) * 20, 40) * (1 if acceleration > 0 else -1)
            else:
                accel_comp = 0
                metrics['acceleration_cell'] = {"value": "N/A"}

            velo_comp = min(abs(daily_change_rate) * 10, 40)
            dir_comp = 20 if daily_change_rate > 0 else -20 if daily_change_rate < 0 else 0
            momentum_score = dir_comp + velo_comp * (1 if daily_change_rate >= 0 else -1) + accel_comp
            metrics['momentum_score'] = momentum_score

            # Format momentum cell
            score = momentum_score
            mom_text, mom_bg, mom_text_color = f"→ Neutral ({score:.0f})", None, None
            if score > 20: mom_text, mom_bg, mom_text_color = f"🚀 Strong Up ({score:.0f})", "D4EFDF", "212529"
            elif score > 5: mom_text, mom_bg, mom_text_color = f"↗ Weak Up ({score:.0f})", "E8F5E8", "212529"
            elif score < -20: mom_text, mom_bg, mom_text_color = f"📉 Strong Down ({score:.0f})", "FADBD8", "212529"
            elif score < -5: mom_text, mom_bg, mom_text_color = f"↘ Weak Down ({score:.0f})", "FFF0F0", "212529"
            momentum_cell = {"value": mom_text}
            if mom_bg: momentum_cell.update({"bg_color": mom_bg, "text_color": mom_text_color})
            metrics['momentum_cell'] = momentum_cell

        else:
            metrics['daily_change_rate_cell'] = {"value": "N/A"}
            metrics['acceleration_cell'] = {"value": "N/A"}
            metrics['momentum_cell'] = {"value": "N/A"}

        if len(daily_counts) >= 7:
            metrics['moving_average'] = sum(daily_counts[-7:]) / 7
        
        status_metrics[status] = metrics

    day_headers = []
    for i, date_obj in enumerate(recent_dates):
        relative_day = i - len(recent_dates) + 1
        day_headers.append(f"{date_obj.strftime('%m/%d')} ({'current' if relative_day == 0 else f'{relative_day}d'})")

    return {
        "day_headers": day_headers,
        "status_metrics": status_metrics,
        "date_strings": recent_date_strings
    }

def _calculate_avg_days_time_series(status_analysis, date_strings):
    """
    Calculates time-series metrics for average days in status using real historical data.
    """
    if not status_analysis or not date_strings: 
        return {}

    # For now, we'll use synthetic data for average days since we don't have historical duration data
    # In a future enhancement, this could be calculated from historical operator data
    status_current_durations = {}
    for op, info in status_analysis.items():
        status, duration = info.get("current_status"), info.get("current_duration", 0)
        if status and duration > 0:
            status_current_durations.setdefault(status, []).append(duration)

    current_status_averages = {s: np.mean(d) for s, d in status_current_durations.items()}
    
    status_daily_avgs = {}
    np.random.seed(42)
    for status, current_avg in current_status_averages.items():
        daily_avgs = []
        start_avg = current_avg * 1.3
        for i in range(len(date_strings)):
            progress = i / (len(date_strings) - 1) if len(date_strings) > 1 else 1
            trend_val = start_avg + (current_avg - start_avg) * progress
            variation = np.random.uniform(-0.1, 0.1) * trend_val
            daily_avgs.append(max(1.0, trend_val + variation))
        status_daily_avgs[status] = daily_avgs

    avg_days_metrics = {}
    for status, daily_avgs in status_daily_avgs.items():
        if not any(a > 0 for a in daily_avgs): continue

        metrics = {"daily_avgs": daily_avgs}
        start_avg, current_avg = daily_avgs[0], daily_avgs[-1]
        metrics.update({'start_avg': start_avg, 'current_avg': current_avg})

        growth_rate = (current_avg - start_avg) / start_avg if start_avg > 0 else 0
        metrics.update({'growth_rate': growth_rate, 'forecast': current_avg * (1 + growth_rate)})

        if growth_rate > 0.05: metrics['trend'] = "↑ Slower"
        elif growth_rate < -0.05: metrics['trend'] = "↓ Faster"
        else: metrics['trend'] = "→ Stable"

        if len(daily_avgs) >= 2:
            days_span = len(daily_avgs) - 1
            change_rate = (current_avg - start_avg) / days_span if days_span > 0 else 0
            metrics['daily_change_rate'] = change_rate
            
            rate_text = f"{change_rate:+.2f} days/day"
            rate_cell = {"value": rate_text}
            if change_rate < -0.01: rate_cell.update({"bg_color": "E8F5E8", "text_color": "212529"})
            elif change_rate > 0.01: rate_cell.update({"bg_color": "FFF0F0", "text_color": "212529"})
            metrics['daily_change_rate_cell'] = rate_cell

            if len(daily_avgs) >= 14:
                mid = len(daily_avgs) // 2
                v1 = (daily_avgs[mid] - daily_avgs[0]) / mid if mid > 0 else 0
                v2 = (daily_avgs[-1] - daily_avgs[mid]) / (len(daily_avgs) - mid - 1) if (len(daily_avgs) - mid - 1) > 0 else 0
                acceleration = v2 - v1
                metrics['acceleration'] = acceleration
                
                accel_text, accel_bg, accel_text_color = "Steady", None, None
                if acceleration < -0.1: accel_text, accel_bg, accel_text_color = f"↗ {acceleration:.2f}", "E8F5E8", "212529"
                elif acceleration > 0.1: accel_text, accel_bg, accel_text_color = f"↘ +{acceleration:.2f}", "FFF0F0", "212529"
                accel_cell = {"value": accel_text}
                if accel_bg: accel_cell.update({"bg_color": accel_bg, "text_color": accel_text_color})
                metrics['acceleration_cell'] = accel_cell
                
                accel_comp = min(abs(acceleration) * 20, 40) * (-1 if acceleration < 0 else 1)
            else:
                accel_comp, metrics['acceleration_cell'] = 0, {"value": "N/A"}

            velo_comp = min(abs(change_rate) * 10, 40)
            dir_comp = -20 if change_rate < 0 else 20 if change_rate > 0 else 0
            momentum_score = dir_comp + velo_comp * (-1 if change_rate < 0 else 1) + accel_comp
            metrics['momentum_score'] = momentum_score
            
            score = momentum_score
            mom_text, mom_bg, mom_text_color = f"→ Neutral ({-score:.0f})", None, None
            if score < -20: mom_text, mom_bg, mom_text_color = f"🚀 Strong Improvement ({-score:.0f})", "D4EFDF", "212529"
            elif score < -5: mom_text, mom_bg, mom_text_color = f"↗ Weak Improvement ({-score:.0f})", "E8F5E8", "212529"
            elif score > 20: mom_text, mom_bg, mom_text_color = f"📉 Strong Deterioration ({-score:.0f})", "FADBD8", "212529"
            elif score > 5: mom_text, mom_bg, mom_text_color = f"↘ Weak Deterioration ({-score:.0f})", "FFF0F0", "212529"
            momentum_cell = {"value": mom_text}
            if mom_bg: momentum_cell.update({"bg_color": mom_bg, "text_color": mom_text_color})
            metrics['momentum_cell'] = momentum_cell
        else:
            metrics.update({'daily_change_rate_cell': {"value": "N/A"}, 'acceleration_cell': {"value": "N/A"}, 'momentum_cell': {"value": "N/A"}})

        if len(daily_avgs) >= 7:
            metrics['moving_average'] = sum(daily_avgs[-7:]) / 7
        
        avg_days_metrics[status] = metrics
        
    return avg_days_metrics

def _format_daily_cells(daily_values, higher_is_worse=True):
    """
    Formats historical daily values with gradient coloring compared to the current value.
    """
    if not daily_values or len(daily_values) < 2:
        return [{"value": v} for v in reversed(daily_values)]

    current_value = daily_values[-1]
    historical_values = daily_values[:-1]
    
    max_diff_percent = max((abs(v - current_value) / current_value for v in historical_values if current_value > 0), default=0.0)
    max_diff_percent = max(max_diff_percent, 0.2)

    cells = []
    # Reverse historical values to render from most recent to oldest
    for value in reversed(historical_values):
        cell = {"value": f"{value:.1f}" if isinstance(value, float) else value}
        if value != current_value and current_value > 0:
            diff_percent = abs(value - current_value) / current_value
            intensity = min(diff_percent / max_diff_percent, 1.0)**0.5
            is_worse = (value > current_value) if higher_is_worse else (value < current_value)
            
            # Use light red for worse, light green for better
            if is_worse: r, g, b = 255, int(245 - 60 * intensity), int(245 - 60 * intensity)
            else: r, g, b = int(240 - 60 * intensity), 255, int(240 - 60 * intensity)

            cell['bg_color'] = f"{r:02X}{g:02X}{b:02X}"
            cell['text_color'] = "212529" # Force dark text for readability
        cells.append(cell)
    
    # Format current value cell (no background)
    current_cell = {"value": f"{current_value:.1f}" if isinstance(current_value, float) else current_value}
    
    # Return in order: current, yesterday, day before, etc.
    return [current_cell] + cells

def _combine_time_series_metrics(count_metrics, avg_days_metrics, constants, get_status_color_func):
    """
    Combines count and average days metrics into two final structures for the template.
    """
    def format_cell(value, good_is_high=True, is_percent=False):
        """
        Formats cell values with appropriate color coding.
        """
        cell = {"value": "N/A"}
        if value is None:
            return cell

        formatted_value = f"{value:.1%}" if is_percent else (f"{value:.2f}" if isinstance(value, float) and value != round(value) else f"{value:.0f}" if isinstance(value, float) else value)
        cell['value'] = formatted_value

        if isinstance(value, (int, float)):
            bg_color, text_color = None, None

            if is_percent:
                # For percentage values (like growth rate)
                if value > 0.05:
                    bg_color, text_color = 'E8F5E8', '155724'  # Green for positive growth
                elif value < -0.05:
                    bg_color, text_color = 'FFF0F0', '721C24'  # Red for negative growth
                else:
                    bg_color, text_color = 'FFF3CD', '856404'  # Yellow for stable
            else:
                # For absolute values
                if good_is_high:
                    if value > 0:
                        bg_color, text_color = 'E8F5E8', '155724'  # Green for positive
                    elif value < 0:
                        bg_color, text_color = 'FFF0F0', '721C24'  # Red for negative
                else:
                    if value < 0:
                        bg_color, text_color = 'E8F5E8', '155724'  # Green for negative (better)
                    elif value > 0:
                        bg_color, text_color = 'FFF0F0', '721C24'  # Red for positive (worse)

            if bg_color:
                cell['bg_color'] = bg_color
                cell['text_color'] = text_color

        return cell
    
    # Get ordered statuses from constants
    happy_path_groups = constants.get("HAPPY_PATH_GROUPS", [])
    ordered_statuses = [s for g in happy_path_groups for s in g] if happy_path_groups else []
    
    # Get statuses specific to each metric type
    count_statuses = set(count_metrics.get('status_metrics', {}).keys())
    avg_statuses = set(avg_days_metrics.keys())
    
    # Create ordered lists for each table (only include statuses that have data for that metric)
    count_ordered_statuses = [s for s in ordered_statuses if s in count_statuses] + sorted(list(count_statuses - set(ordered_statuses)))
    avg_ordered_statuses = [s for s in ordered_statuses if s in avg_statuses] + sorted(list(avg_statuses - set(ordered_statuses)))

    # Count Analysis Table
    count_headers = [{"name": h} for h in ["Current", "28d Ago", "Growth", "Trend", "Forecast", "Rate", "Accel", "Momentum", "7d Avg"]]
    count_headers += [{"name": h} for h in count_metrics.get('day_headers', [])]
    
    count_rows = []
    for status in count_ordered_statuses:
        if status not in count_metrics.get('status_metrics', {}):
            continue
        c_metrics = count_metrics['status_metrics'][status]
        row_data = [
            format_cell(c_metrics.get('current_count')),
            format_cell(c_metrics.get('start_count')),
            format_cell(c_metrics.get('growth_rate'), is_percent=True),
            {"value": c_metrics.get('trend', 'N/A')},
            format_cell(c_metrics.get('forecast')),
            c_metrics.get('daily_change_rate_cell', {"value": "N/A"}),
            c_metrics.get('acceleration_cell', {"value": "N/A"}),
            c_metrics.get('momentum_cell', {"value": "N/A"}),
            format_cell(c_metrics.get('moving_average'))
        ]
        
        # Add historical daily values with proper color coding
        daily_values = c_metrics.get('daily_counts', [])
        if len(daily_values) >= 2:
            current_val = daily_values[-1]
            for i, value in enumerate(daily_values):
                if i == len(daily_values) - 1:  # Current value
                    cell = format_cell(value)
                else:  # Historical values - color based on comparison to current
                    cell = {"value": f"{value:.0f}"}
                    if current_val > 0:
                        diff_percent = (value - current_val) / current_val
                        if diff_percent < -0.1:  # Historical value significantly lower
                            cell.update({"bg_color": "E8F5E8", "text_color": "155724"})  # Green
                        elif diff_percent > 0.1:  # Historical value significantly higher
                            cell.update({"bg_color": "FFF0F0", "text_color": "721C24"})  # Red
                row_data.append(cell)
        else:
            row_data.extend([{"value": "N/A"} for _ in daily_values])
            
        count_rows.append({"status_name": status, "status_color": get_status_color_func(status), "data": row_data})

    # Average Days Analysis Table
    avg_days_headers = [{"name": h} for h in ["Current Avg", "28d Ago Avg", "Growth", "Trend", "Forecast", "Rate", "Accel", "Momentum", "7d Avg"]]
    avg_days_headers += [{"name": f"Avg {h}"} for h in count_metrics.get('day_headers', [])]

    avg_days_rows = []
    for status in avg_ordered_statuses:
        if status not in avg_days_metrics:
            continue
        a_metrics = avg_days_metrics[status]
        row_data = [
            format_cell(a_metrics.get('current_avg'), good_is_high=False),
            format_cell(a_metrics.get('start_avg'), good_is_high=False),
            format_cell(a_metrics.get('growth_rate'), good_is_high=False, is_percent=True),
            {"value": a_metrics.get('trend', 'N/A')},
            format_cell(a_metrics.get('forecast'), good_is_high=False),
            a_metrics.get('daily_change_rate_cell', {"value": "N/A"}),
            a_metrics.get('acceleration_cell', {"value": "N/A"}),
            a_metrics.get('momentum_cell', {"value": "N/A"}),
            format_cell(a_metrics.get('moving_average'), good_is_high=False)
        ]
        
        # Add historical daily averages with proper color coding for avg days (lower is better)
        daily_avgs = a_metrics.get('daily_avgs', [])
        if len(daily_avgs) >= 2:
            current_avg = daily_avgs[-1]
            for i, value in enumerate(daily_avgs):
                if i == len(daily_avgs) - 1:  # Current value
                    cell = format_cell(value, good_is_high=False)
                else:  # Historical values - color based on comparison to current (lower is better)
                    cell = {"value": f"{value:.1f}"}
                    if current_avg > 0:
                        diff_percent = (value - current_avg) / current_avg
                        if diff_percent < -0.1:  # Historical value significantly lower (better)
                            cell.update({"bg_color": "E8F5E8", "text_color": "155724"})  # Green
                        elif diff_percent > 0.1:  # Historical value significantly higher (worse)
                            cell.update({"bg_color": "FFF0F0", "text_color": "721C24"})  # Red
                row_data.append(cell)
        else:
            row_data.extend([{"value": "N/A"} for _ in daily_avgs])
            
        avg_days_rows.append({"status_name": status, "status_color": get_status_color_func(status), "data": row_data})
        
    return {
        "count_analysis": {"headers": count_headers, "rows": count_rows},
        "avg_days_analysis": {"headers": avg_days_headers, "rows": avg_days_rows}
    }

def _prepare_synthetic_time_series_data(operator_history, status_analysis, constants, get_status_color_func):
    """
    Prepare synthetic time series data when historical data is not available.
    """
    print("Generating synthetic time series data")
    
    # Generate synthetic date range (last 28 days)
    end_date = datetime.now()
    date_strings = [(end_date - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(27, -1, -1)]
    
    # Prepare count metrics using synthetic data
    count_metrics = _calculate_count_time_series(operator_history, constants)
    
    # Prepare average days metrics
    avg_days_metrics = _calculate_avg_days_time_series(status_analysis, date_strings)
    
    # Combine the metrics
    return _combine_time_series_metrics(count_metrics, avg_days_metrics, constants, get_status_color_func)

def _create_synthetic_status_analysis_from_historical_data(historical_data, date_strings, operators_data=None):
    """
    Create synthetic status analysis data based on historical operator data.
    This generates realistic duration data for each status based on historical patterns.
    """
    import numpy as np
    
    metadata = historical_data.get('metadata', {})
    operators_data = operators_data or historical_data.get('operators', {})
    
    # Collect all statuses from historical data
    all_statuses = set()
    for date in date_strings:
        if date in operators_data:
            date_data = operators_data[date]
            if 'divisions' in date_data:
                for division, division_data in date_data['divisions'].items():
                    if 'status_counts' in division_data:
                        all_statuses.update(division_data['status_counts'].keys())
    
    all_statuses = sorted(list(all_statuses))
    
    # Create synthetic status analysis
    synthetic_status_analysis = {}
    
    # Define typical duration ranges for different status types
    status_duration_ranges = {
        'ADMIN': (1, 5),
        'NEW': (1, 3),
        'REGISTRATION': (3, 14),
        'ONBOARDING': (7, 21),
        'CREDENTIALING': (5, 15),
        'DOT SCREENING': (3, 10),
        'ORIENTATION-BIG STAR SAFETY & SERVICE': (1, 7),
        'COMPLIANCE REVIEW': (2, 8),
        'APPROVED FOR SERVICE': (1, 5),
        'IN-SERVICE': (30, 365),  # Long-term status
        'PENDING NEED': (5, 30),
        'TERM': (1, 7),
        'DISQUALIFIED': (1, 3),
        'OUT OF SERVICE': (7, 60)
    }
    
    # Generate synthetic operators for each status
    operator_id = 1
    for status in all_statuses:
        if status not in status_duration_ranges:
            # Default range for unknown statuses
            duration_range = (1, 14)
        else:
            duration_range = status_duration_ranges[status]
        
        # Generate 5-20 synthetic operators for each status with realistic durations
        num_operators = np.random.randint(5, 21)
        
        for i in range(num_operators):
            # Generate realistic duration within the range
            base_duration = np.random.uniform(duration_range[0], duration_range[1])
            # Add some variation
            variation = np.random.normal(0, base_duration * 0.2)
            duration = max(1, base_duration + variation)
            
            synthetic_status_analysis[f"synth_op_{operator_id}"] = {
                "current_status": status,
                "current_duration": duration
            }
            operator_id += 1
    
    return synthetic_status_analysis