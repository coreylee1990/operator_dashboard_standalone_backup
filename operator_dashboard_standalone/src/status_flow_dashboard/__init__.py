"""
Status Flow Dashboard Module

A comprehensive dashboard for visualizing operator status transitions
through multiple interactive visualization types.
"""

from .main import main, run_from_menu
from .data.loader import load_detailed_data
from .data.analyzer import analyze_status_transitions
from .utils.config import get_config_paths

__version__ = "1.0.0"
__all__ = [
    "main", 
    "run_from_menu",
    "load_detailed_data", 
    "analyze_status_transitions",
    "get_config_paths"
] 