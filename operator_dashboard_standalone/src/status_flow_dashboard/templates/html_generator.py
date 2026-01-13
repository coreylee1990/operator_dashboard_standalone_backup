"""
HTML generation for the status flow dashboard.
"""

import os
import json
from datetime import datetime
from ..utils.config import get_config_paths, load_status_colors
from ..utils.colors import generate_status_color_map_json, generate_status_ordering_js
from ..visualizations.flowchart import FlowchartVisualization
from ..visualizations.sankey import SankeyVisualization
from ..visualizations.network import NetworkVisualization
from ..visualizations.arc import ArcVisualization
from ..visualizations.chord import ChordVisualization
from ..visualizations.treemap import TreeMapVisualization
from ..visualizations.histogram import HistogramVisualization
from ..visualizations.statistical_analysis import StatisticalAnalysisVisualization
from ..visualizations.duration_plots import DurationPlotsVisualization
from ..visualizations.violin_plots import ViolinPlotsVisualization
from ..visualizations.distribution_plots import DistributionPlotsVisualization
from ..visualizations.stream import StreamVisualization
from ..visualizations.timeline import TimelineVisualization
from ..visualizations.bump import BumpVisualization
from ..visualizations.sunburst import SunburstVisualization
from ..data.analyzer import extract_metadata

class DashboardHTMLGenerator:
    """HTML generator for the status flow dashboard."""
    
    def __init__(self):
        self.paths = get_config_paths()

    def generate_dashboard(self, data, node_size_mode='current'):
        """Generate the complete dashboard HTML."""
        # Extract metadata for filters
        metadata = extract_metadata(data)
        
        # Generate flowchart
        flowchart_viz = FlowchartVisualization(data, node_size_mode=node_size_mode)
        flowchart_html = flowchart_viz.generate_html()
        
        # Create visualization instances
        visualizations = [
            SankeyVisualization(data),
            NetworkVisualization(data),
            ArcVisualization(data),
            ChordVisualization(data),
            TreeMapVisualization(data),
            HistogramVisualization(data),
            StatisticalAnalysisVisualization(data),
            DurationPlotsVisualization(data),
            ViolinPlotsVisualization(data),
            DistributionPlotsVisualization(data),
            StreamVisualization(data),
            TimelineVisualization(data),
            BumpVisualization(data),
            SunburstVisualization(data)
        ]
        
        # Generate status color map JSON
        status_color_map_json = generate_status_color_map_json()
        
        # Embed data and metadata into the HTML
        data_with_metadata = data.copy()
        data_with_metadata['metadata'] = {
            **data_with_metadata.get('metadata', {}),
            'divisions': metadata['divisions'],
            'providers': metadata['providers'],
            'dates': metadata['dates']
        }
        
        # Load status groups from the colors configuration
        status_colors = load_status_colors()
        if 'status_groups' in status_colors:
            data_with_metadata['metadata']['status_groups'] = status_colors['status_groups']
        
        data_json = json.dumps(data_with_metadata, indent=2)
        
        # Generate the complete HTML
        html_content = self._generate_html_template(status_color_map_json, data_json, flowchart_html, visualizations, metadata)
        
        # Write to file
        output_path = self.paths["output_html_path"]
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path
    
    def _generate_html_template(self, status_color_map_json, data_json, flowchart_html, visualizations, metadata):
        """Generate the complete HTML template."""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Operator Status Dashboard</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <script src="https://unpkg.com/d3-sankey@0.12.3/dist/d3-sankey.min.js"></script>
    {self._get_css_styles()}
</head>
<body>
    <div class="container">
        {self._get_header_html()}
        {self._get_filter_html(metadata)}
        {self._get_navigation_html()}
        {self._get_tab_content_html(flowchart_html)}
    </div>

    <script>
        // Embed data
        window.originalData = {data_json};
        const originalData = window.originalData;
        const statusColorMap = {status_color_map_json};
        
        // Global filter state
        let currentFilters = {{
            division: '',
            provider: '',
            operatorType: 'all'
        }};
        
        // Function to get status color
        function getStatusColor(status) {{
            const colorInfo = statusColorMap[status];
            return colorInfo ? colorInfo.color : '#999999';
        }}
        
        // Order nodes by status groups
        {generate_status_ordering_js()}
        
        // Function to filter data based on current filters
        function getFilteredData() {{
            if (!originalData || !originalData.operators) {{
                return originalData;
            }}
            
            const filteredData = JSON.parse(JSON.stringify(originalData)); // Deep copy
            
            // Apply filters to each date's operators
            Object.keys(filteredData.operators).forEach(date => {{
                let operators = filteredData.operators[date];
                
                // Apply division filter
                if (currentFilters.division) {{
                    operators = operators.filter(op => op.Division === currentFilters.division);
                }}
                
                // Apply provider filter
                if (currentFilters.provider) {{
                    operators = operators.filter(op => op.Provider === currentFilters.provider);
                }}
                
                // Apply operator type filter (current operators only)
                if (currentFilters.operatorType === 'current') {{
                    // Get the latest date to determine current operators
                    const dates = Object.keys(filteredData.operators).sort();
                    const latestDate = dates[dates.length - 1];
                    const latestOperators = filteredData.operators[latestDate];
                    
                    // Filter to only include operators that exist in the latest date
                    let currentOperatorNames = new Set();
                    
                    // Apply same division/provider filters to latest operators
                    let filteredLatestOperators = latestOperators;
                    if (currentFilters.division) {{
                        filteredLatestOperators = filteredLatestOperators.filter(op => op.Division === currentFilters.division);
                    }}
                    if (currentFilters.provider) {{
                        filteredLatestOperators = filteredLatestOperators.filter(op => op.Provider === currentFilters.provider);
                    }}
                    
                    filteredLatestOperators.forEach(op => {{
                        currentOperatorNames.add(op.OperatorName);
                    }});
                    
                    // Filter operators for this date to only include current ones
                    operators = operators.filter(op => currentOperatorNames.has(op.OperatorName));
                }}
                
                filteredData.operators[date] = operators;
            }});
            
            return filteredData;
        }}
        
        // Function to apply filters and refresh all visualizations
        function applyFilters() {{
            // Get current filter values
            currentFilters.division = document.getElementById('division-filter').value;
            currentFilters.provider = document.getElementById('provider-filter').value;
            currentFilters.operatorType = document.getElementById('operator-type-filter').value;
            
            console.log('Applying filters:', currentFilters);
            
            // Get filtered data
            const filteredData = getFilteredData();
            
            // Refresh all visualizations with filtered data
            const showRemoved = currentFilters.operatorType === 'all';
            
            createStream(filteredData, showRemoved);
            createTimeline(filteredData, showRemoved);
            createBump(filteredData, showRemoved);
            createSunburst(filteredData, showRemoved);
            createSankeyDiagram(filteredData, showRemoved);
            createSankey2Original(filteredData, showRemoved);
            createSankey3Original(filteredData, showRemoved);
            createSankey4(filteredData, showRemoved);
            createSankey5(filteredData, showRemoved);
            createNetworkGraph(filteredData, showRemoved);
            createArcDiagram(filteredData, showRemoved);
            createChordDiagram(filteredData, showRemoved);
            createTreeMap(filteredData, showRemoved);
            createHistogram(filteredData, showRemoved);
            createStatisticalAnalysis(filteredData, showRemoved);
            createDurationPlots(filteredData, showRemoved);
            createViolinPlots(filteredData, showRemoved);
            createDistributionPlots(filteredData, showRemoved);
            
            // Regenerate flowchart HTML (this would need server-side regeneration)
            // For now, we'll just show a message
            updateFlowchartWithFilters(filteredData);
        }}
        
        // Function to reset all filters
        function resetFilters() {{
            document.getElementById('division-filter').value = '';
            document.getElementById('provider-filter').value = '';
            document.getElementById('operator-type-filter').value = 'all';
            applyFilters();
        }}
        
        // Function to update flowchart (simplified for now)
        function updateFlowchartWithFilters(filteredData) {{
            const flowchartContent = document.getElementById('happy-path-flowchart');
            if (flowchartContent) {{
                // Add a filter indicator
                let filterText = 'Filters: ';
                if (currentFilters.division) filterText += `Division: ${{currentFilters.division}} `;
                if (currentFilters.provider) filterText += `Provider: ${{currentFilters.provider}} `;
                filterText += `Type: ${{currentFilters.operatorType === 'current' ? 'Current Operators Only' : 'All Operators'}}`;
                
                // Look for existing filter indicator or create one
                let filterIndicator = flowchartContent.querySelector('.filter-indicator');
                if (!filterIndicator) {{
                    filterIndicator = document.createElement('div');
                    filterIndicator.className = 'filter-indicator';
                    filterIndicator.style.cssText = 'background: #e3f2fd; padding: 10px; margin: 10px 0; border-radius: 4px; font-weight: bold;';
                    flowchartContent.insertBefore(filterIndicator, flowchartContent.firstChild);
                }}
                filterIndicator.textContent = filterText;
            }}
        }}
        
        // Tab switching functionality
        function showTab(tabName) {{
            console.log('Switching to tab:', tabName);
            
            // Hide all tab panes
            const tabPanes = document.querySelectorAll('.tab-pane');
            console.log('Found tab panes:', tabPanes.length);
            tabPanes.forEach(pane => {{
                pane.classList.remove('active');
                pane.style.display = 'none';
            }});
            
            // Remove active class from all tab buttons
            const tabButtons = document.querySelectorAll('.tab-button');
            tabButtons.forEach(button => {{
                button.classList.remove('active');
            }});
            
            // Show selected tab pane
            const selectedTab = document.getElementById(tabName);
            console.log('Selected tab element:', selectedTab);
            if (selectedTab) {{
                selectedTab.classList.add('active');
                selectedTab.style.display = 'block';
                console.log('Tab switched successfully');
            }} else {{
                console.error('Tab not found:', tabName);
            }}
            
            // Add active class to clicked button
            if (event && event.target) {{
                event.target.classList.add('active');
            }}
        }}
        
        // Document ready
        document.addEventListener('DOMContentLoaded', function() {{
            // Initialize all visualizations
            const filteredData = getFilteredData();
            const showRemoved = currentFilters.operatorType === 'all';
            
            createStream(filteredData, showRemoved);
            createTimeline(filteredData, showRemoved);
            createBump(filteredData, showRemoved);
            createSunburst(filteredData, showRemoved);
            createSankeyDiagram(filteredData, showRemoved);
            createSankey2Original(filteredData, showRemoved);
            createSankey3Original(filteredData, showRemoved);
            createSankey4(filteredData, showRemoved);
            createSankey5(filteredData, showRemoved);
            createNetworkGraph(filteredData, showRemoved);
            createArcDiagram(filteredData, showRemoved);
            createChordDiagram(filteredData, showRemoved);
            createTreeMap(filteredData, showRemoved);
            createHistogram(filteredData, showRemoved);
            createStatisticalAnalysis(filteredData, showRemoved);
            createDurationPlots(filteredData, showRemoved);
            createViolinPlots(filteredData, showRemoved);
            createDistributionPlots(filteredData, showRemoved);
            applyStatusColors();
        }});
        
        // Apply status colors to flowchart elements
        function applyStatusColors() {{
            document.querySelectorAll('[data-status]').forEach(element => {{
                const status = element.getAttribute('data-status');
                const colorInfo = statusColorMap[status];
                if (colorInfo) {{
                    element.style.backgroundColor = colorInfo.color;
                    element.style.color = colorInfo.textColor;
                }}
            }});
        }}

        {self._get_visualization_javascript(visualizations)}
    </script>
</body>
</html>"""

    def _get_css_styles(self):
        """Get the CSS styles for the dashboard."""
        return """
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 0;
            background-color: white;
            width: 100%;
            height: 100%;
            overflow-x: hidden;
        }
        .container {
            max-width: 100%;
            width: 100%;
            margin: 0 auto;
            padding: 20px;
        }
        .header {
            background-color: #704089;
            color: white;
            padding: 20px;
            margin-bottom: 20px;
            border-radius: 8px;
        }
        .tab-navigation {
            display: flex;
            margin-bottom: 20px;
            border-bottom: 1px solid #ddd;
        }
        .tab-button {
            padding: 10px 20px;
            background-color: #f8f9fa;
            border: 1px solid #ddd;
            border-bottom: none;
            cursor: pointer;
            margin-right: 5px;
        }
        .tab-button.active {
            background-color: #704089;
            color: white;
        }
        .tab-pane {
            display: none;
        }
        .tab-pane.active {
            display: block;
        }
        .chart-container {
            height: 700px;
            width: 100%;
            background-color: #f8f9fa;
            padding: 5px;
            border-radius: 8px;
        }
        .flow-container {
            display: flex;
            justify-content: center;
            overflow-x: auto;
            padding: 20px 0;
            width: 100%;
        }
        #sankey, #sankey2, #sankey3, #sankey4, #sankey5, #network, #arc, #chord, #treemap, #histogram, #statistical-analysis, #duration-plots, #violin-plots, #distribution-plots {
            width: 100%;
            height: 100%;
        }
        .tooltip {
            position: absolute;
            padding: 8px;
            background: rgba(0, 0, 0, 0.8);
            color: white;
            border-radius: 4px;
            font-size: 12px;
            pointer-events: none;
            z-index: 1000;
        }
        .status-box {
            width: 140px;
            height: 60px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            border-radius: 8px;
            font-weight: bold;
            padding: 5px;
            margin: 5px;
        }
        .count-badge {
            background-color: rgba(255, 255, 255, 0.7);
            color: #333;
            border-radius: 12px;
            padding: 1px 8px;
            font-size: 0.9em;
            margin-top: 5px;
        }
        .filter-section {
            background-color: #f8f9fa;
            border: 1px solid #ddd;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 20px;
        }
        .filter-section h3 {
            margin: 0 0 10px 0;
            color: #704089;
        }
        .filter-controls {
            display: flex;
            flex-wrap: wrap;
            gap: 15px;
            align-items: end;
        }
        .filter-group {
            display: flex;
            flex-direction: column;
            min-width: 150px;
        }
        .filter-group label {
            font-weight: bold;
            margin-bottom: 5px;
            color: #333;
        }
        .filter-group select {
            padding: 8px;
            border: 1px solid #ccc;
            border-radius: 4px;
            font-size: 14px;
        }
        .filter-group button {
            padding: 8px 16px;
            background-color: #704089;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
        }
        .filter-group button:hover {
            background-color: #5a3370;
        }
    </style>"""

    def _get_header_html(self):
        """Get the header HTML."""
        return """
        <div class="header">
            <h1>Operator Status Dashboard</h1>
            <p>Visualizing operator status transitions over time</p>
        </div>"""

    def _get_filter_html(self, metadata):
        """Get the filter section HTML."""
        # Create options for divisions
        division_options = ['<option value="">All Divisions</option>']
        for division in sorted(metadata['divisions']):
            division_options.append(f'<option value="{division}">{division}</option>')
        
        # Create options for providers
        provider_options = ['<option value="">All Providers</option>']
        for provider in sorted(metadata['providers']):
            provider_options.append(f'<option value="{provider}">{provider}</option>')
        
        return f"""
        <div class="filter-section">
            <h3>Filters</h3>
            <div class="filter-controls">
                <div class="filter-group">
                    <label for="division-filter">Division:</label>
                    <select id="division-filter" onchange="applyFilters()">
                        {"".join(division_options)}
                    </select>
                </div>
                
                <div class="filter-group">
                    <label for="provider-filter">Provider:</label>
                    <select id="provider-filter" onchange="applyFilters()">
                        {"".join(provider_options)}
                    </select>
                </div>
                
                <div class="filter-group">
                    <label for="operator-type-filter">Operator Type:</label>
                    <select id="operator-type-filter" onchange="applyFilters()">
                        <option value="all">All Operators (Ever)</option>
                        <option value="current">Current Operators Only</option>
                    </select>
                </div>
                
                <div class="filter-group">
                    <button id="reset-filters" onclick="resetFilters()">Reset All Filters</button>
                </div>
            </div>
        </div>"""

    def _get_navigation_html(self):
        """Generate navigation tabs."""
        return '''
        <div class="tabs">
            <button class="tab-button active" onclick="showTab('happy-path-flowchart')">Happy Path Flowchart</button>
            <button class="tab-button" onclick="showTab('stream-tab')">Stream Graph</button>
            <button class="tab-button" onclick="showTab('timeline-tab')">Timeline (Individual Journeys)</button>
            <button class="tab-button" onclick="showTab('bump-tab')">Bump Chart (Rankings)</button>
            <button class="tab-button" onclick="showTab('sunburst-tab')">Sunburst (Hierarchical Paths)</button>
            <button class="tab-button" onclick="showTab('sankey-tab')">Sankey v1</button>
            <button class="tab-button" onclick="showTab('sankey2-tab')">Sankey v2 (Original)</button>
            <button class="tab-button" onclick="showTab('sankey3-tab')">Sankey v3 (Original)</button>
            <button class="tab-button" onclick="showTab('sankey4-tab')">Sankey v4 (Timeline)</button>
            <button class="tab-button" onclick="showTab('sankey5-tab')">Sankey v5 (Hierarchical)</button>
            <button class="tab-button" onclick="showTab('network-tab')">Network Graph</button>
            <button class="tab-button" onclick="showTab('arc-tab')">Arc Diagram</button>
            <button class="tab-button" onclick="showTab('chord-tab')">Chord Diagram</button>
            <button class="tab-button" onclick="showTab('treemap-tab')">TreeMap</button>
            <button class="tab-button" onclick="showTab('histogram-tab')">Histogram</button>
            <button class="tab-button" onclick="showTab('statistical-analysis-tab')">Statistical Analysis</button>
            <button class="tab-button" onclick="showTab('duration-plots-tab')">Duration Plots (Box-and-Whiskers)</button>
            <button class="tab-button" onclick="showTab('violin-plots-tab')">Duration Plots (Violin)</button>
            <button class="tab-button" onclick="showTab('distribution-plots-tab')">Distribution Plots (Histogram)</button>
        </div>
        '''

    def _get_tab_content_html(self, flowchart_html):
        """Generate tab content areas."""
        return f'''
        <div class="tab-content-wrapper">
            <div id="happy-path-flowchart" class="tab-pane active">
                {flowchart_html}
            </div>
            
            <div id="stream-tab" class="tab-pane">
                <h3>Stream Graph - Status Volume Changes Over Time</h3>
                <div id="stream" class="chart-container"></div>
            </div>
            
            <div id="timeline-tab" class="tab-pane">
                <h3>Timeline - Individual Operator Journeys</h3>
                <div id="timeline" class="chart-container"></div>
            </div>
            
            <div id="bump-tab" class="tab-pane">
                <h3>Bump Chart - Division/Provider Rankings Over Time</h3>
                <div id="bump" class="chart-container"></div>
            </div>
            
            <div id="sunburst-tab" class="tab-pane">
                <h3>Sunburst Chart - Hierarchical Operator Status Progressions</h3>
                <div id="sunburst" class="chart-container"></div>
            </div>
            
            <div id="sankey-tab" class="tab-pane">
                <h3>Sankey Diagram v1 - Traditional D3 Layout</h3>
                <div id="sankey" class="chart-container"></div>
            </div>
            
            <div id="sankey2-tab" class="tab-pane">
                <h3>Sankey Diagram v2 (Original) - Column Layout</h3>
                <div id="sankey2" class="chart-container"></div>
            </div>
            
            <div id="sankey3-tab" class="tab-pane">
                <h3>Sankey Diagram v3 (Original) - Group Aligned</h3>
                <div id="sankey3" class="chart-container"></div>
            </div>
            
            <div id="sankey4-tab" class="tab-pane">
                <h3>Sankey Diagram v4 - Timeline View</h3>
                <div id="sankey4" class="chart-container"></div>
            </div>
            
            <div id="sankey5-tab" class="tab-pane">
                <h3>Sankey Diagram v5 - Hierarchical Layout</h3>
                <div id="sankey5" class="chart-container"></div>
            </div>
            
            <div id="network-tab" class="tab-pane">
                <h3>Network Graph</h3>
                <div id="network" class="chart-container"></div>
            </div>
            
            <div id="arc-tab" class="tab-pane">
                <h3>Arc Diagram</h3>
                <div id="arc" class="chart-container"></div>
            </div>
            
            <div id="chord-tab" class="tab-pane">
                <h3>Chord Diagram</h3>
                <div id="chord" class="chart-container"></div>
            </div>
            
            <div id="treemap-tab" class="tab-pane">
                <h3>TreeMap - Hierarchical Operator Distribution</h3>
                <div id="treemap" class="chart-container"></div>
            </div>
            
            <div id="histogram-tab" class="tab-pane">
                <h3>Histogram - Statistical Distribution Analysis</h3>
                <div id="histogram" class="chart-container"></div>
            </div>
            
            <div id="statistical-analysis-tab" class="tab-pane">
                <h3>Statistical Analysis - Status Duration Analysis with Normality Testing</h3>
                <div id="statistical-analysis" class="chart-container"></div>
            </div>
            
            <div id="duration-plots-tab" class="tab-pane">
                <h3>Duration Plots - Box-and-Whiskers Charts with Individual Data Points</h3>
                <div id="duration-plots" class="chart-container"></div>
            </div>
            
            <div id="violin-plots-tab" class="tab-pane">
                <h3>Violin Plots - Distribution Shape Analysis with Individual Data Points</h3>
                <div id="violin-plots" class="chart-container"></div>
            </div>
            
            <div id="distribution-plots-tab" class="tab-pane">
                <h3>Distribution Plots - Duration Range Histograms by Status</h3>
                <div id="distribution-plots" class="chart-container"></div>
            </div>
        </div>
        '''

    def _get_visualization_javascript(self, visualizations):
        """Get JavaScript code from all visualizations."""
        js_code = ""
        for viz in visualizations:
            js_code += viz.generate_javascript() + "\n\n"
        return js_code 

    def _get_visualization_tabs(self):
        """Generate HTML for all visualization tabs."""
        tabs = []
        for viz in self.visualizations:
            container_id = viz.get_container_id()
            tab_name = viz.get_tab_name()
            tabs.append(f'<div class="tab-content" id="{container_id}"></div>')
        
        tab_buttons = []
        for i, viz in enumerate(self.visualizations):
            container_id = viz.get_container_id()
            tab_name = viz.get_tab_name()
            active_class = 'active' if i == 0 else ''
            tab_buttons.append(f'<button class="tab-button {active_class}" onclick="showTab(\'{container_id}\')">{tab_name}</button>')
        
        return '\n'.join(tab_buttons), '\n'.join(tabs)

    def _get_all_javascript(self):
        """Get all visualization JavaScript functions."""
        js_functions = []
        for viz in self.visualizations:
            js_functions.append(viz.generate_javascript())
        
        # Add the main initialization JavaScript
        js_functions.append("""
        // Initialize the dashboard
        function initializeDashboard(data) {
            console.log('Initializing dashboard with data:', data);
            
            // Set up tab switching
            setupTabs();
            
            // Generate all visualizations
            createSankey(data);
            createNetwork(data);
            createArc(data);
            createChord(data);
            createFlowchart(data);
            createStream(data);
            createTimeline(data);
            createBumpChart(data);
            createSunburst(data);
            
            // Show first tab by default
            showTab('sankey');
        }
        
        function setupTabs() {
            // Hide all tab contents initially
            const tabContents = document.querySelectorAll('.tab-content');
            tabContents.forEach(tab => {
                tab.style.display = 'none';
            });
        }
        
        function showTab(tabId) {
            // Hide all tabs
            const tabContents = document.querySelectorAll('.tab-content');
            const tabButtons = document.querySelectorAll('.tab-button');
            
            tabContents.forEach(tab => {
                tab.style.display = 'none';
            });
            
            tabButtons.forEach(button => {
                button.classList.remove('active');
            });
            
            // Show selected tab
            document.getElementById(tabId).style.display = 'block';
            
            // Activate corresponding button
            const buttons = document.querySelectorAll('.tab-button');
            buttons.forEach(button => {
                if (button.textContent.includes(getTabDisplayName(tabId)) || 
                    button.onclick.toString().includes(tabId)) {
                    button.classList.add('active');
                }
            });
        }
        
        function getTabDisplayName(tabId) {
            const names = {
                'sankey': 'Sankey',
                'network': 'Network',
                'arc': 'Arc',
                'chord': 'Chord', 
                'flowchart': 'Happy Path',
                'stream': 'Stream',
                'timeline': 'Timeline',
                'bump': 'Bump',
                'sunburst': 'Sunburst'
            };
            return names[tabId] || tabId;
        }
        """)
        
        return '\n'.join(js_functions) 