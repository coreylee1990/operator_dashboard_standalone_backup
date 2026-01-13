"""
Color management utilities for status visualizations.
"""

from .config import load_status_colors

def get_status_color(status):
    """Get the color for a specific status."""
    status_colors = load_status_colors()
    operator_colors = status_colors.get("operators", {})
    
    color = operator_colors.get(status, "#f0f0f0")  # Default gray
    return color

def get_happy_path_order():
    """Get the happy path order from the status colors configuration."""
    status_colors = load_status_colors()
    status_groups = status_colors.get("status_groups", {})
    
    # Build happy path order from status groups
    happy_path_order = []
    
    # Sort by position number
    for position in sorted(status_groups.keys(), key=int):
        group_info = status_groups[position]
        statuses = group_info.get("statuses", [])
        happy_path_order.extend(statuses)
    
    # Add any other common statuses that might not be in the groups
    additional_statuses = ["REMOVED"]
    for status in additional_statuses:
        if status not in happy_path_order:
            happy_path_order.append(status)
    
    return happy_path_order

def generate_status_color_map_json():
    """Generate status color mapping in the format expected by JavaScript."""
    status_colors = load_status_colors()
    operator_colors = status_colors.get("operators", {})
    description_colors = status_colors.get("description", {}).get("operators", {})
    
    color_map = {}
    for status, color in operator_colors.items():
        text_color = "#000000"  # Default black text
        
        # Try to get text color from description
        if status in description_colors:
            desc_info = description_colors[status]
            if isinstance(desc_info, dict) and "textColor" in desc_info:
                text_color = desc_info["textColor"]
        
        color_map[status] = {
            "color": color,
            "textColor": text_color
        }
    
    return color_map

def generate_status_ordering_js():
    """Generate JavaScript function for status ordering that matches the original script."""
    return """
    function orderNodesByGroups(nodeNames) {
        const orderedNodes = [];
        const usedNodes = new Set();
        
        console.log('Node names to order:', nodeNames);
        
        // Get status groups from embedded data
        let statusGroups = {};
        if (window.originalData && window.originalData.metadata && window.originalData.metadata.status_groups) {
            statusGroups = window.originalData.metadata.status_groups;
            console.log('Found status groups in metadata:', statusGroups);
        } else {
            console.warn('No status groups found in metadata');
            console.log('window.originalData:', window.originalData);
            if (window.originalData && window.originalData.metadata) {
                console.log('Available metadata keys:', Object.keys(window.originalData.metadata));
            }
        }
        
        console.log('Available status groups:', Object.keys(statusGroups));
        
        // Process each group in numerical order (0, 1, 2, ..., 15)
        const groupNumbers = Object.keys(statusGroups).map(Number).sort((a, b) => a - b);
        console.log('Processing groups in order:', groupNumbers);
        
        // Special handling for UNKNOWN - always put it first if it exists
        if (nodeNames.includes('UNKNOWN') && !usedNodes.has('UNKNOWN')) {
            orderedNodes.push('UNKNOWN');
            usedNodes.add('UNKNOWN');
            console.log('Added UNKNOWN at beginning');
        }
        
        groupNumbers.forEach(groupNum => {
            const groupKey = groupNum.toString();
            const groupInfo = statusGroups[groupKey];
            
            if (groupInfo && groupInfo.statuses) {
                const groupStatuses = groupInfo.statuses;
                console.log(`Group ${groupNum}: ${groupStatuses.join(', ')}`);
                
                // Find which statuses from this group are present in our data
                const presentStatuses = groupStatuses.filter(status => 
                    nodeNames.includes(status) && !usedNodes.has(status)
                );
                console.log(`  Present in data: ${presentStatuses.join(', ')}`);
                
                // Add them to ordered list
                presentStatuses.forEach(status => {
                    orderedNodes.push(status);
                    usedNodes.add(status);
                });
            }
        });
        
        // Add any remaining nodes that weren't in the status groups
        nodeNames.forEach(status => {
            if (!usedNodes.has(status)) {
                console.log(`Adding ungrouped status: ${status}`);
                
                if (status === 'REMOVED') {
                    // REMOVED will be added at the end
                } else {
                    // Add other ungrouped statuses before REMOVED
                    orderedNodes.push(status);
                    usedNodes.add(status);
                }
            }
        });
        
        // Add REMOVED at the very end if it exists and wasn't already added
        if (nodeNames.includes('REMOVED') && !usedNodes.has('REMOVED')) {
            orderedNodes.push('REMOVED');
            usedNodes.add('REMOVED');
            console.log('Added REMOVED at end');
        }
        
        console.log('Final ordered nodes:', orderedNodes);
        return orderedNodes;
    }
    """ 