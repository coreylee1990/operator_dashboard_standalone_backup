"""
Charts sheet module for the operator Excel report.
"""
import numpy as np
from openpyxl.styles import PatternFill, Alignment, Font, Border, Side
from openpyxl.utils import get_column_letter
from .base_sheet import BaseSheet
from ..constants import (
    HEADER_COLOR, HEADER_FONT_COLOR, CURRENT_OPERATORS_COLOR,
    ACTIVE_OPERATOR_COLOR, ALL_OPERATORS_COLOR, DSA_COLOR
)

class ChartsSheet(BaseSheet):
    """
    Generator for the Charts sheet that contains visualizations of the data.
    """
    
    def __init__(self, workbook, data):
        """
        Initialize the Charts sheet generator.
        
        Args:
            workbook: Excel workbook
            data: Dictionary containing:
                - status_durations: Duration in each status for each operator
                - constants: Dict with statuses, divisions, providers
                - operator_history: Operator history by date
                - current_status_counts: Counts of operators currently in each status
                - active_stats: Statistics for active operators
                - dsa_stats: DSA-style status statistics
        """
        super().__init__(workbook, "Charts", data)
        self.status_durations = data.get("status_durations", {})
        self.constants = data.get("constants", {})
        self.operator_history = data.get("operator_history", {})
        self.current_status_counts = data.get("current_status_counts", {})
        self.active_stats = data.get("active_stats", {})
        self.dsa_stats = data.get("dsa_stats", {})
        
    def generate(self):
        """
        Generate the Charts sheet.
        
        Returns:
            The Charts worksheet
        """
        # Create the sheet
        self.create()
        
        # Process duration data to prepare for visualizations
        self._prepare_visualization_data()
        
        # Generate content
        self._add_status_duration_data()
        self._add_charts()
        
        # Apply final formatting
        self._apply_formatting()
        
        return self.sheet
    
    def _prepare_visualization_data(self):
        """Prepare data for the visualizations."""
        # Create a dictionary to hold durations by status
        self.duration_data = {}
        
        # Get all status names
        # Check if statuses is a dict or list and handle accordingly
        statuses = self.constants.get("statuses", {})
        if isinstance(statuses, dict):
            self.all_statuses = list(statuses.keys())
        else:
            # If it's a list, use it directly
            self.all_statuses = statuses
        
        # Extract duration data for each status from status_durations
        for operator, status_data in self.status_durations.items():
            for status, data in status_data.items():
                if status not in self.duration_data:
                    self.duration_data[status] = []
                
                total_days = data.get("total_days", 0)
                if total_days > 0:
                    self.duration_data[status].append(total_days)
        
        # Prepare box plot data
        self.box_plot_data = {
            "Status": [],
            "Min": [],
            "Q1": [],
            "Median": [],
            "Q3": [],
            "Max": [],
            "Mean": [],
            "StdDev": [],
            "Count": []
        }
        
        # Filter to only include statuses with enough data points
        self.valid_statuses = []
        
        for status in self.all_statuses:
            durations = self.duration_data.get(status, [])
            if len(durations) >= 5:  # Only include statuses with at least 5 data points
                self.valid_statuses.append(status)
                self.box_plot_data["Status"].append(status)
                self.box_plot_data["Min"].append(min(durations))
                self.box_plot_data["Q1"].append(np.percentile(durations, 25))
                self.box_plot_data["Median"].append(np.median(durations))
                self.box_plot_data["Q3"].append(np.percentile(durations, 75))
                self.box_plot_data["Max"].append(max(durations))
                self.box_plot_data["Mean"].append(np.mean(durations))
                self.box_plot_data["StdDev"].append(np.std(durations))
                self.box_plot_data["Count"].append(len(durations))
    
    def _add_status_duration_data(self):
        """Add the status duration data table to the sheet."""
        # Add headers
        headers = ["Status", "Min", "Q1", "Median", "Q3", "Max", "Mean", "StdDev", "Count"]
        
        # Apply header formatting
        self.apply_header_formatting(1, headers, HEADER_COLOR, HEADER_FONT_COLOR)
        
        # Add data rows
        for i, status in enumerate(self.box_plot_data["Status"]):
            row = i + 2
            
            # Status
            self.sheet.cell(row=row, column=1, value=status)
            
            # Min
            self.sheet.cell(row=row, column=2, value=self.box_plot_data["Min"][i])
            
            # Q1
            self.sheet.cell(row=row, column=3, value=self.box_plot_data["Q1"][i])
            
            # Median
            self.sheet.cell(row=row, column=4, value=self.box_plot_data["Median"][i])
            
            # Q3
            self.sheet.cell(row=row, column=5, value=self.box_plot_data["Q3"][i])
            
            # Max
            self.sheet.cell(row=row, column=6, value=self.box_plot_data["Max"][i])
            
            # Mean
            self.sheet.cell(row=row, column=7, value=self.box_plot_data["Mean"][i])
            
            # StdDev
            self.sheet.cell(row=row, column=8, value=self.box_plot_data["StdDev"][i])
            
            # Count
            self.sheet.cell(row=row, column=9, value=self.box_plot_data["Count"][i])
    
    def _add_charts(self):
        """
        Add charts to visualize the status durations.
        Note: This method is a placeholder. In a real implementation,
        you would use a charting library like XlsxWriter to create charts.
        """
        # Get the workbook
        workbook = self.sheet._parent
        
        # Add a note explaining that charts should be created with XlsxWriter
        note_row = len(self.valid_statuses) + 3
        note_cell = self.sheet.cell(row=note_row, column=1)
        note_cell.value = "Note: To add interactive charts to this sheet, use pandas with XlsxWriter as demonstrated in src/test_charts.py"
        note_cell.font = Font(bold=True)
        
        # Merge cells for the note
        self.sheet.merge_cells(start_row=note_row, start_column=1, end_row=note_row, end_column=9)
        note_cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Add a second note with implementation instructions
        note2_row = note_row + 1
        note2_cell = self.sheet.cell(row=note2_row, column=1)
        note2_cell.value = "For implementation, create an Excel file using pandas/XlsxWriter, then copy the charts to this sheet."
        self.sheet.merge_cells(start_row=note2_row, start_column=1, end_row=note2_row, end_column=9)
        note2_cell.alignment = Alignment(horizontal="center", vertical="center")
    
    def _apply_formatting(self):
        """Apply final formatting to the sheet."""
        # IMPORTANT: Don't use manual table formatting or openpyxl Table objects 
        # when using auto filters, as this can cause Excel file corruption
        
        # Instead, apply specific formatting to each row
        for row in range(2, len(self.valid_statuses) + 2):
            # Apply alternating row background colors 
            if row % 2 == 0:  # Even rows
                fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
            else:  # Odd rows
                fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
            
            # Apply to all columns in row except status column
            for col in range(2, 10):
                cell = self.sheet.cell(row=row, column=col)
                # Only apply the background if the cell doesn't already have specific formatting
                if cell.fill.start_color.index == "00000000":  # Default/no fill
                    cell.fill = fill
                    
                # Apply horizontal borders only
                cell.border = Border(
                    left=Side(style=None),
                    right=Side(style=None),
                    top=Side(style=None),
                    bottom=Side(style='thin')
                )
                
                # Format numeric cells
                if col in [2, 3, 4, 5, 6, 7]:  # Days - min, q1, median, q3, max, mean
                    cell.number_format = "0.0"
                elif col == 8:  # StdDev
                    cell.number_format = "0.00"
                elif col == 9:  # Count
                    cell.number_format = "0"
                
                cell.alignment = Alignment(horizontal="right", vertical="center")
            
            # Format the status cells with their status colors
            status_cell = self.sheet.cell(row=row, column=1)
            status = status_cell.value
            status_cell.fill = self._get_status_fill(status)
            status_cell.font = Font(bold=True, color="FFFFFF")
            # Add horizontal border to status cells too
            status_cell.border = Border(
                left=Side(style=None),
                right=Side(style=None),
                top=Side(style=None),
                bottom=Side(style='thin')
            )
        
        # Apply borders to header row
        for col in range(1, 10):
            header_cell = self.sheet.cell(row=1, column=col)
            header_cell.border = Border(
                left=Side(style=None),
                right=Side(style=None),
                top=Side(style=None),
                bottom=Side(style='thin')
            )
        
        # Set column widths
        self.sheet.column_dimensions["A"].width = 20  # Status
        for col in range(2, 10):
            self.sheet.column_dimensions[get_column_letter(col)].width = 12
        
        # Apply common formatting
        self.apply_common_formatting()
        
        # Add auto filter to the header row to allow filtering
        # This should come after all other formatting to avoid conflicts
        table_range = f"A1:I{len(self.valid_statuses) + 1}"
        self.sheet.auto_filter.ref = table_range
        
        # Freeze the header row
        self.sheet.freeze_panes = "A2"
    
    def _get_status_fill(self, status):
        """
        Get fill color for a status.
        
        Args:
            status: The status to get the fill color for
            
        Returns:
            PatternFill object with the appropriate color
        """
        # Define a dictionary of status colors
        status_colors = {
            "NEW": "4472C4",  # Blue
            "REGISTRATION": "4472C4",  # Blue
            "PAPERWORK": "4472C4",  # Blue
            "SCREENING": "70AD47",  # Green
            "TRAINING": "70AD47",  # Green
            "CERTIFICATION": "70AD47",  # Green
            "IN-SERVICE": "70AD47",  # Green
            "TERM": "C00000",  # Red
            "TERMINATED": "C00000",  # Red
            "ADMIN": "7030A0",  # Purple
            "UNKNOWN": "808080",  # Grey
        }
        
        # Try to get the color for this status, or use a default
        color = status_colors.get(status, "808080")  # Default to grey
        
        # Create and return the pattern fill
        return PatternFill(start_color=color, end_color=color, fill_type="solid") 