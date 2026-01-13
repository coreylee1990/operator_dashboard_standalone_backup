"""
Sankey v2 - Original column-based layout from generate_status_flow.py
"""

from .base import BaseVisualization

class SankeyV2OriginalVisualization(BaseVisualization):
    """Original Sankey v2 visualization exactly as it was in the original script."""
    
    def get_container_id(self):
        return "sankey2"
    
    def get_tab_name(self):
        return "Sankey v2 (Original)"
    
    def generate_javascript(self):
        """Generate the exact original JavaScript for Sankey v2."""
        return """
        function createSankey2Original(data, showRemoved = true) {
            d3.select('#sankey2').selectAll('*').remove();
            
            const margin = {top: 30, right: 30, bottom: 30, left: 30};
            const containerWidth = document.getElementById('sankey2').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 650 - margin.top - margin.bottom;
            
            const svg = d3.select('#sankey2')
                .append('svg')
                .attr('width', width + margin.left + margin.right)
                .attr('height', height + margin.top + margin.bottom);
            
            const container = svg.append('g')
                .attr('transform', `translate(${margin.left},${margin.top})`);
            
            // Extract transitions from data
            const statusTransitions = new Map();
            const allStatuses = new Set();
            
            if (data.operators) {
                const sortedDates = Object.keys(data.operators).sort();
                
                // Process consecutive date pairs
                for (let dateIdx = 0; dateIdx < sortedDates.length - 1; dateIdx++) {
                    const currentDate = sortedDates[dateIdx];
                    const nextDate = sortedDates[dateIdx + 1];
                    
                    const currentOperators = data.operators[currentDate] || [];
                    const nextOperators = data.operators[nextDate] || [];
                    
                    // Create lookup for next date operators
                    const nextOpMap = new Map();
                    nextOperators.forEach(op => {
                        nextOpMap.set(op.OperatorName, op.OperatorStatus);
                    });
                    
                    // Track transitions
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
                        
                        // Only count actual transitions (status changes)
                        if (toStatus && fromStatus !== toStatus) {
                            const transitionKey = `${fromStatus}->${toStatus}`;
                            statusTransitions.set(transitionKey, (statusTransitions.get(transitionKey) || 0) + 1);
                        }
                    });
                }
            }
            
            // Filter statuses based on showRemoved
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
            
            // Use embedded status groups for ordering (from the original script)
            const statusGroups = (window.originalData && window.originalData.metadata && window.originalData.metadata.status_groups) || {};
            
            // Build status ordering exactly as in original
            const statusOrder = new Map();
            Object.entries(statusGroups).forEach(([groupNum, groupInfo]) => {
                if (groupInfo && groupInfo.statuses) {
                    groupInfo.statuses.forEach(status => {
                        statusOrder.set(status, parseInt(groupNum));
                    });
                }
            });
            
            // Set special orders
            statusOrder.set('UNKNOWN', -1);
            statusOrder.set('REMOVED', 999);
            
            // Sort statuses by their order
            const orderedStatuses = validStatuses.sort((a, b) => {
                const orderA = statusOrder.get(a) || 500;
                const orderB = statusOrder.get(b) || 500;
                return orderA - orderB;
            });
            
            console.log('Sankey v2 Original: Ordered statuses:', orderedStatuses);
            
            // Calculate node values (total flow through each status)
            const nodeValues = new Map();
            orderedStatuses.forEach(status => {
                let inFlow = 0;
                let outFlow = 0;
                
                statusTransitions.forEach((count, transition) => {
                    const [from, to] = transition.split('->');
                    if (to === status) inFlow += count;
                    if (from === status) outFlow += count;
                });
                
                nodeValues.set(status, Math.max(inFlow, outFlow));
            });
            
            // Create vertical columns for status positioning
            const numColumns = Math.min(8, Math.max(3, orderedStatuses.length));
            const columnWidth = width / numColumns;
            const statusesPerColumn = Math.ceil(orderedStatuses.length / numColumns);
            
            // Position nodes
            const nodeData = orderedStatuses.map((status, index) => {
                const column = Math.floor(index / statusesPerColumn);
                const rowInColumn = index % statusesPerColumn;
                const totalInColumn = Math.min(statusesPerColumn, orderedStatuses.length - column * statusesPerColumn);
                
                const x = column * columnWidth + columnWidth / 2;
                const ySpacing = height / (totalInColumn + 1);
                const y = (rowInColumn + 1) * ySpacing;
                
                const nodeHeight = Math.max(20, Math.min(100, Math.sqrt(nodeValues.get(status) || 1) * 8));
                
                return {
                    id: status,
                    name: status,
                    x: x,
                    y: y - nodeHeight / 2,
                    width: 20,
                    height: nodeHeight,
                    value: nodeValues.get(status) || 0
                };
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
            
            console.log(`Sankey v2 Original: ${nodeData.length} nodes, ${linkData.length} links`);
            
            // Create tooltip
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0);
            
            // Draw links first (so they appear behind nodes)
            const links = container.selectAll('.sankey2-link')
                .data(linkData)
                .enter()
                .append('path')
                .attr('class', 'sankey2-link')
                .attr('d', d => {
                    const sourceX = d.source.x + d.source.width;
                    const sourceY = d.source.y + d.source.height / 2;
                    const targetX = d.target.x;
                    const targetY = d.target.y + d.target.height / 2;
                    
                    const controlPointX = sourceX + (targetX - sourceX) * 0.5;
                    
                    return `M${sourceX},${sourceY} C${controlPointX},${sourceY} ${controlPointX},${targetY} ${targetX},${targetY}`;
                })
                .style('fill', 'none')
                .style('stroke', d => getStatusColor(d.sourceStatus))
                .style('stroke-width', d => Math.max(2, Math.sqrt(d.value) * 3))
                .style('stroke-opacity', 0.6)
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.sourceStatus} → ${d.targetStatus}</strong><br/>Transitions: ${d.value}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    d3.select(this).style('stroke-opacity', 1);
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    d3.select(this).style('stroke-opacity', 0.6);
                });
            
            // Draw nodes
            const nodes = container.selectAll('.sankey2-node')
                .data(nodeData)
                .enter()
                .append('g')
                .attr('class', 'sankey2-node')
                .attr('transform', d => `translate(${d.x},${d.y})`);
            
            nodes.append('rect')
                .attr('width', d => d.width)
                .attr('height', d => d.height)
                .style('fill', d => getStatusColor(d.name))
                .style('stroke', '#333')
                .style('stroke-width', 1)
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.name}</strong><br/>Flow: ${d.value} operators`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    // Highlight connected links
                    links.style('stroke-opacity', link => 
                        (link.sourceStatus === d.name || link.targetStatus === d.name) ? 1 : 0.1
                    );
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    links.style('stroke-opacity', 0.6);
                });
            
            // Add node labels
            nodes.append('text')
                .attr('x', d => d.width + 5)
                .attr('y', d => d.height / 2)
                .attr('dy', '0.35em')
                .style('font-size', '11px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(d => d.name.length > 15 ? d.name.substring(0, 12) + '...' : d.name);
            
            // Add title
            container.append('text')
                .attr('x', width / 2)
                .attr('y', -10)
                .attr('text-anchor', 'middle')
                .style('font-size', '16px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text('Status Flow Diagram v2 (Original)');
        }
        """ 