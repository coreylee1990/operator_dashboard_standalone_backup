"""
Network graph visualization for status transitions.
"""

from .base import BaseVisualization

class NetworkVisualization(BaseVisualization):
    """Network graph visualization for status transitions."""
    
    def get_container_id(self):
        return "network"
    
    def get_tab_name(self):
        return "Network Graph"
    
    def generate_javascript(self):
        """Generate JavaScript for Network graph."""
        return """
        function createNetworkGraph(data, showRemoved = true) {
            d3.select('#network').selectAll('*').remove();
            
            const margin = {top: 20, right: 20, bottom: 20, left: 20};
            const containerWidth = document.getElementById('network').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 700 - margin.top - margin.bottom;
            
            const svg = d3.select('#network')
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
                .data(['arrow'])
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
                    .text('No data available for network graph');
                return;
            }
            
            // Use shared ordering function
            const orderedNodeNames = orderNodesByGroups(filteredNodeNames);
            
            // Count transitions for each status (for node sizing)
            const statusCounts = new Map();
            orderedNodeNames.forEach(status => {
                let count = 0;
                transitions.forEach((value, key) => {
                    const [source, target] = key.split(' -> ');
                    if (source === status || target === status) {
                        count += value;
                    }
                });
                statusCounts.set(status, count);
            });
            
            // Create nodes with initial positioning based on status group order
            const nodes = orderedNodeNames.map((name, index) => {
                const count = statusCounts.get(name) || 0;
                const groupX = 50 + (index * (width - 100) / (orderedNodeNames.length - 1 || 1));
                
                return {
                    id: name,
                    name: name,
                    count: count,
                    x: groupX + (Math.random() - 0.5) * 50,
                    y: height / 2 + (Math.random() - 0.5) * 100,
                    fx: null,
                    fy: null
                };
            });
            
            // Create links
            const links = [];
            transitions.forEach((value, key) => {
                const [source, target] = key.split(' -> ');
                
                if (!showRemoved && (source === 'REMOVED' || target === 'REMOVED')) {
                    return;
                }
                
                const sourceNode = nodes.find(n => n.name === source);
                const targetNode = nodes.find(n => n.name === target);
                
                if (sourceNode && targetNode) {
                    links.push({
                        source: sourceNode.id,
                        target: targetNode.id,
                        value: value,
                        sourceStatus: source,
                        targetStatus: target
                    });
                }
            });
            
            // Create force simulation with positioning hints
            const simulation = d3.forceSimulation(nodes)
                .force('link', d3.forceLink(links).id(d => d.id).distance(150).strength(0.05))
                .force('charge', d3.forceManyBody().strength(-800))
                .force('center', d3.forceCenter(width / 2, height / 2).strength(0.05))
                .force('x', d3.forceX().x(d => {
                    // Encourage nodes to stay near their group X positions
                    const index = orderedNodeNames.indexOf(d.name);
                    return 50 + (index * (width - 100) / (orderedNodeNames.length - 1 || 1));
                }).strength(0.3))
                .force('y', d3.forceY(height / 2).strength(0.05))
                .force('collision', d3.forceCollide().radius(d => Math.max(10, Math.sqrt(d.count) * 2 + 10)));
            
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
            
            // Draw links
            const link = g.append('g')
                .selectAll('.link')
                .data(links)
                .enter().append('line')
                .attr('class', 'link')
                .attr('stroke-width', d => Math.max(1, Math.sqrt(d.value) * 2))
                .attr('stroke', d => getStatusColor(d.sourceStatus))
                .attr('stroke-opacity', 0.6)
                .attr('marker-end', 'url(#arrow)')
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
                .selectAll('.node')
                .data(nodes)
                .enter().append('circle')
                .attr('class', 'node')
                .attr('r', d => Math.max(8, Math.sqrt(d.count) * 2 + 5))
                .attr('fill', d => getStatusColor(d.name))
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', .9);
                    tooltip.html(`<strong>${d.name}</strong><br/>Transitions: ${d.count}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    // Highlight connected links
                    link.style('stroke-opacity', l => 
                        (l.source.id === d.id || l.target.id === d.id) ? 1 : 0.1
                    );
                })
                .on('mouseout', function(d) {
                    tooltip.transition().duration(500).style('opacity', 0);
                    link.style('stroke-opacity', 0.6);
                })
                .call(d3.drag()
                    .on('start', function(event, d) {
                        if (!event.active) simulation.alphaTarget(0.3).restart();
                        d.fx = d.x;
                        d.fy = d.y;
                    })
                    .on('drag', function(event, d) {
                        d.fx = event.x;
                        d.fy = event.y;
                    })
                    .on('end', function(event, d) {
                        if (!event.active) simulation.alphaTarget(0);
                        d.fx = null;
                        d.fy = null;
                    })
                );
            
            // Add labels
            const labels = g.append('g')
                .selectAll('.node-label')
                .data(nodes)
                .enter().append('text')
                .attr('class', 'node-label')
                .style('font-size', '10px')
                .style('text-anchor', 'middle')
                .style('fill', '#333')
                .text(d => d.name.length > 15 ? d.name.substring(0, 12) + '...' : d.name);
            
            // Update positions on simulation tick
            simulation.on('tick', function() {
                link
                    .attr('x1', d => d.source.x)
                    .attr('y1', d => d.source.y)
                    .attr('x2', d => d.target.x)
                    .attr('y2', d => d.target.y);
                
                node
                    .attr('cx', d => d.x)
                    .attr('cy', d => d.y);
                
                labels
                    .attr('x', d => d.x)
                    .attr('y', d => d.y + 25);
            });
            
            // Add reset zoom button
            const resetButton = svg.append('g')
                .attr('transform', `translate(${width - 80}, 30)`)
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