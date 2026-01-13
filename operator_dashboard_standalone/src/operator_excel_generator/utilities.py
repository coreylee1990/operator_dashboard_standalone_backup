"""
Utility functions for the operator excel generator.
"""
import os
from datetime import datetime

def ensure_directory_exists(directory_path):
    """
    Ensure that a directory exists, creating it if necessary.
    
    Args:
        directory_path: Path to the directory to ensure
        
    Returns:
        bool: True if the directory exists or was created, False otherwise
    """
    try:
        if not os.path.exists(directory_path):
            os.makedirs(directory_path)
            print(f"Created directory: {directory_path}")
        return True
    except Exception as e:
        print(f"Error ensuring directory exists: {str(e)}")
        return False

def format_date(date_str, input_format="%Y-%m-%d", output_format="%m/%d/%Y"):
    """
    Format a date string from one format to another.
    
    Args:
        date_str: The date string to format
        input_format: The format of the input date string
        output_format: The desired format of the output date string
        
    Returns:
        str: The formatted date string, or the original string if formatting fails
    """
    try:
        date_obj = datetime.strptime(date_str, input_format)
        return date_obj.strftime(output_format)
    except (ValueError, TypeError):
        return date_str

def get_safe_status_name(status):
    """
    Get a safe version of a status name for use in Excel formula names.
    
    Args:
        status: The status name
        
    Returns:
        str: A safe version of the status name
    """
    # Replace characters that are not allowed in Excel formula names
    safe_name = str(status)
    for char in [' ', '-', '(', ')', '[', ']', '{', '}', '!', '@', '#', '$', '%', '^', '&', '*', '+', '=', '|', '\\', '/', ':', ';', '"', "'", '<', '>', ',', '.', '?']:
        safe_name = safe_name.replace(char, '_')
    
    # Ensure it doesn't start with a number
    if safe_name and safe_name[0].isdigit():
        safe_name = f"s_{safe_name}"
    
    return safe_name 