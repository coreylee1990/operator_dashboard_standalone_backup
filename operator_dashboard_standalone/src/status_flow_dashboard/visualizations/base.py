"""
Base visualization class for all status flow visualizations.
"""

from abc import ABC, abstractmethod
from ..utils.colors import generate_status_color_map_json

class BaseVisualization(ABC):
    """Base class for all visualizations in the status flow dashboard."""
    
    def __init__(self, data, show_removed=True):
        """
        Initialize the visualization.
        
        Args:
            data: The processed data dictionary
            show_removed: Whether to show removed operators
        """
        self.data = data
        self.show_removed = show_removed
        self.status_color_map = generate_status_color_map_json()
    
    @abstractmethod
    def generate_javascript(self):
        """Generate the JavaScript code for this visualization."""
        pass
    
    @abstractmethod
    def get_container_id(self):
        """Get the HTML container ID for this visualization."""
        pass
    
    @abstractmethod
    def get_tab_name(self):
        """Get the tab name for this visualization."""
        pass
    
    def get_common_javascript_functions(self):
        """Get common JavaScript functions used by multiple visualizations."""
        return """
        // Helper function to get color for a status
        function getStatusColor(status) {
            if (statusColorMap[status]) {
                return statusColorMap[status].color;
            }
            return "#f0f0f0"; // Default gray
        }
        
        // Process transitions data helper
        function processTransitionsData(data, showRemoved = true) {
            const transitions = new Map();
            const nodeNames = new Set();
            
            if (data.operators) {
                const dates = Object.keys(data.operators).sort();
                
                for (let i = 0; i < dates.length - 1; i++) {
                    const currentDate = dates[i];
                    const nextDate = dates[i + 1];
                    
                    const currentOps = data.operators[currentDate] || [];
                    const nextOps = data.operators[nextDate] || [];
                    
                    const nextOpsByName = new Map();
                    nextOps.forEach(op => {
                        nextOpsByName.set(op.OperatorName, op.OperatorStatus);
                    });
                    
                    currentOps.forEach(op => {
                        // Clean up status names
                        let fromStatus = op.OperatorStatus;
                        if (fromStatus === null || fromStatus === undefined || fromStatus === 'NaN' || String(fromStatus) === 'NaN') {
                            fromStatus = 'UNKNOWN';
                        } else {
                            fromStatus = String(fromStatus).trim();
                        }
                        
                        const toStatus = nextOpsByName.get(op.OperatorName);
                        let cleanToStatus = toStatus;
                        if (toStatus) {
                            if (toStatus === null || toStatus === undefined || toStatus === 'NaN' || String(toStatus) === 'NaN') {
                                cleanToStatus = 'UNKNOWN';
                            } else {
                                cleanToStatus = String(toStatus).trim();
                            }
                        }
                        
                        nodeNames.add(fromStatus);
                        
                        if (cleanToStatus && fromStatus !== cleanToStatus) {
                            const key = `${fromStatus} -> ${cleanToStatus}`;
                            transitions.set(key, (transitions.get(key) || 0) + 1);
                            nodeNames.add(cleanToStatus);
                        } else if (!cleanToStatus && showRemoved) {
                            const key = `${fromStatus} -> REMOVED`;
                            transitions.set(key, (transitions.get(key) || 0) + 1);
                            nodeNames.add('REMOVED');
                        }
                    });
                }
            }
            
            return { transitions, nodeNames };
        }
        
        // Create tooltip helper
        function createTooltip() {
            return d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0);
        }
        """
    
    def process_data_for_visualization(self):
        """Process the data for visualization-specific needs."""
        # Base implementation - can be overridden by subclasses
        return self.data 