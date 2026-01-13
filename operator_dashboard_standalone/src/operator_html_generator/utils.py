"""
Utilities for data cleaning and preparation.
"""
import math
import numpy as np

def clean_for_json(obj):
    """
    Recursively clean a data structure to make it JSON serializable.
    Converts NaN, inf, -inf to None (which becomes null in JSON).
    """
    if isinstance(obj, dict):
        return {k: clean_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_for_json(elem) for elem in obj]
    elif isinstance(obj, (np.integer, np.floating, np.bool_)):
        return obj.item()
    elif isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj 