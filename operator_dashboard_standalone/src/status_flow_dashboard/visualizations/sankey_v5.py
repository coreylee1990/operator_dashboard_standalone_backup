"""
Sankey v5 - Hierarchical flow with nested status groups and multi-level transitions
"""

from .base import BaseVisualization

class SankeyV5Visualization(BaseVisualization):
    """Sankey v5 with hierarchical status grouping and nested flows."""
    
    def get_container_id(self):
        return "sankey5"
    
    def get_tab_name(self):
        return "Sankey v5 (Hierarchical)"
    
    def generate_javascript(self):
        """Generate JavaScript for hierarchical Sankey v5."""
        return """
        function createSankey5(data, showRemoved = true) {
            d3.select('#sankey5').selectAll('*').remove();
            
            const margin = {top: 60, right: 60, bottom: 60, left: 60};
            const containerWidth = document.getElementById('sankey5').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 700 - margin.top - margin.bottom;
            
            const svg = d3.select('#sankey5')
                .append('svg')
                .attr('width', width + margin.left + margin.right)
                .attr('height', height + margin.top + margin.bottom);
            
            const container = svg.append('g')
                .attr('transform', `translate(${margin.left},${margin.top})`);
            
            // Extract transitions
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
            
            // Load status groups configuration
            const statusGroups = (window.originalData && window.originalData.metadata && window.originalData.metadata.status_groups) || {};
            
            // Create hierarchical structure
            const hierarchy = {
                name: 'Root',
                children: []
            };
            
            // Group statuses by their status groups
            const groupMap = new Map();
            Object.entries(statusGroups).forEach(([groupNum, groupInfo]) => {
                if (groupInfo && groupInfo.statuses) {
                    const groupData = {
                        name: `Group ${groupNum}`,
                        description: groupInfo.description || `Group ${groupNum}`,
                        groupNum: parseInt(groupNum),
                        children: [],
                        statuses: []
                    };
                    
                    groupInfo.statuses.forEach(status => {
                        if (validStatuses.includes(status)) {
                            groupData.statuses.push(status);
                            groupData.children.push({
                                name: status,
                                isLeaf: true,
                                group: parseInt(groupNum)
                            });
                        }
                    });
                    
                    if (groupData.statuses.length > 0) {
                        groupMap.set(parseInt(groupNum), groupData);
                        hierarchy.children.push(groupData);
                    }
                }
            });
            
            // Handle ungrouped statuses
            const ungroupedStatuses = validStatuses.filter(status => {
                return !Object.values(statusGroups).some(group => 
                    group.statuses && group.statuses.includes(status)
                ) && status !== 'UNKNOWN' && status !== 'REMOVED';
            });
            
            if (ungroupedStatuses.length > 0) {
                const ungroupedGroup = {
                    name: 'Ungrouped',
                    description: 'Ungrouped Statuses',
                    groupNum: 50,
                    children: [],
                    statuses: ungroupedStatuses
                };
                
                ungroupedStatuses.forEach(status => {
                    ungroupedGroup.children.push({
                        name: status,
                        isLeaf: true,
                        group: 50
                    });
                });
                
                groupMap.set(50, ungroupedGroup);
                hierarchy.children.push(ungroupedGroup);
            }
            
            // Handle special statuses
            ['UNKNOWN', 'REMOVED'].forEach(status => {
                if (validStatuses.includes(status)) {
                    const specialGroup = {
                        name: status,
                        description: status,
                        groupNum: status === 'UNKNOWN' ? -1 : 99,
                        children: [{
                            name: status,
                            isLeaf: true,
                            group: status === 'UNKNOWN' ? -1 : 99
                        }],
                        statuses: [status]
                    };
                    
                    groupMap.set(specialGroup.groupNum, specialGroup);
                    hierarchy.children.push(specialGroup);
                }
            });
            
            // Sort groups by group number
            hierarchy.children.sort((a, b) => a.groupNum - b.groupNum);
            
            console.log('Sankey v5: Hierarchical structure:', hierarchy);
            
            // Calculate node values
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
            
            // Create hierarchical layout
            const groupHeight = height / hierarchy.children.length;
            const groupPadding = 20;
            const availableGroupHeight = groupHeight - groupPadding;
            
            const nodes = [];
            const links = [];
            
            // Position groups and their statuses
            hierarchy.children.forEach((group, groupIndex) => {
                const groupY = groupIndex * groupHeight;
                const groupCenterY = groupY + groupHeight / 2;
                
                // Create group background
                const groupRect = container.append('rect')
                    .attr('class', 'group-background')
                    .attr('x', 0)
                    .attr('y', groupY + 5)
                    .attr('width', width)
                    .attr('height', availableGroupHeight)
                    .style('fill', '#f8f9fa')
                    .style('stroke', '#dee2e6')
                    .style('stroke-width', 1)
                    .style('rx', 5);
                
                // Add group label
                container.append('text')
                    .attr('class', 'group-label')
                    .attr('x', 10)
                    .attr('y', groupY + 20)
                    .style('font-size', '12px')
                    .style('font-weight', 'bold')
                    .style('fill', '#495057')
                    .text(`${group.name}: ${group.description}`);
                
                // Position statuses within the group
                const statusSpacing = (width - 100) / (group.statuses.length + 1);
                
                group.statuses.forEach((status, statusIndex) => {
                    const statusX = 50 + (statusIndex + 1) * statusSpacing;
                    const statusY = groupCenterY;
                    
                    const nodeHeight = Math.max(15, Math.min(60, Math.sqrt(nodeValues.get(status) || 1) * 5));
                    
                    nodes.push({
                        id: status,
                        name: status,
                        x: statusX,
                        y: statusY - nodeHeight / 2,
                        width: 25,
                        height: nodeHeight,
                        value: nodeValues.get(status) || 0,
                        group: group.groupNum,
                        groupName: group.name
                    });
                });
            });
            
            // Create links between statuses
            statusTransitions.forEach((count, transition) => {
                const [fromStatus, toStatus] = transition.split('->');
                
                if (!showRemoved && (fromStatus === 'REMOVED' || toStatus === 'REMOVED')) {
                    return;
                }
                
                const sourceNode = nodes.find(n => n.id === fromStatus);
                const targetNode = nodes.find(n => n.id === toStatus);
                
                if (sourceNode && targetNode) {
                    links.push({
                        source: sourceNode,
                        target: targetNode,
                        value: count,
                        sourceStatus: fromStatus,
                        targetStatus: toStatus,
                        isInterGroup: sourceNode.group !== targetNode.group
                    });
                }
            });
            
            console.log(`Sankey v5: ${nodes.length} nodes in ${hierarchy.children.length} groups, ${links.length} links`);
            
            // Create tooltip
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0);
            
            // Draw links
            const linkElements = container.selectAll('.sankey5-link')
                .data(links)
                .enter()
                .append('path')
                .attr('class', 'sankey5-link')
                .attr('d', d => {
                    const sourceX = d.source.x + d.source.width;
                    const sourceY = d.source.y + d.source.height / 2;
                    const targetX = d.target.x;
                    const targetY = d.target.y + d.target.height / 2;
                    
                    if (d.isInterGroup) {
                        // Inter-group links with more pronounced curves
                        const midX = (sourceX + targetX) / 2;
                        const curveIntensity = Math.abs(targetY - sourceY) * 0.6;
                        const controlPoint1X = sourceX + (targetX - sourceX) * 0.3;
                        const controlPoint2X = targetX - (targetX - sourceX) * 0.3;
                        
                        return `M${sourceX},${sourceY} C${controlPoint1X},${sourceY - curveIntensity} ${controlPoint2X},${targetY + curveIntensity} ${targetX},${targetY}`;
                    } else {
                        // Intra-group links with simple curves
                        const controlPointX = (sourceX + targetX) / 2;
                        return `M${sourceX},${sourceY} Q${controlPointX},${sourceY} ${targetX},${targetY}`;
                    }
                })
                .style('fill', 'none')
                .style('stroke', d => d.isInterGroup ? '#e74c3c' : getStatusColor(d.sourceStatus))
                .style('stroke-width', d => Math.max(2, Math.sqrt(d.value) * 3))
                .style('stroke-opacity', d => d.isInterGroup ? 0.8 : 0.6)
                .style('stroke-dasharray', d => d.isInterGroup ? '5,3' : 'none')
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.sourceStatus} → ${d.targetStatus}</strong><br/>
                                  Transitions: ${d.value}<br/>
                                  Type: ${d.isInterGroup ? 'Inter-Group' : 'Intra-Group'}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    d3.select(this).style('stroke-opacity', 1);
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    d3.select(this).style('stroke-opacity', d => d.isInterGroup ? 0.8 : 0.6);
                });
            
            // Draw nodes
            const nodeElements = container.selectAll('.sankey5-node')
                .data(nodes)
                .enter()
                .append('g')
                .attr('class', 'sankey5-node')
                .attr('transform', d => `translate(${d.x},${d.y})`);
            
            nodeElements.append('rect')
                .attr('width', d => d.width)
                .attr('height', d => d.height)
                .style('fill', d => getStatusColor(d.name))
                .style('stroke', '#333')
                .style('stroke-width', 2)
                .style('rx', 4)
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.name}</strong><br/>
                                  Group: ${d.groupName}<br/>
                                  Flow: ${d.value} transitions`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    // Highlight connected links
                    linkElements.style('stroke-opacity', link => 
                        (link.sourceStatus === d.name || link.targetStatus === d.name) ? 1 : 0.1
                    );
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    linkElements.style('stroke-opacity', d => d.isInterGroup ? 0.8 : 0.6);
                });
            
            // Add node labels
            nodeElements.append('text')
                .attr('x', d => d.width / 2)
                .attr('y', d => d.height + 15)
                .attr('text-anchor', 'middle')
                .style('font-size', '9px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(d => d.name.length > 10 ? d.name.substring(0, 8) + '...' : d.name);
            
            // Add legend
            const legend = container.append('g')
                .attr('class', 'legend')
                .attr('transform', `translate(${width - 150}, 10)`);
            
            legend.append('rect')
                .attr('width', 140)
                .attr('height', 50)
                .style('fill', 'white')
                .style('stroke', '#ccc')
                .style('rx', 3);
            
            legend.append('line')
                .attr('x1', 10)
                .attr('y1', 15)
                .attr('x2', 30)
                .attr('y2', 15)
                .style('stroke', '#e74c3c')
                .style('stroke-width', 3)
                .style('stroke-dasharray', '5,3');
            
            legend.append('text')
                .attr('x', 35)
                .attr('y', 18)
                .style('font-size', '10px')
                .text('Inter-group');
            
            legend.append('line')
                .attr('x1', 10)
                .attr('y1', 35)
                .attr('x2', 30)
                .attr('y2', 35)
                .style('stroke', '#3498db')
                .style('stroke-width', 3);
            
            legend.append('text')
                .attr('x', 35)
                .attr('y', 38)
                .style('font-size', '10px')
                .text('Intra-group');
            
            // Add title
            container.append('text')
                .attr('x', width / 2)
                .attr('y', -25)
                .attr('text-anchor', 'middle')
                .style('font-size', '16px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text('Hierarchical Status Flow Diagram v5');
        }
        """ 