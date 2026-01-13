"""
Sankey v3 - Original group-aligned layout from generate_status_flow.py
"""

from .base import BaseVisualization

class SankeyV3OriginalVisualization(BaseVisualization):
    """Original Sankey v3 visualization exactly as it was in the original script."""
    
    def get_container_id(self):
        return "sankey3"
    
    def get_tab_name(self):
        return "Sankey v3 (Original)"
    
    def generate_javascript(self):
        """Generate the exact original JavaScript for Sankey v3."""
        return """
        function createSankey3Original(data, showRemoved = true) {
            d3.select('#sankey3').selectAll('*').remove();
            
            const margin = {top: 40, right: 40, bottom: 40, left: 40};
            const containerWidth = document.getElementById('sankey3').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 650 - margin.top - margin.bottom;
            
            const svg = d3.select('#sankey3')
                .append('svg')
                .attr('width', width + margin.left + margin.right)
                .attr('height', height + margin.top + margin.bottom);
            
            const container = svg.append('g')
                .attr('transform', `translate(${margin.left},${margin.top})`);
            
            // Extract transitions from data (same as v2)
            const statusTransitions = new Map();
            const allStatuses = new Set();
            
            if (data.operators) {
                const sortedDates = Object.keys(data.operators).sort();
                
                for (let dateIdx = 0; dateIdx < sortedDates.length - 1; dateIdx++) {
                    const currentDate = sortedDates[dateIdx];
                    const nextDate = sortedDates[dateIdx + 1];
                    
                    const currentOperators = data.operators[currentDate] || [];
                    const nextOperators = data.operators[nextDate] || [];
                    
                    const nextOpMap = new Map();
                    nextOperators.forEach(op => {
                        nextOpMap.set(op.OperatorName, op.OperatorStatus);
                    });
                    
                    currentOperators.forEach(currentOp => {
                        let fromStatus = currentOp.OperatorStatus;
                        if (!fromStatus || fromStatus === 'NaN' || String(fromStatus).trim() === '') {
                            fromStatus = 'UNKNOWN';
                        } else {
                            fromStatus = String(fromStatus).trim();
                        }
                        
                        allStatuses.add(fromStatus);
                        
                        const nextStatus = nextOpMap.get(currentOp.OperatorName);
                        let toStatus;
                        
                        if (nextStatus) {
                            if (!nextStatus || nextStatus === 'NaN' || String(nextStatus).trim() === '') {
                                toStatus = 'UNKNOWN';
                            } else {
                                toStatus = String(nextStatus).trim();
                            }
                            allStatuses.add(toStatus);
                        } else if (showRemoved) {
                            toStatus = 'REMOVED';
                            allStatuses.add('REMOVED');
                        }
                        
                        if (toStatus && fromStatus !== toStatus) {
                            const transitionKey = `${fromStatus}->${toStatus}`;
                            statusTransitions.set(transitionKey, (statusTransitions.get(transitionKey) || 0) + 1);
                        }
                    });
                }
            }
            
            let validStatuses = Array.from(allStatuses);
            if (!showRemoved) {
                validStatuses = validStatuses.filter(status => status !== 'REMOVED');
            }
            
            if (validStatuses.length === 0 || statusTransitions.size === 0) {
                container.append('text')
                    .attr('x', width / 2)
                    .attr('y', height / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('fill', '#666')
                    .text('No status transitions found');
                return;
            }
            
            // Load status groups configuration from embedded data
            const statusGroups = (window.originalData && window.originalData.metadata && window.originalData.metadata.status_groups) || {};
            
            // Build status to group mapping
            const statusToGroup = new Map();
            Object.entries(statusGroups).forEach(([groupNum, groupInfo]) => {
                if (groupInfo && groupInfo.statuses) {
                    groupInfo.statuses.forEach(status => {
                        statusToGroup.set(status, parseInt(groupNum));
                    });
                }
            });
            
            // Set special mappings
            statusToGroup.set('UNKNOWN', -1);
            statusToGroup.set('REMOVED', 99);
            
            // Group statuses by their group numbers
            const statusesByGroup = new Map();
            validStatuses.forEach(status => {
                const groupNum = statusToGroup.get(status) || 50; // Default group for ungrouped statuses
                if (!statusesByGroup.has(groupNum)) {
                    statusesByGroup.set(groupNum, []);
                }
                statusesByGroup.get(groupNum).push(status);
            });
            
            console.log('Sankey v3 Original: Statuses by group:', Array.from(statusesByGroup.entries()));
            
            // Calculate node values (total flow through each status)
            const nodeValues = new Map();
            validStatuses.forEach(status => {
                let inFlow = 0;
                let outFlow = 0;
                
                statusTransitions.forEach((count, transition) => {
                    const [from, to] = transition.split('->');
                    if (to === status) inFlow += count;
                    if (from === status) outFlow += count;
                });
                
                nodeValues.set(status, Math.max(inFlow, outFlow));
            });
            
            // Position nodes by groups
            const nodeData = [];
            const sortedGroups = Array.from(statusesByGroup.keys()).sort((a, b) => a - b);
            const groupSpacing = width / (sortedGroups.length + 1);
            
            sortedGroups.forEach((groupNum, groupIndex) => {
                const groupStatuses = statusesByGroup.get(groupNum);
                const groupX = (groupIndex + 1) * groupSpacing;
                
                // Position statuses within the group vertically
                const groupHeight = height * 0.8; // Use 80% of height for nodes
                const verticalSpacing = groupHeight / (groupStatuses.length + 1);
                const startY = height * 0.1; // Start at 10% from top
                
                groupStatuses.forEach((status, statusIndex) => {
                    const nodeHeight = Math.max(25, Math.min(120, Math.sqrt(nodeValues.get(status) || 1) * 10));
                    const nodeY = startY + (statusIndex + 1) * verticalSpacing - nodeHeight / 2;
                    
                    nodeData.push({
                        id: status,
                        name: status,
                        x: groupX - 15, // Center node on group position
                        y: nodeY,
                        width: 30,
                        height: nodeHeight,
                        value: nodeValues.get(status) || 0,
                        group: groupNum,
                        groupIndex: groupIndex
                    });
                });
            });
            
            // Create link data
            const linkData = [];
            statusTransitions.forEach((count, transition) => {
                const [fromStatus, toStatus] = transition.split('->');
                
                if (!showRemoved && (fromStatus === 'REMOVED' || toStatus === 'REMOVED')) {
                    return;
                }
                
                const sourceNode = nodeData.find(n => n.id === fromStatus);
                const targetNode = nodeData.find(n => n.id === toStatus);
                
                if (sourceNode && targetNode) {
                    linkData.push({
                        source: sourceNode,
                        target: targetNode,
                        value: count,
                        sourceStatus: fromStatus,
                        targetStatus: toStatus
                    });
                }
            });
            
            console.log(`Sankey v3 Original: ${nodeData.length} nodes in ${sortedGroups.length} groups, ${linkData.length} links`);
            
            // Create tooltip
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0);
            
            // Add group labels at the top
            const groupLabels = container.selectAll('.group-label')
                .data(sortedGroups)
                .enter()
                .append('text')
                .attr('class', 'group-label')
                .attr('x', (d, i) => (i + 1) * groupSpacing)
                .attr('y', 15)
                .attr('text-anchor', 'middle')
                .style('font-size', '12px')
                .style('font-weight', 'bold')
                .style('fill', '#666')
                .text(d => {
                    const groupInfo = statusGroups[d.toString()];
                    if (groupInfo && groupInfo.description) {
                        return `Group ${d}: ${groupInfo.description}`;
                    }
                    if (d === -1) return 'Unknown';
                    if (d === 99) return 'Removed';
                    return `Group ${d}`;
                });
            
            // Draw links with improved curves
            const links = container.selectAll('.sankey3-link')
                .data(linkData)
                .enter()
                .append('path')
                .attr('class', 'sankey3-link')
                .attr('d', d => {
                    const sourceX = d.source.x + d.source.width;
                    const sourceY = d.source.y + d.source.height / 2;
                    const targetX = d.target.x;
                    const targetY = d.target.y + d.target.height / 2;
                    
                    // Create smooth curves between groups
                    const dx = targetX - sourceX;
                    const controlPoint1X = sourceX + dx * 0.4;
                    const controlPoint2X = sourceX + dx * 0.6;
                    
                    return `M${sourceX},${sourceY} C${controlPoint1X},${sourceY} ${controlPoint2X},${targetY} ${targetX},${targetY}`;
                })
                .style('fill', 'none')
                .style('stroke', d => getStatusColor(d.sourceStatus))
                .style('stroke-width', d => Math.max(3, Math.sqrt(d.value) * 4))
                .style('stroke-opacity', 0.7)
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.sourceStatus} → ${d.targetStatus}</strong><br/>
                                  Transitions: ${d.value}<br/>
                                  From Group ${d.source.group} to Group ${d.target.group}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    d3.select(this).style('stroke-opacity', 1);
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    d3.select(this).style('stroke-opacity', 0.7);
                });
            
            // Draw nodes
            const nodes = container.selectAll('.sankey3-node')
                .data(nodeData)
                .enter()
                .append('g')
                .attr('class', 'sankey3-node')
                .attr('transform', d => `translate(${d.x},${d.y})`);
            
            nodes.append('rect')
                .attr('width', d => d.width)
                .attr('height', d => d.height)
                .style('fill', d => getStatusColor(d.name))
                .style('stroke', '#333')
                .style('stroke-width', 2)
                .style('rx', 3) // Rounded corners
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.name}</strong><br/>
                                  Flow: ${d.value} operators<br/>
                                  Group ${d.group}: ${statusGroups[d.group.toString()]?.description || 'Unknown'}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    // Highlight connected links
                    links.style('stroke-opacity', link => 
                        (link.sourceStatus === d.name || link.targetStatus === d.name) ? 1 : 0.1
                    );
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    links.style('stroke-opacity', 0.7);
                });
            
            // Add node labels positioned intelligently
            nodes.append('text')
                .attr('x', d => {
                    // Position label to the left if node is in right half, right if in left half
                    return d.x > width / 2 ? -5 : d.width + 5;
                })
                .attr('y', d => d.height / 2)
                .attr('dy', '0.35em')
                .attr('text-anchor', d => d.x > width / 2 ? 'end' : 'start')
                .style('font-size', '10px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(d => {
                    const maxLength = 18;
                    return d.name.length > maxLength ? d.name.substring(0, maxLength - 3) + '...' : d.name;
                });
            
            // Add title
            container.append('text')
                .attr('x', width / 2)
                .attr('y', -15)
                .attr('text-anchor', 'middle')
                .style('font-size', '16px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text('Status Flow Diagram v3 (Original) - Group Aligned');
        }
        """ 