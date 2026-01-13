"""
Chord diagram visualization for status transitions.
"""

from .base import BaseVisualization

class ChordVisualization(BaseVisualization):
    """Chord diagram visualization for status transitions."""
    
    def get_container_id(self):
        return "chord"
    
    def get_tab_name(self):
        return "Chord Diagram"
    
    def generate_javascript(self):
        """Generate JavaScript for Chord diagram."""
        return """
        function createChordDiagram(data, showRemoved = true) {
            d3.select('#chord').selectAll('*').remove();
            
            const margin = {top: 20, right: 20, bottom: 20, left: 20};
            const containerWidth = document.getElementById('chord').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 700 - margin.top - margin.bottom;
            const outerRadius = Math.min(width, height) * 0.4;
            const innerRadius = outerRadius - 30;
            
            const svg = d3.select('#chord')
                .append('svg')
                .attr('width', width + margin.left + margin.right)
                .attr('height', height + margin.top + margin.bottom);
            
            const g = svg.append('g')
                .attr('transform', `translate(${(width + margin.left + margin.right) / 2},${(height + margin.top + margin.bottom) / 2})`);
            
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
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .text('No data available for chord diagram');
                return;
            }
            
            // Use shared ordering function
            const orderedNodes = orderNodesByGroups(filteredNodeNames);
            
            // Create matrix for chord diagram
            const n = orderedNodes.length;
            const matrix = Array(n).fill().map(() => Array(n).fill(0));
            const nodeIndex = new Map();
            orderedNodes.forEach((name, i) => nodeIndex.set(name, i));
            
            // Fill matrix with transition data
            transitions.forEach((value, key) => {
                const [source, target] = key.split(' -> ');
                const sourceIndex = nodeIndex.get(source);
                const targetIndex = nodeIndex.get(target);
                
                if (sourceIndex !== undefined && targetIndex !== undefined) {
                    matrix[sourceIndex][targetIndex] = value;
                }
            });
            
            // Create chord layout
            const chord = d3.chord()
                .padAngle(0.05)
                .sortSubgroups(d3.descending);
            
            const chords = chord(matrix);
            
            // Create arc generator
            const arc = d3.arc()
                .innerRadius(innerRadius)
                .outerRadius(outerRadius);
            
            // Create ribbon generator
            const ribbon = d3.ribbon()
                .radius(innerRadius);
            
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
            
            // Draw the arcs (outer segments)
            const group = g.append('g')
                .selectAll('g')
                .data(chords.groups)
                .enter().append('g');
            
            group.append('path')
                .style('fill', d => getStatusColor(orderedNodes[d.index]))
                .style('stroke', '#000')
                .style('stroke-width', 1)
                .attr('d', arc)
                .on('mouseover', function(event, d) {
                    const statusName = orderedNodes[d.index];
                    const totalIn = d3.sum(matrix, row => row[d.index]);
                    const totalOut = d3.sum(matrix[d.index]);
                    
                    tooltip.transition().duration(200).style('opacity', .9);
                    tooltip.html(`<strong>${statusName}</strong><br/>Incoming: ${totalIn}<br/>Outgoing: ${totalOut}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    // Highlight related ribbons
                    ribbons.style('opacity', r => 
                        (r.source.index === d.index || r.target.index === d.index) ? 0.8 : 0.1
                    );
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    ribbons.style('opacity', 0.7);
                });
            
            // Add labels
            group.append('text')
                .each(d => { d.angle = (d.startAngle + d.endAngle) / 2; })
                .attr('dy', '.35em')
                .attr('transform', d => {
                    const rotate = d.angle * 180 / Math.PI - 90;
                    const flip = d.angle > Math.PI / 2 && d.angle < 3 * Math.PI / 2;
                    return `rotate(${rotate}) translate(${outerRadius + 10}) ${flip ? 'rotate(180)' : ''}`;
                })
                .style('text-anchor', d => d.angle > Math.PI / 2 && d.angle < 3 * Math.PI / 2 ? 'end' : 'start')
                .style('font-size', '9px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(d => {
                    const name = orderedNodes[d.index];
                    return name.length > 12 ? name.substring(0, 10) + '...' : name;
                });
            
            // Draw the ribbons (connections)
            const ribbons = g.append('g')
                .selectAll('path')
                .data(chords)
                .enter().append('path')
                .attr('d', ribbon)
                .style('fill', d => getStatusColor(orderedNodes[d.source.index]))
                .style('opacity', 0.7)
                .style('stroke', d => d3.rgb(getStatusColor(orderedNodes[d.source.index])).darker())
                .style('stroke-width', 0.5)
                .on('mouseover', function(event, d) {
                    const sourceName = orderedNodes[d.source.index];
                    const targetName = orderedNodes[d.target.index];
                    const value = d.source.value;
                    
                    tooltip.transition().duration(200).style('opacity', .9);
                    tooltip.html(`<strong>${sourceName} → ${targetName}</strong><br/>Transitions: ${value}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    d3.select(this).style('opacity', 1);
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    d3.select(this).style('opacity', 0.7);
                });
            
            // Add title
            g.append('text')
                .attr('text-anchor', 'middle')
                .attr('y', -outerRadius - 30)
                .style('font-size', '14px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text('Status Transition Chord Diagram');
        }
        """ 