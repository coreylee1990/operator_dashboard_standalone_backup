"""
Histogram visualization for operator distribution analysis
"""

from .base import BaseVisualization

class HistogramVisualization(BaseVisualization):
    """Histogram showing operator distributions with statistical analysis."""
    
    def get_container_id(self):
        return "histogram"
    
    def get_tab_name(self):
        return "Histogram"
    
    def generate_javascript(self):
        """Generate JavaScript for Histogram visualization."""
        return """
        function createHistogram(data, showRemoved = true) {
            d3.select('#histogram').selectAll('*').remove();
            
            const margin = {top: 80, right: 50, bottom: 150, left: 80};
            const containerWidth = document.getElementById('histogram').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 600 - margin.top - margin.bottom;
            
            const svg = d3.select('#histogram')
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
            
            // Get the latest data for current state
            const dates = Object.keys(data.operators).sort();
            const latestDate = dates[dates.length - 1];
            const operators = data.operators[latestDate] || [];
            
            console.log(`Histogram: Processing ${operators.length} operators from ${latestDate}`);
            
            // Create multiple histograms side by side
            const chartWidth = (width - 60) / 3; // 3 charts with padding
            const chartHeight = height - 100;
            
            // 1. Distribution by Division
            const divisionCounts = {};
            // 2. Distribution by Provider  
            const providerCounts = {};
            // 3. Distribution by Status
            const statusCounts = {};
            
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
                
                divisionCounts[division] = (divisionCounts[division] || 0) + 1;
                providerCounts[provider] = (providerCounts[provider] || 0) + 1;
                statusCounts[status] = (statusCounts[status] || 0) + 1;
            });
            
            // Function to create a histogram
            function createSingleHistogram(counts, title, x, colorScheme, useStatusColors = false) {
                const histContainer = container.append('g')
                    .attr('transform', `translate(${x}, 0)`);
                
                const values = Object.values(counts);
                const labels = Object.keys(counts).sort((a, b) => counts[b] - counts[a]);
                const data = labels.map(label => ({label, value: counts[label]}));
                
                // Calculate statistics
                const mean = values.reduce((a, b) => a + b, 0) / values.length;
                const variance = values.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / values.length;
                const stdDev = Math.sqrt(variance);
                const min = Math.min(...values);
                const max = Math.max(...values);
                
                console.log(`${title} stats: mean=${mean.toFixed(1)}, std=${stdDev.toFixed(1)}, min=${min}, max=${max}`);
                
                // Scales
                const xScale = d3.scaleBand()
                    .domain(labels)
                    .range([0, chartWidth])
                    .padding(0.1);
                
                const yScale = d3.scaleLinear()
                    .domain([0, Math.max(...values)])
                    .range([chartHeight, 0]);
                
                const colorScale = d3.scaleSequential(colorScheme)
                    .domain([0, values.length - 1]);
                
                // Create tooltip
                const tooltip = d3.select('body').append('div')
                    .attr('class', 'tooltip')
                    .style('opacity', 0);
                
                // Bars
                histContainer.selectAll('.bar')
                    .data(data)
                    .enter()
                    .append('rect')
                    .attr('class', 'bar')
                    .attr('x', d => xScale(d.label))
                    .attr('y', d => yScale(d.value))
                    .attr('width', xScale.bandwidth())
                    .attr('height', d => chartHeight - yScale(d.value))
                    .style('fill', (d, i) => {
                        if (useStatusColors) {
                            return getStatusColor(d.label);
                        }
                        return colorScale(i);
                    })
                    .style('stroke', '#333')
                    .style('stroke-width', 1)
                    .on('mouseover', function(event, d) {
                        d3.select(this).style('opacity', 0.8);
                        
                        const percentage = ((d.value / values.reduce((a, b) => a + b, 0)) * 100).toFixed(1);
                        
                        tooltip.transition().duration(200).style('opacity', 0.9);
                        tooltip.html(`
                            <strong>${d.label}</strong><br/>
                            Count: ${d.value}<br/>
                            Percentage: ${percentage}%<br/>
                            Z-score: ${((d.value - mean) / stdDev).toFixed(2)}
                        `)
                            .style('left', (event.pageX + 10) + 'px')
                            .style('top', (event.pageY - 28) + 'px');
                    })
                    .on('mouseout', function() {
                        d3.select(this).style('opacity', 1);
                        tooltip.transition().duration(500).style('opacity', 0);
                    });
                
                // Value labels on bars
                histContainer.selectAll('.bar-label')
                    .data(data)
                    .enter()
                    .append('text')
                    .attr('class', 'bar-label')
                    .attr('x', d => xScale(d.label) + xScale.bandwidth() / 2)
                    .attr('y', d => yScale(d.value) - 5)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '10px')
                    .style('font-weight', 'bold')
                    .style('fill', '#333')
                    .text(d => d.value);
                
                // X-axis
                histContainer.append('g')
                    .attr('class', 'x-axis')
                    .attr('transform', `translate(0, ${chartHeight})`)
                    .selectAll('text')
                    .data(labels)
                    .enter()
                    .append('text')
                    .attr('x', d => xScale(d) + xScale.bandwidth() / 2)
                    .attr('y', 15)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '9px')
                    .text(d => d.length > 10 ? d.substring(0, 8) + '...' : d)
                    .attr('transform', d => `rotate(-45, ${xScale(d) + xScale.bandwidth() / 2}, 15)`);
                
                // Y-axis
                const yAxis = d3.axisLeft(yScale)
                    .ticks(5)
                    .tickFormat(d3.format('d'));
                
                histContainer.append('g')
                    .attr('class', 'y-axis')
                    .call(yAxis);
                
                // Title
                histContainer.append('text')
                    .attr('x', chartWidth / 2)
                    .attr('y', -20)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '14px')
                    .style('font-weight', 'bold')
                    .style('fill', '#333')
                    .text(title);
                
                // Statistics box
                const statsBox = histContainer.append('g')
                    .attr('class', 'stats-box')
                    .attr('transform', `translate(5, 5)`);
                
                statsBox.append('rect')
                    .attr('width', 120)
                    .attr('height', 80)
                    .style('fill', 'rgba(255, 255, 255, 0.9)')
                    .style('stroke', '#333')
                    .style('stroke-width', 1)
                    .style('rx', 3);
                
                const statsText = [
                    `Count: ${values.length}`,
                    `Mean: ${mean.toFixed(1)}`,
                    `Std Dev: ${stdDev.toFixed(1)}`,
                    `Min: ${min}`,
                    `Max: ${max}`
                ];
                
                statsBox.selectAll('.stat-text')
                    .data(statsText)
                    .enter()
                    .append('text')
                    .attr('class', 'stat-text')
                    .attr('x', 5)
                    .attr('y', (d, i) => 15 + i * 12)
                    .style('font-size', '9px')
                    .style('fill', '#333')
                    .text(d => d);
                
                // Add mean line
                histContainer.append('line')
                    .attr('x1', 0)
                    .attr('x2', chartWidth)
                    .attr('y1', yScale(mean))
                    .attr('y2', yScale(mean))
                    .style('stroke', '#e74c3c')
                    .style('stroke-width', 2)
                    .style('stroke-dasharray', '5,5');
                
                histContainer.append('text')
                    .attr('x', chartWidth - 5)
                    .attr('y', yScale(mean) - 5)
                    .attr('text-anchor', 'end')
                    .style('font-size', '10px')
                    .style('fill', '#e74c3c')
                    .style('font-weight', 'bold')
                    .text(`Mean: ${mean.toFixed(1)}`);
            }
            
            // Create three histograms
            createSingleHistogram(divisionCounts, 'By Division', 0, d3.interpolateOranges, false);
            createSingleHistogram(providerCounts, 'By Provider', chartWidth + 20, d3.interpolateGreens, false);
            createSingleHistogram(statusCounts, 'By Status', (chartWidth + 20) * 2, d3.interpolatePurples, true);
            
            // Main title
            container.append('text')
                .attr('x', width / 2)
                .attr('y', -30)
                .attr('text-anchor', 'middle')
                .style('font-size', '18px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text('Operator Distribution Histograms with Statistical Analysis');
            
            // Y-axis label
            container.append('text')
                .attr('x', -height / 2)
                .attr('y', -50)
                .attr('text-anchor', 'middle')
                .attr('transform', `rotate(-90, -${height / 2}, -50)`)
                .style('font-size', '14px')
                .style('font-weight', 'bold')
                .text('Number of Operators');
            
            console.log(`Histogram: Created 3 distribution charts`);
        }
        """ 