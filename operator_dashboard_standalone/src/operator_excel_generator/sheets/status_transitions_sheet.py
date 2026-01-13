"""
Status Transitions sheet module for the operator Excel report.
"""
from openpyxl.styles import PatternFill, Alignment, Font, Border, Side
from openpyxl.comments import Comment
from .base_sheet import BaseSheet
from ..constants import HAPPY_PATH, HEADER_COLOR, HEADER_FONT_COLOR, STATUS_POSITION_COLORS, HAPPY_PATH_GROUPS
from openpyxl.utils import get_column_letter

class StatusTransitionsSheet(BaseSheet):
    """
    Generator for the Status Transitions sheet that shows operator status changes.
    """
    
    def __init__(self, workbook, data):
        """
        Initialize the Status Transitions sheet generator.
        
        Args:
            workbook: Excel workbook
            data: Dictionary containing:
                - transitions: Dictionary with transition information
                - operator_info: Latest info for each operator
                - removed_operators: Dict of removed operators
        """
        super().__init__(workbook, "Status Transitions", data)
        self.transitions = data.get("transitions", {})
        self.operator_info = data.get("operator_info", {})
        self.removed_operators = data.get("removed_operators", {})
    
    # ====================
    # SETUP METHODS
    # ====================
    
    def generate(self):
        """
        Generate the Status Transitions sheet.
        
        Returns:
            The Status Transitions worksheet
        """
        # Create the sheet
        self.create()
        
        # Generate content
        self._setup_headers()
        self._populate_transitions_data()
        self._apply_formatting()
        self._add_validation()
        
        return self.sheet
    
    def _setup_headers(self):
        """Set up the headers for the Status Transitions sheet."""
        # Define headers
        self.headers = [
            "Operator Name", 
            "From Status", 
            "To Status", 
            "From Date", 
            "To Date", 
            "Days Between",
            "Progression",  # Positive is forward in happy path, negative is regression
            "Division",
            "Provider",
            "Removed"  # New column for removed status
        ]
        
        # Apply header formatting
        self.apply_header_formatting(1, self.headers, HEADER_COLOR, HEADER_FONT_COLOR)
    
    # ====================
    # DATA POPULATION METHODS
    # ====================
    
    def _populate_transitions_data(self):
        """Populate the sheet with status transition data."""
        # Create happy path position map
        self.happy_path_positions = {status: idx for idx, status in enumerate(HAPPY_PATH)}
        
        # Populate transitions data
        row = 2
        for operator_name, operator_transitions in self.transitions.items():
            # Get operator info
            division = self.operator_info.get(operator_name, {}).get("division", "Unknown")
            provider = self.operator_info.get(operator_name, {}).get("provider", "Unknown")
            
            # Check if this operator was removed
            is_removed = operator_name in self.removed_operators
            
            for transition in operator_transitions:
                # Calculate progression for color coding
                from_position = self.happy_path_positions.get(transition["from_status"], -1)
                to_position = self.happy_path_positions.get(transition["to_status"], -1)
                
                if from_position >= 0 and to_position >= 0:
                    progression = to_position - from_position
                elif from_position >= 0 and to_position < 0:
                    progression = -1
                elif from_position < 0 and to_position >= 0:
                    progression = 1
                else:
                    progression = 0
                
                # Add operator name with visual indication if removed
                name_cell = self.sheet.cell(row=row, column=1, value=str(operator_name))
                name_cell.alignment = Alignment(horizontal="left", vertical="center")
                
                # Check if this operator was removed and apply styling
                if is_removed:
                    # Apply light red background to the operator name
                    name_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
                    # Add a comment with removal info
                    removal_date = self.removed_operators[operator_name]
                    name_cell.comment = Comment(f"Removed, Last Date in Data: {removal_date}", "Report Generator")
                else:
                    # Apply light blue background for active operators
                    name_cell.fill = PatternFill(start_color="EBF1FA", end_color="EBF1FA", fill_type="solid")
                
                # Add From Status with color formatting
                from_status = str(transition["from_status"])
                from_status_cell = self.sheet.cell(row=row, column=2, value=from_status)
                from_status_cell.alignment = Alignment(horizontal="left", vertical="center")
                from_status_color = self._get_status_color(from_status)
                from_status_cell.fill = PatternFill(start_color=from_status_color.replace("#", ""), 
                                                 end_color=from_status_color.replace("#", ""), 
                                                 fill_type="solid")
                
                # Add To Status with color formatting
                to_status = str(transition["to_status"])
                to_status_cell = self.sheet.cell(row=row, column=3, value=to_status)
                to_status_cell.alignment = Alignment(horizontal="left", vertical="center")
                to_status_color = self._get_status_color(to_status)
                to_status_cell.fill = PatternFill(start_color=to_status_color.replace("#", ""), 
                                               end_color=to_status_color.replace("#", ""), 
                                               fill_type="solid")
                
                # From Date
                from_date_cell = self.sheet.cell(row=row, column=4, value=str(transition["from_date"]))
                from_date_cell.alignment = Alignment(horizontal="center", vertical="center")
                from_date_cell.number_format = "yyyy-mm-dd"
                
                # To Date
                to_date_cell = self.sheet.cell(row=row, column=5, value=str(transition["to_date"]))
                to_date_cell.alignment = Alignment(horizontal="center", vertical="center")
                to_date_cell.number_format = "yyyy-mm-dd"
                
                # Days Between with duration-based color formatting
                days_value = int(transition["days"])
                days_cell = self.sheet.cell(row=row, column=6, value=days_value)
                days_cell.alignment = Alignment(horizontal="right", vertical="center")
                self._apply_duration_color(days_cell, days_value)
                
                # Add progression formula and formatting
                self._add_progression_cell(row, progression)
                
                # Division and Provider
                div_cell = self.sheet.cell(row=row, column=8, value=str(division))
                div_cell.alignment = Alignment(horizontal="left", vertical="center")
                
                prov_cell = self.sheet.cell(row=row, column=9, value=str(provider))
                prov_cell.alignment = Alignment(horizontal="left", vertical="center")
                
                # Add Removed column data
                if is_removed:
                    removed_cell = self.sheet.cell(row=row, column=10, value=self.removed_operators[operator_name])
                    removed_cell.alignment = Alignment(horizontal="center", vertical="center")
                    # Apply light red background to the Removed column cell for removed operators
                    removed_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
                    removed_cell.number_format = "yyyy-mm-dd"
                else:
                    removed_cell = self.sheet.cell(row=row, column=10, value="No")
                    removed_cell.alignment = Alignment(horizontal="center", vertical="center")
                
                row += 1
    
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
    
    def _apply_duration_color(self, cell, days_value):
        """
        Apply color formatting to duration cells based on the value.
        
        Color coding:
        - > 21 days: Red (FFCCCC)
        - > 14 days: Light Orange (FFE0B2)
        - > 7 days: Yellow (FFFF99)
        - > 0 days: Light Green (C8E6C9)
        - 0 or non-numeric: No color
        """
        if isinstance(days_value, (int, float)):
            if days_value > 21:
                cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")  # Red
            elif days_value > 14:
                cell.fill = PatternFill(start_color="FFE0B2", end_color="FFE0B2", fill_type="solid")  # Light Orange
            elif days_value > 7:
                cell.fill = PatternFill(start_color="FFFF99", end_color="FFFF99", fill_type="solid")  # Yellow
            elif days_value > 0:  # Only color if greater than 0
                cell.fill = PatternFill(start_color="C8E6C9", end_color="C8E6C9", fill_type="solid")  # Light Green
    
    def _add_progression_cell(self, row, progression):
        """Add progression formula and apply formatting based on value."""
        # Use Excel formula for progression - lookup positions from Constants sheet
        progression_formula = (
            f'=IF(AND(COUNTIF(Constants!$C$2:$C${len(HAPPY_PATH)+1},B{row})>0,'
            f'COUNTIF(Constants!$C$2:$C${len(HAPPY_PATH)+1},C{row})>0),'
            f'VLOOKUP(C{row},Constants!$C$2:$D${len(HAPPY_PATH)+1},2,FALSE)-'
            f'VLOOKUP(B{row},Constants!$C$2:$D${len(HAPPY_PATH)+1},2,FALSE),'
            f'IF(COUNTIF(Constants!$C$2:$C${len(HAPPY_PATH)+1},B{row})>0,-1,'
            f'IF(COUNTIF(Constants!$C$2:$C${len(HAPPY_PATH)+1},C{row})>0,1,0)))'
        )
        
        prog_cell = self.sheet.cell(row=row, column=7, value=progression)  # Use calculated value instead of formula
        prog_cell.alignment = Alignment(horizontal="right", vertical="center")
        
        # Color code progression based on our calculated value
        if progression > 0:
            prog_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")  # Light green for forward progress
        elif progression < 0:
            prog_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")  # Light red for regression
        
        return prog_cell
    
    # ====================
    # FORMATTING METHODS
    # ====================
    
    def _apply_formatting(self):
        """Apply final formatting to the sheet."""
        # IMPORTANT: Don't use manual table formatting or openpyxl Table objects 
        # when using auto filters, as this can cause Excel file corruption
        
        # Instead, apply specific formatting to each row
        for row in range(2, self.sheet.max_row + 1):
            # Apply alternating row background colors 
            if row % 2 == 0:  # Even rows
                fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
            else:  # Odd rows
                fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
            
            # Apply to all columns in row except cells that will get special formatting
            for col in range(1, self.sheet.max_column + 1):
                cell = self.sheet.cell(row=row, column=col)
                # Only apply the background if the cell doesn't already have specific formatting
                if cell.fill.start_color.index == "00000000":  # Default/no fill
                    cell.fill = fill
                
                # Don't apply borders to match other sheets
                cell.border = Border(
                    left=Side(style=None),
                    right=Side(style=None),
                    top=Side(style=None),
                    bottom=Side(style=None)
                )
        
        # Apply borders to header row - no borders to match other sheets
        for col in range(1, self.sheet.max_column + 1):
            header_cell = self.sheet.cell(row=1, column=col)
            header_cell.border = Border(
                left=Side(style=None),
                right=Side(style=None),
                top=Side(style=None),
                bottom=Side(style=None)
            )
        
        # Set column widths
        self._set_column_widths()
        
        # Apply manual cell formatting to override table formatting - THIS IS CRITICAL FOR FORMATTING TO STICK
        self._apply_cell_formatting()
        
        # Add header notes
        self._add_header_notes()
        
        # Apply common formatting (header height, font size, freeze panes)
        self.apply_common_formatting()
        
        # Reapply cell formatting after table formatting to ensure it takes effect
        self._apply_cell_formatting()
        
        # Add auto filter to the header row to allow filtering
        # This should come after all other formatting to avoid conflicts
        table_range = f"A1:{get_column_letter(self.sheet.max_column)}{self.sheet.max_row}"
        self.sheet.auto_filter.ref = table_range
    
    def _set_column_widths(self):
        """Set appropriate column widths."""
        # Set standard column widths
        standard_columns = {
            "A": 25,  # Operator Name
            "B": 25,  # From Status
            "C": 25,  # To Status
            "D": 15,  # From Date
            "E": 15,  # To Date
            "F": 12,  # Days Between
            "G": 12,  # Progression
            "H": 15,  # Division
            "I": 15,  # Provider
            "J": 12,  # Removed
        }
        
        # Apply standard column widths
        for col_letter, width in standard_columns.items():
            self.sheet.column_dimensions[col_letter].width = width
    
    def _apply_cell_formatting(self):
        """Apply manual formatting to all cells to ensure visual styling is maintained."""
        # Process each row starting from row 2 (after header)
        for row in range(2, self.sheet.max_row + 1):
            # Skip if row is empty
            if not self.sheet.cell(row=row, column=1).value:
                continue
                
            # Get operator name from column A
            operator_name = self.sheet.cell(row=row, column=1).value
            
            # Check if this operator was removed
            is_removed = operator_name in self.removed_operators
            
            # Column 1: Operator Name
            name_cell = self.sheet.cell(row=row, column=1)
            name_cell.alignment = Alignment(horizontal="left", vertical="center")
            
            # Apply background color
            if is_removed:
                name_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
            else:
                name_cell.fill = PatternFill(start_color="EBF1FA", end_color="EBF1FA", fill_type="solid")
            
            # Remove any borders
            name_cell.border = Border(
                left=Side(style=None),
                right=Side(style=None),
                top=Side(style=None),
                bottom=Side(style=None)
            )
            
            # Column 2-3: From Status, To Status
            for col in [2, 3]:
                status_cell = self.sheet.cell(row=row, column=col)
                status = status_cell.value
                status_cell.alignment = Alignment(horizontal="left", vertical="center")
                
                # Apply status color
                if status:
                    color = self._get_status_color(status)
                    status_cell.fill = PatternFill(start_color=color.replace("#", ""), 
                                                end_color=color.replace("#", ""), 
                                                fill_type="solid")
                    # Make text white and bold for better readability against colored background
                    status_cell.font = Font(bold=True, color="FFFFFF")
                
                # Remove any borders
                status_cell.border = Border(
                    left=Side(style=None),
                    right=Side(style=None),
                    top=Side(style=None),
                    bottom=Side(style=None)
                )
            
            # Column 4-5: From Date, To Date
            for col in [4, 5]:
                date_cell = self.sheet.cell(row=row, column=col)
                date_cell.alignment = Alignment(horizontal="center", vertical="center")
                date_cell.number_format = "yyyy-mm-dd"
                
                # Remove any borders
                date_cell.border = Border(
                    left=Side(style=None),
                    right=Side(style=None),
                    top=Side(style=None),
                    bottom=Side(style=None)
                )
            
            # Column 6: Days Between
            days_cell = self.sheet.cell(row=row, column=6)
            days_cell.alignment = Alignment(horizontal="right", vertical="center")
            days_value = days_cell.value
            self._apply_duration_color(days_cell, days_value)
            
            # Remove any borders
            days_cell.border = Border(
                left=Side(style=None),
                right=Side(style=None),
                top=Side(style=None),
                bottom=Side(style=None)
            )
            
            # Column 7: Progression
            prog_cell = self.sheet.cell(row=row, column=7)
            prog_cell.alignment = Alignment(horizontal="right", vertical="center")
            prog_value = prog_cell.value
            
            # Apply progression coloring
            if isinstance(prog_value, (int, float)):
                if prog_value > 0:
                    prog_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                elif prog_value < 0:
                    prog_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
            
            # Remove any borders
            prog_cell.border = Border(
                left=Side(style=None),
                right=Side(style=None),
                top=Side(style=None),
                bottom=Side(style=None)
            )
            
            # Column 8-9: Division, Provider
            for col in [8, 9]:
                text_cell = self.sheet.cell(row=row, column=col)
                text_cell.alignment = Alignment(horizontal="left", vertical="center")
                
                # Remove any borders
                text_cell.border = Border(
                    left=Side(style=None),
                    right=Side(style=None),
                    top=Side(style=None),
                    bottom=Side(style=None)
                )
            
            # Column 10: Removed
            removed_cell = self.sheet.cell(row=row, column=10)
            removed_cell.alignment = Alignment(horizontal="center", vertical="center")
            if is_removed:
                removed_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
                removed_value = removed_cell.value
                if removed_value and removed_value not in ["N/A", "Unknown", "No"]:
                    removed_cell.number_format = "yyyy-mm-dd"
            
            # Remove any borders
            removed_cell.border = Border(
                left=Side(style=None),
                right=Side(style=None),
                top=Side(style=None),
                bottom=Side(style=None)
            )
    
    def _add_validation(self):
        """Add data validation for editable fields."""
        # Add data validation to Status Transitions sheet
        from openpyxl.worksheet.datavalidation import DataValidation
        status_validation = DataValidation(type="list", formula1="=StatusList", allow_blank=True)
        status_validation.error = "Please select a valid status from the list"
        status_validation.errorTitle = "Invalid Status"
        self.sheet.add_data_validation(status_validation)
        
        # Apply to status cells if we have data
        if self.sheet.max_row > 1:
            status_validation.add(f"B2:B{self.sheet.max_row}")  # From Status
            status_validation.add(f"C2:C{self.sheet.max_row}")  # To Status 
    
    def _add_header_notes(self):
        """Add explanatory notes to column headers."""
        # Add note to Days Between header
        days_header = self.sheet.cell(row=1, column=6)
        days_header.comment = Comment(
            "Color coding for days between statuses:\n"
            "- Red: > 21 days\n"
            "- Light Orange: > 14 days\n"
            "- Yellow: > 7 days\n"
            "- Light Green: > 0 days\n"
            "- No color: 0 days",
            "Report Generator"
        )
        
        # Add note to Progression header
        prog_header = self.sheet.cell(row=1, column=7)
        prog_header.comment = Comment(
            "Progression measures movement along the happy path:\n"
            "- Positive values (green): Forward progression\n"
            "- Negative values (red): Regression\n"
            "- Zero: Lateral movement (not shown in happy path)",
            "Report Generator"
        ) 