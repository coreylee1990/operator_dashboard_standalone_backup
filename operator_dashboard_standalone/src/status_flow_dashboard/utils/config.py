"""
Configuration management for the status flow dashboard.
"""

import os
import json

def get_config_paths():
    """Get all the standard file paths used by the dashboard."""
    script_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    root_dir = os.path.dirname(script_dir)
    
    return {
        "script_dir": script_dir,
        "root_dir": root_dir,
        "reports_dir": os.path.join(root_dir, "reports"),
        "detailed_data_path": os.path.join(root_dir, "reports", "detailed_records.json"),
        # Move the main dashboard HTML output to the status_flow_dashboard folder
        "output_html_path": os.path.join(root_dir, "src", "status_flow_dashboard", "status_flow_dashboard.html"),
        "visualizations_dir": os.path.join(root_dir, "reports", "visualizations"),
        "status_colors_path": os.path.join(root_dir, "misc", "status_colors.json")
    }

def load_status_colors():
    """Load status colors and groups from the centralized JSON file."""
    paths = get_config_paths()
    status_colors_path = paths["status_colors_path"]
    
    try:
        with open(status_colors_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Warning: Could not load status_colors.json: {e}")
        # Return fallback configuration
        return {
            "operators": {},
            "status_groups": {},
            "description": {"operators": {}}
        }

def get_happy_path_structure():
    """Get the happy path structure from the status colors configuration for flowchart display."""
    status_colors = load_status_colors()
    status_groups = status_colors.get("status_groups", {})
    
    # Build grouped happy path structure for flowchart
    happy_path_structure = []
    terminal_statuses = []
    
    # Sort by position number and group similar statuses together
    for position in sorted(status_groups.keys(), key=int):
        group_info = status_groups[position]
        statuses = group_info.get("statuses", [])
        
        # Check if this group contains terminal statuses
        if any(status in ["TERM", "DISQUALIFIED", "OUT OF SERVICE", "PENDING NEED"] for status in statuses):
            terminal_statuses.extend(statuses)
        else:
            # For flowchart display, group related statuses together
            if len(statuses) == 1:
                happy_path_structure.append(statuses[0])
            elif len(statuses) > 1:
                # Group multiple statuses in the same position
                happy_path_structure.append(statuses)
    
    return happy_path_structure, terminal_statuses 