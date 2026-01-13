"""
Bump Chart - Track ranking of divisions/providers over time
"""

from .base import BaseVisualization

class BumpVisualization(BaseVisualization):
    """Bump chart showing division/provider rankings over time."""
    
    def get_container_id(self):
        return "bump"
    
    def get_tab_name(self):
        return "Bump Chart (Rankings)"
    
    def generate_javascript(self):
        """Generate JavaScript for bump chart visualization."""
        return """
        function createBump(data, showRemoved = true) {
            d3.select('#bump').selectAll('*').remove();
            
            const margin = {top: 80, right: 200, bottom: 80, left: 100};
            const containerWidth = document.getElementById('bump').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 600 - margin.top - margin.bottom;
            
            const svg = d3.select('#bump')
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
            
            // Add controls for switching between division and provider view
            createBumpControls();
            
            // Initial render showing divisions
            renderBumpChart('division');
            
            function createBumpControls() {
                // Remove existing controls
                d3.select('#bump-controls').remove();
                
                const controlsDiv = d3.select('#bump').node().parentNode
                    .insertBefore(document.createElement('div'), d3.select('#bump').node());
                
                d3.select(controlsDiv)
                    .attr('id', 'bump-controls')
                    .style('margin-bottom', '15px')
                    .style('padding', '15px')
                    .style('background-color', '#f8f9fa')
                    .style('border-radius', '8px')
                    .style('border', '1px solid #ddd');
                
                const controlsHTML = `
                    <div style="display: flex; flex-wrap: wrap; gap: 15px; align-items: center;">
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Track Rankings by:</label>
                            <select id="ranking-type" style="padding: 5px;">
                                <option value="division">Division</option>
                                <option value="provider">Provider</option>
                            </select>
                        </div>
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Metric:</label>
                            <select id="ranking-metric" style="padding: 5px;">
                                <option value="total">Total Operators</option>
                                <option value="active">Active Operators (IN-SERVICE)</option>
                                <option value="new">New Operators</option>
                                <option value="throughput">Throughput (Status Changes)</option>
                            </select>
                        </div>
                        <button id="update-bump" style="padding: 8px 16px; background-color: #704089; color: white; border: none; border-radius: 4px; cursor: pointer;">
                            Update Chart
                        </button>
                    </div>
                `;
                
                controlsDiv.innerHTML = controlsHTML;
                
                // Add event listener
                document.getElementById('update-bump').addEventListener('click', function() {
                    const rankingType = document.getElementById('ranking-type').value;
                    const rankingMetric = document.getElementById('ranking-metric').value;
                    renderBumpChart(rankingType, rankingMetric);
                });
            }
            
            function renderBumpChart(groupBy = 'division', metric = 'total') {
                // Clear previous chart
                container.selectAll('*').remove();
                
                // Process data to calculate rankings over time
                const dates = Object.keys(data.operators).sort();
                const rankingData = new Map();
                
                // Calculate metrics for each date
                dates.forEach(date => {
                    const operators = data.operators[date] || [];
                    const groupStats = new Map();
                    
                    operators.forEach(op => {
                        const groupKey = op[groupBy === 'division' ? 'Division' : 'Provider'] || 'Unknown';
                        
                        if (!groupStats.has(groupKey)) {
                            groupStats.set(groupKey, {
                                total: 0,
                                active: 0,
                                new: 0,
                                statusChanges: 0
                            });
                        }
                        
                        const stats = groupStats.get(groupKey);
                        stats.total += 1;
                        
                        const status = (op.OperatorStatus || '').toString().trim();
                        if (status === 'IN-SERVICE') {
                            stats.active += 1;
                        }
                        if (status === 'NEW') {
                            stats.new += 1;
                        }
                    });
                    
                    // Calculate rankings for this date
                    const sortedGroups = Array.from(groupStats.entries())
                        .map(([group, stats]) => ({
                            group: group,
                            value: stats[metric],
                            ...stats
                        }))
                        .sort((a, b) => b.value - a.value);
                    
                    // Assign rankings
                    sortedGroups.forEach((item, index) => {
                        if (!rankingData.has(item.group)) {
                            rankingData.set(item.group, []);
                        }
                        
                        rankingData.get(item.group).push({
                            date: new Date(date),
                            dateStr: date,
                            rank: index + 1,
                            value: item.value,
                            ...item
                        });
                    });
                });
                
                // Filter to groups that appear in at least half the dates
                const minAppearances = Math.ceil(dates.length / 2);
                const filteredRankingData = new Map();
                
                rankingData.forEach((rankings, group) => {
                    if (rankings.length >= minAppearances) {
                        filteredRankingData.set(group, rankings);
                    }
                });
                
                console.log(`Bump Chart: Tracking ${filteredRankingData.size} ${groupBy}s over ${dates.length} dates`);
                
                if (filteredRankingData.size === 0) {
                    container.append('text')
                        .attr('x', width / 2)
                        .attr('y', height / 2)
                        .attr('text-anchor', 'middle')
                        .style('font-size', '16px')
                        .style('fill', '#666')
                        .text('No sufficient data for ranking comparison');
                    return;
                }
                
                // Create scales
                const timeExtent = d3.extent(dates.map(d => new Date(d)));
                const timeScale = d3.scaleTime()
                    .domain(timeExtent)
                    .range([0, width]);
                
                const maxRank = Math.max(...Array.from(filteredRankingData.values())
                    .flat().map(d => d.rank));
                
                const rankScale = d3.scaleLinear()
                    .domain([1, maxRank])
                    .range([0, height]);
                
                // Create color scale
                const groups = Array.from(filteredRankingData.keys());
                const colorScale = d3.scaleOrdinal()
                    .domain(groups)
                    .range(d3.schemeSet3);
                
                // Create line generator
                const line = d3.line()
                    .x(d => timeScale(d.date))
                    .y(d => rankScale(d.rank))
                    .curve(d3.curveMonotoneX);
                
                // Create tooltip
                const tooltip = d3.select('body').append('div')
                    .attr('class', 'bump-tooltip')
                    .style('opacity', 0)
                    .style('position', 'absolute')
                    .style('padding', '8px')
                    .style('background', 'rgba(0, 0, 0, 0.8)')
                    .style('color', 'white')
                    .style('border-radius', '4px')
                    .style('font-size', '12px')
                    .style('pointer-events', 'none')
                    .style('z-index', '1000');
                
                // Draw ranking lines
                const groupPaths = container.selectAll('.ranking-line')
                    .data(Array.from(filteredRankingData.entries()))
                    .enter()
                    .append('g')
                    .attr('class', 'ranking-line');
                
                groupPaths.append('path')
                    .attr('d', d => line(d[1]))
                    .style('fill', 'none')
                    .style('stroke', d => colorScale(d[0]))
                    .style('stroke-width', 3)
                    .style('stroke-opacity', 0.8)
                    .on('mouseover', function(event, d) {
                        // Highlight this line
                        d3.selectAll('.ranking-line path').style('stroke-opacity', 0.2);
                        d3.selectAll('.ranking-circle').style('fill-opacity', 0.2);
                        d3.select(this).style('stroke-opacity', 1);
                        d3.selectAll(`.ranking-circle[data-group="${d[0]}"]`).style('fill-opacity', 1);
                        
                        // Show group name
                        tooltip.transition().duration(200).style('opacity', 0.9);
                        tooltip.html(`<strong>${d[0]}</strong><br/>Click line for details`)
                            .style('left', (event.pageX + 10) + 'px')
                            .style('top', (event.pageY - 28) + 'px');
                    })
                    .on('mouseout', function() {
                        d3.selectAll('.ranking-line path').style('stroke-opacity', 0.8);
                        d3.selectAll('.ranking-circle').style('fill-opacity', 0.8);
                        tooltip.transition().duration(500).style('opacity', 0);
                    })
                    .on('click', function(event, d) {
                        showRankingDetails(d[0], d[1], metric);
                    });
                
                // Add circles for data points
                filteredRankingData.forEach((rankings, group) => {
                    container.selectAll(`.circle-${group.replace(/[^a-zA-Z0-9]/g, '')}`)
                        .data(rankings)
                        .enter()
                        .append('circle')
                        .attr('class', 'ranking-circle')
                        .attr('data-group', group)
                        .attr('cx', d => timeScale(d.date))
                        .attr('cy', d => rankScale(d.rank))
                        .attr('r', 4)
                        .style('fill', colorScale(group))
                        .style('fill-opacity', 0.8)
                        .style('stroke', '#fff')
                        .style('stroke-width', 1)
                        .on('mouseover', function(event, d) {
                            tooltip.transition().duration(200).style('opacity', 0.9);
                            tooltip.html(`
                                <strong>${group}</strong><br/>
                                Date: ${d.dateStr}<br/>
                                Rank: #${d.rank}<br/>
                                ${getMetricLabel(metric)}: ${d.value}
                            `)
                            .style('left', (event.pageX + 10) + 'px')
                            .style('top', (event.pageY - 28) + 'px');
                        })
                        .on('mouseout', function() {
                            tooltip.transition().duration(500).style('opacity', 0);
                        });
                });
                
                // Add axes
                const timeAxis = d3.axisBottom(timeScale)
                    .tickFormat(d3.timeFormat('%Y-%m-%d'))
                    .ticks(Math.min(dates.length, 8));
                
                container.append('g')
                    .attr('class', 'x-axis')
                    .attr('transform', `translate(0,${height})`)
                    .call(timeAxis)
                    .selectAll('text')
                    .style('text-anchor', 'end')
                    .attr('dx', '-.8em')
                    .attr('dy', '.15em')
                    .attr('transform', 'rotate(-45)');
                
                const rankAxis = d3.axisLeft(rankScale)
                    .tickFormat(d => `#${d}`)
                    .ticks(Math.min(maxRank, 10));
                
                container.append('g')
                    .attr('class', 'y-axis')
                    .call(rankAxis);
                
                // Add axis labels
                container.append('text')
                    .attr('class', 'axis-label')
                    .attr('transform', 'rotate(-90)')
                    .attr('y', 0 - margin.left + 20)
                    .attr('x', 0 - (height / 2))
                    .style('text-anchor', 'middle')
                    .style('font-size', '12px')
                    .style('fill', '#666')
                    .text('Ranking (Lower is Better)');
                
                container.append('text')
                    .attr('class', 'axis-label')
                    .attr('transform', `translate(${width / 2}, ${height + margin.bottom - 10})`)
                    .style('text-anchor', 'middle')
                    .style('font-size', '12px')
                    .style('fill', '#666')
                    .text('Date');
                
                // Add title
                container.append('text')
                    .attr('x', width / 2)
                    .attr('y', -50)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('font-weight', 'bold')
                    .style('fill', '#333')
                    .text(`${groupBy === 'division' ? 'Division' : 'Provider'} Rankings by ${getMetricLabel(metric)}`);
                
                // Add legend
                createBumpLegend(groups, colorScale);
                
                function getMetricLabel(metric) {
                    const labels = {
                        'total': 'Total Operators',
                        'active': 'Active Operators',
                        'new': 'New Operators',
                        'throughput': 'Throughput'
                    };
                    return labels[metric] || metric;
                }
                
                function showRankingDetails(groupName, rankings, metric) {
                    const sortedRankings = [...rankings].sort((a, b) => a.date - b.date);
                    
                    let details = `<div style="max-width: 400px;"><strong>${groupName} Performance Details:</strong><br/><br/>`;
                    details += '<div style="max-height: 200px; overflow-y: auto;">';
                    
                    sortedRankings.forEach(d => {
                        const trend = getTrendIcon(d, sortedRankings);
                        details += `${d.dateStr}: Rank #${d.rank} (${d.value} ${getMetricLabel(metric).toLowerCase()}) ${trend}<br/>`;
                    });
                    
                    details += '</div>';
                    
                    // Calculate performance metrics
                    const firstRank = sortedRankings[0].rank;
                    const lastRank = sortedRankings[sortedRankings.length - 1].rank;
                    const improvement = firstRank - lastRank;
                    const bestRank = Math.min(...sortedRankings.map(d => d.rank));
                    const worstRank = Math.max(...sortedRankings.map(d => d.rank));
                    
                    details += `<br/><strong>Performance Summary:</strong><br/>`;
                    details += `Best Rank: #${bestRank}<br/>`;
                    details += `Worst Rank: #${worstRank}<br/>`;
                    details += `Overall Trend: ${improvement > 0 ? '📈 Improving' : improvement < 0 ? '📉 Declining' : '➡️ Stable'} (${improvement > 0 ? '+' : ''}${improvement})<br/>`;
                    details += `Total Appearances: ${sortedRankings.length} dates</div>`;
                    
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(details)
                        .style('left', '50px')
                        .style('top', '100px');
                    
                    // Keep tooltip visible longer
                    setTimeout(() => {
                        tooltip.transition().duration(1000).style('opacity', 0);
                    }, 8000);
                }
                
                function getTrendIcon(current, rankings) {
                    const currentIndex = rankings.findIndex(r => r.date.getTime() === current.date.getTime());
                    if (currentIndex === 0) return '';
                    
                    const previous = rankings[currentIndex - 1];
                    if (current.rank < previous.rank) return '📈';
                    if (current.rank > previous.rank) return '📉';
                    return '➡️';
                }
            }
            
            function createBumpLegend(groups, colorScale) {
                const legend = container.append('g')
                    .attr('class', 'bump-legend')
                    .attr('transform', `translate(${width + 20}, 20)`);
                
                legend.append('text')
                    .attr('x', 0)
                    .attr('y', -5)
                    .style('font-weight', 'bold')
                    .style('font-size', '12px')
                    .text('Legend (Click line for details)');
                
                const legendItems = legend.selectAll('.legend-item')
                    .data(groups)
                    .enter()
                    .append('g')
                    .attr('class', 'legend-item')
                    .attr('transform', (d, i) => `translate(0, ${i * 20})`);
                
                legendItems.append('line')
                    .attr('x1', 0)
                    .attr('x2', 15)
                    .attr('y1', 5)
                    .attr('y2', 5)
                    .style('stroke', d => colorScale(d))
                    .style('stroke-width', 3);
                
                legendItems.append('text')
                    .attr('x', 20)
                    .attr('y', 5)
                    .attr('dy', '0.35em')
                    .style('font-size', '11px')
                    .style('fill', '#333')
                    .text(d => d.length > 15 ? d.substring(0, 12) + '...' : d);
            }
        }
        """ 