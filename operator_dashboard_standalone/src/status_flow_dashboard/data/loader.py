"""
Data loading functionality for the status flow dashboard.
"""

import os
import json
from ..utils.config import get_config_paths

def load_detailed_data():
    """Load the detailed data file with proper encoding handling."""
    paths = get_config_paths()
    detailed_data_path = paths["detailed_data_path"]
    
    if os.path.exists(detailed_data_path):
        # Try multiple encodings to handle BOM and other encoding issues
        encodings_to_try = ['utf-16-le', 'utf-8-sig', 'utf-8', 'latin-1']
        
        for encoding in encodings_to_try:
            try:
                with open(detailed_data_path, 'r', encoding=encoding) as f:
                    data = json.load(f)
                    print(f"Successfully loaded data with {encoding} encoding")
                    return data
            except UnicodeDecodeError:
                print(f"Failed to decode with {encoding} encoding, trying next...")
                continue
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON with {encoding} encoding: {e}")
                continue
                
        # If we get here, all encodings failed
        print(f"Failed to read detailed data file with any encoding: {detailed_data_path}")
        return None
    else:
        print(f"Detailed data file not found: {detailed_data_path}")
        return None 