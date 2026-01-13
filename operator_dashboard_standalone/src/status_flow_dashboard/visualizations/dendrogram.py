"""
Dendrogram (Clustering) - Hierarchical clustering of operator journeys
"""

from .base import BaseVisualization

class DendrogramVisualization(BaseVisualization):
    """Dendrogram chart showing hierarchical clustering of operator journeys."""
    
    def get_container_id(self):
        return "dendrogram"
    
    def get_tab_name(self):
        return "Dendrogram (Journey Clustering)"
    
    def generate_javascript(self):
        """Generate JavaScript for dendrogram clustering visualization."""
        return """
        function createDendrogram(data, showRemoved = true) {
            d3.select('#dendrogram').selectAll('*').remove();
            
            const containerWidth = document.getElementById('dendrogram').clientWidth || window.innerWidth - 100;
            const width = containerWidth;
            const height = 700;
            const margin = {top: 20, right: 90, bottom: 30, left: 90};
            const innerWidth = width - margin.left - margin.right;
            const innerHeight = height - margin.top - margin.bottom;
            
            const svg = d3.select('#dendrogram')
                .append('svg')
                .attr('width', width)
                .attr('height', height);
            
            const g = svg.append('g')
                .attr('transform', `translate(${margin.left},${margin.top})`);
            
            if (!data.operators) {
                g.append('text')
                    .attr('x', innerWidth / 2)
                    .attr('y', innerHeight / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('fill', '#666')
                    .text('No operator data available');
                return;
            }
            
            // Add controls
            createDendrogramControls();
            
            // Initial render
            renderDendrogram('journey', 'euclidean');
            
            function createDendrogramControls() {
                // Remove existing controls
                d3.select('#dendrogram-controls').remove();
                
                const controlsDiv = d3.select('#dendrogram').node().parentNode
                    .insertBefore(document.createElement('div'), d3.select('#dendrogram').node());
                
                d3.select(controlsDiv)
                    .attr('id', 'dendrogram-controls')
                    .style('margin-bottom', '15px')
                    .style('padding', '15px')
                    .style('background-color', '#f8f9fa')
                    .style('border-radius', '8px')
                    .style('border', '1px solid #ddd');
                
                const controlsHTML = `
                    <div style="display: flex; flex-wrap: wrap; gap: 15px; align-items: center;">
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Clustering Method:</label>
                            <select id="cluster-method" style="padding: 5px;">
                                <option value="journey" selected>Journey Patterns</option>
                                <option value="duration">Duration-based</option>
                                <option value="outcome">Outcome-based</option>
                                <option value="complexity">Journey Complexity</option>
                            </select>
                        </div>
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Distance Metric:</label>
                            <select id="distance-metric" style="padding: 5px;">
                                <option value="euclidean" selected>Euclidean</option>
                                <option value="manhattan">Manhattan</option>
                                <option value="jaccard">Jaccard</option>
                                <option value="cosine">Cosine</option>
                            </select>
                        </div>
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Color By:</label>
                            <select id="color-by" style="padding: 5px;">
                                <option value="cluster">Cluster</option>
                                <option value="division">Division</option>
                                <option value="provider">Provider</option>
                                <option value="outcome">Outcome</option>
                            </select>
                        </div>
                        <div>
                            <label style="font-weight: bold; margin-right: 5px;">Cluster Cut:</label>
                            <input type="range" id="cluster-cut" min="2" max="20" value="8" style="width: 120px;">
                            <span id="cluster-count">8</span> clusters
                        </div>
                        <button id="update-dendrogram" style="padding: 8px 16px; background-color: #704089; color: white; border: none; border-radius: 4px; cursor: pointer;">
                            Update Clustering
                        </button>
                    </div>
                `;
                
                controlsDiv.innerHTML = controlsHTML;
                
                // Add event listeners
                document.getElementById('update-dendrogram').addEventListener('click', function() {
                    const method = document.getElementById('cluster-method').value;
                    const metric = document.getElementById('distance-metric').value;
                    renderDendrogram(method, metric);
                });
                
                document.getElementById('cluster-cut').addEventListener('input', function() {
                    const cutValue = this.value;
                    document.getElementById('cluster-count').textContent = cutValue;
                    updateClusterCut(parseInt(cutValue));
                });
            }
            
            let currentClustering = null;
            let currentJourneys = null;
            
            function renderDendrogram(clusterMethod, distanceMetric) {
                // Clear previous chart
                g.selectAll('*').remove();
                
                // Process operator journeys
                const journeys = processOperatorJourneys(data);
                currentJourneys = journeys;
                
                if (journeys.length === 0) {
                    g.append('text')
                        .attr('x', innerWidth / 2)
                        .attr('y', innerHeight / 2)
                        .attr('text-anchor', 'middle')
                        .style('font-size', '16px')
                        .style('fill', '#666')
                        .text('No valid journeys found for clustering');
                    return;
                }
                
                console.log(`Dendrogram: Processing ${journeys.length} operator journeys`);
                
                // Create feature vectors based on clustering method
                const features = createFeatureVectors(journeys, clusterMethod);
                
                // Perform hierarchical clustering
                const clustering = performHierarchicalClustering(features, distanceMetric);
                currentClustering = clustering;
                
                // Create dendrogram layout
                const root = d3.hierarchy(clustering.tree);
                const treeLayout = d3.tree().size([innerHeight, innerWidth]);
                treeLayout(root);
                
                // Create scales
                const colorScale = createColorScale(journeys);
                
                // Create tooltip
                const tooltip = d3.select('body').append('div')
                    .attr('class', 'dendrogram-tooltip')
                    .style('opacity', 0)
                    .style('position', 'absolute')
                    .style('padding', '8px')
                    .style('background', 'rgba(0, 0, 0, 0.8)')
                    .style('color', 'white')
                    .style('border-radius', '4px')
                    .style('font-size', '12px')
                    .style('pointer-events', 'none')
                    .style('z-index', '1000');
                
                // Draw links (edges)
                const links = g.selectAll('.link')
                    .data(root.links())
                    .enter()
                    .append('path')
                    .attr('class', 'link')
                    .attr('d', d3.linkHorizontal()
                        .x(d => d.y)
                        .y(d => d.x))
                    .style('fill', 'none')
                    .style('stroke', '#999')
                    .style('stroke-width', 1)
                    .style('stroke-opacity', 0.6);
                
                // Draw nodes
                const nodes = g.selectAll('.node')
                    .data(root.descendants())
                    .enter()
                    .append('g')
                    .attr('class', 'node')
                    .attr('transform', d => `translate(${d.y},${d.x})`);
                
                // Add circles for nodes
                nodes.append('circle')
                    .attr('r', d => d.children ? 4 : 6)
                    .style('fill', d => getNodeColor(d, colorScale))
                    .style('stroke', '#fff')
                    .style('stroke-width', 1)
                    .style('cursor', 'pointer')
                    .on('mouseover', function(event, d) {
                        d3.select(this).attr('r', d => d.children ? 6 : 8);
                        
                        const info = getNodeInfo(d);
                        tooltip.transition().duration(200).style('opacity', 0.9);
                        tooltip.html(info)
                            .style('left', (event.pageX + 10) + 'px')
                            .style('top', (event.pageY - 28) + 'px');
                    })
                    .on('mouseout', function(event, d) {
                        d3.select(this).attr('r', d => d.children ? 4 : 6);
                        tooltip.transition().duration(500).style('opacity', 0);
                    })
                    .on('click', function(event, d) {
                        highlightCluster(d);
                    });
                
                // Add labels for leaf nodes
                nodes.filter(d => !d.children)
                    .append('text')
                    .attr('dy', 3)
                    .attr('x', d => d.children ? -8 : 8)
                    .style('text-anchor', d => d.children ? 'end' : 'start')
                    .style('font-size', '10px')
                    .style('fill', '#333')
                    .text(d => d.data.name || `Op${d.data.id}`);
                
                // Add legend
                createLegend(colorScale);
                
                function getNodeColor(node, colorScale) {
                    const colorBy = document.getElementById('color-by')?.value || 'cluster';
                    
                    if (node.children) {
                        return '#999'; // Internal nodes
                    }
                    
                    const journey = node.data;
                    
                    switch (colorBy) {
                        case 'division':
                            return colorScale.division(journey.division);
                        case 'provider':
                            return colorScale.provider(journey.provider);
                        case 'outcome':
                            return journey.successful ? '#28a745' : '#dc3545';
                        case 'cluster':
                        default:
                            return colorScale.cluster(journey.clusterId || 0);
                    }
                }
                
                function getNodeInfo(node) {
                    if (node.children) {
                        const clusterSize = node.leaves().length;
                        const successRate = node.leaves().filter(d => d.data.successful).length / clusterSize;
                        return `
                            <strong>Cluster Node</strong><br/>
                            Size: ${clusterSize} operators<br/>
                            Success Rate: ${(successRate * 100).toFixed(1)}%<br/>
                            Height: ${node.data.height?.toFixed(2) || 'N/A'}<br/>
                            <em>Click to highlight cluster</em>
                        `;
                    } else {
                        const journey = node.data;
                        return `
                            <strong>${journey.name}</strong><br/>
                            Division: ${journey.division}<br/>
                            Provider: ${journey.provider}<br/>
                            Journey: ${journey.path.join(' → ')}<br/>
                            Duration: ${journey.duration} days<br/>
                            Outcome: ${journey.successful ? 'Success' : 'Other'}<br/>
                            Complexity: ${journey.complexity}
                        `;
                    }
                }
                
                function highlightCluster(node) {
                    // Reset all highlighting
                    g.selectAll('.node circle').style('stroke-width', 1);
                    g.selectAll('.link').style('stroke-opacity', 0.6);
                    
                    if (node.children) {
                        // Highlight all descendants of this cluster
                        const clusterNodes = node.descendants();
                        g.selectAll('.node circle')
                            .style('stroke-width', d => clusterNodes.includes(d) ? 3 : 1);
                        
                        // Highlight paths to cluster members
                        const clusterLinks = root.links().filter(link => 
                            clusterNodes.includes(link.source) || clusterNodes.includes(link.target)
                        );
                        g.selectAll('.link')
                            .style('stroke-opacity', d => clusterLinks.includes(d) ? 1 : 0.2);
                    }
                }
            }
            
            function processOperatorJourneys(data) {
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
                            operatorJourneys.set(name, {
                                name: name,
                                division: op.Division,
                                provider: op.Provider,
                                path: [],
                                dates: []
                            });
                        }
                        
                        const journey = operatorJourneys.get(name);
                        if (journey.path.length === 0 || journey.path[journey.path.length - 1] !== status) {
                            journey.path.push(status);
                            journey.dates.push(new Date(date));
                        }
                    });
                });
                
                // Convert to array and calculate metrics
                const journeys = Array.from(operatorJourneys.values())
                    .filter(journey => journey.path.length > 0)
                    .map((journey, index) => {
                        const startDate = journey.dates[0];
                        const endDate = journey.dates[journey.dates.length - 1];
                        const duration = Math.ceil((endDate - startDate) / (1000 * 60 * 60 * 24));
                        const successful = journey.path[journey.path.length - 1] === 'IN-SERVICE';
                        const complexity = journey.path.length;
                        
                        return {
                            id: index,
                            name: journey.name,
                            division: journey.division || 'Unknown',
                            provider: journey.provider || 'Unknown',
                            path: journey.path,
                            duration: duration,
                            successful: successful,
                            complexity: complexity
                        };
                    });
                
                return journeys;
            }
            
            function createFeatureVectors(journeys, method) {
                switch (method) {
                    case 'duration':
                        return journeys.map(j => [j.duration, j.complexity, j.successful ? 1 : 0]);
                    
                    case 'outcome':
                        const outcomeFeatures = journeys.map(j => {
                            const lastStatus = j.path[j.path.length - 1];
                            const pathLength = j.path.length;
                            const hasNewStatus = j.path.includes('NEW') ? 1 : 0;
                            const hasInServiceStatus = j.path.includes('IN-SERVICE') ? 1 : 0;
                            return [pathLength, hasNewStatus, hasInServiceStatus, j.successful ? 1 : 0];
                        });
                        return outcomeFeatures;
                    
                    case 'complexity':
                        return journeys.map(j => [
                            j.complexity,
                            j.duration,
                            j.path.filter(s => s.includes('ORIENTATION')).length,
                            j.path.filter(s => s.includes('APPROVED')).length
                        ]);
                    
                    case 'journey':
                    default:
                        // Create status-based feature vectors
                        const allStatuses = [...new Set(journeys.flatMap(j => j.path))];
                        return journeys.map(j => {
                            const vector = allStatuses.map(status => j.path.includes(status) ? 1 : 0);
                            vector.push(j.duration / 100); // Normalized duration
                            vector.push(j.complexity / 10); // Normalized complexity
                            return vector;
                        });
                }
            }
            
            function performHierarchicalClustering(features, metric) {
                const n = features.length;
                
                // Calculate distance matrix
                const distances = [];
                for (let i = 0; i < n; i++) {
                    distances[i] = [];
                    for (let j = 0; j < n; j++) {
                        distances[i][j] = calculateDistance(features[i], features[j], metric);
                    }
                }
                
                // Perform hierarchical clustering using single linkage
                const clusters = features.map((_, i) => ({
                    id: i,
                    children: null,
                    height: 0,
                    size: 1
                }));
                
                const tree = { children: [...clusters] };
                let nextId = n;
                
                while (clusters.length > 1) {
                    // Find closest clusters
                    let minDist = Infinity;
                    let mergeI = -1, mergeJ = -1;
                    
                    for (let i = 0; i < clusters.length; i++) {
                        for (let j = i + 1; j < clusters.length; j++) {
                            const dist = getClusterDistance(clusters[i], clusters[j], distances);
                            if (dist < minDist) {
                                minDist = dist;
                                mergeI = i;
                                mergeJ = j;
                            }
                        }
                    }
                    
                    // Merge clusters
                    const newCluster = {
                        id: nextId++,
                        children: [clusters[mergeI], clusters[mergeJ]],
                        height: minDist,
                        size: clusters[mergeI].size + clusters[mergeJ].size
                    };
                    
                    clusters.splice(Math.max(mergeI, mergeJ), 1);
                    clusters.splice(Math.min(mergeI, mergeJ), 1);
                    clusters.push(newCluster);
                }
                
                return {
                    tree: clusters[0],
                    distances: distances
                };
            }
            
            function calculateDistance(a, b, metric) {
                switch (metric) {
                    case 'manhattan':
                        return a.reduce((sum, val, i) => sum + Math.abs(val - b[i]), 0);
                    
                    case 'jaccard':
                        const intersection = a.reduce((sum, val, i) => sum + (val && b[i] ? 1 : 0), 0);
                        const union = a.reduce((sum, val, i) => sum + (val || b[i] ? 1 : 0), 0);
                        return union === 0 ? 0 : 1 - (intersection / union);
                    
                    case 'cosine':
                        const dotProduct = a.reduce((sum, val, i) => sum + val * b[i], 0);
                        const magnitudeA = Math.sqrt(a.reduce((sum, val) => sum + val * val, 0));
                        const magnitudeB = Math.sqrt(b.reduce((sum, val) => sum + val * val, 0));
                        return magnitudeA === 0 || magnitudeB === 0 ? 1 : 1 - (dotProduct / (magnitudeA * magnitudeB));
                    
                    case 'euclidean':
                    default:
                        return Math.sqrt(a.reduce((sum, val, i) => sum + Math.pow(val - b[i], 2), 0));
                }
            }
            
            function getClusterDistance(clusterA, clusterB, distances) {
                // Single linkage: minimum distance between any two points
                let minDist = Infinity;
                
                const getLeafIds = (cluster) => {
                    if (cluster.children === null) return [cluster.id];
                    return cluster.children.flatMap(getLeafIds);
                };
                
                const idsA = getLeafIds(clusterA);
                const idsB = getLeafIds(clusterB);
                
                for (const idA of idsA) {
                    for (const idB of idsB) {
                        minDist = Math.min(minDist, distances[idA][idB]);
                    }
                }
                
                return minDist;
            }
            
            function createColorScale(journeys) {
                const divisions = [...new Set(journeys.map(j => j.division))];
                const providers = [...new Set(journeys.map(j => j.provider))];
                
                return {
                    division: d3.scaleOrdinal(d3.schemeCategory10).domain(divisions),
                    provider: d3.scaleOrdinal(d3.schemeSet3).domain(providers),
                    cluster: d3.scaleOrdinal(d3.schemeTableau10).domain(d3.range(20))
                };
            }
            
            function createLegend(colorScale) {
                const legend = g.append('g')
                    .attr('class', 'legend')
                    .attr('transform', `translate(${innerWidth - 150}, 20)`);
                
                legend.append('text')
                    .attr('x', 0)
                    .attr('y', 0)
                    .style('font-weight', 'bold')
                    .style('font-size', '12px')
                    .text('Legend');
                
                // This will be updated based on color-by selection
                updateLegend(colorScale);
            }
            
            function updateLegend(colorScale) {
                // Implementation for dynamic legend updates
                const colorBy = document.getElementById('color-by')?.value || 'cluster';
                // Add legend items based on current color scheme
            }
            
            function updateClusterCut(numClusters) {
                if (!currentClustering || !currentJourneys) return;
                
                // Assign cluster IDs based on cut level
                const cutHeight = findCutHeight(currentClustering.tree, numClusters);
                assignClusterIds(currentClustering.tree, cutHeight, 0);
                
                // Update colors
                const colorScale = createColorScale(currentJourneys);
                g.selectAll('.node circle')
                    .style('fill', d => getNodeColor(d, colorScale));
            }
            
            function findCutHeight(node, targetClusters) {
                // Simple approximation - in practice would use more sophisticated method
                const allHeights = [];
                
                function collectHeights(n) {
                    if (n.children) {
                        allHeights.push(n.height);
                        n.children.forEach(collectHeights);
                    }
                }
                
                collectHeights(node);
                allHeights.sort((a, b) => b - a);
                
                return allHeights[Math.min(targetClusters - 2, allHeights.length - 1)] || 0;
            }
            
            function assignClusterIds(node, cutHeight, clusterId) {
                if (node.height <= cutHeight || !node.children) {
                    // This is a cluster
                    const leaves = node.children ? getAllLeaves(node) : [node];
                    leaves.forEach(leaf => {
                        if (currentJourneys[leaf.id]) {
                            currentJourneys[leaf.id].clusterId = clusterId;
                        }
                    });
                    return clusterId + 1;
                } else {
                    // Continue down the tree
                    let currentId = clusterId;
                    for (const child of node.children) {
                        currentId = assignClusterIds(child, cutHeight, currentId);
                    }
                    return currentId;
                }
            }
            
            function getAllLeaves(node) {
                if (!node.children) return [node];
                return node.children.flatMap(getAllLeaves);
            }
        }
        """ 