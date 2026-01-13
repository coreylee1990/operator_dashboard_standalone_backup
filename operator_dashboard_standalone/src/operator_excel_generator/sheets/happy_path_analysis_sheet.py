"""
Happy Path Analysis sheet module for the operator Excel report.
"""
from openpyxl.styles import PatternFill, Alignment, Font, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.comments import Comment
from .base_sheet import BaseSheet
from ..constants import (
    HEADER_COLOR, HEADER_FONT_COLOR,
    HAPPY_PATH_GROUPS, STATUS_POSITION_COLORS
)

class HappyPathAnalysisSheet(BaseSheet):
    """
    Generator for the Happy Path Analysis sheet that shows operator progression through the happy path.
    """
    
    def __init__(self, workbook, data):
        """
        Initialize the Happy Path Analysis sheet generator.
        
        Args:
            workbook: Excel workbook
            data: Dictionary containing:
                - constants: Dict with statuses, divisions, providers
                - operator_history: Operator history by date
                - progress_metrics: Happy path progress metrics
                - current_status_counts: Counts of operators currently in each status
                - removed_operators: Dict of removed operators
                - transitions: Status transitions information
                - status_durations: Duration in each status for each operator
        """
        super().__init__(workbook, "Happy Path Analysis", data)
        self.constants = data.get("constants", {})
        self.operator_history = data.get("operator_history", {})
        self.progress_metrics = data.get("progress_metrics", {})
        self.current_status_counts = data.get("current_status_counts", {})
        self.removed_operators = data.get("removed_operators", {})
        self.transitions = data.get("transitions", {})
        self.status_durations = data.get("status_durations", {})
        
        # Calculate total count of current operators
        self.total_current_operators = sum(self.current_status_counts.values())
        
        # Create flattened list of happy path statuses with their positions
        self.happy_path_statuses = []
        for position, status_group in enumerate(HAPPY_PATH_GROUPS):
            for status in status_group:
                self.happy_path_statuses.append((position, status))
    
    # ====================
    # SETUP METHODS
    # ====================
    
    def generate(self):
        """
        Generate the Happy Path Analysis sheet.
        
        Returns:
            The Happy Path Analysis worksheet
        """
        # Create the sheet
        self.create()
        
        # Generate content
        self._setup_headers()
        self._populate_happy_path_data()
        self._add_status_matrix()
        self._apply_formatting()
        
        return self.sheet
    
    def _setup_headers(self):
        """Set up the headers for the Happy Path Analysis sheet."""
        # Define headers
        self.headers = [
            "Status Position",
            "Status",
            "Current Operators",
            "% of Current Operators",
            "Cumulative %",
            "Progress %", 
            "Avg Days in Status",
            "Regression Count",
            "Progression Count",
            "Net Progression"
        ]
        
        # Apply header formatting
        self.apply_header_formatting(1, self.headers, HEADER_COLOR, HEADER_FONT_COLOR)
        
        # Add explanatory notes to column headers
        self._add_header_notes()
    
    def _add_header_notes(self):
        """Add explanatory notes to column headers."""
        # Current Operators (Column C)
        current_ops_header = self.sheet.cell(row=1, column=3)
        current_ops_header.comment = Comment(
            "The total number of operators currently in this status.",
            "Report Generator"
        )
        
        # % of Current Operators (Column D)
        percent_ops_header = self.sheet.cell(row=1, column=4)
        percent_ops_header.comment = Comment(
            "Percentage of all current operators that are in this status.",
            "Report Generator"
        )
        
        # Cumulative % (Column E)
        cumulative_header = self.sheet.cell(row=1, column=5)
        cumulative_header.comment = Comment(
            "Cumulative percentage of operators through all statuses up to and including this status.\n"
            "This shows what percentage of all operators are at or before this status in the workflow.",
            "Report Generator"
        )
        
        # Progress % (Column F)
        progress_header = self.sheet.cell(row=1, column=6)
        progress_header.comment = Comment(
            "Progress percentage through the workflow based on status position.\n"
            "100% represents completing all steps in the happy path to IN-SERVICE.\n"
            "ADMIN, Unknown, and negative statuses like TERM are excluded from this calculation.",
            "Report Generator"
        )
        
        # Avg Days in Status (Column G)
        avg_days_header = self.sheet.cell(row=1, column=7)
        avg_days_header.comment = Comment(
            "Average number of days operators spend in this status.\n"
            "Color coding:\n"
            "- Red: > 21 days\n"
            "- Light Orange: > 14 days\n"
            "- Yellow: > 7 days\n"
            "- Light Green: > 0 days",
            "Report Generator"
        )
        
        # Regression Count (Column H)
        regression_header = self.sheet.cell(row=1, column=8)
        regression_header.comment = Comment(
            "Number of times operators moved backward from this status in the happy path.\n"
            "Highlighted in red when > 0.",
            "Report Generator"
        )
        
        # Progression Count (Column I)
        progression_header = self.sheet.cell(row=1, column=9)
        progression_header.comment = Comment(
            "Number of times operators moved forward from this status in the happy path.\n"
            "Highlighted in green when > 0.",
            "Report Generator"
        )
        
        # Net Progression (Column J)
        net_prog_header = self.sheet.cell(row=1, column=10)
        net_prog_header.comment = Comment(
            "Progression Count minus Regression Count.\n"
            "Positive values (green): More forward movement than backward\n"
            "Negative values (red): More backward movement than forward",
            "Report Generator"
        )
    
    # ====================
    # DATA POPULATION METHODS
    # ====================
    
    def _populate_happy_path_data(self):
        """Populate the sheet with happy path analysis data."""
        # Calculate counts and statistics for each happy path status
        status_data = self._calculate_happy_path_stats()
        
        # Define positive status position range (from NEW to IN-SERVICE)
        # Use positions from HAPPY_PATH_GROUPS (1 for NEW through 11 for IN-SERVICE)
        positive_positions = list(range(1, 12))  # Positions 1-11 (NEW to IN-SERVICE)
        
        # Calculate the total operators in positive statuses for proper percentage calculation
        total_positive_operators = 0
        for position, status in self.happy_path_statuses:
            if position in positive_positions and status in self.current_status_counts:
                total_positive_operators += self.current_status_counts[status]
        
        # Determine the unique positions in the happy path (for progress percentage calculation)
        unique_positive_positions = sorted(set(position for position, _ in self.happy_path_statuses 
                                              if position in positive_positions))
        
        # Calculate how many steps total in the positive path (for progress percentage)
        total_steps = len(unique_positive_positions)
                
        # Add each status row in happy path order
        row = 2
        
        # Track already processed positions to avoid duplicating progress percentages
        processed_positions = set()
        
        # Track cumulative operator count for cumulative percentage calculation
        cumulative_operator_count = 0
        
        # Sort statuses by position in HAPPY_PATH_GROUPS
        for position, status in self.happy_path_statuses:
            # Skip if this status doesn't exist in our data
            if status not in self.constants["statuses"]:
                continue
                
            # Get data for this status
            data = status_data.get(status, {})
            count = data.get("count", 0)
            
            # Calculate percentage of current operators
            percent = count / self.total_current_operators if self.total_current_operators > 0 else 0
            
            # Update cumulative count and calculate cumulative percentage
            cumulative_operator_count += count
            cumulative_percent = cumulative_operator_count / self.total_current_operators if self.total_current_operators > 0 else 0
            
            # Calculate progress percentage based on position
            # Formula: (position_index / total_positions) * 100
            if position in positive_positions:
                if position not in processed_positions:
                    # Get the index of this position in the unique positions list
                    position_index = unique_positive_positions.index(position)
                    # Calculate progress percentage as percentage through workflow
                    # For the last position (IN-SERVICE), always show 100%
                    if position == unique_positive_positions[-1]:  # Last position
                        progress_percent = 1.0  # 100%
                    else:
                        # Otherwise calculate based on position in workflow
                        progress_percent = (position_index + 1) / total_steps
                    processed_positions.add(position)
            else:
                # For non-positive positions, don't show progress percentage
                progress_percent = None
            
            avg_days = data.get("avg_days", 0)
            regression_count = data.get("regression_count", 0)
            progression_count = data.get("progression_count", 0)
            net_progression = progression_count - regression_count
            
            # Add data to sheet
            col = 1
            
            # Position + 1 (display position starting at 1 instead of 0)
            position_cell = self.sheet.cell(row=row, column=col, value=position + 1)
            position_cell.alignment = Alignment(horizontal="center", vertical="center")
            col += 1
            
            # Status
            status_cell = self.sheet.cell(row=row, column=col, value=status)
            status_cell.fill = self._get_status_fill(status)
            status_cell.alignment = Alignment(horizontal="left", vertical="center")
            status_cell.font = Font(bold=True, color="FFFFFF")
            col += 1
            
            # Current Operators
            count_cell = self.sheet.cell(row=row, column=col, value=count)
            count_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # % of Current Operators
            percent_cell = self.sheet.cell(row=row, column=col, value=percent)
            percent_cell.number_format = "0.0%"
            percent_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Cumulative %
            cumulative_cell = self.sheet.cell(row=row, column=col, value=cumulative_percent)
            cumulative_cell.number_format = "0.0%"
            cumulative_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Progress %
            # Only show progress percentage for positive status positions
            if position in positive_positions and progress_percent is not None:
                progress_cell = self.sheet.cell(row=row, column=col, value=progress_percent)
                progress_cell.number_format = "0.0%"
                progress_cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                # For negative statuses, don't show a value
                progress_cell = self.sheet.cell(row=row, column=col, value="")
                progress_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Avg Days in Status
            avg_days_cell = self.sheet.cell(row=row, column=col, value=avg_days)
            avg_days_cell.number_format = "0.0"
            avg_days_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Regression Count
            regression_cell = self.sheet.cell(row=row, column=col, value=regression_count)
            regression_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Progression Count
            progression_cell = self.sheet.cell(row=row, column=col, value=progression_count)
            progression_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            # Net Progression
            net_cell = self.sheet.cell(row=row, column=col, value=net_progression)
            net_cell.alignment = Alignment(horizontal="right", vertical="center")
            col += 1
            
            row += 1
    
    def _calculate_happy_path_stats(self):
        """Calculate statistics for each happy path status."""
        # Initialize data structure for all statuses
        status_data = {}
        
        # Create a list of all statuses from HAPPY_PATH_GROUPS
        all_statuses = [status for group in HAPPY_PATH_GROUPS for status in group]
        
        # Initialize stats for each status
        for status in all_statuses:
            status_data[status] = {
                "count": 0,
                "avg_days": 0,
                "total_days": 0,
                "operators_count": 0,
                "regression_count": 0,
                "progression_count": 0
            }
        
        # Current status counts
        for status, count in self.current_status_counts.items():
            if status in status_data:
                status_data[status]["count"] = count
        
        # First, collect data from the transitions to calculate regressions and progressions
        regression_counts = {}
        progression_counts = {}
        
        # Initialize regression and progression counts for each status
        for status in all_statuses:
            regression_counts[status] = 0
            progression_counts[status] = 0
        
        # Count transitions for progressions and regressions
        for operator, transitions in self.transitions.items():
            for transition in transitions:
                from_status = transition["from_status"]
                to_status = transition["to_status"]
                
                # Skip if either status is not in our tracked statuses
                if from_status not in all_statuses or to_status not in all_statuses:
                    continue
                
                # Get positions for from and to statuses
                from_position = -1
                to_position = -1
                
                for pos, status in self.happy_path_statuses:
                    if status == from_status:
                        from_position = pos
                    if status == to_status:
                        to_position = pos
                
                # Count progression if moving forward in the happy path
                if from_position >= 0 and to_position > from_position:
                    progression_counts[from_status] = progression_counts.get(from_status, 0) + 1
                
                # Count regression if moving backward in the happy path
                if from_position >= 0 and to_position < from_position:
                    regression_counts[from_status] = regression_counts.get(from_status, 0) + 1
        
        # Use status_analysis for average days calculation (same as Time Series sheet)
        # This uses only current operators and their current durations
        if hasattr(self, 'data') and 'status_analysis' in self.data:
            status_analysis = self.data['status_analysis']
            
            # Group current operators by status and get their durations
            status_current_durations = {}
            for op, info in status_analysis.items():
                current_status = info.get("current_status")
                current_duration = info.get("current_duration", 0)
                
                if current_status and current_duration > 0 and current_status in all_statuses:
                    if current_status not in status_current_durations:
                        status_current_durations[current_status] = []
                    status_current_durations[current_status].append(current_duration)
            
            # Calculate current averages for each status
            for status, durations in status_current_durations.items():
                if durations and status in status_data:
                    status_data[status]["avg_days"] = sum(durations) / len(durations)
                    status_data[status]["operators_count"] = len(durations)
                    status_data[status]["total_days"] = sum(durations)
        
        # Update regression and progression counts
        for status in all_statuses:
            status_data[status]["regression_count"] = regression_counts.get(status, 0)
            status_data[status]["progression_count"] = progression_counts.get(status, 0)
        
        return status_data
    
    # ====================
    # STATUS MATRIX
    # ====================
    
    def _add_status_matrix(self):
        """Add a status transition probability matrix to the sheet."""
        # Get statuses in the correct happy path order
        seen_statuses = set()
        status_order = []
        
        # Use happy_path_statuses to maintain the correct order
        for position, status in self.happy_path_statuses:
            # Skip duplicates and ensure status exists in data
            if status in seen_statuses or status not in self.constants["statuses"]:
                continue
            status_order.append(status)
            seen_statuses.add(status)
        
        if not status_order:
            return
        
        # Start the matrix at column 11 (K)
        matrix_start_col = 11
        
        # Remove borders for matrix cells - use no border instead of thin border
        no_border = Border()
        
        # Write matrix column headers (statuses) in row 1, columns K onward
        for i, status in enumerate(status_order):
            col = matrix_start_col + i
            header_cell = self.sheet.cell(row=1, column=col, value=status)
            header_cell.font = Font(bold=True, color="FFFFFF")  # White text
            
            # Apply coloring based on STATUS_POSITION_COLORS
            header_cell.fill = self._get_status_fill(status)
            
            header_cell.alignment = Alignment(wrap_text=True, horizontal="center", vertical="bottom")
            header_cell.border = no_border
            self.sheet.column_dimensions[get_column_letter(col)].width = 10
        
        # Calculate transition counts and probabilities
        transition_counts = {}
        
        # Count all transitions from transitions data
        for operator, trans_list in self.transitions.items():
            for transition in trans_list:
                from_status = transition["from_status"]
                to_status = transition["to_status"]
                
                if from_status not in transition_counts:
                    transition_counts[from_status] = {}
                
                if to_status not in transition_counts[from_status]:
                    transition_counts[from_status][to_status] = 0
                
                transition_counts[from_status][to_status] += 1
        
        # Write matrix data in rows 2+, columns K onward
        for i, from_status in enumerate(status_order):
            row = i + 2  # Start at row 2
            
            # Calculate total transitions from this status
            total_from_status = 0
            if from_status in transition_counts:
                for to_status, count in transition_counts[from_status].items():
                    total_from_status += count
            
            for j, to_status in enumerate(status_order):
                col = matrix_start_col + j
                probability = 0
                
                if from_status in transition_counts and to_status in transition_counts[from_status] and total_from_status > 0:
                    probability = transition_counts[from_status][to_status] / total_from_status
                
                cell_value = probability * 100  # Convert to percentage
                cell = self.sheet.cell(row=row, column=col, value=cell_value)
                cell.number_format = '0.00"%"'
                
                # Apply conditional formatting based on the value
                if cell_value > 90:
                    cell.fill = PatternFill(start_color="FFD700", end_color="FFD700", fill_type="solid")  # Deep Gold
                elif cell_value > 75:
                    cell.fill = PatternFill(start_color="FFC300", end_color="FFC300", fill_type="solid")  # Gold
                elif cell_value > 60:
                    cell.fill = PatternFill(start_color="FFD966", end_color="FFD966", fill_type="solid")  # Medium Gold
                elif cell_value > 40:
                    cell.fill = PatternFill(start_color="FFEB99", end_color="FFEB99", fill_type="solid")  # Light Gold
                elif cell_value > 20:
                    cell.fill = PatternFill(start_color="FFF7CC", end_color="FFF7CC", fill_type="solid")  # Very Light Gold
                elif cell_value > 0:
                    cell.fill = PatternFill(start_color="FFFBEA", end_color="FFFBEA", fill_type="solid")  # Faint Gold
                else:
                    cell.fill = PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")  # Grey for zero
                
                # Center alignment and remove border
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = no_border
        
        # Add comments to column headers to explain the matrix
        for j, to_status in enumerate(status_order):
            col = matrix_start_col + j
            header_cell = self.sheet.cell(row=1, column=col)
            note = f"This is the percentage of operators transitioning to status '{to_status}' from each row status."
            header_cell.comment = Comment(note, "Report Generator")
    
    # ====================
    # FORMATTING METHODS
    # ====================
    
    def _apply_formatting(self):
        """Apply final formatting to the sheet."""
        # Get the number of statuses for determining matrix size
        status_count = 0
        for row in range(2, self.sheet.max_row + 1):
            if self.sheet.cell(row=row, column=2).value:
                status_count += 1
        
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
        
        # Apply manual cell formatting to ensure visual styling is maintained
        self._apply_cell_formatting(status_count)
        
        # Set column widths
        self._set_column_widths()
        
        # Apply common formatting (header height, font size, freeze panes)
        self.apply_common_formatting()
        
        # Reapply cell formatting after table formatting to ensure it takes effect
        self._apply_cell_formatting(status_count)
        
        # Add auto filter to the header row to allow filtering
        # This should come after all other formatting to avoid conflicts
        table_range = f"A1:{get_column_letter(self.sheet.max_column)}{self.sheet.max_row}"
        self.sheet.auto_filter.ref = table_range
    
    def _apply_cell_formatting(self, status_count):
        """
        Apply manual formatting to all cells in columns A-I to ensure visual styling is maintained.
        
        Args:
            status_count: Number of status rows
        """
        # Process each row starting from row 2 (after header)
        for row in range(2, status_count + 2):  # +2 for header row and to include the last row
            # Skip if row is empty
            if not self.sheet.cell(row=row, column=1).value:
                continue
            
            # Column A: Status Position
            pos_cell = self.sheet.cell(row=row, column=1)
            pos_cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Column B: Status - already has formatting applied in _populate_happy_path_data
            status_cell = self.sheet.cell(row=row, column=2)
            status = status_cell.value
            status_cell.alignment = Alignment(horizontal="left", vertical="center")
            # Reapply the status color to ensure it sticks
            status_cell.fill = self._get_status_fill(status)
            # Make text white and bold for better readability against colored background
            status_cell.font = Font(bold=True, color="FFFFFF")
            
            # Column C: Current Operators
            count_cell = self.sheet.cell(row=row, column=3)
            count_cell.alignment = Alignment(horizontal="right", vertical="center")
            
            # Column D: % of Current Operators
            percent_cell = self.sheet.cell(row=row, column=4)
            percent_cell.number_format = "0.0%"
            percent_cell.alignment = Alignment(horizontal="right", vertical="center")
            
            # Column E: Cumulative %
            cumulative_cell = self.sheet.cell(row=row, column=5)
            cumulative_value = cumulative_cell.value
            if cumulative_value not in ["", None]:
                cumulative_cell.number_format = "0.0%"
            cumulative_cell.alignment = Alignment(horizontal="right", vertical="center")
            
            # Column F: Progress %
            progress_cell = self.sheet.cell(row=row, column=6)
            progress_value = progress_cell.value
            if progress_value not in ["", None]:
                progress_cell.number_format = "0.0%"
            progress_cell.alignment = Alignment(horizontal="right", vertical="center")
            
            # Column G: Avg Days in Status
            avg_days_cell = self.sheet.cell(row=row, column=7)
            avg_days_cell.number_format = "0.0"
            avg_days_cell.alignment = Alignment(horizontal="right", vertical="center")
            
            # Apply duration-based coloring to avg days
            avg_days_value = avg_days_cell.value
            if isinstance(avg_days_value, (int, float)):
                if avg_days_value > 21:
                    avg_days_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")  # Red
                elif avg_days_value > 14:
                    avg_days_cell.fill = PatternFill(start_color="FFE0B2", end_color="FFE0B2", fill_type="solid")  # Light Orange
                elif avg_days_value > 7:
                    avg_days_cell.fill = PatternFill(start_color="FFFF99", end_color="FFFF99", fill_type="solid")  # Yellow
                elif avg_days_value > 0:  # Only color if greater than 0
                    avg_days_cell.fill = PatternFill(start_color="C8E6C9", end_color="C8E6C9", fill_type="solid")  # Light Green
            
            # Column H: Regression Count
            regression_cell = self.sheet.cell(row=row, column=8)
            regression_cell.alignment = Alignment(horizontal="right", vertical="center")
            regression_value = regression_cell.value
            if isinstance(regression_value, (int, float)) and regression_value > 0:
                regression_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
            
            # Column I: Progression Count
            progression_cell = self.sheet.cell(row=row, column=9)
            progression_cell.alignment = Alignment(horizontal="right", vertical="center")
            progression_value = progression_cell.value
            if isinstance(progression_value, (int, float)) and progression_value > 0:
                progression_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            
            # Column J: Net Progression
            net_cell = self.sheet.cell(row=row, column=10)
            net_cell.alignment = Alignment(horizontal="right", vertical="center")
            net_value = net_cell.value
            if isinstance(net_value, (int, float)):
                if net_value > 0:
                    net_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                elif net_value < 0:
                    net_cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
    
    def _apply_manual_data_formatting(self, num_rows):
        """
        Apply manual formatting to the data section without using Excel tables.
        This prevents Excel workbook corruption that can occur when tables overlap.
        
        Args:
            num_rows: Number of rows in the data section
        """
        # Not needed anymore since we use table formatting above
        pass
    
    def _set_column_widths(self):
        """Set appropriate column widths."""
        # Set standard column widths
        standard_columns = {
            "A": 15,  # Status Position
            "B": 30,  # Status
            "C": 15,  # Current Operators
            "D": 15,  # % of Current Operators
            "E": 15,  # Cumulative %
            "F": 15,  # Progress %
            "G": 15,  # Avg Days in Status
            "H": 15,  # Regression Count
            "I": 15,  # Progression Count
            "J": 15,  # Net Progression
        }
        
        # Apply standard column widths
        for col_letter, width in standard_columns.items():
            self.sheet.column_dimensions[col_letter].width = width
        
        # Make the header row taller for the matrix
        self.sheet.row_dimensions[1].height = 30
        
        # Set column B (Status) to fixed width and center alignment
        for row in range(1, self.sheet.max_row + 1):
            cell = self.sheet.cell(row=row, column=2)
            if row > 1:  # Skip header row
                cell.alignment = Alignment(horizontal="left", vertical="center")
    
    def _get_status_fill(self, status):
        """
        Get fill color for a status based on its position in the happy path.
        
        Args:
            status: The status to get the fill color for
            
        Returns:
            PatternFill object with the appropriate color
        """
        # Create a lookup dict for quick position lookup
        if not hasattr(self, '_status_position_lookup'):
            self._status_position_lookup = {}
            for pos, sts in self.happy_path_statuses:
                self._status_position_lookup[sts] = pos
        
        # Get position for this status
        position = self._status_position_lookup.get(status)
        
        # If we have a position and a color for it, use that
        if position is not None and position in STATUS_POSITION_COLORS:
            color = STATUS_POSITION_COLORS[position]
            # Ensure color is a valid aRGB hex value (8 chars with #)
            if color.startswith('#'):
                color = color[1:]  # Remove # if present
            return PatternFill(start_color=color, end_color=color, fill_type="solid")
        
        # Default color for statuses not in the groups
        return PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid") 