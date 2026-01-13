"""
TreeMap visualization for hierarchical operator data
"""

from .base import BaseVisualization

class TreeMapVisualization(BaseVisualization):
    """TreeMap showing Division → Provider → Status hierarchy."""
    
    def get_container_id(self):
        return "treemap"
    
    def get_tab_name(self):
        return "TreeMap"
    
    def generate_javascript(self):
        """Generate JavaScript for TreeMap visualization."""
        return """
        function createTreeMap(data, showRemoved = true) {
            d3.select('#treemap').selectAll('*').remove();
            
            const margin = {top: 50, right: 20, bottom: 80, left: 20};
            const containerWidth = document.getElementById('treemap').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 700 - margin.top - margin.bottom;
            
            const svg = d3.select('#treemap')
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
            
            // Build hierarchical data: Division -> Provider -> Status
            const hierarchy = {name: "Root", children: []};
            const divisionMap = new Map();
            
            // Get the latest data for current state
            const dates = Object.keys(data.operators).sort();
            const latestDate = dates[dates.length - 1];
            const operators = data.operators[latestDate] || [];
            
            console.log(`TreeMap: Processing ${operators.length} operators from ${latestDate}`);
            
            operators.forEach(op => {
                const division = op.Division || 'Unknown Division';
                const provider = op.Provider || 'Unknown Provider';
                let status = op.OperatorStatus;
                
                if (!status || status === 'NaN' || String(status).trim() === '') {
                    status = 'UNKNOWN';
                } else {
                    status = String(status).trim();
                }
                
                if (!showRemoved && status === 'REMOVED') {
                    return;
                }
                
                // Create division if not exists
                if (!divisionMap.has(division)) {
                    const divisionNode = {
                        name: division,
                        children: [],
                        type: 'division'
                    };
                    divisionMap.set(division, divisionNode);
                    hierarchy.children.push(divisionNode);
                }
                
                const divisionNode = divisionMap.get(division);
                
                // Find or create provider
                let providerNode = divisionNode.children.find(p => p.name === provider);
                if (!providerNode) {
                    providerNode = {
                        name: provider,
                        children: [],
                        type: 'provider'
                    };
                    divisionNode.children.push(providerNode);
                }
                
                // Find or create status
                let statusNode = providerNode.children.find(s => s.name === status);
                if (!statusNode) {
                    statusNode = {
                        name: status,
                        value: 0,
                        type: 'status',
                        operators: []
                    };
                    providerNode.children.push(statusNode);
                }
                
                statusNode.value += 1;
                statusNode.operators.push(op.OperatorName);
            });
            
            console.log('TreeMap hierarchy:', hierarchy);
            
            // Create D3 hierarchy
            const root = d3.hierarchy(hierarchy)
                .sum(d => d.value || 0)
                .sort((a, b) => b.value - a.value);
            
            // Create treemap layout
            const treemap = d3.treemap()
                .size([width, height])
                .padding(2)
                .round(true);
            
            treemap(root);
            
            // Create tooltip
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0);
            
            // Color scale for divisions
            const divisions = hierarchy.children.map(d => d.name);
            const colorScale = d3.scaleOrdinal(d3.schemeCategory10)
                .domain(divisions);
            
            // Create leaf nodes (status level)
            const leaf = container.selectAll('.leaf')
                .data(root.leaves())
                .enter()
                .append('g')
                .attr('class', 'leaf')
                .attr('transform', d => `translate(${d.x0},${d.y0})`);
            
            // Add rectangles
            leaf.append('rect')
                .attr('width', d => d.x1 - d.x0)
                .attr('height', d => d.y1 - d.y0)
                .style('fill', d => {
                    const status = d.data.name;
                    const statusColor = getStatusColor(status);
                    return statusColor !== '#999999' ? statusColor : colorScale(d.parent.parent.data.name);
                })
                .style('stroke', '#fff')
                .style('stroke-width', 1)
                .style('opacity', 0.8)
                .on('mouseover', function(event, d) {
                    d3.select(this).style('opacity', 1);
                    
                    const division = d.parent.parent.data.name;
                    const provider = d.parent.data.name;
                    const status = d.data.name;
                    const count = d.value;
                    
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`
                        <strong>Division:</strong> ${division}<br/>
                        <strong>Provider:</strong> ${provider}<br/>
                        <strong>Status:</strong> ${status}<br/>
                        <strong>Count:</strong> ${count} operators<br/>
                        <small>Click to see operator list</small>
                    `)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                })
                .on('mouseout', function(event, d) {
                    d3.select(this).style('opacity', 0.8);
                    tooltip.transition().duration(500).style('opacity', 0);
                })
                .on('click', function(event, d) {
                    const operators = d.data.operators.join(', ');
                    alert(`Operators in ${d.data.name}:\\n\\n${operators}`);
                });
            
            // Add text labels for larger rectangles
            leaf.append('text')
                .attr('x', d => (d.x1 - d.x0) / 2)
                .attr('y', d => (d.y1 - d.y0) / 2)
                .attr('dy', '0.35em')
                .attr('text-anchor', 'middle')
                .style('font-size', d => {
                    const area = (d.x1 - d.x0) * (d.y1 - d.y0);
                    return Math.min(12, Math.max(8, Math.sqrt(area) / 8)) + 'px';
                })
                .style('fill', '#333')
                .style('font-weight', 'bold')
                .style('pointer-events', 'none')
                .text(d => {
                    const area = (d.x1 - d.x0) * (d.y1 - d.y0);
                    if (area < 1000) return ''; // Don't show text for very small rectangles
                    
                    const status = d.data.name;
                    const count = d.value;
                    return area > 3000 ? `${status} (${count})` : `${count}`;
                });
            
            // Add division labels
            const divisionGroups = container.selectAll('.division-group')
                .data(root.children)
                .enter()
                .append('g')
                .attr('class', 'division-group');
            
            divisionGroups.append('text')
                .attr('x', d => d.x0 + 5)
                .attr('y', d => d.y0 + 15)
                .style('font-size', '14px')
                .style('font-weight', 'bold')
                .style('fill', '#000')
                .style('pointer-events', 'none')
                .text(d => d.data.name);
            
            // Add provider labels for larger sections
            const providerGroups = container.selectAll('.provider-group')
                .data(root.children.flatMap(d => d.children))
                .enter()
                .append('g')
                .attr('class', 'provider-group');
            
            providerGroups.append('text')
                .attr('x', d => d.x0 + 5)
                .attr('y', d => d.y0 + 30)
                .style('font-size', '12px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .style('pointer-events', 'none')
                .text(d => {
                    const area = (d.x1 - d.x0) * (d.y1 - d.y0);
                    return area > 5000 ? d.data.name : '';
                });
            
            // Add title
            container.append('text')
                .attr('x', width / 2)
                .attr('y', -5)
                .attr('text-anchor', 'middle')
                .style('font-size', '16px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text('Operator Distribution: Division → Provider → Status');
            
            console.log(`TreeMap: Created visualization with ${root.leaves().length} leaf nodes`);
        }
        """ 