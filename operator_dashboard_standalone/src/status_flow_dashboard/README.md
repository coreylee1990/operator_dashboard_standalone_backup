# Status Flow Dashboard - Modular Structure

This directory contains the refactored Status Flow Dashboard, organized into a clean, modular structure for better maintainability and extensibility.

## Directory Structure

```
status_flow_dashboard/
├── __init__.py                 # Main package exports
├── main.py                     # Main entry point
├── README.md                   # This file
├── data/                       # Data loading and analysis
│   ├── __init__.py
│   ├── loader.py              # Data loading from JSON files
│   └── analyzer.py            # Status transition analysis
├── utils/                      # Utility modules
│   ├── __init__.py
│   ├── config.py              # Configuration and path management
│   └── colors.py              # Color management for status visualization
├── visualizations/            # Visualization modules
│   ├── __init__.py
│   ├── base.py                # Base class for all visualizations
│   ├── sankey.py              # Sankey diagram variants
│   ├── network.py             # Network graph visualization
│   ├── arc.py                 # Arc diagram visualization
│   ├── chord.py               # Chord diagram visualization
│   └── flowchart.py           # Happy path flowchart
└── templates/                 # HTML generation
    ├── __init__.py
    └── html_generator.py      # Dashboard HTML template generation
```

## Benefits of This Structure

### 1. **Separation of Concerns**
- **Data layer**: Loading and analysis logic separated from presentation
- **Visualization layer**: Each chart type is self-contained
- **Template layer**: HTML generation is modular and reusable
- **Utils layer**: Common functionality is centralized

### 2. **Maintainability**
- Each visualization can be developed and tested independently
- Bug fixes are isolated to specific modules
- Code is easier to read and understand
- Better organization reduces cognitive load

### 3. **Extensibility**
- New visualizations can be added by creating new classes that inherit from `BaseVisualization`
- New data sources can be supported by extending the data loader
- HTML templates can be customized without affecting other components

### 4. **Testability**
- Individual components can be unit tested
- Mock data can be easily injected for testing
- Visualization logic is separated from data processing

### 5. **Reusability**
- Visualization classes can be reused in other projects
- Data analysis functions can be imported separately
- HTML generation can be customized for different use cases

## Usage

### Basic Usage
```python
from status_flow_dashboard import main
main()  # Generates and opens the dashboard
```

### Advanced Usage
```python
from status_flow_dashboard.data.loader import load_detailed_data
from status_flow_dashboard.data.analyzer import analyze_status_transitions
from status_flow_dashboard.templates.html_generator import DashboardHTMLGenerator

# Load data
data = load_detailed_data()

# Analyze transitions
transitions = analyze_status_transitions(data, division="North")

# Generate dashboard
generator = DashboardHTMLGenerator()
html_path = generator.generate_dashboard(transitions)
```

### Adding New Visualizations

1. Create a new file in `visualizations/` directory
2. Inherit from `BaseVisualization`
3. Implement required methods:
   - `get_container_id()`
   - `get_tab_name()`
   - `generate_javascript()`

Example:
```python
from .base import BaseVisualization

class MyVisualization(BaseVisualization):
    def get_container_id(self):
        return "my-viz"
    
    def get_tab_name(self):
        return "My Visualization"
    
    def generate_javascript(self):
        return "function createMyVisualization() { /* implementation */ }"
```

## Migration from Original Script

The original `generate_status_flow.py` (4,500+ lines) has been broken down as follows:

- **Data loading** → `data/loader.py`
- **Status analysis** → `data/analyzer.py`
- **Sankey diagrams** → `visualizations/sankey.py`
- **Network graphs** → `visualizations/network.py`
- **Arc diagrams** → `visualizations/arc.py`
- **Chord diagrams** → `visualizations/chord.py`
- **Flowcharts** → `visualizations/flowchart.py`
- **HTML generation** → `templates/html_generator.py`
- **Configuration** → `utils/config.py`
- **Color management** → `utils/colors.py`

## Backward Compatibility

The `generate_status_flow_v2.py` script provides the same interface as the original script while using the new modular structure internally.

## Future Enhancements

This structure makes it easy to add:
- New visualization types
- Interactive filtering in the UI
- Real-time data updates
- Export functionality
- Custom themes and styling
- API endpoints for web services
- Database connectivity
- Performance optimizations

## Development Guidelines

1. **Each module should have a single responsibility**
2. **Use dependency injection for testability**
3. **Document all public methods and classes**
4. **Follow consistent naming conventions**
5. **Add type hints where appropriate**
6. **Write unit tests for new functionality** 