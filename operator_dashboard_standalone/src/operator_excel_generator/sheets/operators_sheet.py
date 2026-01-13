"""
Operators sheet module for the operator Excel report.
"""
from openpyxl.styles import PatternFill, Alignment, Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.comments import Comment
from .base_sheet import BaseSheet
from ..constants import (
    HEADER_COLOR, HEADER_FONT_COLOR, HAPPY_PATH_GROUPS,
    STATUS_POSITION_COLORS
)

class OperatorsSheet(BaseSheet):
    """
    Generator for the Operators sheet that contains the main operator data.
    """
    
    def __init__(self, workbook, data):
        """
        Initialize the Operators sheet generator.
        
        Args:
            workbook: Excel workbook
            data: Dictionary containing:
                - operator_history: Operator history by date
                - operator_info: Latest info for each operator
                - first_appearance: First appearance date for each operator
                - status_durations: Duration in each status for each operator
                - progress_metrics: Happy path progress metrics
                - constants: Dict with statuses, divisions, providers
                - status_analysis: Current/previous status analysis
                - removed_operators: Dict of removed operators
        """
        super().__init__(workbook, "Operators", data)
        self.operator_history = data.get("operator_history", {})
        self.operator_info = data.get("operator_info", {})
        self.first_appearance = data.get("first_appearance", {})
        self.status_durations = data.get("status_durations", {})
        self.progress_metrics = data.get("progress_metrics", {})
        self.constants = data.get("constants", {})
        self.status_analysis = data.get("status_analysis", {})
        self.removed_operators = data.get("removed_operators", {})
    
    # ====================
    # SETUP METHODS
    # ====================
    
    def generate(self):
        """
        Generate the Operators sheet.
        
        Returns:
            The Operators worksheet
        """
        # Create the sheet as the first sheet (index 0)
        self.create(index=0)
        
        # Setup headers first
        self._setup_headers()
        
        # Populate data (without applying styles yet)
        self._populate_operator_data()
        
        # Apply formatting (with manual table formatting if enabled)
        self._apply_formatting()
        
        # Apply data validation (this doesn't affect formatting)
        self._add_validation()
        
        return self.sheet
    
    def _setup_headers(self):
        """Set up the headers for the Operators sheet."""
        # Define headers
        self.headers = [
            "Operator Name", 
            "Status",
            "Progress %",
            "Division", 
            "Provider", 
            "First Appearance",
            "Latest Date", 
            "Days Active",
            "Days in Current Status",
            "Current Status Start Date",
            "Previous Status",
            "Days in Previous Status",
            "Previous Status Start Date",
            "Previous Status End Date",
            "Statuses Count",
            "Regressions",
            "Removed"
        ]
        
        # Add duration columns for each status in the order from HAPPY_PATH_GROUPS
        self._add_status_duration_headers()
        
        # Apply header formatting
        self.apply_header_formatting(1, self.headers, HEADER_COLOR, HEADER_FONT_COLOR)
        
        # Apply special formatting for status duration columns
        self._format_status_duration_headers()
        
        # Add notes to key column headers
        self._add_header_notes()
    
    def _add_status_duration_headers(self):
        """Add headers for duration in each status."""
        # Flatten the HAPPY_PATH_GROUPS to get all statuses in order
        all_statuses_in_order = [s for group in HAPPY_PATH_GROUPS for s in group]
        
        # Add all statuses in the defined order
        for status in all_statuses_in_order:
            if status in self.constants["statuses"]:  # Only add if status exists in data
                self.headers.append(f"Days in {status}")
        
        # Add any remaining statuses that might not be in the happy path groups
        remaining_statuses = sorted(list(set(self.constants["statuses"]) - set(all_statuses_in_order)))
        for status in remaining_statuses:
            self.headers.append(f"Days in {status}")
    
    # ====================
    # FORMATTING METHODS
    # ====================
    
    def _format_status_duration_headers(self):
        """Apply special formatting to status duration column headers."""
        for col in range(18, len(self.headers) + 1):
            cell = self.sheet.cell(row=1, column=col)
            header_text = cell.value
            
            # Extract status name from header text ("Days in X")
            if header_text and header_text.startswith("Days in "):
                status = header_text[8:]  # Remove "Days in " prefix
                
                # Find the position of the status in HAPPY_PATH_GROUPS
                color = self._get_status_color(status)
                
                # Apply custom color
                cell.fill = PatternFill(start_color=color.replace("#", ""), 
                                        end_color=color.replace("#", ""), 
                                        fill_type="solid")
    
    def _get_status_color(self, status):
        """Get color for a status based on its position in the happy path."""
        # Find the position of the status in HAPPY_PATH_GROUPS
        for idx, group in enumerate(HAPPY_PATH_GROUPS):
            if status in group:
                position = idx
                if position in STATUS_POSITION_COLORS:
                    color = STATUS_POSITION_COLORS[position]
                    if not color.startswith('#'):
                        color = f"#{color}"
                    return color
        # Return default color if no position found
        return f"#{HEADER_COLOR}"
    
    def _apply_formatting(self):
        """Apply final formatting to the sheet."""
        # Set column widths first
        self._set_column_widths()
        
        # IMPORTANT: Don't use manual table formatting or openpyxl Table objects 
        # when using auto filters, as this can cause Excel file corruption
        
        # Instead, apply specific formatting to each row
        for row in range(2, self.sheet.max_row + 1):
            # Apply alternating row background colors (except for cells with special coloring)
            if row % 2 == 0:  # Even rows
                fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
            else:  # Odd rows
                fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
            
            # Apply to all columns in row except cells that will get special formatting
            for col in range(1, self.sheet.max_column + 1):
                # Skip status columns and cells that will get special formatting later
                if col == 1 or col == 2 or col == 11 or col == 17:  # Name, Status, Previous Status, Removed
                    continue
                    
                cell = self.sheet.cell(row=row, column=col)
                # Only apply the background if the cell doesn't already have specific formatting
                if cell.fill.start_color.index == "00000000":  # Default/no fill
                    cell.fill = fill
        
        # Apply manual cell formatting to ensure special styling
        self._apply_cell_formatting()
        
        # Apply common formatting (header height, font size, freeze panes)
        self.apply_common_formatting()
        
        # Reapply cell formatting to ensure it takes effect
        self._apply_cell_formatting()
        
        # Make sure status column headers are properly formatted with colors
        self._format_status_duration_headers()
        
        # Add auto filter to the header row to allow filtering
        # This should come after all other formatting to avoid conflicts
        table_range = f"A1:{get_column_letter(self.sheet.max_column)}{self.sheet.max_row}"
        self.sheet.auto_filter.ref = table_range
    
    def _apply_cell_formatting(self):
        """Apply manual formatting to all cells to ensure visual styling is maintained."""
        # Process each row starting from row 2 (after header)
        for row in range(2, self.sheet.max_row + 1):
            # Get operator name from column A
            operator_name = self.sheet.cell(row=row, column=1).value
            if not operator_name:
                continue
                
            # Check if operator is removed
            is_removed = operator_name in self.removed_operators
            
            # Column 1: Operator Name
            name_cell = self.sheet.cell(row=row, column=1)
            name_cell.alignment = Alignment(horizontal="left", vertical="center")
            
            # Apply background color
            if is_removed:
                name_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
            else:
                name_cell.fill = PatternFill(start_color="EBF1FA", end_color="EBF1FA", fill_type="solid")
            
            # Column 2: Status
            status_cell = self.sheet.cell(row=row, column=2)
            current_status = status_cell.value
            status_cell.alignment = Alignment(horizontal="left", vertical="center")
            
            # Apply status color and make text white and bold
            if current_status in self.constants["statuses"]:
                color = self._get_status_color(current_status)
                status_cell.fill = PatternFill(start_color=color.replace("#", ""), 
                                            end_color=color.replace("#", ""), 
                                            fill_type="solid")
                # Make text white and bold for better readability against colored background
                status_cell.font = Font(bold=True, color="FFFFFF")
            
            # Column 3: Progress %
            progress_cell = self.sheet.cell(row=row, column=3)
            progress_cell.number_format = "0.0%"
            progress_cell.alignment = Alignment(horizontal="right", vertical="center")
            
            # Column 4-5: Division, Provider
            self.sheet.cell(row=row, column=4).alignment = Alignment(horizontal="left", vertical="center")
            self.sheet.cell(row=row, column=5).alignment = Alignment(horizontal="left", vertical="center")
            
            # Column 6-7, 10, 13-14: Date fields
            for col in [6, 7, 10, 13, 14]:
                date_cell = self.sheet.cell(row=row, column=col)
                date_cell.alignment = Alignment(horizontal="center", vertical="center")
                value = date_cell.value
                if value and value not in ["N/A", "Unknown"]:
                    date_cell.number_format = "yyyy-mm-dd"
            
            # Column 8: Days Active - numeric field without color coding
            num_cell = self.sheet.cell(row=row, column=8)
            num_cell.alignment = Alignment(horizontal="right", vertical="center")
            
            # Column 9: Days in Current Status - apply duration color coding
            curr_dur_cell = self.sheet.cell(row=row, column=9)
            curr_dur_cell.alignment = Alignment(horizontal="right", vertical="center")
            self._apply_duration_color(curr_dur_cell, curr_dur_cell.value)
            
            # Column 10: Current Status Start Date
            # (already handled in date fields)
            
            # Column 11: Previous Status
            prev_status_cell = self.sheet.cell(row=row, column=11)
            prev_status = prev_status_cell.value
            prev_status_cell.alignment = Alignment(horizontal="left", vertical="center")
            # Apply status color, same as current status
            if prev_status in self.constants["statuses"]:
                color = self._get_status_color(prev_status)
                prev_status_cell.fill = PatternFill(start_color=color.replace("#", ""), 
                                                  end_color=color.replace("#", ""), 
                                                  fill_type="solid")
                # Make text white and bold for better readability against colored background
                prev_status_cell.font = Font(bold=True, color="FFFFFF")
            
            # Column 12: Days in Previous Status - apply duration color coding
            prev_dur_cell = self.sheet.cell(row=row, column=12)
            prev_dur_cell.alignment = Alignment(horizontal="right", vertical="center")
            self._apply_duration_color(prev_dur_cell, prev_dur_cell.value)
            
            # Column 15-16: Statuses Count, Regressions - numeric fields without color coding
            for col in [15, 16]:
                num_cell = self.sheet.cell(row=row, column=col)
                num_cell.alignment = Alignment(horizontal="right", vertical="center")
            
            # Column 17: Removed
            removed_cell = self.sheet.cell(row=row, column=17)
            removed_cell.alignment = Alignment(horizontal="center", vertical="center")
            if is_removed:
                removed_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
                removed_value = removed_cell.value
                if removed_value and removed_value not in ["N/A", "Unknown"]:
                    removed_cell.number_format = "yyyy-mm-dd"
            
            # Status duration columns (18+)
            for col in range(18, self.sheet.max_column + 1):
                dur_cell = self.sheet.cell(row=row, column=col)
                dur_cell.alignment = Alignment(horizontal="right", vertical="center")
                
                # Apply color coding based on duration value
                days_value = dur_cell.value
                self._apply_duration_color(dur_cell, days_value)
                
        # Make sure status column headers are properly formatted with colors
        self._format_status_duration_headers()
    
    def _set_column_widths(self):
        """Set appropriate column widths."""
        # Set standard column widths
        standard_columns = {
            "A": 25,  # Operator Name
            "B": 18,  # Status
            "C": 12,  # Progress
            "D": 15,  # Division
            "E": 15,  # Provider
            "F": 15,  # First Appearance
            "G": 15,  # Latest Date
            "H": 12,  # Days Active
            "I": 12,  # Days in Current Status
            "J": 15,  # Current Status Start Date
            "K": 18,  # Previous Status
            "L": 12,  # Days in Previous Status
            "M": 15,  # Previous Status Start Date
            "N": 15,  # Previous Status End Date
            "O": 12,  # Statuses Count
            "P": 12,  # Regressions
            "Q": 12,  # Removed
        }
        
        # Apply standard column widths
        for col_letter, width in standard_columns.items():
            self.sheet.column_dimensions[col_letter].width = width
        
        # Set width for status duration columns
        for col in range(18, len(self.headers) + 1):
            col_letter = get_column_letter(col)
            self.sheet.column_dimensions[col_letter].width = 10
    
    def _add_validation(self):
        """Add data validation for editable fields."""
        # Data validation for Status column
        status_validation = DataValidation(type="list", formula1="=StatusList", allow_blank=True)
        status_validation.error = "Please select a valid status from the list"
        status_validation.errorTitle = "Invalid Status"
        self.sheet.add_data_validation(status_validation)
        
        # Apply to all status cells
        max_row = self.sheet.max_row
        status_validation.add(f"B2:B{max_row}")
    
    # ====================
    # DATA POPULATION METHODS
    # ====================
    
    def _populate_operator_data(self):
        """Populate the sheet with operator data."""
        row = 2
        
        # Sort operators by name for consistent ordering
        sorted_operators = sorted(self.operator_info.keys())
        
        # Get status progress map if available
        status_progress_map = self.data.get("status_progress_map", {})
        
        for operator_name in sorted_operators:
            # Check if this operator was removed
            is_removed = operator_name in self.removed_operators
            
            # Get operator info
            info = self.operator_info[operator_name]
            first_date = self.first_appearance.get(operator_name, "Unknown")
            latest_date = info.get("latest_date", "Unknown")
            
            # Get status analysis data
            status_data = self.status_analysis.get(operator_name, {})
            current_status = status_data.get("current_status", "Unknown")
            current_duration = status_data.get("current_duration", 0)
            current_start_date = status_data.get("current_start_date", "Unknown")
            previous_status = status_data.get("previous_status", "No Previous")
            previous_duration = status_data.get("previous_duration", 0)
            previous_start_date = status_data.get("previous_start_date", "N/A")
            previous_end_date = status_data.get("previous_end_date", "N/A")
            
            # Get progress percentage from status_progress_map if available, otherwise use progress_metrics
            if current_status in status_progress_map:
                progress = status_progress_map[current_status]
            else:
                # Fallback to progress_metrics if status not in map (shouldn't happen after our fix)
                progress = self.progress_metrics.get(operator_name, {}).get("progress_percentage", 0)
                # If we still don't have a progress value, ensure it's 0.0
                if progress is None:
                    progress = 0.0
            
            # Calculate days active
            days_active = 0
            if first_date != "Unknown" and latest_date != "Unknown":
                try:
                    from datetime import datetime
                    first_date_obj = datetime.strptime(first_date, "%Y-%m-%d")
                    latest_date_obj = datetime.strptime(latest_date, "%Y-%m-%d")
                    days_active = (latest_date_obj - first_date_obj).days + 1
                except (ValueError, TypeError):
                    days_active = 0
            
            # Get total unique statuses count and regressions count
            total_statuses = len(set(h.get("status", "") for h in self.operator_history.get(operator_name, {}).values()))
            regressions = self.progress_metrics.get(operator_name, {}).get("regressions", 0)
            
            # Add main operator data
            col = 1
            
            # Column 1: Operator Name
            name_cell = self.sheet.cell(row=row, column=col, value=operator_name)
            name_cell.alignment = Alignment(horizontal="left", vertical="center")
            
            # Highlight removed operators with light red background
            if is_removed:
                name_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
            # For active operators (not removed), apply a light blue background for better visibility
            else:
                name_cell.fill = PatternFill(start_color="EBF1FA", end_color="EBF1FA", fill_type="solid")
            col += 1
            
            # Column 2: Status
            status_cell = self.sheet.cell(row=row, column=col, value=current_status)
            status_cell.alignment = Alignment(horizontal="left", vertical="center")
            # Apply status color (optional)
            if current_status in self.constants["statuses"]:
                color = self._get_status_color(current_status)
                status_cell.fill = PatternFill(start_color=color.replace("#", ""), 
                                             end_color=color.replace("#", ""), 
                                             fill_type="solid")
                # Make text white and bold for better readability against colored background
                status_cell.font = Font(bold=True, color="FFFFFF")
            col += 1
            
            # Column 3: Progress %
            progress_cell = self.sheet.cell(row=row, column=col, value=progress)
            progress_cell.number_format = "0.0%"
            progress_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Column 4: Division
            division_cell = self.sheet.cell(row=row, column=col, value=info.get("division", "Unknown"))
            division_cell.alignment = Alignment(horizontal="left", vertical="center")
            col += 1
            
            # Column 5: Provider
            provider_cell = self.sheet.cell(row=row, column=col, value=info.get("provider", "Unknown"))
            provider_cell.alignment = Alignment(horizontal="left", vertical="center")
            col += 1
            
            # Column 6: First Appearance
            first_app_cell = self.sheet.cell(row=row, column=col, value=first_date)
            first_app_cell.alignment = Alignment(horizontal="center", vertical="center")
            if first_date != "Unknown":
                first_app_cell.number_format = "yyyy-mm-dd"
            col += 1
            
            # Column 7: Latest Date
            latest_date_cell = self.sheet.cell(row=row, column=col, value=latest_date)
            latest_date_cell.alignment = Alignment(horizontal="center", vertical="center")
            if latest_date != "Unknown":
                latest_date_cell.number_format = "yyyy-mm-dd"
            col += 1
            
            # Column 8: Days Active
            days_active_cell = self.sheet.cell(row=row, column=col, value=days_active)
            days_active_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Column 9: Days in Current Status
            curr_duration_cell = self.sheet.cell(row=row, column=col, value=current_duration)
            curr_duration_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Column 10: Current Status Start Date
            curr_start_cell = self.sheet.cell(row=row, column=col, value=current_start_date)
            curr_start_cell.alignment = Alignment(horizontal="center", vertical="center")
            if current_start_date != "Unknown":
                curr_start_cell.number_format = "yyyy-mm-dd"
            col += 1
            
            # Column 11: Previous Status
            prev_status_cell = self.sheet.cell(row=row, column=col, value=previous_status)
            prev_status_cell.alignment = Alignment(horizontal="left", vertical="center")
            col += 1
            
            # Column 12: Days in Previous Status
            prev_duration_cell = self.sheet.cell(row=row, column=col, value=previous_duration)
            prev_duration_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Column 13: Previous Status Start Date
            prev_start_cell = self.sheet.cell(row=row, column=col, value=previous_start_date)
            prev_start_cell.alignment = Alignment(horizontal="center", vertical="center")
            if previous_start_date not in ["N/A", "Unknown"]:
                prev_start_cell.number_format = "yyyy-mm-dd"
            col += 1
            
            # Column 14: Previous Status End Date
            prev_end_cell = self.sheet.cell(row=row, column=col, value=previous_end_date)
            prev_end_cell.alignment = Alignment(horizontal="center", vertical="center")
            if previous_end_date not in ["N/A", "Unknown"]:
                prev_end_cell.number_format = "yyyy-mm-dd"
            col += 1
            
            # Column 15: Statuses Count
            status_count_cell = self.sheet.cell(row=row, column=col, value=total_statuses)
            status_count_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Column 16: Regressions
            regression_cell = self.sheet.cell(row=row, column=col, value=regressions)
            regression_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Column 17: Removed
            if is_removed:
                removed_value = self.removed_operators[operator_name]
                removed_cell = self.sheet.cell(row=row, column=col, value=removed_value)
                removed_cell.alignment = Alignment(horizontal="center", vertical="center")
                removed_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
                if removed_value not in ["N/A", "Unknown"]:
                    removed_cell.number_format = "yyyy-mm-dd"
            else:
                removed_cell = self.sheet.cell(row=row, column=col, value="No")
                removed_cell.alignment = Alignment(horizontal="center", vertical="center")
            col += 1
            
            # Add duration for each status
            self._add_status_durations(row, col, operator_name)
            
            row += 1
    
    def _add_status_durations(self, row, start_col, operator_name):
        """Add duration data for each status column."""
        col = start_col
        
        # Get durations for this operator
        durations = self.status_durations.get(operator_name, {})
        
        # First, handle statuses in the happy path order
        all_statuses_in_order = [s for group in HAPPY_PATH_GROUPS for s in group]
        
        # Add ordered statuses first
        for status in all_statuses_in_order:
            if status in self.constants["statuses"]:  # Skip if status not in data
                duration_value = 0
                if status in durations:
                    duration_value = durations[status]["total_days"]
                
                duration_cell = self.sheet.cell(row=row, column=col, value=int(duration_value))
                duration_cell.alignment = Alignment(horizontal="right", vertical="center")
                
                # Apply color coding based on duration value
                self._apply_duration_color(duration_cell, duration_value)
                col += 1
        
        # Then remaining statuses
        remaining_statuses = sorted(list(set(self.constants["statuses"]) - set(all_statuses_in_order)))
        for status in remaining_statuses:
            duration_value = 0
            if status in durations:
                duration_value = durations[status]["total_days"]
                
            duration_cell = self.sheet.cell(row=row, column=col, value=int(duration_value))
            duration_cell.alignment = Alignment(horizontal="right", vertical="center")
            
            # Apply color coding based on duration value
            self._apply_duration_color(duration_cell, duration_value)
            col += 1
    
    def _apply_duration_color(self, cell, days_value):
        """
        Apply color formatting to duration cells based on the value.
        
        Color coding:
        - > 21 days: Red (FFCCCC)
        - > 14 days: Light Orange (FFE0B2)
        - > 7 days: Yellow (FFFF99)
        - > 0 days: Light Green (C8E6C9)
        - 0 or non-numeric: No color
        
        Exception: IN-SERVICE status gets its own color regardless of duration
        """
        # Check if this is specifically for IN-SERVICE status
        if hasattr(cell, "parent") and cell.parent:
            # Get row and column to determine if this is for IN-SERVICE
            row = cell.row
            col = cell.column
            
            # Check if this is a status duration column (18+) or Days in Current/Previous Status column (9 or 12)
            if col >= 18:  # Status duration columns
                # Get the header for this column
                header_text = self.sheet.cell(row=1, column=col).value
                if header_text and "Days in IN-SERVICE" in header_text:
                    in_service_color = self._get_status_color("IN-SERVICE").replace("#", "")
                    cell.fill = PatternFill(start_color=in_service_color, end_color=in_service_color, fill_type="solid")
                    return
            elif col in [9, 12]:  # Days in Current/Previous Status columns
                # Get the corresponding status from column B (for current) or K (for previous)
                status_col = 2 if col == 9 else 11  # Column 2 is Status, Column 11 is Previous Status
                status = self.sheet.cell(row=row, column=status_col).value
                if status == "IN-SERVICE":
                    in_service_color = self._get_status_color("IN-SERVICE").replace("#", "")
                    cell.fill = PatternFill(start_color=in_service_color, end_color=in_service_color, fill_type="solid")
                    return
        
        # For all other statuses, apply normal duration-based color coding
        if isinstance(days_value, (int, float)):
            if days_value > 21:
                cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")  # Red
            elif days_value > 14:
                cell.fill = PatternFill(start_color="FFE0B2", end_color="FFE0B2", fill_type="solid")  # Light Orange
            elif days_value > 7:
                cell.fill = PatternFill(start_color="FFFF99", end_color="FFFF99", fill_type="solid")  # Yellow
            elif days_value > 0:  # Only color if greater than 0
                cell.fill = PatternFill(start_color="C8E6C9", end_color="C8E6C9", fill_type="solid")  # Light Green
    
    def _add_header_notes(self):
        """Add explanatory notes to column headers."""
        # Operator Name (Column A)
        name_header = self.sheet.cell(row=1, column=1)
        name_header.comment = Comment(
            "The name of the operator. Removed operators are highlighted in red.\n"
            "Light blue background: Active operator\n"
            "Light red background: Removed operator",
            "Report Generator"
        )
        
        # Status (Column B)
        status_header = self.sheet.cell(row=1, column=2)
        status_header.comment = Comment(
            "The current status of the operator. Color-coded by status position in the happy path.",
            "Report Generator"
        )
        
        # Progress % (Column C)
        progress_header = self.sheet.cell(row=1, column=3)
        progress_header.comment = Comment(
            "The progress percentage from the Happy Path Analysis sheet based on current status position.\n"
            "This represents where the operator is in the overall workflow process.\n"
            "100% means the operator has reached IN-SERVICE status.",
            "Report Generator"
        )
        
        # Division (Column D)
        division_header = self.sheet.cell(row=1, column=4)
        division_header.comment = Comment(
            "The division the operator belongs to.",
            "Report Generator"
        )
        
        # Provider (Column E)
        provider_header = self.sheet.cell(row=1, column=5)
        provider_header.comment = Comment(
            "The provider associated with the operator.",
            "Report Generator"
        )
        
        # First Appearance (Column F)
        first_appearance_header = self.sheet.cell(row=1, column=6)
        first_appearance_header.comment = Comment(
            "The date when the operator first appeared in the data.",
            "Report Generator"
        )
        
        # Latest Date (Column G)
        latest_date_header = self.sheet.cell(row=1, column=7)
        latest_date_header.comment = Comment(
            "The most recent date when the operator was updated in the data.",
            "Report Generator"
        )
        
        # Days Active (Column H)
        days_active_header = self.sheet.cell(row=1, column=8)
        days_active_header.comment = Comment(
            "The total number of days from first appearance to latest date.",
            "Report Generator"
        )
        
        # Days in Current Status (Column I)
        curr_duration_header = self.sheet.cell(row=1, column=9)
        curr_duration_header.comment = Comment(
            "The number of days the operator has been in their current status.\n"
            "Color coding for days in status:\n"
            "- Red: > 21 days\n"
            "- Light Orange: > 14 days\n"
            "- Yellow: > 7 days\n"
            "- Light Green: > 0 days\n"
            "- No color: 0 days\n"
            "Exception: IN-SERVICE status always uses IN-SERVICE color",
            "Report Generator"
        )
        
        # Current Status Start Date (Column J)
        curr_start_header = self.sheet.cell(row=1, column=10)
        curr_start_header.comment = Comment(
            "The date when the operator entered their current status.",
            "Report Generator"
        )
        
        # Previous Status (Column K)
        prev_status_header = self.sheet.cell(row=1, column=11)
        prev_status_header.comment = Comment(
            "The status the operator was in before their current status.",
            "Report Generator"
        )
        
        # Days in Previous Status (Column L)
        prev_duration_header = self.sheet.cell(row=1, column=12)
        prev_duration_header.comment = Comment(
            "The number of days the operator spent in their previous status.",
            "Report Generator"
        )
        
        # Previous Status Start Date (Column M)
        prev_start_header = self.sheet.cell(row=1, column=13)
        prev_start_header.comment = Comment(
            "The date when the operator entered their previous status.",
            "Report Generator"
        )
        
        # Previous Status End Date (Column N)
        prev_end_header = self.sheet.cell(row=1, column=14)
        prev_end_header.comment = Comment(
            "The date when the operator left their previous status.",
            "Report Generator"
        )
        
        # Statuses Count (Column O)
        status_count_header = self.sheet.cell(row=1, column=15)
        status_count_header.comment = Comment(
            "The total number of unique statuses the operator has been in.",
            "Report Generator"
        )
        
        # Regressions (Column P)
        regression_header = self.sheet.cell(row=1, column=16)
        regression_header.comment = Comment(
            "The number of times the operator moved backward in the happy path.",
            "Report Generator"
        )
        
        # Removed (Column Q)
        removed_header = self.sheet.cell(row=1, column=17)
        removed_header.comment = Comment(
            "Whether the operator has been removed from the most recent data.\n"
            "If 'No', the operator is still active.\n"
            "If a date is shown, it's the last date the operator appeared in the data.\n"
            "Removed operators are highlighted in light red.",
            "Report Generator"
        )
        
        # Add note to the first Days in Status column to explain color coding
        if len(self.headers) >= 18:
            days_header = self.sheet.cell(row=1, column=18)
            days_header.comment = Comment(
                "Color coding for Days in Status columns:\n"
                "- Red: > 21 days\n"
                "- Light Orange: > 14 days\n"
                "- Yellow: > 7 days\n"
                "- Light Green: > 0 days\n"
                "- No color: 0 days\n"
                "Exception: IN-SERVICE status always uses IN-SERVICE color",
                "Report Generator"
            ) 