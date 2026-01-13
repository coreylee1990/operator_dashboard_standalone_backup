# 📊 Operator HTML Dashboard Generator

## Overview

The **Operator HTML Dashboard Generator** is a sophisticated, modular system that creates interactive HTML dashboards from operator data. It features automatic data type detection, smart filtering, and a component-based architecture that makes it easy to maintain and extend.

## ✨ **Key Features**

- **🧠 Smart Table System**: Auto-detects column types and applies appropriate filters
- **🏗️ Modular Architecture**: Component-based design for maintainability
- **📱 Responsive Design**: Bootstrap 5 with mobile support
- **🔍 Advanced Filtering**: Excel-style filters with multiple filter types
- **📈 Interactive Charts**: Chart.js integration with dynamic data
- **📤 Export Capabilities**: CSV, Excel, PDF, and print options
- **🎨 Professional UI**: Modern design with color-coded status indicators
- **⚡ High Performance**: Optimized for large datasets
- **🔄 Backward Compatible**: Works with existing Excel generator data

## 🏗️ **Project Structure**

```
src/operator_html_generator/
├── 📁 templates/                    # Jinja2 HTML templates
│   ├── base.html                   # Base template with common layout
│   ├── dashboard.html              # Original monolithic template (legacy)
│   ├── dashboard_new.html          # New modular main template
│   └── 📁 components/              # Reusable template components
│       ├── smart_table.html        # Smart table with auto-filters
│       ├── operators_table.html    # Main operators table component
│       └── status_analysis.html    # Status analysis component
│
├── 📁 data_preparers/              # Data processing modules
│   ├── __init__.py                 # Package initialization
│   ├── operators_data.py           # Operators table data preparation
│   ├── status_analysis_data.py     # Status analysis data preparation
│   └── smart_table_data.py         # Smart table configuration system
│
├── 📁 static/                      # Static assets
│   └── 📁 css/
│       └── custom.css              # Custom styling
│
├── html_generator.py               # Original generator (legacy)
├── html_generator_modular.py       # New modular generator
├── main.py                         # Entry point for standalone usage
├── constants.py                    # Configuration and constants
└── README.md                       # This file
```

## 🧩 **Component Architecture**

### **Core Components**

1. **🎛️ Modular HTML Generator** (`html_generator_modular.py`)
   - Main orchestrator that coordinates all components
   - Handles data preparation and template rendering
   - Manages smart table configurations

2. **📊 Data Preparers** (`data_preparers/`)
   - **OperatorsDataPreparer**: Main operators table data
   - **StatusAnalysisDataPreparer**: Statistical analysis data
   - **SmartTableDataPreparer**: Auto-configures table filtering

3. **🎨 Template Components** (`templates/components/`)
   - **Smart Table**: Reusable table with auto-detection
   - **Operators Table**: Main operators display
   - **Status Analysis**: Multi-tab analytical dashboard

4. **🧠 Smart Table System**
   - Automatically detects column data types
   - Applies appropriate filter types
   - Provides consistent user experience

### **Component Interaction Flow**

```mermaid
graph TD
    A[Raw Data] --> B[ModularHTMLGenerator]
    B --> C[Data Preparers]
    C --> D[OperatorsDataPreparer]
    C --> E[StatusAnalysisDataPreparer]
    C --> F[SmartTableDataPreparer]
    
    D --> G[Operators Data]
    E --> H[Status Analysis Data]
    F --> I[Smart Table Configs]
    
    G --> J[Template Renderer]
    H --> J
    I --> J
    
    J --> K[Component Templates]
    K --> L[Smart Table]
    K --> M[Status Analysis]
    K --> N[Main Dashboard]
    
    L --> O[Auto-Filter Detection]
    O --> P[Filter UI Components]
    
    N --> Q[Final HTML Dashboard]
```

## 🚀 **Quick Start**

### **1. Prerequisites**

```bash
# Required Python packages (already in requirements.txt)
pandas>=1.3.0
numpy>=1.21.0
jinja2>=3.0.0
scipy>=1.7.0
```

### **2. Basic Usage**

```python
from src.operator_html_generator.html_generator_modular import ModularHTMLGenerator
import pandas as pd

# Prepare your DataFrame
df = pd.DataFrame({
    'operator_name': ['John Doe', 'Jane Smith'],
    'snapshot_date': ['2024-01-15', '2024-01-16'],
    'current_status': ['In Service', 'Training'],
    'days_in_current_status': [45, 12],
    'division': ['North', 'South'],
    'provider': ['Provider A', 'Provider B']
})

# Generate HTML dashboard
generator = ModularHTMLGenerator(df)
html_path = generator.generate_report()

print(f"Dashboard created: {html_path}")
```

### **3. Using with Existing Data**

```python
from src.operator_html_generator.html_generator_modular import create_modular_html_from_legacy_data

# Convert existing data format
html_path = create_modular_html_from_legacy_data(
    operator_history,
    operator_info, 
    first_appearance,
    status_durations,
    transitions,
    progress_metrics,
    constants,
    status_analysis,
    dsa_stats,
    current_status_counts,
    removed_operators
)
```

## 🧠 **Smart Table System**

### **Automatic Filter Detection**

The Smart Table System automatically analyzes your data and applies the most appropriate filter type:

| Data Type | Filter Applied | UI Component |
|-----------|---------------|--------------|
| **String** (≤50 unique) | Multi-select dropdown | Checkboxes with search |
| **String** (>50 unique) | Text search | Search input |
| **Date/DateTime** | Date range picker | From/To date inputs |
| **Integer/Float** | Number range | Min/Max inputs |
| **Boolean** | Boolean selector | Yes/No dropdown |
| **Currency** | Currency range | $ formatted inputs |
| **Status** | Badge multi-select | Color-coded options |

### **Using Smart Tables**

```python
from src.operator_html_generator.data_preparers import SmartTableDataPreparer

# Create smart table configuration
preparer = SmartTableDataPreparer(df, constants)

columns = [
    {'field': 'operator_name', 'title': 'Operator Name'},  # Auto-detects as text
    {'field': 'current_status', 'title': 'Status'},       # Auto-detects as badge
    {'field': 'start_date', 'title': 'Start Date'},       # Auto-detects as date
    {'field': 'salary', 'title': 'Salary'},               # Auto-detects as currency
]

config = preparer.create_table_config('myTable', columns)
```

## 📊 **Dashboard Features**

### **Main Sections**

1. **📈 Summary Cards**
   - Total operators count
   - In-service operators
   - In-progress operators  
   - Terminated operators

2. **👥 Operators Table**
   - Complete operator listing
   - Smart filtering on all columns
   - Export capabilities
   - Progress indicators

3. **📊 Status Analysis** (5 analytical perspectives)
   - **Current Operators**: Latest status distribution
   - **Risk Analysis**: At-risk operator identification
   - **Active Operators**: SPC controls and process metrics
   - **All Operators**: Historical comprehensive analysis
   - **DSA Style**: Statistical breakdown matching Excel

4. **🔄 Future Tabs** (Placeholder structure ready)
   - Transitions analysis
   - Happy path analysis
   - Time series analysis

### **Interactive Features**

- **🔍 Advanced Filtering**: Excel-style filters with multiple types
- **📤 Export Options**: Copy, CSV, Excel, PDF, Print
- **📱 Responsive Design**: Works on desktop, tablet, and mobile
- **🎨 Theme Support**: Light/dark theme toggle
- **🔄 Real-time Search**: Instant filtering across all columns
- **📊 Interactive Charts**: Clickable and responsive visualizations

## ⚙️ **Configuration**

### **Constants Configuration** (`constants.py`)

```python
# Output paths
OUTPUT_HTML_DIR = os.path.join("reports", "html_reports")
OUTPUT_HTML_PATH = os.path.join(OUTPUT_HTML_DIR, "operator_dashboard.html")

# CDN configurations for libraries
BOOTSTRAP_CSS = "https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/..."
DATATABLES_CSS = "https://cdn.datatables.net/1.13.4/css/..."

# Table configuration
RECORDS_PER_PAGE = 25
```

### **Custom Styling** (`static/css/custom.css`)

```css
/* Custom table styling */
.smart-table-container {
    position: relative;
}

/* Filter container styling */
.date-filter-container,
.number-filter-container {
    position: relative;
    z-index: 1000;
}
```

## 🛠️ **Development Guide**

### **Adding New Components**

1. **Create Data Preparer**:
```python
# src/operator_html_generator/data_preparers/new_component_data.py
class NewComponentDataPreparer:
    def __init__(self, df, constants):
        self.df = df
        self.constants = constants
    
    def prepare_data(self):
        # Your data preparation logic
        return prepared_data
```

2. **Create Template Component**:
```html
<!-- src/operator_html_generator/templates/components/new_component.html -->
<div class="tab-pane fade" id="new-component" role="tabpanel">
    <!-- Your component HTML -->
</div>
```

3. **Update Main Generator**:
```python
# Add to html_generator_modular.py
new_preparer = NewComponentDataPreparer(self.df, self.constants)
template_data['new_component_data'] = new_preparer.prepare_data()
```

### **Creating Custom Smart Tables**

```python
def create_custom_table_config(df, constants=None):
    preparer = SmartTableDataPreparer(df, constants)
    
    columns = [
        {
            'field': 'custom_field',
            'title': 'Custom Column',
            'data_type': 'string',           # Override auto-detection
            'render_type': 'badge',          # Custom render type
            'filter_type': 'multiselect',    # Force specific filter
            'filterable': True,              # Enable/disable filtering
            'min_width': '120px'             # Column width
        }
    ]
    
    options = {
        'pageLength': 50,
        'order': [[1, 'desc']],
        'scrollX': True
    }
    
    return preparer.create_table_config('customTable', columns, options)
```

## 🏃 **Running the Dashboard**

### **Method 1: PowerShell Menu (Recommended)**

```powershell
# Run the main PowerShell script
.\run_orion_tech.ps1

# Select option 9: "Generate Interactive HTML Dashboard"
```

### **Method 2: Direct Python Execution**

```bash
# From project root
python src/generate_html_report.py

# With custom options
python src/generate_html_report.py --no-browser
```

### **Method 3: Programmatic Usage**

```python
from src.operator_html_generator.main import main

# Generate with default settings
main()

# Generate with custom path
main(output_path="custom/path/dashboard.html")
```

## 📤 **Output**

The generator creates:

- **📄 HTML Dashboard**: Complete interactive dashboard
- **📁 File Structure**: Organized in `reports/html_reports/`
- **🔗 Dependencies**: All dependencies loaded via CDN
- **📱 Responsive Layout**: Works across all devices
- **⚡ Performance**: Optimized for fast loading

### **File Locations**

```
reports/
└── html_reports/
    └── operator_dashboard.html    # Main dashboard file
```

## 🔧 **Troubleshooting**

### **Common Issues**

1. **❌ Import Errors**
```bash
# Ensure you're in the project root directory
cd /path/to/OrionTechAudits

# Check Python path
python -c "import sys; print(sys.path)"
```

2. **❌ Template Not Found**
```python
# Verify templates directory exists
ls src/operator_html_generator/templates/
```

3. **❌ Data Format Issues**
```python
# Check DataFrame structure
print(df.columns.tolist())
print(df.dtypes)
```

### **Debug Mode**

```python
# Enable detailed logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Generate with debug info
generator = ModularHTMLGenerator(df, constants)
html_path = generator.generate_report()
```

## 📈 **Performance Optimization**

### **For Large Datasets**

```python
# Use pagination
options = {
    'pageLength': 25,
    'deferRender': True,
    'processing': True
}

# Disable unnecessary filters
columns = [
    {
        'field': 'large_text_field',
        'title': 'Large Field',
        'filterable': False  # Disable filtering for performance
    }
]
```

### **Memory Management**

```python
# Process data in chunks for very large datasets
def process_large_dataset(df):
    chunk_size = 10000
    for chunk in pd.read_csv('large_file.csv', chunksize=chunk_size):
        # Process each chunk
        yield process_chunk(chunk)
```

## 🤝 **Integration**

### **With Excel Generator**

```python
# Use existing Excel data
from operator_excel_generator import OperatorExcelGenerator

excel_gen = OperatorExcelGenerator(data_file)
excel_gen.generate_report()

# Convert to HTML
html_gen = ModularHTMLGenerator(excel_gen.df)
html_gen.generate_report()
```

### **With External Systems**

```python
# API integration example
import requests

def fetch_operator_data():
    response = requests.get('https://api.example.com/operators')
    df = pd.DataFrame(response.json())
    return df

df = fetch_operator_data()
generator = ModularHTMLGenerator(df)
html_path = generator.generate_report()
```

## 📚 **Documentation**

- **[Modular Architecture Guide](../../MODULAR_ARCHITECTURE.md)**: Detailed component breakdown
- **[Smart Table System](../../SMART_TABLE_SYSTEM.md)**: Comprehensive filter documentation
- **[API Reference](api/README.md)**: Complete function documentation

## 🔮 **Future Roadmap**

### **Planned Features**
- **🔄 Real-time Updates**: WebSocket integration for live data
- **📊 Advanced Analytics**: Machine learning insights
- **🎨 Theme Customization**: User-selectable themes
- **📱 Mobile App**: Native mobile companion
- **🔗 API Integration**: REST API for external systems
- **📧 Automated Reports**: Scheduled email delivery
- **🔍 Advanced Search**: Full-text search capabilities

### **Extension Points**
- Custom filter types
- Additional chart types
- External data connectors
- Custom export formats
- Workflow integrations

## 🤝 **Contributing**

### **Development Setup**

```bash
# Clone repository
git clone <repository-url>
cd OrionTechAudits

# Install dependencies
pip install -r requirements.txt

# Run tests
python -m pytest tests/

# Create new feature branch
git checkout -b feature/new-component
```

### **Code Standards**

- Follow PEP 8 for Python code
- Use type hints where possible
- Include docstrings for all functions
- Add unit tests for new features
- Update documentation

## 📄 **License**

This project is part of the OrionTechAudits system. See main project documentation for licensing details.

---

## 📞 **Support**

For questions, issues, or feature requests:

1. Check the documentation files
2. Review existing code examples
3. Create detailed issue reports
4. Follow the contributing guidelines

**The Operator HTML Dashboard Generator provides a powerful, flexible foundation for creating professional data dashboards with minimal setup and maximum customization potential.** 