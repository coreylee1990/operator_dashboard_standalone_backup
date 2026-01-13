"""
Constants for the Operator Excel Generator.
"""
import os
import json

# File path definitions
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")
DETAILED_DATA_PATH = os.path.join(REPORTS_DIR, "detailed_records.json")
OUTPUT_EXCEL_PATH = os.path.join(REPORTS_DIR, "operator_status_report.xlsx")

# Load status colors and groups from JSON file
STATUS_COLORS_PATH = os.path.join(ROOT_DIR, "misc", "status_colors.json")

def _load_status_config():
    """Load status configuration from JSON file."""
    try:
        with open(STATUS_COLORS_PATH, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Warning: Could not load status_colors.json: {e}")
        # Return fallback configuration if file can't be loaded
        return {
            "status_groups": {},
            "operators": {}
        }

# Load configuration
_status_config = _load_status_config()

# Business logic definitions for operator statuses
HAPPY_PATH = [
    "NEW",
    "REGISTRATION", 
    "ONBOARDING", 
    "CREDENTIALING",
    "DOT SCREENING", "DOT SCREENING (NON)",
    "ORIENTATION- EV VIDEO ORIENTATION", 
    "ORIENTATION- AutoSync Safety and Service",
    "ORIENTATION-BIG STAR SAFETY & SERVICE", 
    "ORIENTATION-CLIENT HOSTED",
    "APPROVED-ORIENTATION BTW",
    "COMPLIANCE REVIEW",
    "SBPC APPROVED FOR SERVICE",
    "APPROVED FOR CONTRACTING",
    "APPROVED FOR LEASING",
    "APPROVED FOR SERVICE",
    "Approved for CHO (Client Hosted Orientation)",
    "IN-SERVICE"
]

# Status categories
TERMINAL_STATUSES = ["TERM", "DISQUALIFIED", "OUT OF SERVICE", "PENDING NEED"]

# Excel formatting colors
HEADER_COLOR = "72438d"
HEADER_FONT_COLOR = "FFFFFF"
CURRENT_OPERATORS_COLOR = "FFD700"  # Gold for Current Operators columns
ACTIVE_OPERATOR_COLOR = "7030A0"    # Purple for Active Operators columns
ALL_OPERATORS_COLOR = "D9D1E7"      # Light purple/lavender for All Operators columns
DSA_COLOR = "A6A6A6"               # Gray for DSA columns
RISK_ANALYSIS_COLOR = "963634"      # Light Red for Risk Analysis
AVG_DURATION_COLOR = "4F81BD"       # Blue for Average Duration section in Time Series

# Happy path groups for status ordering and display - loaded from JSON
HAPPY_PATH_GROUPS = []
STATUS_POSITION_COLORS = {}

# Build HAPPY_PATH_GROUPS and STATUS_POSITION_COLORS from JSON configuration
status_groups = _status_config.get("status_groups", {})
for position_str, group_info in status_groups.items():
    try:
        position = int(position_str)
        statuses = group_info.get("statuses", [])
        color = group_info.get("color", "#D3D3D3")
        
        # Ensure we have enough positions in HAPPY_PATH_GROUPS
        while len(HAPPY_PATH_GROUPS) <= position:
            HAPPY_PATH_GROUPS.append([])
        
        # Set the statuses for this position
        HAPPY_PATH_GROUPS[position] = statuses
        
        # Set the color for this position (remove # if present)
        if color.startswith('#'):
            color = color[1:]
        STATUS_POSITION_COLORS[position] = color
        
    except (ValueError, KeyError) as e:
        print(f"Warning: Invalid status group configuration for position {position_str}: {e}")

# Fallback to hardcoded values if JSON loading failed or is incomplete
if not HAPPY_PATH_GROUPS:
    print("Warning: Using fallback hardcoded status groups")
    HAPPY_PATH_GROUPS = [
        ["ADMIN", "Unknown"],                              # Position 0
        ["NEW"],                                           # Position 1
        ["REGISTRATION"],                                  # Position 2
        ["ONBOARDING"],                                    # Position 3
        ["CREDENTIALING"],                                 # Position 4
        ["DOT SCREENING", "DOT SCREENING (NON)"],          # Position 5
        ["ORIENTATION- EV VIDEO ORIENTATION", "ORIENTATION- AutoSync Safety and Service", 
         "ORIENTATION-BIG STAR SAFETY & SERVICE", "ORIENTATION-CLIENT HOSTED", 
         "ORIENTATION-CLIENT HOSTED (Medicar)"],           # Position 6
        ["APPROVED-ORIENTATION BTW", "APPROVED-ORIENTATION BTW(Go Link)"], # Position 7
        ["COMPLIANCE REVIEW"],       # Position 8
        ["SBPC APPROVED FOR SERVICE", "APPROVED FOR CONTRACTING", "APPROVED FOR LEASING"], # Position 9
        ["APPROVED FOR SERVICE", "Approved for CHO (Client Hosted Orientation)"], # Position 10
        ["IN-SERVICE"],                                    # Position 11
        ["PENDING NEED"],                                  # Position 12
        ["OUT OF SERVICE"],                                # Position 13
        ["DISQUALIFIED"],                                  # Position 14
        ["TERM"]                                           # Position 15
    ]

if not STATUS_POSITION_COLORS:
    print("Warning: Using fallback hardcoded status colors")
    STATUS_POSITION_COLORS = {
        0: "D3D3D3",    # Light Gray for ADMIN, Unknown
        1: "ffff00",    # Gold for NEW
        2: "00b0f0",    # Blue for REGISTRATION
        3: "ffe642",    # Darker Gold for ONBOARDING
        4: "f7d600",    # Metallic Gold for CREDENTIALING
        5: "e0ca02",    # Antique Gold for DOT SCREENING
        6: "bfbc04",    # Darker Antique Gold for ORIENTATIONs
        7: "9c9903",    # Deep Gold for APPROVED-ORIENTATION BTW
        8: "b668f2",    # Light Purple for COMPLIANCE REVIEW
        9: "945cbf",    # Amethyst for APPROVED FOR services
        10: "7030a0",   # Medium Purple for APPROVED services
        11: "61c796",   # Teal/Green for IN-SERVICE
        12: "FF9966",   # Light Orange for PENDING NEED
        13: "FF6633",   # Orange for OUT OF SERVICE
        14: "FF3300",   # Dark Orange for DISQUALIFIED
        15: "CC0000",   # Red for TERM
    } 

def get_status_color(status):
    """
    Get the color for a specific status from the JSON configuration.
    
    Args:
        status: The status name to get the color for
        
    Returns:
        The hex color code (without #) for the status, or a default gray if not found
    """
    operator_colors = _status_config.get("operators", {})
    color = operator_colors.get(status, "#D3D3D3")
    
    # Remove # if present
    if color.startswith('#'):
        color = color[1:]
    
    return color

def reload_status_config():
    """
    Reload the status configuration from the JSON file.
    Useful if the JSON file has been updated and you want to refresh the configuration.
    """
    global _status_config, HAPPY_PATH_GROUPS, STATUS_POSITION_COLORS
    
    _status_config = _load_status_config()
    
    # Rebuild groups and colors
    HAPPY_PATH_GROUPS.clear()
    STATUS_POSITION_COLORS.clear()
    
    status_groups = _status_config.get("status_groups", {})
    for position_str, group_info in status_groups.items():
        try:
            position = int(position_str)
            statuses = group_info.get("statuses", [])
            color = group_info.get("color", "#D3D3D3")
            
            # Ensure we have enough positions in HAPPY_PATH_GROUPS
            while len(HAPPY_PATH_GROUPS) <= position:
                HAPPY_PATH_GROUPS.append([])
            
            # Set the statuses for this position
            HAPPY_PATH_GROUPS[position] = statuses
            
            # Set the color for this position (remove # if present)
            if color.startswith('#'):
                color = color[1:]
            STATUS_POSITION_COLORS[position] = color
            
        except (ValueError, KeyError) as e:
            print(f"Warning: Invalid status group configuration for position {position_str}: {e}") 