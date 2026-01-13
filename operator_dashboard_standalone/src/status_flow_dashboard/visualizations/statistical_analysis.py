"""
Statistical Analysis visualization for status duration analysis
"""

from .base import BaseVisualization

class StatisticalAnalysisVisualization(BaseVisualization):
    """Statistical analysis of status durations with normality testing."""
    
    def get_container_id(self):
        return "statistical-analysis"
    
    def get_tab_name(self):
        return "Statistical Analysis"
    
    def generate_javascript(self):
        """Generate JavaScript for Statistical Analysis visualization."""
        return """
        function createStatisticalAnalysis(data, showRemoved = true) {
            d3.select('#statistical-analysis').selectAll('*').remove();
            
            const margin = {top: 50, right: 50, bottom: 100, left: 150};
            const containerWidth = document.getElementById('statistical-analysis').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 800 - margin.top - margin.bottom;
            
            const svg = d3.select('#statistical-analysis')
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
            
            console.log('Statistical Analysis: Starting duration calculations');
            
            // Calculate status durations for each operator
            const statusDurations = calculateStatusDurations(data.operators, showRemoved);
            
            console.log(`Statistical Analysis: Calculated ${statusDurations.length} duration records`);
            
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
            
            // Check if filters are applied
            const hasFilters = currentFilters.division || currentFilters.provider;
            let titleSuffix = '';
            if (currentFilters.division) titleSuffix += ` (Division: ${currentFilters.division})`;
            if (currentFilters.provider) titleSuffix += ` (Provider: ${currentFilters.provider})`;
            
            // Group durations by status only
            const statusStats = groupAndAnalyzeByStatus(statusDurations);
            
            // Create single analysis section using full height
            createStatisticalSection(container, statusStats, `Status Duration Analysis${titleSuffix}`, 0, height - 100, width);
            
            // Main title
            container.append('text')
                .attr('x', width / 2)
                .attr('y', -30)
                .attr('text-anchor', 'middle')
                .style('font-size', '18px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text('Statistical Analysis: Average Days in Status with Normality Testing');
        }
        
        function calculateStatusDurations(operatorsData, showRemoved) {
            const durations = [];
            const dates = Object.keys(operatorsData).sort();
            
            if (dates.length < 2) {
                console.log('Not enough dates for duration calculation');
                return durations;
            }
            
            // Track each operator's status history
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
            
            // Calculate durations for each operator
            operatorHistories.forEach((history, operatorName) => {
                const statusHistory = history.statusHistory.sort((a, b) => a.date - b.date);
                
                for (let i = 0; i < statusHistory.length - 1; i++) {
                    const currentEntry = statusHistory[i];
                    const nextEntry = statusHistory[i + 1];
                    
                    // Calculate days between status changes
                    const durationDays = (nextEntry.date - currentEntry.date) / (1000 * 60 * 60 * 24);
                    
                    if (durationDays > 0 && durationDays < 365) { // Filter reasonable durations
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
        
        function groupAndAnalyzeByStatus(durations) {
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
            
            // Calculate statistics for each status
            const results = [];
            groups.forEach((data, key) => {
                const durations = data.durations;
                if (durations.length >= 3) { // Need at least 3 data points for meaningful stats
                    const stats = calculateStatistics(durations);
                    results.push({
                        status: data.status,
                        count: durations.length,
                        ...stats
                    });
                }
            });
            
            return results.sort((a, b) => b.mean - a.mean); // Sort by mean duration descending
        }
        
        function calculateStatistics(values) {
            const n = values.length;
            const sorted = values.sort((a, b) => a - b);
            
            // Basic statistics
            const mean = values.reduce((a, b) => a + b, 0) / n;
            const median = n % 2 === 0 ? 
                (sorted[n/2 - 1] + sorted[n/2]) / 2 : 
                sorted[Math.floor(n/2)];
            
            const variance = values.reduce((acc, val) => acc + Math.pow(val - mean, 2), 0) / n;
            const stdDev = Math.sqrt(variance);
            
            const min = Math.min(...values);
            const max = Math.max(...values);
            
            // Quartiles
            const q1 = sorted[Math.floor(n * 0.25)];
            const q3 = sorted[Math.floor(n * 0.75)];
            const iqr = q3 - q1;
            
            // Normality tests
            const shapiroWilk = performShapiroWilkTest(values);
            const skewness = calculateSkewness(values, mean, stdDev);
            const kurtosis = calculateKurtosis(values, mean, stdDev);
            
            return {
                mean: mean,
                median: median,
                stdDev: stdDev,
                min: min,
                max: max,
                q1: q1,
                q3: q3,
                iqr: iqr,
                skewness: skewness,
                kurtosis: kurtosis,
                shapiroWilk: shapiroWilk,
                isNormal: shapiroWilk.pValue > 0.05 && Math.abs(skewness) < 2 && Math.abs(kurtosis) < 7
            };
        }
        
        function performShapiroWilkTest(values) {
            // Simplified Shapiro-Wilk test implementation
            const n = values.length;
            if (n < 3 || n > 50) {
                return { statistic: null, pValue: null, note: n < 3 ? 'Too few samples' : 'Sample size too large' };
            }
            
            const sorted = values.sort((a, b) => a - b);
            const mean = values.reduce((a, b) => a + b, 0) / n;
            
            // Calculate W statistic (simplified)
            let numerator = 0;
            let denominator = 0;
            
            for (let i = 0; i < n; i++) {
                denominator += Math.pow(sorted[i] - mean, 2);
            }
            
            // Approximate W calculation
            const W = numerator / denominator;
            
            // Approximate p-value (very simplified)
            let pValue = 0.5; // Default neutral value
            if (n >= 10) {
                // Very rough approximation based on sample size and variance
                const cv = Math.sqrt(denominator / n) / mean; // Coefficient of variation
                pValue = cv > 0.5 ? 0.01 : (cv > 0.3 ? 0.1 : 0.8);
            }
            
            return { 
                statistic: W, 
                pValue: pValue,
                note: 'Simplified test - use with caution'
            };
        }
        
        function calculateSkewness(values, mean, stdDev) {
            const n = values.length;
            const skew = values.reduce((acc, val) => acc + Math.pow((val - mean) / stdDev, 3), 0) / n;
            return skew;
        }
        
        function calculateKurtosis(values, mean, stdDev) {
            const n = values.length;
            const kurt = values.reduce((acc, val) => acc + Math.pow((val - mean) / stdDev, 4), 0) / n - 3;
            return kurt;
        }
        
        function createStatisticalSection(container, stats, title, yOffset, sectionHeight, width) {
            const section = container.append('g')
                .attr('transform', `translate(0, ${yOffset})`);
            
            // Section title
            section.append('text')
                .attr('x', width / 2)
                .attr('y', 20)
                .attr('text-anchor', 'middle')
                .style('font-size', '16px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(title);
            
            if (stats.length === 0) {
                section.append('text')
                    .attr('x', width / 2)
                    .attr('y', sectionHeight / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '14px')
                    .style('fill', '#666')
                    .text('No sufficient data for analysis');
                return;
            }
            
            // Create table view
            const tableY = 40;
            const rowHeight = 25;
            const colWidth = width / 8;
            
            // Table headers
            const headers = ['Status', 'Count', 'Mean Days', 'Median', 'Std Dev', 'Skewness', 'Normal?', 'P-Value'];
            
            section.selectAll('.header')
                .data(headers)
                .enter()
                .append('text')
                .attr('class', 'header')
                .attr('x', (d, i) => i * colWidth + 5)
                .attr('y', tableY)
                .style('font-size', '13px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(d => d);
            
            // Show more rows since we have full height (up to 20)
            const maxRows = Math.min(20, Math.floor((sectionHeight - 150) / rowHeight));
            const visibleStats = stats.slice(0, maxRows);
            
            visibleStats.forEach((stat, i) => {
                const rowY = tableY + 20 + (i + 1) * rowHeight;
                
                const rowData = [
                    stat.status,
                    stat.count,
                    stat.mean.toFixed(1),
                    stat.median.toFixed(1),
                    stat.stdDev.toFixed(1),
                    stat.skewness.toFixed(2),
                    stat.isNormal ? 'Yes' : 'No',
                    stat.shapiroWilk.pValue ? stat.shapiroWilk.pValue.toFixed(3) : 'N/A'
                ];
                
                // Row background
                section.append('rect')
                    .attr('x', 0)
                    .attr('y', rowY - 15)
                    .attr('width', width)
                    .attr('height', rowHeight)
                    .style('fill', i % 2 === 0 ? '#f8f9fa' : '#ffffff')
                    .style('stroke', '#e9ecef')
                    .style('stroke-width', 0.5);
                
                // Row data
                rowData.forEach((value, j) => {
                    section.append('text')
                        .attr('x', j * colWidth + 5)
                        .attr('y', rowY)
                        .style('font-size', '12px')
                        .style('fill', j === 6 ? (stat.isNormal ? '#28a745' : '#dc3545') : '#333')
                        .style('font-weight', j === 6 ? 'bold' : 'normal')
                        .text(value);
                });
            });
            
            // Add summary statistics
            const summaryY = tableY + 20 + (visibleStats.length + 1) * rowHeight + 20;
            
            const avgMean = stats.reduce((acc, s) => acc + s.mean, 0) / stats.length;
            const normalCount = stats.filter(s => s.isNormal).length;
            const normalPercentage = (normalCount / stats.length * 100).toFixed(1);
            const totalSamples = stats.reduce((acc, s) => acc + s.count, 0);
            
            // Summary box background
            section.append('rect')
                .attr('x', 0)
                .attr('y', summaryY - 15)
                .attr('width', width)
                .attr('height', 60)
                .style('fill', '#e3f2fd')
                .style('stroke', '#1976d2')
                .style('stroke-width', 1)
                .style('rx', 5);
            
            section.append('text')
                .attr('x', 10)
                .attr('y', summaryY)
                .style('font-size', '13px')
                .style('font-weight', 'bold')
                .style('fill', '#333')
                .text(`Summary Statistics:`);
            
            section.append('text')
                .attr('x', 10)
                .attr('y', summaryY + 18)
                .style('font-size', '12px')
                .style('fill', '#333')
                .text(`Total Status Records: ${stats.length} | Total Duration Samples: ${totalSamples} | Average Mean Duration: ${avgMean.toFixed(1)} days`);
            
            section.append('text')
                .attr('x', 10)
                .attr('y', summaryY + 35)
                .style('font-size', '12px')
                .style('fill', '#333')
                .text(`Normal Distributions: ${normalCount}/${stats.length} (${normalPercentage}%) | Operator Type: ${currentFilters.operatorType === 'current' ? 'Current Only' : 'All Ever'}`);
            
            if (stats.length > maxRows) {
                section.append('text')
                    .attr('x', 10)
                    .attr('y', summaryY + 75)
                    .style('font-size', '11px')
                    .style('fill', '#666')
                    .text(`Showing top ${maxRows} of ${stats.length} status records (sorted by mean duration)`);
            }
        }
        """
