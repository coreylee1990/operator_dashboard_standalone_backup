"""
Distribution Plots visualization for status duration range analysis with histograms
"""

from .base import BaseVisualization

class DistributionPlotsVisualization(BaseVisualization):
    """Distribution plots showing histograms of duration ranges for each status."""
    
    def get_container_id(self):
        return "distribution-plots"
    
    def get_tab_name(self):
        return "Distribution Plots (Histogram)"
    
    def generate_javascript(self):
        """Generate JavaScript for Distribution Plots visualization."""
        return """
        let distributionData = null;
        let currentSelectedStatus = null;
        
        function createDistributionPlots(data, showRemoved = true) {
            d3.select('#distribution-plots').selectAll('*').remove();
            
            const margin = {top: 120, right: 50, bottom: 150, left: 80};
            const containerWidth = document.getElementById('distribution-plots').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 700 - margin.top - margin.bottom;
            
            const container = d3.select('#distribution-plots');
            
            if (!data.operators) {
                container.append('div')
                    .style('text-align', 'center')
                    .style('margin-top', '200px')
                    .style('font-size', '16px')
                    .style('color', '#666')
                    .text('No operator data available for analysis');
                return;
            }
            
            console.log('Distribution Plots: Starting duration calculations');
            
            // Calculate status durations for each operator
            const statusDurations = calculateDistributionDurations(data.operators, showRemoved);
            
            console.log(`Distribution Plots: Calculated ${statusDurations.length} duration records`);
            
            if (statusDurations.length === 0) {
                container.append('div')
                    .style('text-align', 'center')
                    .style('margin-top', '200px')
                    .style('font-size', '16px')
                    .style('color', '#666')
                    .text('No status duration data available');
                return;
            }
            
            // Define day range bins
            const dayRanges = [
                {min: 0, max: 5, label: '0-5'},
                {min: 5, max: 10, label: '5-10'},
                {min: 10, max: 15, label: '10-15'},
                {min: 15, max: 30, label: '15-30'},
                {min: 30, max: 60, label: '30-60'},
                {min: 60, max: 90, label: '60-90'},
                {min: 90, max: 180, label: '90-180'},
                {min: 180, max: 365, label: '180+'}
            ];
            
            // Group durations by status and create histogram data
            const histogramData = createDistributionHistogramData(statusDurations, dayRanges);
            
            // Filter out statuses with insufficient data and order by status groups
            const validStatuses = Object.keys(histogramData).filter(status => {
                const totalCount = dayRanges.reduce((sum, range) => sum + (histogramData[status][range.label] || 0), 0);
                return totalCount >= 3;
            });
            
            const orderedStatuses = orderDistributionByStatusGroups(validStatuses);
            
            console.log(`Distribution Plots: ${orderedStatuses.length} statuses with sufficient data`);
            
            if (orderedStatuses.length === 0) {
                container.append('div')
                    .style('text-align', 'center')
                    .style('margin-top', '200px')
                    .style('font-size', '16px')
                    .style('color', '#666')
                    .text('No statuses with sufficient duration data (minimum 3 samples)');
                return;
            }
            
            // Store data globally for dropdown updates
            distributionData = {
                histogramData: histogramData,
                orderedStatuses: orderedStatuses,
                dayRanges: dayRanges,
                statusDurations: statusDurations
            };
            
            // Check if filters are applied
            let titleSuffix = '';
            if (currentFilters.division) titleSuffix += ` (Division: ${currentFilters.division})`;
            if (currentFilters.provider) titleSuffix += ` (Provider: ${currentFilters.provider})`;
            
            // Create status selector dropdown
            const controlsDiv = container.append('div')
                .style('text-align', 'center')
                .style('margin-bottom', '20px')
                .style('padding', '15px')
                .style('background-color', '#f8f9fa')
                .style('border-radius', '8px');
            
            controlsDiv.append('label')
                .style('font-weight', 'bold')
                .style('margin-right', '10px')
                .style('font-size', '14px')
                .text('Select Status to Analyze:');
            
            const dropdown = controlsDiv.append('select')
                .attr('id', 'status-selector')
                .style('padding', '8px')
                .style('font-size', '14px')
                .style('border-radius', '4px')
                .style('border', '1px solid #ccc')
                .style('background-color', 'white')
                .on('change', function() {
                    const selectedStatus = this.value;
                    updateDistributionChart(selectedStatus, width, height, margin, titleSuffix);
                });
            
            // Add dropdown options
            dropdown.selectAll('option')
                .data(orderedStatuses)
                .enter()
                .append('option')
                .attr('value', d => d)
                .text(d => d);
            
            // Set initial status
            currentSelectedStatus = orderedStatuses[0];
            
            // Create SVG container for the chart
            container.append('svg')
                .attr('id', 'distribution-svg')
                .attr('width', width + margin.left + margin.right)
                .attr('height', height + margin.top + margin.bottom);
            
            // Initial chart
            updateDistributionChart(currentSelectedStatus, width, height, margin, titleSuffix);
        }
        
        function updateDistributionChart(selectedStatus, width, height, margin, titleSuffix) {
            const svg = d3.select('#distribution-svg');
            svg.selectAll('*').remove();
            
            const container = svg.append('g')
                .attr('transform', `translate(${margin.left},${margin.top})`);
            
            const statusData = distributionData.histogramData[selectedStatus];
            const dayRanges = distributionData.dayRanges;
            const statusColor = getStatusColor(selectedStatus);
            
            // Prepare data for this status
            const chartData = dayRanges.map(range => ({
                range: range.label,
                count: statusData[range.label] || 0,
                rangeObj: range
            })).filter(d => d.count > 0);
            
            if (chartData.length === 0) {
                container.append('text')
                    .attr('x', width / 2)
                    .attr('y', height / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('fill', '#666')
                    .text(`No duration data available for ${selectedStatus}`);
                return;
            }
            
            // Create scales
            const xScale = d3.scaleBand()
                .domain(dayRanges.map(d => d.label))
                .range([0, width])
                .padding(0.2);
            
            const maxCount = d3.max(chartData, d => d.count);
            const yScale = d3.scaleLinear()
                .domain([0, maxCount * 1.1])
                .range([height, 0]);
            
            // Create tooltip
            const tooltip = d3.select('body').selectAll('.distribution-tooltip')
                .data([1]);
            
            const tooltipEnter = tooltip.enter()
                .append('div')
                .attr('class', 'distribution-tooltip tooltip');
            
            const tooltipMerged = tooltipEnter.merge(tooltip)
                .style('opacity', 0);
            
            // Create bars
            chartData.forEach(d => {
                const barGroup = container.append('g');
                
                barGroup.append('rect')
                    .attr('x', xScale(d.range))
                    .attr('y', yScale(d.count))
                    .attr('width', xScale.bandwidth())
                    .attr('height', height - yScale(d.count))
                    .style('fill', statusColor)
                    .style('fill-opacity', 0.8)
                    .style('stroke', statusColor)
                    .style('stroke-width', 2)
                    .on('mouseover', function(event) {
                        d3.select(this)
                            .style('fill-opacity', 1)
                            .style('stroke-width', 3);
                        
                        const totalForStatus = distributionData.statusDurations.filter(dur => dur.status === selectedStatus).length;
                        const percentage = ((d.count / totalForStatus) * 100).toFixed(1);
                        
                        tooltipMerged.transition().duration(200).style('opacity', 0.9);
                        tooltipMerged.html(`
                            <strong>${selectedStatus}</strong><br/>
                            Duration Range: ${d.range} days<br/>
                            Count: ${d.count} operators<br/>
                            Percentage: ${percentage}% of all ${selectedStatus} durations
                        `)
                            .style('left', (event.pageX + 10) + 'px')
                            .style('top', (event.pageY - 28) + 'px');
                    })
                    .on('mouseout', function() {
                        d3.select(this)
                            .style('fill-opacity', 0.8)
                            .style('stroke-width', 2);
                        tooltipMerged.transition().duration(500).style('opacity', 0);
                    });
                
                // Add count label on top of bar
                barGroup.append('text')
                    .attr('x', xScale(d.range) + xScale.bandwidth() / 2)
                    .attr('y', yScale(d.count) - 5)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '12px')
                    .style('font-weight', 'bold')
                    .style('fill', '#333')
                    .text(d.count);
            });
            
            // Add axes
            const xAxis = d3.axisBottom(xScale);
            container.append('g')
                .attr('class', 'x-axis')
                .attr('transform', `translate(0, ${height})`)
                .call(xAxis)
                .selectAll('text')
                .style('font-size', '12px')
                .style('font-weight', 'bold');
            
            const yAxis = d3.axisLeft(yScale)
                .ticks(8)
                .tickFormat(d => d.toString());
            container.append('g')
                .attr('class', 'y-axis')
                .call(yAxis);
            
            // Add axis labels
            container.append('text')
                .attr('x', width / 2)
                .attr('y', height + 50)
                .attr('text-anchor', 'middle')
                .style('font-size', '14px')
                .style('font-weight', 'bold')
                .text('Duration Ranges (Days)');
            
            container.append('text')
                .attr('x', -height / 2)
                .attr('y', -50)
                .attr('text-anchor', 'middle')
                .attr('transform', `rotate(-90, -${height / 2}, -50)`)
                .style('font-size', '14px')
                .style('font-weight', 'bold')
                .text('Number of Operators');
            
            // Add title
            container.append('text')
                .attr('x', width / 2)
                .attr('y', -60)
                .attr('text-anchor', 'middle')
                .style('font-size', '18px')
                .style('font-weight', 'bold')
                .style('fill', statusColor)
                .text(`${selectedStatus} - Duration Distribution${titleSuffix}`);
            
            // Add summary statistics
            const totalForStatus = distributionData.statusDurations.filter(dur => dur.status === selectedStatus).length;
            const durations = distributionData.statusDurations.filter(dur => dur.status === selectedStatus).map(d => d.durationDays);
            const avgDuration = (durations.reduce((a, b) => a + b, 0) / durations.length).toFixed(1);
            const minDuration = Math.min(...durations).toFixed(1);
            const maxDuration = Math.max(...durations).toFixed(1);
            
            container.append('text')
                .attr('x', 10)
                .attr('y', -30)
                .style('font-size', '12px')
                .style('fill', '#666')
                .text(`Total Samples: ${totalForStatus} | Avg Duration: ${avgDuration} days | Range: ${minDuration}-${maxDuration} days`);
            
            console.log(`Distribution Plots: Updated chart for ${selectedStatus}`);
        }
        
        function createDistributionHistogramData(statusDurations, dayRanges) {
            const histogramData = {};
            
            statusDurations.forEach(duration => {
                const status = duration.status;
                const days = duration.durationDays;
                
                if (!histogramData[status]) {
                    histogramData[status] = {};
                    dayRanges.forEach(range => {
                        histogramData[status][range.label] = 0;
                    });
                }
                
                // Find which range this duration falls into
                for (let range of dayRanges) {
                    if (range.min === 180) { // Special case for 180+ days
                        if (days >= range.min) {
                            histogramData[status][range.label]++;
                            break;
                        }
                    } else {
                        if (days >= range.min && days < range.max) {
                            histogramData[status][range.label]++;
                            break;
                        }
                    }
                }
            });
            
            return histogramData;
        }
        
        function calculateDistributionDurations(operatorsData, showRemoved) {
            const durations = [];
            const dates = Object.keys(operatorsData).sort();
            
            if (dates.length < 2) {
                console.log('Not enough dates for duration calculation');
                return durations;
            }
            
            const operatorHistories = new Map();
            
            // Build complete status history for each operator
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
            
            // Calculate continuous status periods for each operator
            operatorHistories.forEach((history, operatorName) => {
                const statusHistory = history.statusHistory.sort((a, b) => a.date - b.date);
                
                if (statusHistory.length === 0) return;
                
                let currentStatusPeriod = {
                    status: statusHistory[0].status,
                    startDate: statusHistory[0].date,
                    endDate: statusHistory[0].date
                };
                
                for (let i = 1; i < statusHistory.length; i++) {
                    const currentEntry = statusHistory[i];
                    
                    // If status changed, close the previous period and start a new one
                    if (currentEntry.status !== currentStatusPeriod.status) {
                        // Calculate duration for the completed period
                        const durationDays = (currentStatusPeriod.endDate - currentStatusPeriod.startDate) / (1000 * 60 * 60 * 24) + 1;
                        
                        if (durationDays > 0 && durationDays < 365) {
                            durations.push({
                                operator: operatorName,
                                division: history.division,
                                provider: history.provider,
                                status: currentStatusPeriod.status,
                                durationDays: durationDays
                            });
                        }
                        
                        // Start new period
                        currentStatusPeriod = {
                            status: currentEntry.status,
                            startDate: currentEntry.date,
                            endDate: currentEntry.date
                        };
                    } else {
                        // Same status, extend the current period
                        currentStatusPeriod.endDate = currentEntry.date;
                    }
                }
                
                // Don't forget the last period (still ongoing or ended)
                const finalDurationDays = (currentStatusPeriod.endDate - currentStatusPeriod.startDate) / (1000 * 60 * 60 * 24) + 1;
                
                if (finalDurationDays > 0 && finalDurationDays < 365) {
                    durations.push({
                        operator: operatorName,
                        division: history.division,
                        provider: history.provider,
                        status: currentStatusPeriod.status,
                        durationDays: finalDurationDays
                    });
                }
            });
            
            console.log(`Distribution Plots: Calculated ${durations.length} continuous status periods`);
            return durations;
        }
        
        function orderDistributionByStatusGroups(statuses) {
            if (typeof orderNodesByGroups === 'function') {
                return orderNodesByGroups(statuses);
            }
            
            return statuses.sort();
        }
        """ 