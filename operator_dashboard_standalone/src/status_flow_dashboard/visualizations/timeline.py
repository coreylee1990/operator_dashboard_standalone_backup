"""
Timeline/Gantt Chart - Individual operator journeys through statuses
"""

from .base import BaseVisualization

class TimelineVisualization(BaseVisualization):
    """Timeline showing individual operator journeys through statuses."""
    
    def get_container_id(self):
        return "timeline"
    
    def get_tab_name(self):
        return "Timeline (Individual Journeys)"
    
    def generate_javascript(self):
        """Generate JavaScript for timeline/gantt chart visualization."""
        return """
        function createTimeline(data, showRemoved = true) {
            d3.select('#timeline').selectAll('*').remove();
            
            const margin = {top: 100, right: 200, bottom: 60, left: 150};
            const containerWidth = document.getElementById('timeline').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const baseHeight = 800;
            
            const svg = d3.select('#timeline')
                .append('svg')
                .attr('width', width + margin.left + margin.right);
            
            if (!data.operators) {
                svg.attr('height', baseHeight);
                const container = svg.append('g')
                    .attr('transform', `translate(${margin.left},${margin.top})`);
                container.append('text')
                    .attr('x', width / 2)
                    .attr('y', baseHeight / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('fill', '#666')
                    .text('No operator data available');
                return;
            }
            
            // Process data to create operator journeys
            const dates = Object.keys(data.operators).sort();
            const operatorJourneys = new Map();
            
            // Track each operator's journey
            dates.forEach(date => {
                const operators = data.operators[date] || [];
                operators.forEach(op => {
                    const name = op.OperatorName;
                    let status = op.OperatorStatus;
                    
                    if (!status || status === 'NaN' || String(status).trim() === '') {
                        status = 'UNKNOWN';
                    } else {
                        status = String(status).trim();
                    }
                    
                    if (!operatorJourneys.has(name)) {
                        operatorJourneys.set(name, {
                            name: name,
                            division: op.Division || 'Unknown',
                            provider: op.Provider || 'Unknown',
                            segments: [],
                            totalDays: 0,
                            statusCount: 0
                        });
                    }
                    
                    const journey = operatorJourneys.get(name);
                    journey.segments.push({
                        date: new Date(date),
                        status: status,
                        dateStr: date
                    });
                });
            });
            
            // Convert segments into time spans
            const timelineData = [];
            operatorJourneys.forEach((journey, operatorName) => {
                if (journey.segments.length === 0) return;
                
                // Sort segments by date
                journey.segments.sort((a, b) => a.date - b.date);
                
                const timeSpans = [];
                let currentStatus = null;
                let statusStart = null;
                let uniqueStatuses = new Set();
                
                journey.segments.forEach((segment, index) => {
                    if (currentStatus !== segment.status) {
                        // End previous status if exists
                        if (currentStatus && statusStart) {
                            const endDate = index > 0 ? journey.segments[index - 1].date : segment.date;
                            timeSpans.push({
                                status: currentStatus,
                                startDate: statusStart,
                                endDate: endDate,
                                days: Math.max(1, (endDate - statusStart) / (1000 * 60 * 60 * 24))
                            });
                        }
                        
                        // Start new status
                        currentStatus = segment.status;
                        statusStart = segment.date;
                        uniqueStatuses.add(segment.status);
                    }
                });
                
                // Add final status span
                if (currentStatus && statusStart) {
                    const lastDate = journey.segments[journey.segments.length - 1].date;
                    timeSpans.push({
                        status: currentStatus,
                        startDate: statusStart,
                        endDate: lastDate,
                        days: Math.max(1, (lastDate - statusStart) / (1000 * 60 * 60 * 24))
                    });
                }
                
                // Calculate total journey time
                const firstDate = journey.segments[0].date;
                const lastDate = journey.segments[journey.segments.length - 1].date;
                const totalDays = Math.max(1, (lastDate - firstDate) / (1000 * 60 * 60 * 24));
                
                timelineData.push({
                    operatorName: operatorName,
                    division: journey.division,
                    provider: journey.provider,
                    timeSpans: timeSpans,
                    totalDays: totalDays,
                    statusCount: uniqueStatuses.size,
                    firstDate: firstDate,
                    lastDate: lastDate
                });
            });
            
            // Filter out removed operators if needed
            let filteredData = timelineData;
            if (!showRemoved) {
                filteredData = timelineData.filter(journey => {
                    const lastStatus = journey.timeSpans[journey.timeSpans.length - 1]?.status;
                    return lastStatus !== 'REMOVED';
                });
            }
            
            console.log(`Timeline: Processing ${filteredData.length} operator journeys`);
            
            // Add controls for sorting and filtering
            createTimelineControls(filteredData);
            
            // Initial render with default sorting
            renderTimeline(filteredData, 'totalDays', 'desc', 'all');
            
            function createTimelineControls(journeyData) {
                // Remove existing controls
                d3.select('#timeline-controls').remove();
                
                const controlsDiv = d3.select('#timeline').node().parentNode
                    .insertBefore(document.createElement('div'), d3.select('#timeline').node());
                
                d3.select(controlsDiv)
                    .attr('id', 'timeline-controls')
                    .style('margin-bottom', '15px')
                    .style('padding', '15px')
                    .style('background-color', '#f8f9fa')
                    .style('border-radius', '8px')
                    .style('border', '1px solid #ddd');
                
                const controlsHTML = `
                    <div style="display: flex; flex-wrap: wrap; gap: 15px; align-items: center;">
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Sort by:</label>
                            <select id="sort-criteria" style="padding: 5px;">
                                <option value="totalDays">Total Journey Time</option>
                                <option value="statusCount">Number of Statuses</option>
                                <option value="operatorName">Operator Name</option>
                                <option value="firstDate">Start Date</option>
                                <option value="lastDate">End Date</option>
                            </select>
                        </div>
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Order:</label>
                            <select id="sort-order" style="padding: 5px;">
                                <option value="desc">Descending</option>
                                <option value="asc">Ascending</option>
                            </select>
                        </div>
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Show only:</label>
                            <select id="journey-filter" style="padding: 5px;">
                                <option value="all">All Journeys</option>
                                <option value="long">Long Journeys (>30 days)</option>
                                <option value="short">Short Journeys (≤30 days)</option>
                                <option value="complex">Complex (≥5 statuses)</option>
                                <option value="simple">Simple (≤2 statuses)</option>
                            </select>
                        </div>
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Limit to:</label>
                            <select id="limit-results" style="padding: 5px;">
                                <option value="all">All operators</option>
                                <option value="50">50 operators</option>
                                <option value="100">100 operators</option>
                                <option value="200">200 operators</option>
                            </select>
                        </div>
                        <button id="update-timeline" style="padding: 8px 16px; background-color: #704089; color: white; border: none; border-radius: 4px; cursor: pointer;">
                            Update Timeline
                        </button>
                    </div>
                `;
                
                controlsDiv.innerHTML = controlsHTML;
                
                // Add event listener
                document.getElementById('update-timeline').addEventListener('click', function() {
                    const sortBy = document.getElementById('sort-criteria').value;
                    const sortOrder = document.getElementById('sort-order').value;
                    const filter = document.getElementById('journey-filter').value;
                    const limit = document.getElementById('limit-results').value;
                    
                    let filtered = [...journeyData];
                    
                    // Apply filter
                    if (filter === 'long') {
                        filtered = filtered.filter(d => d.totalDays > 30);
                    } else if (filter === 'short') {
                        filtered = filtered.filter(d => d.totalDays <= 30);
                    } else if (filter === 'complex') {
                        filtered = filtered.filter(d => d.statusCount >= 5);
                    } else if (filter === 'simple') {
                        filtered = filtered.filter(d => d.statusCount <= 2);
                    }
                    
                    renderTimeline(filtered, sortBy, sortOrder, limit);
                });
            }
            
            function renderTimeline(journeyData, sortBy, sortOrder, limit = 'all') {
                // Sort data
                const sorted = [...journeyData].sort((a, b) => {
                    let aVal = a[sortBy];
                    let bVal = b[sortBy];
                    
                    if (sortBy === 'operatorName') {
                        aVal = aVal.toLowerCase();
                        bVal = bVal.toLowerCase();
                    }
                    
                    if (sortOrder === 'asc') {
                        return aVal < bVal ? -1 : aVal > bVal ? 1 : 0;
                    } else {
                        return aVal > bVal ? -1 : aVal < bVal ? 1 : 0;
                    }
                });
                
                // Apply limit
                let limited = sorted;
                if (limit !== 'all') {
                    limited = sorted.slice(0, parseInt(limit));
                }
                
                // Clear previous timeline
                svg.selectAll('.timeline-content').remove();
                
                // Calculate dimensions
                const rowHeight = 25;
                const height = Math.max(400, limited.length * rowHeight + margin.top + margin.bottom);
                svg.attr('height', height);
                
                const container = svg.append('g')
                    .attr('class', 'timeline-content')
                    .attr('transform', `translate(${margin.left},${margin.top})`);
                
                if (limited.length === 0) {
                    container.append('text')
                        .attr('x', width / 2)
                        .attr('y', height / 2)
                        .attr('text-anchor', 'middle')
                        .style('font-size', '16px')
                        .style('fill', '#666')
                        .text('No journeys match the current filter');
                    return;
                }
                
                // Create time scale
                const allDates = [];
                limited.forEach(journey => {
                    allDates.push(journey.firstDate, journey.lastDate);
                });
                
                const timeExtent = d3.extent(allDates);
                const timeScale = d3.scaleTime()
                    .domain(timeExtent)
                    .range([0, width - 100]); // Leave space for stats
                
                // Create tooltip
                const tooltip = d3.select('body').append('div')
                    .attr('class', 'timeline-tooltip')
                    .style('opacity', 0)
                    .style('position', 'absolute')
                    .style('padding', '8px')
                    .style('background', 'rgba(0, 0, 0, 0.8)')
                    .style('color', 'white')
                    .style('border-radius', '4px')
                    .style('font-size', '12px')
                    .style('pointer-events', 'none')
                    .style('z-index', '1000');
                
                // Create operator rows
                const operatorRows = container.selectAll('.operator-row')
                    .data(limited)
                    .enter()
                    .append('g')
                    .attr('class', 'operator-row')
                    .attr('transform', (d, i) => `translate(0, ${i * rowHeight})`);
                
                // Add operator names
                operatorRows.append('text')
                    .attr('class', 'operator-name')
                    .attr('x', -10)
                    .attr('y', rowHeight / 2)
                    .attr('dy', '0.35em')
                    .attr('text-anchor', 'end')
                    .style('font-size', '10px')
                    .style('fill', '#333')
                    .text(d => d.operatorName.length > 15 ? d.operatorName.substring(0, 12) + '...' : d.operatorName);
                
                // Add status segments
                operatorRows.selectAll('.status-segment')
                    .data(d => d.timeSpans)
                    .enter()
                    .append('rect')
                    .attr('class', 'status-segment')
                    .attr('x', d => timeScale(d.startDate))
                    .attr('y', 2)
                    .attr('width', d => Math.max(1, timeScale(d.endDate) - timeScale(d.startDate)))
                    .attr('height', rowHeight - 4)
                    .style('fill', d => getStatusColor(d.status))
                    .style('stroke', '#fff')
                    .style('stroke-width', 0.5)
                    .on('mouseover', function(event, d) {
                        tooltip.transition().duration(200).style('opacity', 0.9);
                        tooltip.html(`
                            <strong>${d.status}</strong><br/>
                            Duration: ${Math.round(d.days)} days<br/>
                            Start: ${d.startDate.toLocaleDateString()}<br/>
                            End: ${d.endDate.toLocaleDateString()}
                        `)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                        
                        d3.select(this).style('stroke-width', 2);
                    })
                    .on('mouseout', function() {
                        tooltip.transition().duration(500).style('opacity', 0);
                        d3.select(this).style('stroke-width', 0.5);
                    });
                
                // Add summary stats
                operatorRows.append('text')
                    .attr('class', 'journey-stats')
                    .attr('x', width - 90)
                    .attr('y', rowHeight / 2)
                    .attr('dy', '0.35em')
                    .style('font-size', '9px')
                    .style('fill', '#666')
                    .text(d => `${Math.round(d.totalDays)}d, ${d.statusCount}s`);
                
                // Add time axis
                const timeAxis = d3.axisBottom(timeScale)
                    .tickFormat(d3.timeFormat('%Y-%m-%d'))
                    .ticks(6);
                
                container.append('g')
                    .attr('class', 'time-axis')
                    .attr('transform', `translate(0, ${limited.length * rowHeight + 10})`)
                    .call(timeAxis)
                    .selectAll('text')
                    .style('text-anchor', 'end')
                    .attr('dx', '-.8em')
                    .attr('dy', '.15em')
                    .attr('transform', 'rotate(-45)');
                
                // Add column headers
                container.append('text')
                    .attr('x', -10)
                    .attr('y', -10)
                    .attr('text-anchor', 'end')
                    .style('font-weight', 'bold')
                    .style('font-size', '11px')
                    .text('Operator');
                
                container.append('text')
                    .attr('x', width - 90)
                    .attr('y', -10)
                    .attr('text-anchor', 'middle')
                    .style('font-weight', 'bold')
                    .style('font-size', '11px')
                    .text('Days, Statuses');
                
                // Add title with stats
                container.append('text')
                    .attr('x', width / 2)
                    .attr('y', -40)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '14px')
                    .style('font-weight', 'bold')
                    .style('fill', '#333')
                    .text(`Showing ${limited.length} of ${journeyData.length} operator journeys`);
                
                // Add legend at top right
                createTimelineLegend(container, width);
            }
            
            function createTimelineLegend(container, width) {
                // Get unique statuses from current data
                const uniqueStatuses = new Set();
                operatorJourneys.forEach(journey => {
                    journey.segments.forEach(segment => {
                        uniqueStatuses.add(segment.status);
                    });
                });
                
                const orderedStatuses = orderNodesByGroups(Array.from(uniqueStatuses));
                
                const legend = container.append('g')
                    .attr('class', 'timeline-legend')
                    .attr('transform', `translate(${width - 180}, -70)`);
                
                legend.append('text')
                    .attr('x', 0)
                    .attr('y', -5)
                    .style('font-weight', 'bold')
                    .style('font-size', '11px')
                    .text('Status Legend');
                
                const legendItems = legend.selectAll('.legend-item')
                    .data(orderedStatuses.slice(0, 8)) // Show only first 8 to save space
                    .enter()
                    .append('g')
                    .attr('class', 'legend-item')
                    .attr('transform', (d, i) => `translate(0, ${i * 12})`);
                
                legendItems.append('rect')
                    .attr('width', 10)
                    .attr('height', 10)
                    .style('fill', d => getStatusColor(d));
                
                legendItems.append('text')
                    .attr('x', 15)
                    .attr('y', 5)
                    .attr('dy', '0.35em')
                    .style('font-size', '9px')
                    .text(d => d.length > 15 ? d.substring(0, 12) + '...' : d);
                
                if (orderedStatuses.length > 8) {
                    legend.append('text')
                        .attr('x', 0)
                        .attr('y', 8 * 12 + 5)
                        .style('font-size', '9px')
                        .style('fill', '#666')
                        .text(`+${orderedStatuses.length - 8} more...`);
                }
            }
        }
        """ 