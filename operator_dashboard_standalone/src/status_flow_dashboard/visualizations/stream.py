"""
Stream Graph - Stacked area chart showing status volumes over time
"""

from .base import BaseVisualization

class StreamVisualization(BaseVisualization):
    """Stream graph showing operator status volumes over time."""
    
    def get_container_id(self):
        return "stream"
    
    def get_tab_name(self):
        return "Stream Graph"
    
    def generate_javascript(self):
        """Generate JavaScript for stream graph visualization."""
        return """
        function createStream(data, showRemoved = true) {
            d3.select('#stream').selectAll('*').remove();
            
            const margin = {top: 40, right: 150, bottom: 60, left: 80};
            const containerWidth = document.getElementById('stream').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 600 - margin.top - margin.bottom;
            
            const svg = d3.select('#stream')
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
            
            // Process data to get status counts by date
            const dates = Object.keys(data.operators).sort();
            const statusCounts = new Map();
            const allStatuses = new Set();
            
            // Initialize data structure
            dates.forEach(date => {
                statusCounts.set(date, new Map());
            });
            
            // Count operators by status for each date
            dates.forEach(date => {
                const operators = data.operators[date] || [];
                const dateMap = statusCounts.get(date);
                
                operators.forEach(op => {
                    let status = op.OperatorStatus;
                    if (!status || status === 'NaN' || String(status).trim() === '') {
                        status = 'UNKNOWN';
                    } else {
                        status = String(status).trim();
                    }
                    
                    allStatuses.add(status);
                    dateMap.set(status, (dateMap.get(status) || 0) + 1);
                });
            });
            
            // Filter statuses if needed
            let validStatuses = Array.from(allStatuses);
            if (!showRemoved) {
                validStatuses = validStatuses.filter(status => status !== 'REMOVED');
            }
            
            // Order statuses using the happy path order
            const orderedStatuses = orderNodesByGroups(validStatuses);
            
            // Convert to array format for D3 stack
            const stackData = dates.map(date => {
                const row = { date: new Date(date) };
                orderedStatuses.forEach(status => {
                    row[status] = statusCounts.get(date).get(status) || 0;
                });
                return row;
            });
            
            console.log(`Stream: ${dates.length} dates, ${orderedStatuses.length} statuses`, stackData);
            
            // Create scales
            const xScale = d3.scaleTime()
                .domain(d3.extent(stackData, d => d.date))
                .range([0, width]);
            
            // Create stack generator
            const stack = d3.stack()
                .keys(orderedStatuses)
                .order(d3.stackOrderNone)
                .offset(d3.stackOffsetSilhouette);
            
            const stackedData = stack(stackData);
            
            // Calculate y scale domain
            const maxValue = d3.max(stackedData, layer => d3.max(layer, d => d[1]));
            const minValue = d3.min(stackedData, layer => d3.min(layer, d => d[0]));
            
            const yScale = d3.scaleLinear()
                .domain([minValue, maxValue])
                .range([height, 0]);
            
            // Create area generator
            const area = d3.area()
                .x(d => xScale(d.data.date))
                .y0(d => yScale(d[0]))
                .y1(d => yScale(d[1]))
                .curve(d3.curveBasis);
            
            // Create tooltip
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0);
            
            // Draw areas
            const layers = container.selectAll('.stream-layer')
                .data(stackedData)
                .enter()
                .append('g')
                .attr('class', 'stream-layer');
            
            layers.append('path')
                .attr('class', 'stream-area')
                .attr('d', area)
                .style('fill', d => getStatusColor(d.key))
                .style('fill-opacity', 0.8)
                .style('stroke', '#fff')
                .style('stroke-width', 0.5)
                .on('mouseover', function(event, d) {
                    // Highlight this layer
                    d3.select(this)
                        .style('fill-opacity', 1)
                        .style('stroke-width', 2);
                    
                    // Show status name in tooltip
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.key}</strong><br/>Click to see details`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                })
                .on('mouseout', function() {
                    d3.select(this)
                        .style('fill-opacity', 0.8)
                        .style('stroke-width', 0.5);
                    
                    tooltip.transition().duration(500).style('opacity', 0);
                })
                .on('click', function(event, d) {
                    // Show detailed data for this status
                    showStatusDetails(d.key, stackData);
                });
            
            // Add invisible overlay for date-based interactions
            const bisectDate = d3.bisector(d => d.date).left;
            
            const overlay = container.append('rect')
                .attr('class', 'overlay')
                .attr('width', width)
                .attr('height', height)
                .style('fill', 'none')
                .style('pointer-events', 'all')
                .on('mousemove', function(event) {
                    const [mouseX] = d3.pointer(event);
                    const date = xScale.invert(mouseX);
                    const index = bisectDate(stackData, date, 1);
                    const d0 = stackData[index - 1];
                    const d1 = stackData[index];
                    
                    if (!d0 || !d1) return;
                    
                    const d = date - d0.date > d1.date - date ? d1 : d0;
                    
                    // Show date-specific data
                    let tooltipContent = `<strong>${d.date.toLocaleDateString()}</strong><br/>`;
                    let total = 0;
                    
                    orderedStatuses.forEach(status => {
                        const count = d[status] || 0;
                        total += count;
                        if (count > 0) {
                            tooltipContent += `${status}: ${count}<br/>`;
                        }
                    });
                    
                    tooltipContent += `<strong>Total: ${total}</strong>`;
                    
                    tooltip.transition().duration(100).style('opacity', 0.9);
                    tooltip.html(tooltipContent)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    
                    // Update vertical guide line
                    guideLine.attr('x1', mouseX).attr('x2', mouseX).style('opacity', 1);
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                    guideLine.style('opacity', 0);
                });
            
            // Add guide line
            const guideLine = container.append('line')
                .attr('class', 'guide-line')
                .attr('y1', 0)
                .attr('y2', height)
                .style('stroke', '#666')
                .style('stroke-width', 1)
                .style('stroke-dasharray', '3,3')
                .style('opacity', 0);
            
            // Add axes
            const xAxis = d3.axisBottom(xScale)
                .tickFormat(d3.timeFormat('%Y-%m-%d'))
                .ticks(Math.min(dates.length, 10));
            
            container.append('g')
                .attr('class', 'x-axis')
                .attr('transform', `translate(0,${height})`)
                .call(xAxis)
                .selectAll('text')
                .style('text-anchor', 'end')
                .attr('dx', '-.8em')
                .attr('dy', '.15em')
                .attr('transform', 'rotate(-45)');
            
            const yAxis = d3.axisLeft(yScale)
                .tickFormat(d => Math.abs(d));
            
            container.append('g')
                .attr('class', 'y-axis')
                .call(yAxis);
            
            // Add axis labels
            container.append('text')
                .attr('class', 'axis-label')
                .attr('transform', 'rotate(-90)')
                .attr('y', 0 - margin.left + 20)
                .attr('x', 0 - (height / 2))
                .style('text-anchor', 'middle')
                .style('font-size', '12px')
                .style('fill', '#666')
                .text('Number of Operators');
            
            container.append('text')
                .attr('class', 'axis-label')
                .attr('transform', `translate(${width / 2}, ${height + margin.bottom - 10})`)
                .style('text-anchor', 'middle')
                .style('font-size', '12px')
                .style('fill', '#666')
                .text('Date');
            
            // Create legend
            createStreamLegend(orderedStatuses, width + 20, showRemoved);
            
            // Helper function to show status details
            function showStatusDetails(status, data) {
                const statusData = data.map(d => ({
                    date: d.date,
                    count: d[status] || 0
                })).filter(d => d.count > 0);
                
                if (statusData.length === 0) return;
                
                let details = `<div style="max-width: 300px;"><strong>${status} Details:</strong><br/><br/>`;
                details += '<div style="max-height: 200px; overflow-y: auto;">';
                
                statusData.forEach(d => {
                    details += `${d.date.toLocaleDateString()}: ${d.count} operators<br/>`;
                });
                
                details += '</div>';
                details += `<br/><strong>Total appearances:</strong> ${statusData.length} dates<br/>`;
                details += `<strong>Peak count:</strong> ${d3.max(statusData, d => d.count)}<br/>`;
                details += `<strong>Average count:</strong> ${Math.round(d3.mean(statusData, d => d.count))}</div>`;
                
                tooltip.transition().duration(200).style('opacity', 0.9);
                tooltip.html(details)
                    .style('left', '50px')
                    .style('top', '100px');
                
                // Keep tooltip visible longer for details
                setTimeout(() => {
                    tooltip.transition().duration(1000).style('opacity', 0);
                }, 5000);
            }
        }
        
        function createStreamLegend(statuses, x, showRemoved) {
            const legendContainer = d3.select('#stream svg g');
            
            // Remove existing legend
            legendContainer.selectAll('.stream-legend').remove();
            
            const legend = legendContainer.append('g')
                .attr('class', 'stream-legend')
                .attr('transform', `translate(${x}, 20)`);
            
            const legendItems = legend.selectAll('.legend-item')
                .data(statuses)
                .enter()
                .append('g')
                .attr('class', 'legend-item')
                .attr('transform', (d, i) => `translate(0, ${i * 20})`)
                .style('cursor', 'pointer')
                .on('click', function(event, d) {
                    // Toggle visibility of this status
                    const area = d3.select(`#stream .stream-area[data-status="${d}"]`);
                    const isVisible = area.style('opacity') !== '0';
                    area.style('opacity', isVisible ? 0 : 0.8);
                    d3.select(this).style('opacity', isVisible ? 0.5 : 1);
                });
            
            legendItems.append('rect')
                .attr('width', 12)
                .attr('height', 12)
                .style('fill', d => getStatusColor(d))
                .style('stroke', '#333')
                .style('stroke-width', 0.5);
            
            legendItems.append('text')
                .attr('x', 18)
                .attr('y', 6)
                .attr('dy', '0.35em')
                .style('font-size', '11px')
                .style('fill', '#333')
                .text(d => d.length > 20 ? d.substring(0, 17) + '...' : d);
        }
        """ 