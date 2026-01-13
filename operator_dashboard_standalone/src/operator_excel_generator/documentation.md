# Excel Formatting Best Practices

This document outlines the best practices for applying and maintaining Excel formatting in the Operator Excel Generator codebase.

## Key Principles for Making Formatting Stick

1. **Apply Formatting After Table Creation**
   - Apply visual formatting *after* creating Excel tables or applying other structural elements
   - Table styles will override manual formatting if applied in the wrong order

2. **Use the `_apply_cell_formatting()` Method**
   - Each sheet class should implement a dedicated `_apply_cell_formatting()` method
   - This method should be called from within the `_apply_formatting()` method *after* table formatting
   - Apply all cell-specific formatting in this method, not during initial data population

3. **Re-apply All Formatting to Each Cell**
   - Even if you already set formatting during data population, reapply it in `_apply_cell_formatting()`
   - This ensures it overrides any table formatting that might have reset custom styling

4. **Apply Both Fill and Alignment Together**
   - Always set both fill and alignment properties together for consistency
   - Example:
     ```python
     cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
     cell.alignment = Alignment(horizontal="center", vertical="center")
     ```

5. **Use Standard Color Codes**
   - Define all colors in constants.py
   - Use the `_get_status_color()` method for status-based coloring
   - Format for consistency: make sure all color codes are without the "#" prefix when used in PatternFill

## Implementation Template

Every sheet class should follow this pattern:

```python
def generate(self):
    # Create the sheet
    self.create()
    
    # Set up headers
    self._setup_headers()
    
    # Populate data
    self._populate_data()
    
    # Apply formatting
    self._apply_formatting()
    
    # Add validation if needed
    self._add_validation()
    
    return self.sheet

def _apply_formatting(self):
    # Apply table formatting
    if self.data.get("use_manual_formatting", False):
        # Use manual formatting instead of Excel tables
        self.apply_manual_table_formatting(1, self.sheet.max_row, 1, self.sheet.max_column)
    else:
        # Apply table formatting
        self.apply_table_formatting("TableName")
    
    # Set column widths
    self._set_column_widths()
    
    # CRITICAL: Apply manual cell formatting to override table formatting
    self._apply_cell_formatting()
    
    # Add header notes
    self._add_header_notes()

def _apply_cell_formatting(self):
    # Apply specific formatting to each cell, row by row
    for row in range(2, self.sheet.max_row + 1):
        # Apply formatting for each column...
```

## Common Issues & Solutions

1. **Formatting Not Being Applied**
   - **Issue**: Formatting applied during data population is lost
   - **Solution**: Add an `_apply_cell_formatting()` method and call it *after* table formatting

2. **Inconsistent Colors**
   - **Issue**: Colors look different in different parts of the report
   - **Solution**: Use the constants defined in constants.py and ensure color codes are properly formatted

3. **Table Styles Overriding Custom Formatting**
   - **Issue**: Excel table styles take precedence over custom formatting
   - **Solution**: Set `use_manual_formatting=True` in the data dict to disable Excel tables and use manual formatting

4. **Date Formatting Not Applied**
   - **Issue**: Dates appear as numbers instead of formatted dates
   - **Solution**: Explicitly set `cell.number_format = "yyyy-mm-dd"` in the `_apply_cell_formatting()` method 