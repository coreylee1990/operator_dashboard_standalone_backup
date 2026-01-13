"""
Constants sheet module for the operator Excel report.
"""
from openpyxl.styles import Font, PatternFill
from openpyxl.workbook.defined_name import DefinedName
from .base_sheet import BaseSheet
from ..constants import HAPPY_PATH, TERMINAL_STATUSES

class ConstantsSheet(BaseSheet):
    """
    Generator for the Constants sheet that holds lookup values and reference lists.
    """
    
    def __init__(self, workbook, data):
        """
        Initialize the Constants sheet generator.
        
        Args:
            workbook: Excel workbook
            data: Dictionary containing:
                - constants: dict with statuses, divisions, providers
        """
        super().__init__(workbook, "Constants", data)
        self.constants = data.get("constants", {})
    
    # ====================
    # SETUP METHODS
    # ====================
    
    def generate(self):
        """
        Generate the Constants sheet.
        
        Returns:
            The Constants worksheet
        """
        # Create the sheet
        self.create()
        
        # Generate content
        self._add_statuses()
        self._add_happy_path()
        self._add_terminal_statuses()
        self._add_divisions()
        self._add_providers()
        
        # Create named ranges
        self._create_named_ranges()
        
        return self.sheet
    
    # ====================
    # DATA POPULATION METHODS
    # ====================
    
    def _add_statuses(self):
        """Add the full list of statuses to the sheet."""
        # Add header
        self.sheet['A1'] = "Statuses"
        self.sheet['A1'].font = Font(bold=True)
        self.sheet['A1'].fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
        
        # Add values
        for i, status in enumerate(self.constants.get("statuses", []), start=2):
            self.sheet[f'A{i}'] = status
    
    def _add_happy_path(self):
        """Add happy path statuses with positions to the sheet."""
        # Add headers
        self.sheet['C1'] = "Happy Path"
        self.sheet['D1'] = "Position"
        self.sheet['C1'].font = Font(bold=True)
        self.sheet['D1'].font = Font(bold=True)
        self.sheet['C1'].fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
        self.sheet['D1'].fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
        
        # Add values
        for i, status in enumerate(HAPPY_PATH, start=2):
            self.sheet[f'C{i}'] = status
            self.sheet[f'D{i}'] = i-1  # Use 0-indexed position
    
    def _add_terminal_statuses(self):
        """Add terminal statuses to the sheet."""
        # Calculate starting row (after Happy Path)
        terminal_row = len(HAPPY_PATH) + 4
        
        # Add header
        self.sheet[f'C{terminal_row}'] = "Terminal Statuses"
        self.sheet[f'C{terminal_row}'].font = Font(bold=True)
        
        # Add values
        for i, status in enumerate(TERMINAL_STATUSES, start=1):
            self.sheet[f'C{terminal_row+i}'] = status
    
    def _add_divisions(self):
        """Add divisions to the sheet."""
        # Add header
        self.sheet['F1'] = "Divisions"
        self.sheet['F1'].font = Font(bold=True)
        self.sheet['F1'].fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
        
        # Add values
        for i, division in enumerate(self.constants.get("divisions", []), start=2):
            self.sheet[f'F{i}'] = division
    
    def _add_providers(self):
        """Add providers to the sheet."""
        # Add header
        self.sheet['H1'] = "Providers"
        self.sheet['H1'].font = Font(bold=True)
        self.sheet['H1'].fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
        
        # Add values
        for i, provider in enumerate(self.constants.get("providers", []), start=2):
            self.sheet[f'H{i}'] = provider
    
    # ====================
    # NAMED RANGES
    # ====================
    
    def _create_named_ranges(self):
        """Create named ranges for validation lists."""
        # Status list range
        status_range = f'Constants!$A$2:$A${len(self.constants.get("statuses", [])) + 1}'
        self.workbook.defined_names.add(DefinedName('StatusList', attr_text=status_range))
        
        # Happy path lookup range
        happy_path_range = f"Constants!$C$2:$D${len(HAPPY_PATH) + 1}"
        self.workbook.defined_names.add(DefinedName('HappyPath', attr_text=happy_path_range))
        
        # Division list range
        division_range = f'Constants!$F$2:$F${len(self.constants.get("divisions", [])) + 1}'
        self.workbook.defined_names.add(DefinedName('DivisionList', attr_text=division_range))
        
        # Provider list range
        provider_range = f'Constants!$H$2:$H${len(self.constants.get("providers", [])) + 1}'
        self.workbook.defined_names.add(DefinedName('ProviderList', attr_text=provider_range)) 