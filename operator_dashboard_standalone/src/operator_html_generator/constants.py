"""
Constants for the Operator HTML Generator.
"""
import os

# File path definitions
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")
OUTPUT_HTML_DIR = os.path.join(REPORTS_DIR, "html_reports")
OUTPUT_HTML_PATH = os.path.join(OUTPUT_HTML_DIR, "operator_dashboard.html")

# Template and static file paths
TEMPLATES_DIR = os.path.join(SCRIPT_DIR, "templates")
STATIC_DIR = os.path.join(SCRIPT_DIR, "static")
CSS_DIR = os.path.join(STATIC_DIR, "css")
JS_DIR = os.path.join(STATIC_DIR, "js")

# CDN links for external libraries
BOOTSTRAP_CSS = "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css"
BOOTSTRAP_JS = "https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"
DATATABLES_CSS = "https://cdn.datatables.net/1.13.7/css/dataTables.bootstrap5.min.css"
DATATABLES_JS = "https://cdn.datatables.net/1.13.7/js/jquery.dataTables.min.js"
DATATABLES_BOOTSTRAP_JS = "https://cdn.datatables.net/1.13.7/js/dataTables.bootstrap5.min.js"
CHARTJS_JS = "https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.js"
JQUERY_JS = "https://code.jquery.com/jquery-3.7.1.min.js"
FONTAWESOME_CSS = "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css"
FLATPICKR_CSS = "https://cdn.jsdelivr.net/npm/flatpickr/dist/flatpickr.min.css"
FLATPICKR_JS = "https://cdn.jsdelivr.net/npm/flatpickr"

# HTML specific settings
RECORDS_PER_PAGE = 25
CHART_COLORS = [
    '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40',
    '#FF6384', '#C9CBCF', '#4BC0C0', '#FF6384', '#36A2EB', '#FFCE56'
]

# Table configuration
TABLE_CONFIG = {
    'pageLength': RECORDS_PER_PAGE,
    'responsive': True,
    'scrollX': True,
    'order': [[0, 'asc']],
    'dom': 'Bfrtip',
    'buttons': ['copy', 'csv', 'excel', 'pdf', 'print'],
    'search': {
        'regex': True,
        'caseInsensitive': True
    }
}

# DataTables Buttons extension for export functionality
DATATABLES_BUTTONS_CSS = "https://cdn.datatables.net/buttons/2.4.2/css/buttons.bootstrap5.min.css"
DATATABLES_BUTTONS_JS = "https://cdn.datatables.net/buttons/2.4.2/js/dataTables.buttons.min.js"
DATATABLES_BUTTONS_BOOTSTRAP_JS = "https://cdn.datatables.net/buttons/2.4.2/js/buttons.bootstrap5.min.js"
DATATABLES_BUTTONS_HTML5_JS = "https://cdn.datatables.net/buttons/2.4.2/js/buttons.html5.min.js"
DATATABLES_BUTTONS_PRINT_JS = "https://cdn.datatables.net/buttons/2.4.2/js/buttons.print.min.js"

# DataTables FixedColumns extension for fixed columns
DATATABLES_FIXEDCOLUMNS_CSS = "https://cdn.datatables.net/fixedcolumns/4.3.0/css/fixedColumns.bootstrap5.min.css"
DATATABLES_FIXEDCOLUMNS_JS = "https://cdn.datatables.net/fixedcolumns/4.3.0/js/dataTables.fixedColumns.min.js" 