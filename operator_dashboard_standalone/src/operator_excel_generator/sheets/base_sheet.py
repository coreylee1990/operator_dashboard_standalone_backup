"""
Base sheet module to be inherited by all sheet modules.
"""
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.comments import Comment
from openpyxl.worksheet.filters import AutoFilter

class BaseSheet:
    """
    Base class for Excel sheet generators.
    
    Each sheet module inherits from this class and is organized into
    sections: setup, formatting, data_population, and utility methods.
    """
    
    def __init__(self, workbook, sheet_name, data):
        """
        Initialize the sheet generator.
        
        Args:
            workbook: The Excel workbook to add this sheet to
            sheet_name: Name of the sheet
            data: Data dictionary to populate the sheet with
        """
        self.workbook = workbook
        self.sheet_name = sheet_name
        self.data = data
        self.sheet = None
        
    # ====================
    # SETUP METHODS
    # ====================
    
    def create(self, index=None):
        """
        Create the sheet in the workbook and return it.
        
        Args:
            index: Optional index for sheet position (0-based)
            
        Returns:
            The created worksheet
        """
        if index is not None:
            self.sheet = self.workbook.create_sheet(self.sheet_name, index)
        else:
            self.sheet = self.workbook.create_sheet(self.sheet_name)
        return self.sheet
    
    def generate(self):
        """
        Main method to generate the sheet. To be implemented by subclasses.
        
        The typical implementation follows these steps:
        1. Create the sheet
        2. Set up headers
        3. Format the sheet
        4. Populate data
        5. Apply final formatting
        
        Returns:
            The worksheet that was created
        """
        raise NotImplementedError("Subclasses must implement the generate method")
    
    # ====================
    # FORMATTING METHODS
    # ====================
    
    def apply_header_formatting(self, header_row, headers, header_color, font_color="FFFFFF"):
        """
        Apply formatting to headers.
        
        Args:
            header_row: Row number for headers (typically 1)
            headers: List of header texts
            header_color: Background color for headers
            font_color: Font color for headers
        """
        for col, header in enumerate(headers, 1):
            cell = self.sheet.cell(row=header_row, column=col, value=str(header))
            cell.font = Font(bold=True, color=font_color)
            cell.fill = PatternFill(start_color=header_color, end_color=header_color, fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    
    def add_column_notes(self, column_notes):
        """
        Add explanatory notes to column headers.
        
        Args:
            column_notes: Dict mapping column letters to note text
        """
        for col_letter, note_text in column_notes.items():
            cell = self.sheet[f"{col_letter}1"]
            if cell.value:  # Only add comments to cells with headers
                cell.comment = Comment(note_text, "Report Generator")
    
    def apply_table_formatting(self, table_name=None):
        """
        Apply Excel table formatting to all data.
        If use_manual_formatting is True in data, use manual formatting instead of tables
        to prevent Excel workbook corruption.
        
        Args:
            table_name: Optional name for the table (default: SheetNameTable)
        """
        # Check if we should use manual formatting instead of tables
        if self.data.get("use_manual_formatting", False):
            # Use manual formatting to avoid Excel corruption
            rows = self.sheet.max_row
            cols = self.sheet.max_column
            if rows > 0 and cols > 0:
                self.apply_manual_table_formatting(1, rows, 1, cols)
            return
        
        # Safety check - enforce manual formatting for large tables that might cause corruption
        rows = self.sheet.max_row
        cols = self.sheet.max_column
        
        # Large tables with many columns are more prone to corruption
        if cols > 50 or (rows > 100 and cols > 20):
            print(f"Warning: Table in {self.sheet_name} is large ({rows} rows, {cols} columns). Using manual formatting instead.")
            self.apply_manual_table_formatting(1, rows, 1, cols)
            return
        
        # Continue with table formatting if not using manual formatting
        if not table_name:
            table_name = f"{self.sheet_name.replace(' ', '')}Table"
        
        # Ensure table name is unique and contains no spaces or special characters
        table_name = ''.join(c for c in table_name if c.isalnum() or c == '_')
        
        # Make sure we're not creating a table with an empty range
        if self.sheet.max_row < 1 or self.sheet.max_column < 1:
            return
            
        table_range = f"A1:{get_column_letter(self.sheet.max_column)}{self.sheet.max_row}"
        
        # Check if a table already exists in this sheet
        for existing_table in self.sheet.tables.values():
            if existing_table.name == table_name:
                # Table with this name already exists, don't add another one
                return
        
        try:
            table = Table(displayName=table_name, ref=table_range)
            # Enable filtering by setting autoFilter
            table.autoFilter = AutoFilter(ref=table_range)
            
            table_style = TableStyleInfo(
                name="TableStyleMedium2", 
                showFirstColumn=False,
                showLastColumn=False, 
                showRowStripes=True, 
                showColumnStripes=False
            )
            table.tableStyleInfo = table_style
            self.sheet.add_table(table)
        except Exception as e:
            print(f"Warning: Could not create table in {self.sheet_name}: {str(e)}. Using manual formatting instead.")
            self.apply_manual_table_formatting(1, rows, 1, cols)
    
    def apply_number_formatting(self, column_formats):
        """
        Apply number formatting to all data cells in a worksheet.
        
        Args:
            column_formats: Dictionary mapping column indices to format strings
        """
        # Skip header row
        for row in range(2, self.sheet.max_row + 1):
            for col, format_str in column_formats.items():
                cell = self.sheet.cell(row=row, column=col)
                if cell.value is not None:
                    cell.number_format = format_str
    
    def apply_manual_table_formatting(self, start_row, end_row, start_col, end_col):
        """
        Apply manual table-like formatting without using Excel tables.
        This is a safer alternative to Excel tables when dealing with advanced formatting.
        
        Args:
            start_row: First row to format (1-based, inclusive)
            end_row: Last row to format (1-based, inclusive)
            start_col: First column to format (1-based, inclusive)
            end_col: Last column to format (1-based, inclusive)
        """
        # Define header border style (bottom only)
        header_border = Border(
            left=Side(style=None),
            right=Side(style=None),
            top=Side(style=None),
            bottom=Side(style='thin')
        )
        
        # Define data row border style (bottom only)
        row_border = Border(
            left=Side(style=None),
            right=Side(style=None),
            top=Side(style=None),
            bottom=Side(style='thin')
        )
        
        # Apply formatting to each cell in the range
        for row in range(start_row, end_row + 1):
            # Apply borders based on row type
            if row == start_row:
                # Header row - apply header border
                for col in range(start_col, end_col + 1):
                    cell = self.sheet.cell(row=row, column=col)
                    cell.border = header_border
            else:
                # Data rows - apply alternating background colors
                if row % 2 == 0:  # Even rows
                    fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
                else:  # Odd rows
                    fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
                
                # Apply to all columns in row
                for col in range(start_col, end_col + 1):
                    cell = self.sheet.cell(row=row, column=col)
                    cell.fill = fill
                    cell.border = row_border
    
    def remove_gridlines_outside_table(self):
        """
        Remove grid lines for all cells outside the table area.
        This is done by applying empty borders to cells beyond the data area.
        
        This should be called after all data has been populated and formatted.
        """
        # Skip if the feature is not enabled in data
        if not self.data.get("remove_gridlines_outside_table", False):
            return
            
        # Define an empty border (no grid lines)
        no_border = Border(
            left=Side(style=None),
            right=Side(style=None),
            top=Side(style=None),
            bottom=Side(style=None)
        )
        
        # Determine the actual data area
        data_end_row = self.sheet.max_row
        data_end_col = self.sheet.max_column
        
        # Get the maximum possible dimensions for the sheet
        max_possible_row = 100  # Extend well beyond our data
        max_possible_col = 50   # Extend well beyond our data
        
        # Apply empty borders to cells outside the data area
        
        # 1. Rows below the data
        for row in range(data_end_row + 1, max_possible_row + 1):
            for col in range(1, max_possible_col + 1):
                cell = self.sheet.cell(row=row, column=col)
                cell.border = no_border
        
        # 2. Columns to the right of the data
        for row in range(1, data_end_row + 1):
            for col in range(data_end_col + 1, max_possible_col + 1):
                cell = self.sheet.cell(row=row, column=col)
                cell.border = no_border
    
    def apply_common_formatting(self):
        """
        Apply common formatting to the sheet:
        1. Set header row height
        2. Set smaller font for headers
        3. Apply table formatting
        4. Freeze panes appropriately
        5. Remove gridlines outside table
        
        This method should be called at the end of the generate method in each sheet.
        """
        # Skip this formatting for Constants sheet
        if self.sheet_name == "Constants":
            return
            
        # 1. Set header row height (row 1)
        self.sheet.row_dimensions[1].height = 40  # Taller header row
        
        # Set smaller font for headers (row 1)
        for col in range(1, self.sheet.max_column + 1):
            header_cell = self.sheet.cell(row=1, column=col)
            if header_cell.font:
                # Preserve other font properties like bold and color
                current_font = header_cell.font
                header_cell.font = Font(
                    name=current_font.name,
                    size=9,  # Smaller font size
                    bold=current_font.bold,
                    italic=current_font.italic,
                    color=current_font.color
                )
            else:
                header_cell.font = Font(size=9, bold=True)
        
        # 2. Apply table formatting if not already applied
        # Only apply manual formatting if explicitly requested in the data
        if self.data.get("use_manual_formatting", False):
            rows = self.sheet.max_row
            cols = self.sheet.max_column
            if rows > 0 and cols > 0:
                self.apply_manual_table_formatting(1, rows, 1, cols)
        
        # 3. Freeze panes based on sheet name
        if self.sheet_name in ["Operators", "Happy Path Analysis"]:
            # Freeze columns A and B, and row 1
            self.sheet.freeze_panes = "C2"
        else:
            # Freeze column A and row 1
            self.sheet.freeze_panes = "B2"
            
        # 4. Remove gridlines outside the table area
        self.remove_gridlines_outside_table()
    
    # ====================
    # UTILITY METHODS
    # ====================
    
    def status_column_with_format(self, row, col, value, fmt):
        """
        Helper to create a status cell with formatting.
        
        Args:
            row: Row number
            col: Column number
            value: Cell value
            fmt: Format string for status value
            
        Returns:
            The created cell
        """
        cell = self.sheet.cell(row=row, column=col, value=value)
        cell.number_format = fmt
        return cell 