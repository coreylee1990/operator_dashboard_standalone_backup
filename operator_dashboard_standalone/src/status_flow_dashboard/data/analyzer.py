"""
Data analysis functionality for status transitions.
"""

import pandas as pd
from collections import defaultdict
from ..utils.colors import get_happy_path_order

def analyze_status_transitions(data, division=None, provider=None, date_range=None):
    """
    Analyze status transitions over time
    
    Args:
        data: The detailed data dictionary
        division: Optional division to filter by
        provider: Optional provider to filter by
        date_range: Optional tuple of (start_date, end_date) to analyze
    
    Returns:
        Dictionary with nodes and links for Sankey diagram
    """
    if not data or "operators" not in data:
        print("No operator data available")
        return None
    
    # Get sorted dates
    dates = sorted(data["metadata"]["dates"])
    
    # Apply date range filter if specified
    if date_range:
        start_date, end_date = date_range
        dates = [d for d in dates if start_date <= d <= end_date]
    
    if len(dates) < 2:
        print("Need at least two dates to analyze transitions")
        return None
    
    # Track operator statuses across dates
    operator_statuses = {}
    
    # Keep track of all operators we've ever seen
    all_operators_ever_seen = set()
    
    # Process each date
    for date in dates:
        if date not in data["operators"]:
            continue
        
        operators = data["operators"][date]
        
        # Convert to DataFrame for easier filtering
        df = pd.DataFrame(operators)
        
        # Apply filters
        if division:
            df = df[df["Division"] == division]
            
        if provider:
            df = df[df["Provider"] == provider]
            
        # Update status for each operator
        for _, row in df.iterrows():
            operator_name = row["OperatorName"]
            status = row["OperatorStatus"]
            
            # Clean up status - handle NaN, None, and trim whitespace
            if pd.isna(status) or status is None or str(status).lower() == 'nan':
                status = "UNKNOWN"
            else:
                status = str(status).strip()
            
            # Add to all operators ever seen
            all_operators_ever_seen.add(operator_name)
            
            if operator_name not in operator_statuses:
                operator_statuses[operator_name] = {}
                
            operator_statuses[operator_name][date] = status
    
    # Identify operators who disappeared from the dataset
    # These are operators who were in some earlier date but not in the last date
    removed_operators = set()
    last_date = dates[-1]
    
    for operator_name in all_operators_ever_seen:
        # Check if this operator is in the last date
        last_date_operators = pd.DataFrame(data["operators"][last_date])
        
        if division:
            last_date_operators = last_date_operators[last_date_operators["Division"] == division]
            
        if provider:
            last_date_operators = last_date_operators[last_date_operators["Provider"] == provider]
        
        in_last_date = operator_name in last_date_operators["OperatorName"].values
        
        if not in_last_date:
            removed_operators.add(operator_name)
    
    # Count transitions between statuses
    transitions = defaultdict(int)
    total_operators = len(operator_statuses)
    
    # Track all unique statuses to create nodes
    all_statuses = set()
    
    # Analyze transitions between consecutive dates
    for op_name, date_statuses in operator_statuses.items():
        date_list = sorted(date_statuses.keys())
        
        for i in range(len(date_list) - 1):
            current_date = date_list[i]
            next_date = date_list[i + 1]
            
            # Skip if dates are not consecutive in our original list
            if dates.index(next_date) - dates.index(current_date) > 1:
                continue
                
            source_status = date_statuses[current_date]
            target_status = date_statuses[next_date]
            
            # Skip if status didn't change
            if source_status == target_status:
                continue
                
            # Add to transitions
            transitions[(source_status, target_status)] += 1
            
            # Add to unique statuses
            all_statuses.add(source_status)
            all_statuses.add(target_status)
        
        # If this operator is not in the last date, add transition to REMOVED
        if op_name in removed_operators and date_list:
            last_status = date_statuses[date_list[-1]]
            transitions[(last_status, "REMOVED")] += 1
            all_statuses.add(last_status)
            all_statuses.add("REMOVED")
    
    # Convert all statuses to strings to avoid type comparison issues
    all_statuses_str = [str(status) for status in all_statuses]
    
    # Use centralized node ordering for Sankey to match the happy flow chart
    happy_path_order = get_happy_path_order()
    
    # Add any other statuses not in the happy path order, sorted alphabetically
    extra_statuses = [s for s in all_statuses_str if s not in happy_path_order]
    sorted_statuses = [s for s in happy_path_order if s in all_statuses_str] + sorted(extra_statuses)
    
    sankey_data = {
        "nodes": [{"name": status} for status in sorted_statuses],
        "links": []
    }
    
    # Map status names to indices for the links
    status_to_index = {status: i for i, status in enumerate(sorted_statuses)}
    
    # Add links data
    for (source, target), value in transitions.items():
        source_str = str(source)
        target_str = str(target)
        if source_str in status_to_index and target_str in status_to_index:
            sankey_data["links"].append({
                "source": status_to_index[source_str],
                "target": status_to_index[target_str],
                "value": value,
                "source_status": source_str,
                "target_status": target_str
            })
    
    # Add metadata
    sankey_data["metadata"] = {
        "total_operators": total_operators,
        "date_range": [dates[0], dates[-1]],
        "division": division or "All Divisions",
        "provider": provider or "All Providers",
        "total_transitions": sum(transitions.values()),
        "removed_operators": len(removed_operators)
    }
    
    return sankey_data

def extract_metadata(data):
    """Extract metadata from detailed data for filters."""
    divisions = set()
    providers = set()
    
    # Extract dates - check metadata first, then fallback to operators keys
    if "metadata" in data and "dates" in data["metadata"]:
        dates = data["metadata"]["dates"]
    elif "operators" in data:
        dates = list(data["operators"].keys())
    else:
        dates = []
    
    # Convert dates to strings to avoid type comparison issues
    dates_str = [str(date) for date in dates]
    
    # Extract divisions and providers from all dates
    if "operators" in data:
        for date in data["operators"]:
            if date in data["operators"]:
                for operator in data["operators"][date]:
                    if "Division" in operator and operator["Division"]:
                        divisions.add(str(operator["Division"]))
                    if "Provider" in operator and operator["Provider"]:
                        providers.add(str(operator["Provider"]))
    
    return {
        "divisions": sorted(list(divisions)),
        "providers": sorted(list(providers)),
        "dates": sorted(dates_str)
    } 