"""
Time to Service Calculator
Calculates the average time for operators to progress from REGISTRATION to IN-SERVICE status
"""

import pandas as pd
from datetime import datetime, timedelta
from collections import defaultdict


def calculate_time_to_service(operator_history, cutoff_days=365):
    """
    Calculate Time to Service metric from historical operator data.
    
    Args:
        operator_history: Dict with operator history data (date -> operators)
        cutoff_days: Only include operators who first appeared in REGISTRATION within this many days
        
    Returns:
        Dict with time to service statistics
    """
    
    if not operator_history:
        return {
            'average_days': 0,
            'operator_count': 0,
            'operators': [],
            'distribution': {
                'min': 0,
                'max': 0,
                'median': 0
            }
        }
    
    # Reorganize data by operator name to track journeys
    operator_journeys = defaultdict(list)
    
    print(f"Processing {len(operator_history)} dates of historical data...")
    
    # Process historical data to build operator journeys
    for date_str, date_data in operator_history.items():
        try:
            # Handle various date formats
            if 'T' in date_str:
                date_obj = datetime.strptime(date_str.split('T')[0], '%Y-%m-%d')
            else:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        except (ValueError, TypeError):
            print(f"Skipping invalid date: {date_str}")
            continue
            
        # Handle different data structures
        if isinstance(date_data, dict):
            # Date -> operators dict
            for operator_name, operator_data in date_data.items():
                if isinstance(operator_data, dict):
                    status = operator_data.get('status') or operator_data.get('OperatorStatus')
                    division = operator_data.get('division') or operator_data.get('Division')
                    provider = operator_data.get('provider') or operator_data.get('Provider')
                    
                    if status and not pd.isna(status) and str(status).strip():
                        operator_journeys[operator_name].append({
                            'date': date_obj,
                            'status': str(status).strip(),
                            'division': division,
                            'provider': provider
                        })
        elif isinstance(date_data, list):
            # Date -> list of operators
            for operator_data in date_data:
                if isinstance(operator_data, dict):
                    operator_name = operator_data.get('name') or operator_data.get('OperatorName')
                    status = operator_data.get('status') or operator_data.get('OperatorStatus')
                    division = operator_data.get('division') or operator_data.get('Division')
                    provider = operator_data.get('provider') or operator_data.get('Provider')
                    
                    if operator_name and status and not pd.isna(status) and str(status).strip():
                        operator_journeys[operator_name].append({
                            'date': date_obj,
                            'status': str(status).strip(),
                            'division': division,
                            'provider': provider
                        })
    
    print(f"Found {len(operator_journeys)} unique operators in historical data")
    
    # Calculate cutoff date (increased to 1 year to get more data)
    cutoff_date = datetime.now() - timedelta(days=cutoff_days)
    print(f"Using cutoff date: {cutoff_date.strftime('%Y-%m-%d')} ({cutoff_days} days ago)")
    
    # Find operators who completed REGISTRATION → IN-SERVICE journey
    time_to_service_data = []
    registration_statuses = ['REGISTRATION', 'REGISTERED']
    in_service_statuses = ['IN-SERVICE', 'IN_SERVICE', 'ACTIVE']
    
    for operator_name, journey in operator_journeys.items():
        # Sort journey by date
        journey.sort(key=lambda x: x['date'])
        
        # Find first appearance in REGISTRATION
        first_registration = None
        reached_in_service = None
        
        for entry in journey:
            # Look for first REGISTRATION status
            if entry['status'] in registration_statuses and first_registration is None:
                first_registration = entry
            
            # Look for IN-SERVICE status (after registration)
            if entry['status'] in in_service_statuses and first_registration is not None:
                reached_in_service = entry
                break  # Take the first time they reached IN-SERVICE after registration
        
        # Calculate time to service if both conditions are met
        if first_registration and reached_in_service:
            # Only include if they started registration in the specified time window
            if first_registration['date'] >= cutoff_date:
                days_to_service = (reached_in_service['date'] - first_registration['date']).days
                
                # Only include positive durations (sanity check)
                if days_to_service >= 0:
                    time_to_service_data.append({
                        'operator_name': operator_name,
                        'first_registration_date': first_registration['date'].strftime('%Y-%m-%d'),
                        'in_service_date': reached_in_service['date'].strftime('%Y-%m-%d'),
                        'days_to_service': days_to_service,
                        'division': first_registration['division'],
                        'provider': first_registration['provider']
                    })
    
    print(f"Found {len(time_to_service_data)} operators who completed REGISTRATION -> IN-SERVICE journey")
    
    # Calculate statistics
    if time_to_service_data:
        days_list = [op['days_to_service'] for op in time_to_service_data]
        days_list.sort()
        
        # Remove outliers (over 365 days) for more realistic average
        filtered_days = [d for d in days_list if d <= 365]
        
        if filtered_days:
            average_days = sum(filtered_days) / len(filtered_days)
            median_days = filtered_days[len(filtered_days) // 2]
            
            print(f"Calculated average: {average_days:.1f} days ({len(filtered_days)} operators, {len(days_list) - len(filtered_days)} outliers removed)")
        else:
            average_days = sum(days_list) / len(days_list)
            median_days = days_list[len(days_list) // 2]
            print(f"Using all data (no filtering): {average_days:.1f} days")
        
        return {
            'average_days': round(average_days, 1),
            'operator_count': len(time_to_service_data),
            'operators': time_to_service_data[:10],  # Limit to first 10 for debugging
            'distribution': {
                'min': min(days_list),
                'max': max(days_list),
                'median': median_days
            },
            'cutoff_date': cutoff_date.strftime('%Y-%m-%d'),
            'cutoff_days': cutoff_days,
            'all_operators_count': len(operator_journeys),
            'filtered_count': len(filtered_days) if 'filtered_days' in locals() else len(days_list)
        }
    else:
        print("No operators found who completed the registration -> in-service journey")
        return {
            'average_days': 0,
            'operator_count': 0,
            'operators': [],
            'distribution': {
                'min': 0,
                'max': 0,
                'median': 0
            },
            'cutoff_date': cutoff_date.strftime('%Y-%m-%d'),
            'cutoff_days': cutoff_days,
            'all_operators_count': len(operator_journeys),
            'filtered_count': 0
        }


def prepare_time_to_service_data(data):
    """
    Prepare time to service data from the detailed records structure.
    
    Args:
        data: The loaded detailed_records.json data
        
    Returns:
        Dict with time to service statistics
    """
    
    if not data or 'operators' not in data:
        return calculate_time_to_service({})
    
    # The detailed_records.json has structure: operators -> date -> operator_data
    # We need to reorganize this for the calculation
    operators_by_date = data['operators']
    
    return calculate_time_to_service(operators_by_date) 