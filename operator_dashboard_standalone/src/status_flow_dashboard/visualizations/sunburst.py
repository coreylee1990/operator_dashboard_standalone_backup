"""
Sunburst/Radial Tree - Hierarchical view of operator status progressions
"""

from .base import BaseVisualization

class SunburstVisualization(BaseVisualization):
    """Sunburst chart showing hierarchical operator status progressions."""
    
    def get_container_id(self):
        return "sunburst"
    
    def get_tab_name(self):
        return "Sunburst (Hierarchical Paths)"
    
    def generate_javascript(self):
        """Generate JavaScript for sunburst/radial tree visualization."""
        return """
        function createSunburst(data, showRemoved = true) {
            d3.select('#sunburst').selectAll('*').remove();
            
            const containerWidth = document.getElementById('sunburst').clientWidth || window.innerWidth - 100;
            const width = containerWidth;
            const height = 700;
            const radius = Math.min(width, height) / 2 - 40;
            
            const svg = d3.select('#sunburst')
                .append('svg')
                .attr('width', width)
                .attr('height', height);
            
            const g = svg.append('g')
                .attr('transform', `translate(${width / 2},${height / 2})`);
            
            // Declare currentRoot at function scope level
            let currentRoot = null;
            
            if (!data.operators) {
                g.append('text')
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('fill', '#666')
                    .text('No operator data available');
                return;
            }
            
            // Add controls
            createSunburstControls();
            
            // Initial render
            renderSunburst(3); // Default to 3 levels deep
            
            function createSunburstControls() {
                // Remove existing controls
                d3.select('#sunburst-controls').remove();
                
                const controlsDiv = d3.select('#sunburst').node().parentNode
                    .insertBefore(document.createElement('div'), d3.select('#sunburst').node());
                
                d3.select(controlsDiv)
                    .attr('id', 'sunburst-controls')
                    .style('margin-bottom', '15px')
                    .style('padding', '15px')
                    .style('background-color', '#f8f9fa')
                    .style('border-radius', '8px')
                    .style('border', '1px solid #ddd');
                
                const controlsHTML = `
                    <div style="display: flex; flex-wrap: wrap; gap: 15px; align-items: center;">
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Journey Depth:</label>
                            <select id="journey-depth" style="padding: 5px;">
                                <option value="2">2 Levels (Entry → Next)</option>
                                <option value="3" selected>3 Levels (Entry → Progress → End)</option>
                                <option value="4">4 Levels (Full Journey)</option>
                                <option value="5">5 Levels (Extended Path)</option>
                            </select>
                        </div>
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Color by:</label>
                            <select id="color-mode" style="padding: 5px;">
                                <option value="status">Status Type</option>
                                <option value="success">Success Rate</option>
                                <option value="volume">Volume</option>
                            </select>
                        </div>
                        <button id="update-sunburst" style="padding: 8px 16px; background-color: #704089; color: white; border: none; border-radius: 4px; cursor: pointer;">
                            Update Chart
                        </button>
                        <button id="reset-zoom" style="padding: 8px 16px; background-color: #28a745; color: white; border: none; border-radius: 4px; cursor: pointer;">
                            Reset Zoom
                        </button>
                    </div>
                `;
                
                controlsDiv.innerHTML = controlsHTML;
                
                // Add event listeners
                document.getElementById('update-sunburst').addEventListener('click', function() {
                    const depth = parseInt(document.getElementById('journey-depth').value);
                    renderSunburst(depth);
                });
                
                document.getElementById('reset-zoom').addEventListener('click', function() {
                    resetZoom();
                });
            }
            
            function renderSunburst(maxDepth = 3) {
                // Clear previous chart
                g.selectAll('*').remove();
                
                // Build hierarchy from operator journeys
                const hierarchyData = buildHierarchy(maxDepth);
                
                if (!hierarchyData || !hierarchyData.children || hierarchyData.children.length === 0) {
                    g.append('text')
                        .attr('text-anchor', 'middle')
                        .style('font-size', '16px')
                        .style('fill', '#666')
                        .text('No journey data available for visualization');
                    return;
                }
                
                console.log(`Sunburst: Built hierarchy with ${countNodes(hierarchyData)} total nodes`);
                
                // Create hierarchy and calculate angles
                const root = d3.hierarchy(hierarchyData)
                    .sum(d => d.value || 0)
                    .sort((a, b) => b.value - a.value);
                
                // Set currentRoot here
                currentRoot = root;
                
                // Create partition layout
                const partition = d3.partition()
                    .size([2 * Math.PI, radius]);
                
                partition(root);
                
                // Create color scale
                const colorMode = document.getElementById('color-mode')?.value || 'status';
                const colorScale = createColorScale(root, colorMode);
                
                // Create tooltip
                const tooltip = d3.select('body').append('div')
                    .attr('class', 'sunburst-tooltip')
                    .style('opacity', 0)
                    .style('position', 'absolute')
                    .style('padding', '8px')
                    .style('background', 'rgba(0, 0, 0, 0.8)')
                    .style('color', 'white')
                    .style('border-radius', '4px')
                    .style('font-size', '12px')
                    .style('pointer-events', 'none')
                    .style('z-index', '1000');
                
                // Create arcs
                const arc = d3.arc()
                    .startAngle(d => d.x0)
                    .endAngle(d => d.x1)
                    .innerRadius(d => d.y0)
                    .outerRadius(d => d.y1);
                
                // Draw segments
                const segments = g.selectAll('.segment')
                    .data(root.descendants().filter(d => d.depth > 0))
                    .enter()
                    .append('g')
                    .attr('class', 'segment');
                
                segments.append('path')
                    .attr('d', arc)
                    .style('fill', d => getSegmentColor(d, colorScale, colorMode))
                    .style('stroke', '#fff')
                    .style('stroke-width', 1)
                    .style('cursor', 'pointer')
                    .on('mouseover', function(event, d) {
                        // Highlight segment
                        d3.select(this).style('stroke-width', 3);
                        
                        // Show tooltip
                        const pathText = getPathText(d);
                        const stats = getSegmentStats(d);
                        
                        tooltip.transition().duration(200).style('opacity', 0.9);
                        tooltip.html(`
                            <strong>${d.data.name}</strong><br/>
                            Path: ${pathText}<br/>
                            Operators: ${d.value}<br/>
                            ${stats}<br/>
                            <em>Click to zoom in</em>
                        `)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                    })
                    .on('mouseout', function() {
                        d3.select(this).style('stroke-width', 1);
                        tooltip.transition().duration(500).style('opacity', 0);
                    })
                    .on('click', function(event, d) {
                        zoomToSegment(d);
                    });
                
                // Add labels for larger segments
                segments.append('text')
                    .attr('transform', d => {
                        const angle = (d.x0 + d.x1) / 2;
                        const radius = (d.y0 + d.y1) / 2;
                        return `rotate(${(angle * 180 / Math.PI) - 90}) translate(${radius},0) rotate(${angle > Math.PI ? 180 : 0})`;
                    })
                    .attr('dy', '0.35em')
                    .attr('text-anchor', d => (d.x0 + d.x1) / 2 > Math.PI ? 'end' : 'start')
                    .style('font-size', d => Math.min(12, (d.y1 - d.y0) / 4) + 'px')
                    .style('fill', '#333')
                    .style('pointer-events', 'none')
                    .text(d => {
                        const angle = d.x1 - d.x0;
                        const radius = d.y1 - d.y0;
                        if (angle > 0.1 && radius > 15) {
                            return d.data.name.length > 12 ? d.data.name.substring(0, 10) + '...' : d.data.name;
                        }
                        return '';
                    });
                
                // Add center label
                g.append('text')
                    .attr('text-anchor', 'middle')
                    .attr('dy', '-0.5em')
                    .style('font-size', '16px')
                    .style('font-weight', 'bold')
                    .style('fill', '#333')
                    .text('Operator Journeys');
                
                g.append('text')
                    .attr('text-anchor', 'middle')
                    .attr('dy', '1em')
                    .style('font-size', '12px')
                    .style('fill', '#666')
                    .text(`${root.value} total operators`);
                
                function getPathText(node) {
                    const path = [];
                    let current = node;
                    while (current.parent) {
                        path.unshift(current.data.name);
                        current = current.parent;
                    }
                    return path.join(' → ');
                }
                
                function getSegmentStats(node) {
                    if (node.data.successRate !== undefined) {
                        return `Success Rate: ${(node.data.successRate * 100).toFixed(1)}%`;
                    }
                    if (node.children) {
                        return `${node.children.length} sub-paths`;
                    }
                    return `Level ${node.depth}`;
                }
                
                function getSegmentColor(node, colorScale, mode) {
                    if (mode === 'status') {
                        return getStatusColor(node.data.name);
                    } else if (mode === 'success') {
                        const rate = node.data.successRate || 0;
                        return d3.interpolateRdYlGn(rate);
                    } else { // volume
                        return colorScale(node.value);
                    }
                }
            }
            
            function buildHierarchy(maxDepth) {
                const dates = Object.keys(data.operators).sort();
                const operatorJourneys = new Map();
                
                // Build individual journeys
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
                            operatorJourneys.set(name, []);
                        }
                        
                        operatorJourneys.get(name).push({
                            date: new Date(date),
                            status: status
                        });
                    });
                });
                
                // Convert to paths
                const paths = [];
                operatorJourneys.forEach((journey, operatorName) => {
                    if (journey.length === 0) return;
                    
                    // Sort by date and get unique status sequence
                    journey.sort((a, b) => a.date - b.date);
                    const statusPath = [];
                    let lastStatus = null;
                    
                    journey.forEach(segment => {
                        if (segment.status !== lastStatus) {
                            statusPath.push(segment.status);
                            lastStatus = segment.status;
                        }
                    });
                    
                    // Truncate to max depth
                    if (statusPath.length > maxDepth) {
                        statusPath.length = maxDepth;
                    }
                    
                    if (statusPath.length > 0) {
                        paths.push({
                            path: statusPath,
                            operator: operatorName,
                            isSuccess: statusPath[statusPath.length - 1] === 'IN-SERVICE'
                        });
                    }
                });
                
                // Build hierarchy
                const hierarchy = { name: 'Root', children: [] };
                
                paths.forEach(({ path, isSuccess }) => {
                    let currentNode = hierarchy;
                    let currentPath = '';
                    
                    for (let i = 0; i < path.length; i++) {
                        const status = path[i];
                        currentPath += (currentPath ? ' → ' : '') + status;
                        
                        // Find or create child
                        let child = currentNode.children?.find(c => c.name === status);
                        if (!child) {
                            child = {
                                name: status,
                                children: [],
                                value: 0,
                                successCount: 0,
                                totalCount: 0,
                                path: currentPath
                            };
                            if (!currentNode.children) currentNode.children = [];
                            currentNode.children.push(child);
                        }
                        
                        // Update counts
                        if (i === path.length - 1) { // Last status in path
                            child.value += 1;
                            child.totalCount += 1;
                            if (isSuccess) child.successCount += 1;
                        }
                        
                        currentNode = child;
                    }
                });
                
                // Calculate success rates
                function calculateSuccessRates(node) {
                    if (node.children) {
                        node.children.forEach(calculateSuccessRates);
                        // Aggregate from children
                        node.totalCount = node.children.reduce((sum, child) => sum + child.totalCount, 0);
                        node.successCount = node.children.reduce((sum, child) => sum + child.successCount, 0);
                    }
                    
                    if (node.totalCount > 0) {
                        node.successRate = node.successCount / node.totalCount;
                        if (node.value === 0) node.value = node.totalCount;
                    }
                }
                
                calculateSuccessRates(hierarchy);
                
                return hierarchy;
            }
            
            function createColorScale(root, mode) {
                if (mode === 'volume') {
                    const extent = d3.extent(root.descendants(), d => d.value);
                    return d3.scaleSequential(d3.interpolateBlues)
                        .domain(extent);
                }
                return null; // Other modes handled elsewhere
            }
            
            function countNodes(node) {
                let count = 1;
                if (node.children) {
                    count += node.children.reduce((sum, child) => sum + countNodes(child), 0);
                }
                return count;
            }
            
            function zoomToSegment(d) {
                // Create new partition focused on this segment
                const newRoot = d;
                
                // Update the display
                const partition = d3.partition()
                    .size([2 * Math.PI, radius]);
                
                partition(newRoot);
                
                const arc = d3.arc()
                    .startAngle(d => d.x0)
                    .endAngle(d => d.x1)
                    .innerRadius(d => d.y0)
                    .outerRadius(d => d.y1);
                
                // Transition to new layout
                g.selectAll('.segment path')
                    .data(newRoot.descendants().filter(d => d.depth > 0))
                    .transition()
                    .duration(750)
                    .attr('d', arc);
                
                // Update center text
                g.select('text')
                    .transition()
                    .duration(750)
                    .text(d.data.name);
                
                // Update labels
                g.selectAll('.segment text')
                    .data(newRoot.descendants().filter(d => d.depth > 0))
                    .transition()
                    .duration(750)
                    .attr('transform', d => {
                        const angle = (d.x0 + d.x1) / 2;
                        const radius = (d.y0 + d.y1) / 2;
                        return `rotate(${(angle * 180 / Math.PI) - 90}) translate(${radius},0) rotate(${angle > Math.PI ? 180 : 0})`;
                    });
                
                currentRoot = newRoot;
            }
            
            function resetZoom() {
                if (currentRoot && currentRoot.parent) {
                    // Go back to original root
                    let originalRoot = currentRoot;
                    while (originalRoot.parent) {
                        originalRoot = originalRoot.parent;
                    }
                    
                    zoomToSegment(originalRoot);
                }
            }
        }
        """