"""
Flowchart visualization for the happy path status progression.
"""

import pandas as pd
from datetime import datetime
from .base import BaseVisualization
from ..utils.config import get_happy_path_structure

class FlowchartVisualization(BaseVisualization):
    """Generate HTML for the happy path flowchart."""
    
    def __init__(self, data, division=None, provider=None, date_range=None, 
                 node_size_mode='current', show_removed=True):
        super().__init__(data, show_removed)
        self.division = division
        self.provider = provider
        self.date_range = date_range
        self.node_size_mode = node_size_mode
    
    def get_container_id(self):
        return "flowchart"
    
    def get_tab_name(self):
        return "Happy Path Flowchart"
    
    def generate_javascript(self):
        # For flowchart, we generate HTML directly, not JavaScript
        return ""
    
    def generate_html(self):
        """Generate HTML for the happy path flowchart."""
        # Get the most recent date's data
        if not self.data or "operators" not in self.data:
            return ""
        
        # Get all dates from the operators dictionary
        dates = sorted(self.data["operators"].keys())
        if not dates:
            return ""
        
        # Apply date range filter if specified
        if self.date_range:
            start_date, end_date = self.date_range
            dates = [d for d in dates if start_date <= d <= end_date]
        
        if not dates:
            return ""
        
        # Initialize set to track all unique operators
        all_operators = set()
        
        # Initialize status counts dictionary
        status_counts = {}
        
        if self.node_size_mode == 'current':
            # Current Operators Mode - only use latest date
            latest_date = dates[-1]
            operators = self.data["operators"][latest_date]
            
            # Apply division and provider filters
            if self.division or self.provider:
                operators = [
                    op for op in operators 
                    if (not self.division or op["Division"] == self.division) and 
                       (not self.provider or op["Provider"] == self.provider)
                ]
            
            # Count operators in each status on the latest date
            for operator in operators:
                # Ensure status is a string
                status = str(operator["OperatorStatus"])
                status_counts[status] = status_counts.get(status, 0) + 1
                all_operators.add(operator["OperatorName"])
        else:
            # Total Historical Operators Mode - use all operators across date range
            # Initialize tracking dictionaries for operators by status
            operators_by_status = {}
            
            # Process each date
            for date in dates:
                if date not in self.data["operators"]:
                    continue
                    
                operators = self.data["operators"][date]
                
                # Apply division and provider filters
                if self.division or self.provider:
                    operators = [
                        op for op in operators 
                        if (not self.division or op["Division"] == self.division) and 
                           (not self.provider or op["Provider"] == self.provider)
                    ]
                
                # Track operators by status
                for operator in operators:
                    status = str(operator["OperatorStatus"])
                    op_name = operator["OperatorName"]
                    
                    if status not in operators_by_status:
                        operators_by_status[status] = set()
                    
                    operators_by_status[status].add(op_name)
                    all_operators.add(op_name)
            
            # Now set the counts based on unique operators who had each status
            for status, operator_set in operators_by_status.items():
                status_counts[status] = len(operator_set)
        
        # Convert all status names to strings
        status_counts = {str(k): v for k, v in status_counts.items()}
        
        # Define the happy path sequence
        happy_path, terminal_statuses = get_happy_path_structure()
        
        # Determine the title display text based on mode
        mode_display = "Current Operators" if self.node_size_mode == 'current' else "Total Historical Operators"
        
        # Generate the flowchart HTML with timestamp showing the correct mode
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        flowchart_html = f"""
        <div class="timestamp">Last updated: {timestamp} | {mode_display} in View: {len(all_operators)}</div>
        """
        
        # Generate the flowchart HTML
        html = f"""
    <div class="flow-container compact-flow">
        <div class="flow-diagram compact-diagram">
    """

        # Add main path nodes (no arrows)
        for i, status in enumerate(happy_path):
            if isinstance(status, list):
                html += f"""
                <div class="status-node vertical-group compact-node">
                """
                for sub_status in status:
                    count = status_counts.get(sub_status, 0)
                    status_class = str(sub_status).lower().replace(" ", "-").replace("(", "").replace(")", "")
                    html += f"""
                    <div class="status-box compact-box {status_class}" data-status="{sub_status}">{sub_status}<br><span class="count-badge compact-badge">{count}</span></div>
                    """
                html += """
                </div>
                """
            else:
                count = status_counts.get(status, 0)
                status_class = str(status).lower().replace(" ", "-").replace("(", "").replace(")", "")
                html += f"""
                <div class="status-node compact-node {status_class}">
                    <div class="status-box compact-box" data-status="{status}">{status}<br><span class="count-badge compact-badge">{count}</span></div>
                </div>
                """

        # Add terminal paths - only once, without arrows between them
        html += """
        <div class="terminal-paths compact-terminal">
        """
        for status in terminal_statuses:
            count = status_counts.get(status, 0)
            status_class = str(status).lower().replace(" ", "-").replace("(", "").replace(")", "")
            html += f"""
            <div class="status-node compact-node {status_class}">
                <div class="status-box compact-box" data-status="{status}">{status}<br><span class="count-badge compact-badge">{count}</span></div>
            </div>
            """
        
        # Add removed status if we have any and show_removed is true
        if self.show_removed and "REMOVED" in status_counts and status_counts["REMOVED"] > 0:
            count = status_counts["REMOVED"]
            html += f"""
            <div class="status-node compact-node removed">
                <div class="status-box compact-box" data-status="REMOVED" style="border: 2px dashed #cc0000;">REMOVED<br><span class="count-badge compact-badge">{count}</span></div>
            </div>
            """
        html += """
        </div>
        """
        html += """
        </div>
    </div>
        """
        
        return flowchart_html + html 