"""
Sankey v4 - Timeline-based flow showing transitions over time periods
"""

from .base import BaseVisualization

class SankeyV4Visualization(BaseVisualization):
    """Sankey v4 showing status transitions across time periods."""
    
    def get_container_id(self):
        return "sankey4"
    
    def get_tab_name(self):
        return "Sankey v4 (Timeline)"
    
    def generate_javascript(self):
        """Generate JavaScript for timeline-based Sankey v4."""
        return """
        function createSankey4(data, showRemoved = true) {
            d3.select('#sankey4').selectAll('*').remove();
            
            const margin = {top: 120, right: 50, bottom: 50, left: 200};
            const containerWidth = document.getElementById('sankey4').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 700 - margin.top - margin.bottom;
            
            const svg = d3.select('#sankey4')
                .append('svg')
                .attr('width', width + margin.left + margin.right)
                .attr('height', height + margin.top + margin.bottom);
            
            const container = svg.append('g')
                .attr('transform', `translate(${margin.left},${margin.top})`);
            
            if (!data.operators) {
                container.append('text')
                    .attr('x', width / 2)
                    .attr('y', height / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('fill', '#666')
                    .text('No operator data available');
                return;
            }
            
            const dates = Object.keys(data.operators).sort();
            if (dates.length < 2) {
                container.append('text')
                    .attr('x', width / 2)
                    .attr('y', height / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('fill', '#666')
                    .text('Need at least 2 dates for timeline view');
                return;
            }
            
            // Create time periods (consecutive date pairs)
            const timePeriods = [];
            for (let i = 0; i < dates.length - 1; i++) {
                timePeriods.push({
                    from: dates[i],
                    to: dates[i + 1],
                    label: `${dates[i]} → ${dates[i + 1]}`
                });
            }
            
            // Calculate transitions for each time period
            const periodTransitions = new Map();
            const allStatuses = new Set();
            
            timePeriods.forEach((period, periodIndex) => {
                const currentOps = data.operators[period.from] || [];
                const nextOps = data.operators[period.to] || [];
                
                const nextOpMap = new Map();
                nextOps.forEach(op => {
                    nextOpMap.set(op.OperatorName, op.OperatorStatus);
                });
                
                const transitions = new Map();
                
                currentOps.forEach(op => {
                    let fromStatus = op.OperatorStatus;
                    if (!fromStatus || fromStatus === 'NaN' || String(fromStatus).trim() === '') {
                        fromStatus = 'UNKNOWN';
                    } else {
                        fromStatus = String(fromStatus).trim();
                    }
                    
                    allStatuses.add(fromStatus);
                    
                    const nextStatus = nextOpMap.get(op.OperatorName);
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
                        transitions.set(transitionKey, (transitions.get(transitionKey) || 0) + 1);
                    }
                });
                
                periodTransitions.set(periodIndex, transitions);
            });
            
            // Filter statuses
            let validStatuses = Array.from(allStatuses);
            if (!showRemoved) {
                validStatuses = validStatuses.filter(status => status !== 'REMOVED');
            }
            
            const orderedStatuses = orderNodesByGroups(validStatuses);
            
            // Create timeline layout
            const periodWidth = width / timePeriods.length;
            const statusHeight = height / orderedStatuses.length;
            
            // Create nodes for each status at each time period
            const nodes = [];
            const links = [];
            
            timePeriods.forEach((period, periodIndex) => {
                const x = periodIndex * periodWidth + periodWidth / 2;
                
                orderedStatuses.forEach((status, statusIndex) => {
                    const y = statusIndex * statusHeight + statusHeight / 2;
                    
                    // Calculate flow through this status in this period
                    const periodTransitionData = periodTransitions.get(periodIndex);
                    let flow = 0;
                    if (periodTransitionData) {
                        periodTransitionData.forEach((count, transition) => {
                            const [from, to] = transition.split('->');
                            if (from === status || to === status) {
                                flow += count;
                            }
                        });
                    }
                    
                    const nodeId = `${status}_${periodIndex}`;
                    nodes.push({
                        id: nodeId,
                        status: status,
                        period: periodIndex,
                        x: x,
                        y: y,
                        width: 15,
                        height: Math.max(5, Math.min(50, Math.sqrt(flow) * 3)),
                        flow: flow
                    });
                });
                
                // Create links for this period
                if (periodIndex < timePeriods.length) {
                    const periodTransitionData = periodTransitions.get(periodIndex);
                    if (periodTransitionData) {
                        periodTransitionData.forEach((count, transition) => {
                            const [fromStatus, toStatus] = transition.split('->');
                            
                            if (!showRemoved && (fromStatus === 'REMOVED' || toStatus === 'REMOVED')) {
                                return;
                            }
                            
                            const sourceNode = nodes.find(n => n.status === fromStatus && n.period === periodIndex);
                            const targetNode = nodes.find(n => n.status === toStatus && n.period === periodIndex);
                            
                            if (sourceNode && targetNode) {
                                links.push({
                                    source: sourceNode,
                                    target: targetNode,
                                    value: count,
                                    period: periodIndex,
                                    sourceStatus: fromStatus,
                                    targetStatus: toStatus
                                });
                            }
                        });
                    }
                }
            });
            
            console.log(`Sankey v4: ${nodes.length} nodes, ${links.length} links across ${timePeriods.length} periods`);
            
            // Create tooltip
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0);
            
            // Draw period labels
            container.selectAll('.period-label')
                .data(timePeriods)
                .enter()
                .append('text')
                .attr('class', 'period-label')
                .attr('x', (d, i) => i * periodWidth + periodWidth / 2)
                .attr('y', -30)
                .attr('text-anchor', 'start')
                .attr('transform', (d, i) => `rotate(-90, ${i * periodWidth + periodWidth / 2}, -30)`)
                .style('font-size', '10px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(d => d.label);
            
            // Draw status labels on the left
            container.selectAll('.status-label')
                .data(orderedStatuses)
                .enter()
                .append('text')
                .attr('class', 'status-label')
                .attr('x', -10)
                .attr('y', (d, i) => i * statusHeight + statusHeight / 2)
                .attr('dy', '0.35em')
                .attr('text-anchor', 'end')
                .style('font-size', '10px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(d => d);
            
            // Draw links
            const linkElements = container.selectAll('.sankey4-link')
                .data(links)
                .enter()
                .append('path')
                .attr('class', 'sankey4-link')
                .attr('d', d => {
                    const sourceX = d.source.x + d.source.width / 2;
                    const sourceY = d.source.y;
                    const targetX = d.target.x - d.target.width / 2;
                    const targetY = d.target.y;
                    
                    // Create curved path within the same time period
                    const midX = (sourceX + targetX) / 2;
                    const curveOffset = Math.abs(targetY - sourceY) * 0.3;
                    
                    return `M${sourceX},${sourceY} Q${midX + curveOffset},${sourceY} ${midX},${(sourceY + targetY) / 2} Q${midX - curveOffset},${targetY} ${targetX},${targetY}`;
                })
                .style('fill', 'none')
                .style('stroke', d => getStatusColor(d.sourceStatus))
                .style('stroke-width', d => Math.max(1, Math.sqrt(d.value) * 2))
                .style('stroke-opacity', 0.6)
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.sourceStatus} → ${d.targetStatus}</strong><br/>
                                  Period: ${timePeriods[d.period].label}<br/>
                                  Transitions: ${d.value}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    d3.select(this).style('stroke-opacity', 1);
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    d3.select(this).style('stroke-opacity', 0.6);
                });
            
            // Draw nodes
            const nodeElements = container.selectAll('.sankey4-node')
                .data(nodes)
                .enter()
                .append('rect')
                .attr('class', 'sankey4-node')
                .attr('x', d => d.x - d.width / 2)
                .attr('y', d => d.y - d.height / 2)
                .attr('width', d => d.width)
                .attr('height', d => d.height)
                .style('fill', d => getStatusColor(d.status))
                .style('stroke', '#333')
                .style('stroke-width', 1)
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.status}</strong><br/>
                                  Period: ${timePeriods[d.period].label}<br/>
                                  Flow: ${d.flow} transitions`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    // Highlight related links
                    linkElements.style('stroke-opacity', link => 
                        (link.sourceStatus === d.status || link.targetStatus === d.status) && link.period === d.period ? 1 : 0.1
                    );
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    linkElements.style('stroke-opacity', 0.6);
                });
            
            // Add title
            // container.append('text')
            //     .attr('x', width / 2)
            //     .attr('y', -80)
            //     .attr('text-anchor', 'middle')
            //     .style('font-size', '16px')
            //     .style('font-weight', 'bold')
            //     .style('fill', '#333')
            //     .text('Timeline Status Flow Diagram v4');
        }
        """ 