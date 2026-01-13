"""
Duration Plots visualization for status duration analysis with box plots and individual data points
"""

from .base import BaseVisualization

class DurationPlotsVisualization(BaseVisualization):
    """Duration plots showing box-and-whiskers charts with individual data points for status durations."""
    
    def get_container_id(self):
        return "duration-plots"
    
    def get_tab_name(self):
        return "Duration Plots (Box-and-Whiskers)"
    
    def generate_javascript(self):
        """Generate JavaScript for Duration Plots visualization."""
        return """
        function createDurationPlots(data, showRemoved = true) {
            d3.select('#duration-plots').selectAll('*').remove();
            
            const margin = {top: 80, right: 50, bottom: 150, left: 80};
            const containerWidth = document.getElementById('duration-plots').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 700 - margin.top - margin.bottom;
            
            const svg = d3.select('#duration-plots')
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
                    .text('No operator data available for analysis');
                return;
            }
            
            console.log('Duration Plots: Starting duration calculations');
            
            // Calculate status durations for each operator
            const statusDurations = calculateStatusDurations(data.operators, showRemoved);
            
            console.log(`Duration Plots: Calculated ${statusDurations.length} duration records`);
            
            if (statusDurations.length === 0) {
                container.append('text')
                    .attr('x', width / 2)
                    .attr('y', height / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('fill', '#666')
                    .text('No status duration data available');
                return;
            }
            
            // Group durations by status and calculate box plot statistics
            const statusStats = calculateBoxPlotStats(statusDurations);
            
            // Filter out statuses with insufficient data and order by status groups
            const validStats = statusStats.filter(s => s.durations.length >= 3);
            const orderedStats = orderByStatusGroups(validStats);
            
            console.log(`Duration Plots: ${orderedStats.length} statuses with sufficient data`);
            
            if (orderedStats.length === 0) {
                container.append('text')
                    .attr('x', width / 2)
                    .attr('y', height / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('fill', '#666')
                    .text('No statuses with sufficient duration data (minimum 3 samples)');
                return;
            }
            
            // Check if filters are applied
            let titleSuffix = '';
            if (currentFilters.division) titleSuffix += ` (Division: ${currentFilters.division})`;
            if (currentFilters.provider) titleSuffix += ` (Provider: ${currentFilters.provider})`;
            
            // Create scales
            const xScale = d3.scaleBand()
                .domain(orderedStats.map(d => d.status))
                .range([0, width])
                .padding(0.2);
            
            const maxDuration = d3.max(orderedStats, d => d3.max(d.durations));
            const yScale = d3.scaleLinear()
                .domain([0, maxDuration * 1.1])
                .range([height, 0]);
            
            // Create tooltip
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0);
            
            // Create box plots for each status
            orderedStats.forEach((statusData, i) => {
                const x = xScale(statusData.status) + xScale.bandwidth() / 2;
                const boxWidth = xScale.bandwidth() * 0.6;
                const statusColor = getStatusColor(statusData.status);
                
                const boxGroup = container.append('g')
                    .attr('class', 'box-plot')
                    .attr('transform', `translate(${x}, 0)`);
                
                // Draw individual data points first (behind box)
                const jitterWidth = boxWidth * 0.8;
                statusData.durations.forEach((duration, pointIndex) => {
                    const jitter = (Math.random() - 0.5) * jitterWidth;
                    
                    boxGroup.append('circle')
                        .attr('cx', jitter)
                        .attr('cy', yScale(duration))
                        .attr('r', 3)
                        .style('fill', statusColor)
                        .style('fill-opacity', 0.6)
                        .style('stroke', '#333')
                        .style('stroke-width', 0.5)
                        .on('mouseover', function(event) {
                            d3.select(this)
                                .attr('r', 5)
                                .style('fill-opacity', 1);
                            
                            tooltip.transition().duration(200).style('opacity', 0.9);
                            tooltip.html(`
                                <strong>${statusData.status}</strong><br/>
                                Duration: ${duration.toFixed(1)} days<br/>
                                Sample ${pointIndex + 1} of ${statusData.durations.length}
                            `)
                                .style('left', (event.pageX + 10) + 'px')
                                .style('top', (event.pageY - 28) + 'px');
                        })
                        .on('mouseout', function() {
                            d3.select(this)
                                .attr('r', 3)
                                .style('fill-opacity', 0.6);
                            tooltip.transition().duration(500).style('opacity', 0);
                        });
                });
                
                // Draw box plot elements
                // Whiskers
                boxGroup.append('line')
                    .attr('x1', 0)
                    .attr('x2', 0)
                    .attr('y1', yScale(statusData.min))
                    .attr('y2', yScale(statusData.max))
                    .style('stroke', '#333')
                    .style('stroke-width', 2);
                
                // Min line
                boxGroup.append('line')
                    .attr('x1', -boxWidth/4)
                    .attr('x2', boxWidth/4)
                    .attr('y1', yScale(statusData.min))
                    .attr('y2', yScale(statusData.min))
                    .style('stroke', '#333')
                    .style('stroke-width', 2);
                
                // Max line
                boxGroup.append('line')
                    .attr('x1', -boxWidth/4)
                    .attr('x2', boxWidth/4)
                    .attr('y1', yScale(statusData.max))
                    .attr('y2', yScale(statusData.max))
                    .style('stroke', '#333')
                    .style('stroke-width', 2);
                
                // Box (Q1 to Q3)
                boxGroup.append('rect')
                    .attr('x', -boxWidth/2)
                    .attr('y', yScale(statusData.q3))
                    .attr('width', boxWidth)
                    .attr('height', yScale(statusData.q1) - yScale(statusData.q3))
                    .style('fill', statusColor)
                    .style('fill-opacity', 0.3)
                    .style('stroke', '#333')
                    .style('stroke-width', 2);
                
                // Median line
                boxGroup.append('line')
                    .attr('x1', -boxWidth/2)
                    .attr('x2', boxWidth/2)
                    .attr('y1', yScale(statusData.median))
                    .attr('y2', yScale(statusData.median))
                    .style('stroke', '#333')
                    .style('stroke-width', 3);
                
                // Add statistics label
                boxGroup.append('text')
                    .attr('x', 0)
                    .attr('y', yScale(statusData.max) - 15)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '10px')
                    .style('font-weight', 'bold')
                    .style('fill', '#333')
                    .text(`n=${statusData.durations.length}`);
                
                // Box plot hover for detailed stats
                boxGroup.append('rect')
                    .attr('x', -boxWidth/2)
                    .attr('y', yScale(statusData.max))
                    .attr('width', boxWidth)
                    .attr('height', yScale(statusData.min) - yScale(statusData.max))
                    .style('fill', 'transparent')
                    .style('cursor', 'pointer')
                    .on('mouseover', function(event) {
                        tooltip.transition().duration(200).style('opacity', 0.9);
                        tooltip.html(`
                            <strong>${statusData.status}</strong><br/>
                            <strong>Box Plot Statistics:</strong><br/>
                            Sample Size: ${statusData.durations.length}<br/>
                            Min: ${statusData.min.toFixed(1)} days<br/>
                            Q1: ${statusData.q1.toFixed(1)} days<br/>
                            Median: ${statusData.median.toFixed(1)} days<br/>
                            Q3: ${statusData.q3.toFixed(1)} days<br/>
                            Max: ${statusData.max.toFixed(1)} days<br/>
                            Mean: ${statusData.mean.toFixed(1)} days<br/>
                            IQR: ${statusData.iqr.toFixed(1)} days
                        `)
                            .style('left', (event.pageX + 10) + 'px')
                            .style('top', (event.pageY - 28) + 'px');
                    })
                    .on('mouseout', function() {
                        tooltip.transition().duration(500).style('opacity', 0);
                    });
            });
            
            // Add axes and labels
            const xAxis = d3.axisBottom(xScale);
            container.append('g')
                .attr('class', 'x-axis')
                .attr('transform', `translate(0, ${height})`)
                .call(xAxis)
                .selectAll('text')
                .style('text-anchor', 'end')
                .style('font-size', '11px')
                .style('font-weight', 'bold')
                .attr('transform', 'rotate(-45)')
                .attr('dx', '-0.8em')
                .attr('dy', '0.15em')
                .style('fill', function(d) {
                    return getStatusColor(d);
                });
            
            const yAxis = d3.axisLeft(yScale)
                .ticks(10)
                .tickFormat(d => `${d} days`);
            container.append('g')
                .attr('class', 'y-axis')
                .call(yAxis);
            
            // Add axis labels
            container.append('text')
                .attr('x', width / 2)
                .attr('y', height + 140)
                .attr('text-anchor', 'middle')
                .style('font-size', '14px')
                .style('font-weight', 'bold')
                .text('Status (Ordered by Process Flow)');
            
            container.append('text')
                .attr('x', -height / 2)
                .attr('y', -50)
                .attr('text-anchor', 'middle')
                .attr('transform', `rotate(-90, -${height / 2}, -50)`)
                .style('font-size', '14px')
                .style('font-weight', 'bold')
                .text('Duration (Days)');
            
            // Add title
            container.append('text')
                .attr('x', width / 2)
                .attr('y', -50)
                .attr('text-anchor', 'middle')
                .style('font-size', '18px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(`Status Duration Distribution${titleSuffix}`);
            
            // Add legend
            const legend = container.append('g')
                .attr('class', 'legend')
                .attr('transform', `translate(${width - 200}, 20)`);
            
            legend.append('rect')
                .attr('width', 190)
                .attr('height', 110)
                .style('fill', 'rgba(255, 255, 255, 0.9)')
                .style('stroke', '#333')
                .style('stroke-width', 1)
                .style('rx', 5);
            
            legend.append('text')
                .attr('x', 10)
                .attr('y', 15)
                .style('font-size', '12px')
                .style('font-weight', 'bold')
                .text('Box Plot Legend:');
            
            const legendItems = [
                'Box = 25th to 75th percentile',
                'Line in box = Median',
                'Whiskers = Min to Max',
                'Dots = Individual durations',
                'Colors = Status colors'
            ];
            
            legendItems.forEach((item, i) => {
                legend.append('text')
                    .attr('x', 10)
                    .attr('y', 35 + i * 15)
                    .style('font-size', '10px')
                    .text(item);
            });
            
            console.log(`Duration Plots: Created ${orderedStats.length} box plots`);
        }
        
        function calculateStatusDurations(operatorsData, showRemoved) {
            const durations = [];
            const dates = Object.keys(operatorsData).sort();
            
            if (dates.length < 2) {
                console.log('Not enough dates for duration calculation');
                return durations;
            }
            
            const operatorHistories = new Map();
            
            dates.forEach(date => {
                const operators = operatorsData[date];
                
                operators.forEach(op => {
                    let status = op.OperatorStatus;
                    if (!status || status === 'NaN' || String(status).trim() === '') {
                        status = 'UNKNOWN';
                    } else {
                        status = String(status).trim();
                    }
                    
                    if (!showRemoved && status === 'REMOVED') {
                        return;
                    }
                    
                    const operatorName = op.OperatorName;
                    const division = op.Division || 'Unknown Division';
                    const provider = op.Provider || 'Unknown Provider';
                    
                    if (!operatorHistories.has(operatorName)) {
                        operatorHistories.set(operatorName, {
                            division: division,
                            provider: provider,
                            statusHistory: []
                        });
                    }
                    
                    const history = operatorHistories.get(operatorName);
                    history.statusHistory.push({
                        date: new Date(date),
                        status: status
                    });
                });
            });
            
            operatorHistories.forEach((history, operatorName) => {
                const statusHistory = history.statusHistory.sort((a, b) => a.date - b.date);
                
                for (let i = 0; i < statusHistory.length - 1; i++) {
                    const currentEntry = statusHistory[i];
                    const nextEntry = statusHistory[i + 1];
                    
                    const durationDays = (nextEntry.date - currentEntry.date) / (1000 * 60 * 60 * 24);
                    
                    if (durationDays > 0 && durationDays < 365) {
                        durations.push({
                            operator: operatorName,
                            division: history.division,
                            provider: history.provider,
                            status: currentEntry.status,
                            durationDays: durationDays
                        });
                    }
                }
            });
            
            return durations;
        }
        
        function calculateBoxPlotStats(durations) {
            const groups = new Map();
            
            durations.forEach(duration => {
                const statusKey = duration.status;
                
                if (!groups.has(statusKey)) {
                    groups.set(statusKey, {
                        status: statusKey,
                        durations: []
                    });
                }
                
                groups.get(statusKey).durations.push(duration.durationDays);
            });
            
            const results = [];
            groups.forEach((data, key) => {
                if (data.durations.length >= 3) {
                    const sorted = data.durations.sort((a, b) => a - b);
                    const n = sorted.length;
                    
                    const q1 = sorted[Math.floor(n * 0.25)];
                    const median = n % 2 === 0 ? 
                        (sorted[n/2 - 1] + sorted[n/2]) / 2 : 
                        sorted[Math.floor(n/2)];
                    const q3 = sorted[Math.floor(n * 0.75)];
                    const iqr = q3 - q1;
                    const mean = sorted.reduce((a, b) => a + b, 0) / n;
                    
                    results.push({
                        status: data.status,
                        durations: data.durations,
                        min: Math.min(...sorted),
                        max: Math.max(...sorted),
                        q1: q1,
                        median: median,
                        q3: q3,
                        iqr: iqr,
                        mean: mean
                    });
                }
            });
            
            return results;
        }
        
        function orderByStatusGroups(statusStats) {
            if (typeof orderNodesByGroups === 'function') {
                const orderedStatuses = orderNodesByGroups(statusStats.map(s => s.status));
                return orderedStatuses.map(status => 
                    statusStats.find(s => s.status === status)
                ).filter(s => s !== undefined);
            }
            
            return statusStats.sort((a, b) => b.mean - a.mean);
        }
        """