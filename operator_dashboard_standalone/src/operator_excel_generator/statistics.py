"""
Statistical calculation functions for operator data.
"""
import numpy as np
from scipy.stats import skew, kurtosis, spearmanr
from datetime import datetime
from lifelines import KaplanMeierFitter

def calculate_kaplan_meier_estimates(days_list, censored=None):
    """
    Calculate Kaplan-Meier survival estimates for status durations.
    
    Args:
        days_list: List of day values representing durations in status
        censored: Optional list of boolean values indicating if each observation is censored
                 (True = censored, False = event observed)
                 If None, assumes all events are observed (no censoring)
    
    Returns:
        Dictionary with Kaplan-Meier survival data including:
        - times: Array of time points
        - survival_probabilities: Probability of remaining in status after each time point
        - median_survival: Median survival time (time at which 50% have transitioned out)
        - confidence_intervals: Upper and lower confidence intervals (if available)
    """
    if not days_list or len(days_list) < 3:
        return {
            "times": [],
            "survival_probabilities": [],
            "median_survival": None,
            "confidence_intervals": None
        }
    
    # If censoring information isn't provided, assume all events are observed
    if censored is None:
        censored = [False] * len(days_list)
    
    try:
        # Initialize the Kaplan-Meier fitter
        kmf = KaplanMeierFitter()
        
        # Fit the model
        kmf.fit(days_list, event_observed=(~np.array(censored)))
        
        # Extract the survival function
        times = kmf.timeline
        survival_probs = kmf.survival_function_['KM_estimate'].values
        
        # Get confidence intervals if available
        try:
            lower_ci = kmf.confidence_interval_['KM_estimate_lower_0.95'].values
            upper_ci = kmf.confidence_interval_['KM_estimate_upper_0.95'].values
            confidence_intervals = {"lower_95": lower_ci.tolist(), "upper_95": upper_ci.tolist()}
        except:
            confidence_intervals = None
        
        # Calculate median survival time (time at which survival probability = 0.5)
        try:
            median_survival = kmf.median_survival_time_
        except:
            # Find closest point to 0.5 survival probability
            idx = np.argmin(np.abs(survival_probs - 0.5))
            median_survival = times[idx] if idx < len(times) else None
        
        return {
            "times": times.tolist(),
            "survival_probabilities": survival_probs.tolist(),
            "median_survival": float(median_survival) if median_survival is not None else None,
            "confidence_intervals": confidence_intervals
        }
        
    except Exception as e:
        print(f"Error calculating Kaplan-Meier estimates: {str(e)}")
        return {
            "times": [],
            "survival_probabilities": [],
            "median_survival": None,
            "confidence_intervals": None,
            "error": str(e)
        }

def calculate_spc_metrics(days_list):
    """
    Calculate Statistical Process Control (SPC) metrics for a list of days.
    
    Args:
        days_list: List of day values representing durations in status
        
    Returns:
        Dictionary with SPC metrics including:
        - center_line: Process average (mean)
        - lcl: Lower Control Limit (3 sigma below mean)
        - ucl: Upper Control Limit (3 sigma above mean)
        - zone_a_lower: Lower boundary of Zone A (2-3 sigma below mean)
        - zone_a_upper: Upper boundary of Zone A (2-3 sigma above mean)
        - zone_b_lower: Lower boundary of Zone B (1-2 sigma below mean)
        - zone_b_upper: Upper boundary of Zone B (1-2 sigma above mean)
        - zone_c_lower: Lower boundary of Zone C (0-1 sigma below mean)
        - zone_c_upper: Upper boundary of Zone C (0-1 sigma above mean)
        - moving_range: Average moving range
        - mr_ucl: Upper control limit for moving range
        - nelson_violations: List of Nelson rule violations
    """
    if not days_list or len(days_list) < 5:
        return {
            "center_line": None,
            "lcl": None,
            "ucl": None,
            "process_capability": None,
            "out_of_control": False
        }
    
    try:
        # Calculate basic statistics
        mean = np.mean(days_list)
        std_dev = np.std(days_list, ddof=1)  # Sample standard deviation
        
        # Calculate control limits
        lcl = max(0, mean - 3 * std_dev)  # Prevent negative LCL for durations
        ucl = mean + 3 * std_dev
        
        # Calculate zone boundaries for Nelson rules
        zone_a_lower = mean - 2 * std_dev
        zone_a_upper = mean + 2 * std_dev
        zone_b_lower = mean - std_dev
        zone_b_upper = mean + std_dev
        
        # Calculate moving ranges (difference between consecutive points)
        moving_ranges = []
        for i in range(1, len(days_list)):
            moving_ranges.append(abs(days_list[i] - days_list[i-1]))
        
        # Calculate average moving range and control limits for moving range
        if moving_ranges:
            mr_avg = np.mean(moving_ranges)
            mr_ucl = 3.267 * mr_avg  # D4 constant for n=2
        else:
            mr_avg = None
            mr_ucl = None
        
        # Check for Nelson rule violations
        nelson_violations = []
        
        # Only check rules if we have enough data points
        if len(days_list) >= 8:
            # Rule 1: Any point more than 3 sigma from center line
            if any(x > ucl or x < lcl for x in days_list):
                nelson_violations.append(1)
                
            # Rule 2: 9 points in a row on same side of center line
            runs_above = max_consecutive_above_mean(days_list, mean)
            runs_below = max_consecutive_below_mean(days_list, mean)
            if runs_above >= 9 or runs_below >= 9:
                nelson_violations.append(2)
                
            # Rule 3: 6 points in a row steadily increasing or decreasing
            if has_trend_of_length(days_list, 6):
                nelson_violations.append(3)
                
            # Rule 4: 14 points in a row alternating up and down
            if has_alternating_pattern(days_list, 14):
                nelson_violations.append(4)
                
            # Rule 5: 2 out of 3 points in Zone A or beyond
            if points_in_zone_a(days_list, mean, std_dev, 2, 3):
                nelson_violations.append(5)
                
            # Rule 6: 4 out of 5 points in Zone B or beyond
            if points_in_zone_b(days_list, mean, std_dev, 4, 5):
                nelson_violations.append(6)
                
            # Rule 7: 15 points in a row in Zone C
            if points_in_zone_c(days_list, mean, std_dev, 15):
                nelson_violations.append(7)
                
            # Rule 8: 8 points in a row outside Zone C
            if points_outside_zone_c(days_list, mean, std_dev, 8):
                nelson_violations.append(8)
        
        # Calculate process capability (Cp)
        # For durations data, usually there is only an upper specification limit
        # As an approximation, we'll use 2*std_dev as the process spread
        process_capability = std_dev / mean if mean > 0 else None
        
        # Determine if process is out of control
        out_of_control = len(nelson_violations) > 0
        
        return {
            "center_line": mean,
            "lcl": lcl,
            "ucl": ucl,
            "zone_a_lower": zone_a_lower,
            "zone_a_upper": zone_a_upper,
            "zone_b_lower": zone_b_lower,
            "zone_b_upper": zone_b_upper,
            "zone_c_lower": mean,  # Zone C lower boundary is the mean
            "zone_c_upper": zone_b_upper,  # Zone C upper boundary is Zone B upper
            "moving_range_avg": mr_avg,
            "mr_ucl": mr_ucl,
            "nelson_violations": nelson_violations,
            "process_capability": process_capability,
            "out_of_control": out_of_control
        }
    except Exception as e:
        print(f"Error calculating SPC metrics: {str(e)}")
        return {
            "center_line": None,
            "lcl": None,
            "ucl": None,
            "process_capability": None,
            "out_of_control": False,
            "error": str(e)
        }

def max_consecutive_above_mean(data, mean):
    """Count maximum consecutive points above mean."""
    max_run = 0
    current_run = 0
    
    for value in data:
        if value > mean:
            current_run += 1
            max_run = max(max_run, current_run)
        else:
            current_run = 0
            
    return max_run

def max_consecutive_below_mean(data, mean):
    """Count maximum consecutive points below mean."""
    max_run = 0
    current_run = 0
    
    for value in data:
        if value < mean:
            current_run += 1
            max_run = max(max_run, current_run)
        else:
            current_run = 0
            
    return max_run

def has_trend_of_length(data, length):
    """Check if there's a trend (increasing or decreasing) of specified length."""
    if len(data) < length:
        return False
        
    for i in range(len(data) - length + 1):
        segment = data[i:i+length]
        if all(segment[j] < segment[j+1] for j in range(length-1)) or all(segment[j] > segment[j+1] for j in range(length-1)):
            return True
            
    return False

def has_alternating_pattern(data, length):
    """Check if there's an alternating up-down pattern of specified length."""
    if len(data) < length:
        return False
        
    for i in range(len(data) - length + 1):
        segment = data[i:i+length]
        alternating_up = True
        alternating_down = True
        
        for j in range(length-1):
            if j % 2 == 0:
                if not (segment[j] < segment[j+1]):
                    alternating_up = False
                if not (segment[j] > segment[j+1]):
                    alternating_down = False
            else:
                if not (segment[j] > segment[j+1]):
                    alternating_up = False
                if not (segment[j] < segment[j+1]):
                    alternating_down = False
                    
        if alternating_up or alternating_down:
            return True
            
    return False

def points_in_zone_a(data, mean, std_dev, n, m):
    """Check if n out of m consecutive points are in Zone A or beyond."""
    if len(data) < m:
        return False
        
    for i in range(len(data) - m + 1):
        segment = data[i:i+m]
        count = sum(1 for x in segment if x > mean + 2*std_dev or x < mean - 2*std_dev)
        if count >= n:
            return True
            
    return False

def points_in_zone_b(data, mean, std_dev, n, m):
    """Check if n out of m consecutive points are in Zone B or beyond."""
    if len(data) < m:
        return False
        
    for i in range(len(data) - m + 1):
        segment = data[i:i+m]
        count = sum(1 for x in segment if x > mean + std_dev or x < mean - std_dev)
        if count >= n:
            return True
            
    return False

def points_in_zone_c(data, mean, std_dev, length):
    """Check if consecutive points are all in Zone C."""
    if len(data) < length:
        return False
        
    for i in range(len(data) - length + 1):
        segment = data[i:i+length]
        if all(mean - std_dev < x < mean + std_dev for x in segment):
            return True
            
    return False

def points_outside_zone_c(data, mean, std_dev, length):
    """Check if consecutive points are all outside Zone C."""
    if len(data) < length:
        return False
        
    for i in range(len(data) - length + 1):
        segment = data[i:i+length]
        if all(x <= mean - std_dev or x >= mean + std_dev for x in segment):
            return True
            
    return False

def calculate_advanced_statistics(days_list):
    """
    Calculate advanced statistical measures for a list of days.
    (Regular method: statistics are based on total days per unique operator)
    
    Args:
        days_list: List of day values
        
    Returns:
        Dictionary with various statistical measures
    """
    if not days_list:
        return {
            "std_dev": 0,
            "variance": 0,
            "cv": 0,
            "q1": 0,
            "q3": 0,
            "iqr": 0,
            "lower_bound": 0,
            "upper_bound": 0,
            "skewness": None,
            "kurtosis": None,
            "durations": [],
            "trend": 0,
            "survival": calculate_kaplan_meier_estimates(days_list),
            "spc": calculate_spc_metrics(days_list)
        }
    
    # Basic statistics
    mean = sum(days_list) / len(days_list)
    sorted_days = sorted(days_list)
    n = len(days_list)
    
    # Standard deviation and variance
    squared_diff_sum = sum((x - mean) ** 2 for x in days_list)
    variance = squared_diff_sum / n
    std_dev = variance ** 0.5
    
    # Coefficient of variation (as percentage)
    cv = (std_dev / mean * 100) if mean != 0 else 0
    
    # Quartiles
    q1_idx = int(n * 0.25)
    q3_idx = int(n * 0.75)
    q1 = sorted_days[q1_idx]
    q3 = sorted_days[q3_idx]
    iqr = q3 - q1
    
    # Outlier bounds
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    
    # Skewness and kurtosis using SciPy (more reliable)
    skewness = None
    kurtosis_val = None
    
    if n >= 3:
        try:
            skewness = float(skew(days_list))
        except:
            # If scipy method fails, use robust calculation
            if std_dev != 0:
                # Use Bowley's coefficient (quartile-based) for small samples
                if q3 - q1 != 0:
                    median = sorted_days[n//2] if n % 2 == 1 else (sorted_days[n//2-1] + sorted_days[n//2]) / 2
                    skewness = ((q3 - median) - (median - q1)) / (q3 - q1)
                else:
                    skewness = None
    
    if n >= 4:
        try:
            kurtosis_val = float(kurtosis(days_list))
        except:
            # If scipy method fails, use percentile-based approach for small samples
            if n >= 5:
                try:
                    p10 = np.percentile(days_list, 10)
                    p25 = np.percentile(days_list, 25)
                    p75 = np.percentile(days_list, 75)
                    p90 = np.percentile(days_list, 90)
                    
                    if p75 - p25 != 0:
                        # Approximation based on percentile ratios
                        kurtosis_val = ((p90 - p10) / (p75 - p25)) - 2.91
                    else:
                        kurtosis_val = None
                except:
                    kurtosis_val = None
    
    # Calculate trend if we have enough data points
    trend = 0
    if n >= 5:
        try:
            # Create time index (assuming days_list is chronological)
            time_idx = np.arange(len(days_list))
            # Calculate Spearman correlation to detect trend
            corr, _ = spearmanr(time_idx, days_list)
            trend = corr
        except:
            trend = 0
    
    # Calculate Kaplan-Meier survival estimates
    survival = calculate_kaplan_meier_estimates(days_list)
    
    # Calculate Statistical Process Control metrics
    spc = calculate_spc_metrics(days_list)
    
    return {
        "std_dev": std_dev,
        "variance": variance,
        "cv": cv,
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "lower_bound": lower_bound,
        "upper_bound": upper_bound,
        "skewness": skewness,
        "kurtosis": kurtosis_val,
        "durations": days_list,  # Store raw durations for further analysis
        "trend": trend,
        "survival": survival,
        "spc": spc
    }

def calculate_stats_for_active_operators(operator_history, status_durations, removed_operators):
    """
    Calculate status statistics for operators that were never removed.
    
    Args:
        operator_history: Dictionary of operator status history by date
        status_durations: Dictionary of status durations
        removed_operators: Dictionary of operators that were removed
    
    Returns:
        Dictionary with status statistics for only active operators
    """
    # Filter out removed operators
    active_operators = set(operator_history.keys()) - set(removed_operators.keys())
    
    # Calculate statistics for each status using only active operators
    results = {}
    for status in set([s for op in active_operators for dates in operator_history[op].values() for s in [dates['status']]]):
        # Collect days in this status for active operators only
        days_list = []
        operators_in_status = set()
        
        for operator in active_operators:
            if operator in status_durations and status in status_durations[operator]:
                days = status_durations[operator][status]["total_days"]
                if days > 0:
                    days_list.append(days)
                    operators_in_status.add(operator)
        
        if not days_list:
            continue
            
        # Basic statistics
        n = len(days_list)
        avg_days = sum(days_list) / n if n > 0 else 0
        min_days = min(days_list) if days_list else 0
        max_days = max(days_list) if days_list else 0
        
        # Calculate median
        sorted_days = sorted(days_list)
        median_days = sorted_days[n//2] if n % 2 == 1 else (sorted_days[n//2-1] + sorted_days[n//2]) / 2
        
        # Total operators in this status
        n_ops = len(operators_in_status)
        
        # Advanced statistics
        stats = calculate_advanced_statistics(days_list)
        
        # Calculate SPC metrics
        spc = calculate_spc_metrics(days_list)
        
        # Calculate Kaplan-Meier survival estimates
        survival_data = calculate_kaplan_meier_estimates(days_list)
        
        # Extract key survival metrics
        median_survival = survival_data.get("median_survival")
        
        # Get survival rates at specific timepoints
        times = survival_data.get("times", [])
        probs = survival_data.get("survival_probabilities", [])
        
        # Find 5-day, 10-day, and 20-day survival rates
        survival_rates = {5: None, 10: None, 20: None}
        
        # Loop through times and find closest matches to 5, 10, and 20 days
        for t, p in zip(times, probs):
            for day in [5, 10, 20]:
                if t >= day and survival_rates[day] is None:
                    survival_rates[day] = p
        
        results[status] = {
            "mean": avg_days,
            "min": min_days,
            "max": max_days,
            "median": median_days,
            "total_operators": n_ops,
            "std_dev": stats["std_dev"],
            "variance": stats["variance"],
            "cv": stats["cv"],
            "q1": stats["q1"],
            "q3": stats["q3"],
            "iqr": stats["iqr"],
            "lower_bound": stats["lower_bound"],
            "upper_bound": stats["upper_bound"],
            "skewness": stats["skewness"],
            "kurtosis": stats["kurtosis"],
            "durations": days_list,  # Store raw durations
            "trend": stats["trend"],
            "survival": survival_data,
            "median_survival": median_survival,
            "5d_survival": survival_rates[5],
            "10d_survival": survival_rates[10],
            "20d_survival": survival_rates[20],
            "spc": spc  # Add SPC metrics to the results
        }
    
    return results

def calculate_days_in_status_formula(operator_row, status, operators_sheet_name="Operators"):
    """
    Creates a formula to calculate days in status for a given operator and status.
    
    This uses a comprehensive approach that correctly captures days in status by looking at:
    1. When the operator entered the status (To Status)
    2. When they left the status (From Status in future transitions)
    3. If they never left the status (current status), uses Latest Date
    
    Args:
        operator_row: Excel row number of the operator
        status: The status to calculate days for
        operators_sheet_name: Name of the operators sheet
    
    Returns:
        Excel formula string
    """
    # Make a safe version of the status for use in Excel formulas
    safe_status = status.replace('"', '""')
    
    formula = (
        # Calculate days when this status transitions to another (FROM this status)
        f'=SUMIFS(\'Status Transitions\'!$F$2:$F$10000,'   # Sum Days Between 
        f'\'Status Transitions\'!$A$2:$A$10000,{operators_sheet_name}!$A{operator_row},'  # For this operator
        f'\'Status Transitions\'!$B$2:$B$10000,"{safe_status}")'   # When From Status matches
        
        # Add days for special case: current/final status
        # If their current status is this status, add days from last transition to latest date
        f'+IF(AND({operators_sheet_name}!$B{operator_row}="{safe_status}",'
        # Check if there's a transition TO this status (arrival date)
        f'COUNTIFS(\'Status Transitions\'!$A$2:$A$10000,{operators_sheet_name}!$A{operator_row},'
        f'\'Status Transitions\'!$C$2:$C$10000,"{safe_status}")>0),'
        # Calculate days between latest arrival at this status and latest date
        f'DATEDIF('
        # Find last date they transitioned TO this status
        f'MAX(IF(AND(\'Status Transitions\'!$A$2:$A$10000={operators_sheet_name}!$A{operator_row},'
        f'\'Status Transitions\'!$C$2:$C$10000="{safe_status}"),\'Status Transitions\'!$E$2:$E$10000,0)),'
        f'{operators_sheet_name}!$F{operator_row},"D"),'  # Latest Date from operator info
        f'0)'  # If not current status, add nothing
    )
    
    return formula

def analyze_current_previous_status(operator_history, first_appearance):
    """
    Analyze the current and previous status for each operator.
    
    Args:
        operator_history: Dictionary of operator history
        first_appearance: Dictionary with first appearance dates
        
    Returns:
        Dictionary with current/previous status analysis
    """
    results = {}
    
    for operator, history in operator_history.items():
        # Get dates in order
        dates = sorted(history.keys())
        
        if not dates:
            continue
        
        # Get current status (most recent date)
        current_date = dates[-1]
        current_status = history[current_date]["status"]
        
        # Find the start date for the current status (walk back until status changes)
        current_start_date = current_date
        for i in range(len(dates) - 1, -1, -1):
            if history[dates[i]]["status"] != current_status:
                # The previous date is the start of the current status
                if i + 1 < len(dates):
                    current_start_date = dates[i + 1]
                break
            # If we reach the first date and it's still the current status
            if i == 0:
                current_start_date = dates[0]
        
        # Calculate current duration
        try:
            start_date_obj = datetime.strptime(current_start_date, "%Y-%m-%d")
            end_date_obj = datetime.strptime(current_date, "%Y-%m-%d")
            current_duration = (end_date_obj - start_date_obj).days + 1
        except (ValueError, TypeError):
            current_duration = 0
        
        # Find previous status and its duration
        previous_status = "No Previous"
        previous_start_date = "N/A"
        previous_end_date = "N/A"
        previous_duration = 0
        if current_start_date != dates[0]:
            # The previous status is the status just before the current_start_date
            idx = dates.index(current_start_date)
            if idx > 0:
                previous_end_date = dates[idx - 1]
                previous_status = history[previous_end_date]["status"]
                # Walk back to find the start of the previous status
                previous_start_date = previous_end_date
                for j in range(idx - 1, -1, -1):
                    if history[dates[j]]["status"] != previous_status:
                        if j + 1 < idx:
                            previous_start_date = dates[j + 1]
                        break
                    if j == 0:
                        previous_start_date = dates[0]
                # Calculate previous duration
                try:
                    prev_start_obj = datetime.strptime(previous_start_date, "%Y-%m-%d")
                    prev_end_obj = datetime.strptime(previous_end_date, "%Y-%m-%d")
                    previous_duration = (prev_end_obj - prev_start_obj).days + 1
                except (ValueError, TypeError):
                    previous_duration = 0
        
        results[operator] = {
            "current_status": current_status,
            "current_start_date": current_start_date,
            "current_duration": current_duration,
            "previous_status": previous_status,
            "previous_start_date": previous_start_date,
            "previous_end_date": previous_end_date,
            "previous_duration": previous_duration,
        }
    
    return results

def calculate_dsa_style_status_stats(operator_history, most_recent_date):
    """
    Calculate DSA-style status statistics.
    
    Args:
        operator_history: Dictionary of operator history
        most_recent_date: The most recent date in the data
        
    Returns:
        Tuple of (dsa_stats, current_status_counts)
    """
    status_days = {}
    current_status_counts = {}
    
    # Process each operator
    for operator, history in operator_history.items():
        # Find current status
        if most_recent_date in history:
            current_status = history[most_recent_date]["status"]
            # Count current statuses
            if current_status not in current_status_counts:
                current_status_counts[current_status] = 0
            current_status_counts[current_status] += 1
        
        # Process all statuses this operator has been in
        for status in set(info["status"] for info in history.values()):
            if status not in status_days:
                status_days[status] = []
            
            # Find all periods with this status
            dates = sorted(history.keys())
            i = 0
            while i < len(dates):
                if history[dates[i]]["status"] == status:
                    # Found start of a period with this status
                    start_idx = i
                    # Look for end of period
                    while i < len(dates) and history[dates[i]]["status"] == status:
                        i += 1
                    
                    # Calculate days in this status period
                    end_idx = i - 1
                    start_date = datetime.strptime(dates[start_idx], "%Y-%m-%d")
                    end_date = datetime.strptime(dates[end_idx], "%Y-%m-%d")
                    days = (end_date - start_date).days + 1
                    
                    # Record this period
                    status_days[status].append(days)
                else:
                    i += 1
    
    # Calculate statistics for each status
    result = {}
    for status, days_list in status_days.items():
        if not days_list:
            continue
            
        count = len(days_list)
        mean = sum(days_list) / count if count > 0 else 0
        median = sorted(days_list)[count // 2] if count % 2 == 1 else (sorted(days_list)[count // 2 - 1] + sorted(days_list)[count // 2]) / 2
        min_val = min(days_list)
        max_val = max(days_list)
        
        # Advanced statistics
        if count > 1:
            variance = sum((x - mean) ** 2 for x in days_list) / count
            std_dev = variance ** 0.5
            cv = (std_dev / mean * 100) if mean != 0 else 0
            
            # Calculate quartiles
            sorted_days = sorted(days_list)
            q1_idx = int(count * 0.25)
            q3_idx = int(count * 0.75)
            q1 = sorted_days[q1_idx]
            q3 = sorted_days[q3_idx]
            iqr = q3 - q1
            
            # Calculate bounds
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            
            # Calculate skewness and kurtosis using SciPy (more reliable)
            skewness = None
            kurt = None
            if count >= 3:
                try:
                    skewness = float(skew(days_list))
                except:
                    skewness = None
            
            if count >= 4:
                try:
                    kurt = float(kurtosis(days_list))
                except:
                    kurt = None
            
            # Calculate trend
            trend = 0
            if count >= 5:
                try:
                    # Create time index (assuming days_list is chronological)
                    time_idx = np.arange(len(days_list))
                    # Calculate Spearman correlation to detect trend
                    corr, _ = spearmanr(time_idx, days_list)
                    trend = corr
                except:
                    trend = 0
            
            # Calculate Kaplan-Meier survival estimates
            survival_data = calculate_kaplan_meier_estimates(days_list)
            
            # Extract key survival metrics
            median_survival = survival_data.get("median_survival")
            
            # Get survival rates at specific timepoints
            times = survival_data.get("times", [])
            probs = survival_data.get("survival_probabilities", [])
            
            # Find 5-day, 10-day, and 20-day survival rates
            survival_rates = {5: None, 10: None, 20: None}
            
            # Loop through times and find closest matches to 5, 10, and 20 days
            for t, p in zip(times, probs):
                for day in [5, 10, 20]:
                    if t >= day and survival_rates[day] is None:
                        survival_rates[day] = p
        else:
            variance = 0
            std_dev = 0
            cv = 0
            q1 = days_list[0]
            q3 = days_list[0]
            iqr = 0
            lower_bound = days_list[0]
            upper_bound = days_list[0]
            skewness = None
            kurt = None
            trend = 0
            median_survival = days_list[0]
            survival_rates = {5: None, 10: None, 20: None}
        
        result[status] = {
            "count": count,
            "mean": mean,
            "median": median,
            "min": min_val,
            "max": max_val,
            "var": variance,
            "std": std_dev,
            "cv": cv,
            "q1": q1,
            "q3": q3,
            "iqr": iqr,
            "lower": lower_bound,
            "upper": upper_bound,
            "skewness": skewness,
            "kurtosis": kurt,
            "durations": days_list,  # Store raw durations
            "trend": trend,
            "survival": calculate_kaplan_meier_estimates(days_list),
            "median_survival": median_survival,
            "5d_survival": survival_rates[5],
            "10d_survival": survival_rates[10],
            "20d_survival": survival_rates[20]
        }
    
    return result, current_status_counts 

def calculate_status_risk_metrics(
    operator_history, 
    current_previous_status_analysis, 
    active_status_stats, 
    all_transitions, 
    happy_path_positions,
    current_status_counts_total,
    at_risk_std_dev_multiplier=1.0
):
    """
    Calculates risk metrics for each status, including at-risk operators
    and probability of regression.
    Uses the same data as the rest of the Status Analysis sheet.
    """
    # Debug: Print keys and sample values for all main inputs
    print("[DEBUG] active_status_stats keys:", list(active_status_stats.keys()))
    if active_status_stats:
        k = next(iter(active_status_stats))
        print(f"[DEBUG] Sample active_status_stats['{k}']:", active_status_stats[k])
    print("[DEBUG] current_previous_status_analysis keys:", repr(list(current_previous_status_analysis.keys())[:5]))
    if current_previous_status_analysis:
        k = next(iter(current_previous_status_analysis))
        print(f"[DEBUG] Sample current_previous_status_analysis['{repr(k)}']:", repr(current_previous_status_analysis[k]))
    print("[DEBUG] current_status_counts_total:", current_status_counts_total)

    risk_metrics_results = {}

    # Gather all statuses present in active stats or current counts
    all_relevant_statuses = set(active_status_stats.keys()) | set(current_status_counts_total.keys())

    for status_name in all_relevant_statuses:
        # Get stats for this status
        stats = active_status_stats.get(status_name, {})
        mean_dur = stats.get("mean")
        std_dur = stats.get("std_dev")
        median_dur = stats.get("median")
        q3_dur = stats.get("q3")
        q1_dur = stats.get("q1")
        durations = stats.get("durations", [])
        total_in_status = current_status_counts_total.get(status_name, 0)

        # Calculate at-risk threshold
        threshold = None
        if mean_dur is not None and std_dur is not None and mean_dur > 0:
            threshold1 = mean_dur + (0.5 * std_dur)
            threshold2 = q3_dur + (q3_dur - q1_dur) if q3_dur is not None and q1_dur is not None else None
            threshold3 = median_dur + (q3_dur - median_dur) if median_dur is not None and q3_dur is not None else None
            thresholds = [t for t in [threshold1, threshold2, threshold3] if t is not None and median_dur is not None and t > median_dur]
            if thresholds:
                threshold = min(thresholds)
            else:
                threshold = median_dur * 1.5 if median_dur is not None else mean_dur
        elif median_dur is not None:
            threshold = median_dur * 1.5
        else:
            threshold = 0

        # Count at-risk operators
        at_risk_count = 0
        for op_name, op_data in current_previous_status_analysis.items():
            if op_data.get("current_status") == status_name:
                current_duration = op_data.get("current_duration", 0)
                if current_duration > threshold:
                    at_risk_count += 1

        # Calculate at-risk percentage
        at_risk_percentage = (at_risk_count / total_in_status * 100) if total_in_status > 0 else 0.0

        # Calculate regression probability
        from_status_pos = happy_path_positions.get(status_name, -1)
        regression_count = 0
        total_transitions = 0
        for operator_transitions in all_transitions.values():
            for transition in operator_transitions:
                if transition["from_status"] == status_name:
                    total_transitions += 1
                    to_status = transition["to_status"]
                    to_pos = happy_path_positions.get(to_status, -1)
                    if to_pos != -1 and to_pos < from_status_pos:
                        regression_count += 1
        regression_prob = (regression_count / total_transitions * 100) if total_transitions > 0 else 0.0

        # Debug output
        print(f"[RISK METRICS] Status: {status_name}")
        print(f"  Mean: {mean_dur}, Std: {std_dur}, Median: {median_dur}, Q3: {q3_dur}, Q1: {q1_dur}")
        print(f"  Threshold: {threshold}, At-risk count: {at_risk_count}, Total in status: {total_in_status}")
        print(f"  Regression: {regression_count}/{total_transitions} ({regression_prob:.1f}%)")

        risk_metrics_results[status_name] = {
            "at_risk_threshold_days": round(threshold, 1) if threshold is not None else 0,
            "operators_currently_in_status": total_in_status,
            "at_risk_operator_count": at_risk_count,
            "at_risk_operator_percentage": round(at_risk_percentage, 1),
            "regression_probability": round(regression_prob, 1)
        }

    return risk_metrics_results 