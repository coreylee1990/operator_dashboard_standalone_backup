"""
Data loading and processing functions for the operator excel generator.
"""
import os
import json
from .constants import DETAILED_DATA_PATH

def load_detailed_data():
    """
    Load the detailed data file with proper encoding handling.
    
    Returns:
        dict: The loaded JSON data, or None if loading failed.
    """
    if os.path.exists(DETAILED_DATA_PATH):
        # Try multiple encodings to handle BOM and other encoding issues
        encodings_to_try = ['utf-16-le', 'utf-8-sig', 'utf-8', 'latin-1']
        
        for encoding in encodings_to_try:
            try:
                with open(DETAILED_DATA_PATH, 'r', encoding=encoding) as f:
                    print(f"Attempting to load with {encoding} encoding...")
                    data = json.load(f)
                    print(f"Successfully loaded data with {encoding} encoding")
                    return data
            except UnicodeDecodeError:
                print(f"Failed to decode with {encoding} encoding, trying next...")
                continue
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON with {encoding} encoding: {e}")
                continue
        
        # Try as binary file
        print("Attempting to load as binary file...")
        try:
            with open(DETAILED_DATA_PATH, 'rb') as f:
                data = json.load(f)
                print("Successfully loaded data as binary")
                return data
        except Exception as e:
            print(f"Error loading as binary: {e}")
                
        # If we get here, all encodings failed
        print(f"Failed to read detailed data file with any encoding: {DETAILED_DATA_PATH}")
        return None
    else:
        print(f"Detailed data file not found: {DETAILED_DATA_PATH}")
        return None 