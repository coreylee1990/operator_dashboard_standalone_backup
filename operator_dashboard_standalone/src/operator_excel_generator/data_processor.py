"""
Data processing functions for operator data analysis.
"""
from datetime import datetime
from .constants import TERMINAL_STATUSES, HAPPY_PATH, HAPPY_PATH_GROUPS

def extract_operator_data(data):
    """
    Extract and structure operator data across all dates, 
    including both current and removed operators.
    
    Args:
        data: The detailed data dictionary
    
    Returns:
        Tuple of (operator_history, first_appearance, constants, operator_set, removed_operators)
    """
    if not data or "operators" not in data:
        print("No operator data available")
        return None, None, None, None, None
    
    # Get sorted dates
    dates = sorted(data["metadata"]["dates"])
    
    if not dates:
        print("No dates found in data")
        return None, None, None, None, None
    
    # Get the most recent date
    most_recent_date = dates[-1]
    print(f"Most recent date: {most_recent_date}")
    
    # Get operators from the most recent date (current operators)
    current_operators = set()
    for operator in data["operators"].get(most_recent_date, []):
        current_operators.add(operator["OperatorName"])
    
    print(f"Found {len(current_operators)} operators on the most recent date")
    
    # Extract data for ALL operators
    operator_history = {}
    first_appearance = {}
    last_appearance = {}  # Track last appearance for all operators
    statuses = set()
    divisions = set()
    providers = set()
    
    # Process all dates to build history
    for date_str in dates:
        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
        
        for operator in data["operators"].get(date_str, []):
            operator_name = operator["OperatorName"]
            
            # Record status - convert all values to strings to handle NaN values
            status = str(operator["OperatorStatus"]).strip()
            division = str(operator.get("Division", "Unknown")).strip()
            provider = str(operator.get("Provider", "Unknown")).strip()
            
            # Replace "nan" with "Unknown"
            if status.lower() == "nan":
                status = "Unknown"
            if division.lower() == "nan":
                division = "Unknown"
            if provider.lower() == "nan":
                provider = "Unknown"
            
            # Add to constants
            statuses.add(status)
            divisions.add(division)
            providers.add(provider)
            
            # Initialize operator history if needed
            if operator_name not in operator_history:
                operator_history[operator_name] = {}
                first_appearance[operator_name] = date_str
            
            # Update last appearance
            last_appearance[operator_name] = date_str
            
            # Store status for this date
            operator_history[operator_name][date_str] = {
                "status": status,
                "date": date_obj,
                "division": division,
                "provider": provider
            }
    
    # Identify operators that were removed (appeared in data but not in most recent date)
    removed_operators = {}
    for operator_name, last_date in last_appearance.items():
        if operator_name not in current_operators:
            removed_operators[operator_name] = last_date
    
    # Create constants dict - convert all values to strings
    constants = {
        "statuses": sorted([str(s) for s in statuses]),
        "divisions": sorted([str(d) for d in divisions]),
        "providers": sorted([str(p) for p in providers]),
        "HAPPY_PATH_GROUPS": HAPPY_PATH_GROUPS
    }
    
    print(f"Processed history for {len(operator_history)} total operators")
    print(f"Found {len(removed_operators)} removed operators")
    print(f"Found {len(statuses)} unique statuses, {len(divisions)} divisions, and {len(providers)} providers")
    
    return operator_history, first_appearance, constants, current_operators, removed_operators

def get_latest_operator_info(data, operator_history):
    """
    Get the latest information for each operator.
    
    Args:
        data: The detailed data dictionary
        operator_history: Dictionary of operator history
        
    Returns:
        Dictionary with the latest info for each operator
    """
    operator_info = {}
    
    for operator_name, history in operator_history.items():
        # Get the latest date for this operator
        latest_date = max(history.keys())
        latest_info = history[latest_date]
        
        operator_info[operator_name] = {
            "latest_status": latest_info["status"],
            "latest_date": latest_date,
            "division": latest_info["division"],
            "provider": latest_info["provider"]
        }
    
    return operator_info

def calculate_status_durations(operator_history):
    """
    Calculate the time spent by each operator in each status.
    (Regular method: sums all days for each unique operator in each status)
    
    Args:
        operator_history: Dictionary of operator history
        
    Returns:
        Dictionary with duration information for each operator
    """
    status_durations = {}
    
    for operator_name, history in operator_history.items():
        # Initialize duration tracking for this operator
        status_durations[operator_name] = {}
        
        # Sort dates for chronological processing
        sorted_dates = sorted(history.keys())
        
        if not sorted_dates:
            continue
            
        # Process each date to determine status spans
        current_status = None
        current_status_start = None
        
        for i, date_str in enumerate(sorted_dates):
            status = history[date_str]["status"]
            date_obj = history[date_str]["date"]
            
            # If this is the first date or status changed
            if current_status is None or status != current_status:
                # If not the first date, calculate duration for previous status
                if current_status is not None:
                    # Calculate days in previous status
                    days = (date_obj - current_status_start).days
                    
                    # If days is 0 (same day transition), count as at least 1 day
                    if days < 1:
                        days = 1
                        
                    # Initialize this status if needed
                    if current_status not in status_durations[operator_name]:
                        status_durations[operator_name][current_status] = {
                            "total_days": 0,
                            "periods": []
                        }
                        
                    # Add duration
                    status_durations[operator_name][current_status]["total_days"] += days
                    status_durations[operator_name][current_status]["periods"].append({
                        "start_date": current_status_start_str,
                        "end_date": date_str,
                        "days": days
                    })
                
                # Update tracking for new status
                current_status = status
                current_status_start = date_obj
                current_status_start_str = date_str
                
        # Handle the final status (still active)
        if current_status is not None:
            # For the final status, calculate days up to the latest date in data
            latest_date_str = sorted_dates[-1]
            latest_date = history[latest_date_str]["date"]
            
            # Ensure at least 1 day is counted for latest status
            days = (latest_date - current_status_start).days + 1
            if days < 1:
                days = 1
                
            # Initialize if needed
            if current_status not in status_durations[operator_name]:
                status_durations[operator_name][current_status] = {
                    "total_days": 0,
                    "periods": []
                }
                
            # Add duration for current status
            status_durations[operator_name][current_status]["total_days"] += days
            status_durations[operator_name][current_status]["periods"].append({
                "start_date": current_status_start_str,
                "end_date": latest_date_str,
                "days": days
            })
    
    return status_durations

def identify_status_transitions(operator_history):
    """
    Identify all status transitions for each operator.
    
    Args:
        operator_history: Dictionary of operator status history by date
    
    Returns:
        Dictionary mapping operators to their status transitions
    """
    transitions = {}
    
    # For each operator
    for operator, history in operator_history.items():
        transitions[operator] = []
        
        # Get the dates this operator appears in, sorted
        operator_dates = sorted(history.keys())
        
        if len(operator_dates) < 2:
            continue
        
        # Group consecutive dates with the same status
        current_status = None
        status_start_date = None
        
        for i, date in enumerate(operator_dates):
            status = history[date]["status"]
            
            # If this is the first date or status changed
            if current_status is None:
                current_status = status
                status_start_date = date
            elif status != current_status:
                # We have a transition
                # Find the last date with the previous status
                prev_status_end_date = operator_dates[i-1]
                
                # Record transition
                transitions[operator].append({
                    "from_date": status_start_date,
                    "to_date": date,
                    "from_status": current_status,
                    "to_status": status,
                    "days": (history[date]["date"] - history[status_start_date]["date"]).days
                })
                
                # Set up for the next status
                current_status = status
                status_start_date = date
    
    return transitions

def calculate_happy_path_progress(operator_history, happy_path=HAPPY_PATH):
    """
    Calculate each operator's progress through the happy path.
    
    Args:
        operator_history: Dictionary of operator status history by date
        happy_path: List of statuses in the ideal progression
    
    Returns:
        Dictionary with operator happy path metrics
    """
    progress_metrics = {}
    
    # Create a map of happy path positions for quick lookup
    happy_path_positions = {status: idx for idx, status in enumerate(happy_path)}
    
    # For each operator
    for operator, history in operator_history.items():
        # Get the dates this operator appears in, sorted
        operator_dates = sorted(history.keys())
        
        if not operator_dates:
            continue
        
        # Track highest achieved position in happy path
        highest_position = -1
        highest_status = None
        current_position = -1
        current_status = history[operator_dates[-1]]["status"]
        
        # Calculate regressions (moving backward in happy path)
        regressions = 0
        previous_position = -1
        
        # Analyze path through statuses
        for date in operator_dates:
            status = history[date]["status"]
            
            # Get position in happy path (-1 if not in happy path)
            position = happy_path_positions.get(status, -1)
            
            # Update highest achieved position
            if position > highest_position:
                highest_position = position
                highest_status = status
            
            # Check for regression
            if previous_position > -1 and position > -1 and position < previous_position:
                regressions += 1
            
            previous_position = position
        
        # Current position
        current_position = happy_path_positions.get(current_status, -1)
        
        # Calculate progress percentage (based on highest achieved)
        max_position = len(happy_path) - 1
        progress_pct = (highest_position / max_position * 100) if highest_position >= 0 and max_position > 0 else 0
        
        # Store metrics
        progress_metrics[operator] = {
            "highest_position": highest_position,
            "highest_status": highest_status,
            "current_position": current_position,
            "current_status": current_status,
            "progress_percentage": round(progress_pct, 1),
            "regressions": regressions,
            "in_terminal_status": current_status in TERMINAL_STATUSES
        }
    
    return progress_metrics 