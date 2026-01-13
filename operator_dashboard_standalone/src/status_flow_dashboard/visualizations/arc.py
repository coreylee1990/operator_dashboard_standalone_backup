"""
Arc diagram visualization for status transitions.
"""

from .base import BaseVisualization

class ArcVisualization(BaseVisualization):
    """Arc diagram visualization for status transitions."""
    
    def get_container_id(self):
        return "arc"
    
    def get_tab_name(self):
        return "Arc Diagram"
    
    def generate_javascript(self):
        """Generate JavaScript for Arc diagram."""
        return """
        function createArcDiagram(data, showRemoved = true) {
            d3.select('#arc').selectAll('*').remove();
            
            const margin = {top: 60, right: 20, bottom: 60, left: 20};
            const containerWidth = document.getElementById('arc').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 600 - margin.top - margin.bottom;
            
            const svg = d3.select('#arc')
                .append('svg')
                .attr('width', width + margin.left + margin.right)
                .attr('height', height + margin.top + margin.bottom);
            
            const g = svg.append('g')
                .attr('transform', `translate(${margin.left},${margin.top})`);
            
            // Add zoom behavior
            const zoom = d3.zoom()
                .scaleExtent([0.1, 3])
                .on('zoom', function(event) {
                    g.attr('transform', event.transform);
                });
            
            svg.call(zoom);
            
            // Add arrow markers for direction
            svg.append('defs').selectAll('marker')
                .data(['arc-arrow'])
                .enter().append('marker')
                .attr('id', d => d)
                .attr('viewBox', '0 -3 6 6')
                .attr('refX', 12)
                .attr('refY', 0)
                .attr('markerWidth', 2)
                .attr('markerHeight', 2)
                .attr('orient', 'auto')
                .append('path')
                .attr('d', 'M0,-3L6,0L0,3')
                .attr('fill', '#999');
            
            // Process transitions data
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
            
            let filteredNodeNames = Array.from(nodeNames);
            if (!showRemoved) {
                filteredNodeNames = filteredNodeNames.filter(name => name !== 'REMOVED');
            }
            
            if (filteredNodeNames.length === 0) {
                g.append('text')
                    .attr('x', width / 2)
                    .attr('y', height / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .text('No data available for arc diagram');
                return;
            }
            
            // Use shared ordering function
            const orderedNodes = orderNodesByGroups(filteredNodeNames);
            
            // Calculate node positions along the bottom of the diagram
            const nodeSpacing = width / (orderedNodes.length + 1);
            const nodeY = height - 40;
            
            // Create node data with positions
            const nodes = orderedNodes.map((name, i) => {
                let count = 0;
                transitions.forEach((value, key) => {
                    const [source, target] = key.split(' -> ');
                    if (source === name || target === name) {
                        count += value;
                    }
                });
                
                return {
                    name: name,
                    x: (i + 1) * nodeSpacing,
                    y: nodeY,
                    index: i,
                    count: count
                };
            });
            
            // Create node lookup
            const nodeByName = new Map();
            nodes.forEach(node => nodeByName.set(node.name, node));
            
            // Create links
            const links = [];
            transitions.forEach((value, key) => {
                const [source, target] = key.split(' -> ');
                
                if (!showRemoved && (source === 'REMOVED' || target === 'REMOVED')) {
                    return;
                }
                
                const sourceNode = nodeByName.get(source);
                const targetNode = nodeByName.get(target);
                
                if (sourceNode && targetNode) {
                    links.push({
                        source: sourceNode,
                        target: targetNode,
                        value: value,
                        sourceStatus: source,
                        targetStatus: target
                    });
                }
            });
            
            // Create tooltip
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0)
                .style('position', 'absolute')
                .style('background', 'rgba(0,0,0,0.8)')
                .style('color', 'white')
                .style('padding', '8px')
                .style('border-radius', '4px')
                .style('font-size', '12px');
            
            // Draw arcs
            const arc = g.append('g')
                .selectAll('.arc')
                .data(links)
                .enter().append('path')
                .attr('class', 'arc')
                .attr('d', d => {
                    const dx = d.target.x - d.source.x;
                    const dy = d.target.y - d.source.y;
                    const dr = Math.sqrt(dx * dx + dy * dy);
                    
                    // Create arc path - arc goes above the line
                    const arcHeight = Math.max(30, Math.min(200, dr * 0.5));
                    const midX = (d.source.x + d.target.x) / 2;
                    const midY = (d.source.y + d.target.y) / 2 - arcHeight;
                    
                    return `M${d.source.x},${d.source.y} Q${midX},${midY} ${d.target.x},${d.target.y}`;
                })
                .attr('stroke', d => getStatusColor(d.sourceStatus))
                .attr('stroke-width', d => Math.max(1, Math.sqrt(d.value) * 1.5))
                .attr('stroke-opacity', 0.6)
                .attr('fill', 'none')
                .attr('marker-end', 'url(#arc-arrow)')
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', .9);
                    tooltip.html(`<strong>${d.sourceStatus} → ${d.targetStatus}</strong><br/>Transitions: ${d.value}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    d3.select(this).attr('stroke-opacity', 1);
                })
                .on('mouseout', function(event, d) {
                    tooltip.transition().duration(500).style('opacity', 0);
                    d3.select(this).attr('stroke-opacity', 0.6);
                });
            
            // Draw nodes
            const node = g.append('g')
                .selectAll('.arc-node')
                .data(nodes)
                .enter().append('circle')
                .attr('class', 'arc-node')
                .attr('cx', d => d.x)
                .attr('cy', d => d.y)
                .attr('r', d => Math.max(6, Math.sqrt(d.count) * 2 + 4))
                .attr('fill', d => getStatusColor(d.name))
                .attr('stroke', '#fff')
                .attr('stroke-width', 2)
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', .9);
                    tooltip.html(`<strong>${d.name}</strong><br/>Transitions: ${d.count}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    // Highlight connected arcs
                    arc.style('stroke-opacity', l => 
                        (l.source.name === d.name || l.target.name === d.name) ? 1 : 0.1
                    );
                })
                .on('mouseout', function(d) {
                    tooltip.transition().duration(500).style('opacity', 0);
                    arc.style('stroke-opacity', 0.6);
                });
            
            // Add node labels
            const labels = g.append('g')
                .selectAll('.arc-label')
                .data(nodes)
                .enter().append('text')
                .attr('class', 'arc-label')
                .attr('x', d => d.x)
                .attr('y', d => d.y + 35)
                .attr('text-anchor', 'middle')
                .style('font-size', '10px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(d => {
                    if (d.name.length > 15) {
                        return d.name.substring(0, 12) + '...';
                    }
                    return d.name;
                })
                .each(function(d) {
                    const spacing = nodeSpacing;
                    // Rotate labels if they would overlap
                    if (spacing < 100) {
                        d3.select(this)
                            .attr('transform', `rotate(-45, ${d.x}, ${d.y + 35})`)
                            .attr('text-anchor', 'end')
                            .attr('y', d.y + 25);
                    }
                });
            
            // Add reset zoom button
            const resetButton = svg.append('g')
                .attr('transform', `translate(${width - 60}, 30)`)
                .style('cursor', 'pointer')
                .on('click', function() {
                    svg.transition().duration(750).call(
                        zoom.transform,
                        d3.zoomIdentity
                    );
                });
            
            resetButton.append('rect')
                .attr('width', 60)
                .attr('height', 25)
                .attr('rx', 3)
                .attr('fill', '#704089')
                .attr('stroke', '#fff');
            
            resetButton.append('text')
                .attr('x', 30)
                .attr('y', 17)
                .attr('text-anchor', 'middle')
                .attr('fill', 'white')
                .attr('font-size', '12px')
                .text('Reset');
        }
        """ 