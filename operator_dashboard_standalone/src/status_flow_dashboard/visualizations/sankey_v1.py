"""
Sankey v1 - Traditional D3 Sankey diagram with cycle-breaking algorithm
"""

from .base import BaseVisualization

class SankeyV1Visualization(BaseVisualization):
    """Sankey v1 diagram visualization for status transitions."""
    
    def get_container_id(self):
        return "sankey"
    
    def get_tab_name(self):
        return "Sankey v1"
    
    def generate_javascript(self):
        """Generate JavaScript for Sankey v1 diagram."""
        return """
        function createSankeyDiagram(data, showRemoved = true) {
            d3.select('#sankey').selectAll('*').remove();
            
            const margin = {top: 20, right: 20, bottom: 20, left: 20};
            const containerWidth = document.getElementById('sankey').clientWidth || window.innerWidth - 100;
            const width = containerWidth - margin.left - margin.right;
            const height = 700 - margin.top - margin.bottom;
            
            const svg = d3.select('#sankey')
                .append('svg')
                .attr('width', width + margin.left + margin.right)
                .attr('height', height + margin.top + margin.bottom);
            
            const g = svg.append('g')
                .attr('transform', `translate(${margin.left},${margin.top})`);
            
            const sankey = d3.sankey()
                .nodeWidth(15)
                .nodePadding(8)
                .extent([[1, 1], [width - 1, height - 6]]);
            
            const transitions = new Map();
            const nodeNames = new Set();
            
            if (data.operators) {
                const dates = Object.keys(data.operators).sort();
                
                for (let i = 0; i < dates.length - 1; i++) {
                    const currentDate = dates[i];
                    const nextDate = dates[i + 1];
                    
                    const currentOps = data.operators[currentDate] || [];
                    const nextOps = data.operators[nextDate] || [];
                    
                    const nextOpsByName = new Map();
                    nextOps.forEach(op => {
                        nextOpsByName.set(op.OperatorName, op.OperatorStatus);
                    });
                    
                    currentOps.forEach(op => {
                        let fromStatus = op.OperatorStatus;
                        if (fromStatus === null || fromStatus === undefined || fromStatus === 'NaN' || String(fromStatus) === 'NaN') {
                            fromStatus = 'UNKNOWN';
                        } else {
                            fromStatus = String(fromStatus).trim();
                        }
                        
                        const toStatus = nextOpsByName.get(op.OperatorName);
                        let cleanToStatus = toStatus;
                        if (toStatus) {
                            if (toStatus === null || toStatus === undefined || toStatus === 'NaN' || String(toStatus) === 'NaN') {
                                cleanToStatus = 'UNKNOWN';
                            } else {
                                cleanToStatus = String(toStatus).trim();
                            }
                        }
                        
                        nodeNames.add(fromStatus);
                        
                        if (cleanToStatus && fromStatus !== cleanToStatus) {
                            const key = `${fromStatus} -> ${cleanToStatus}`;
                            transitions.set(key, (transitions.get(key) || 0) + 1);
                            nodeNames.add(cleanToStatus);
                        } else if (!cleanToStatus && showRemoved) {
                            const key = `${fromStatus} -> REMOVED`;
                            transitions.set(key, (transitions.get(key) || 0) + 1);
                            nodeNames.add('REMOVED');
                        }
                    });
                }
            }
            
            let filteredNodeNames = Array.from(nodeNames);
            if (!showRemoved) {
                filteredNodeNames = filteredNodeNames.filter(name => name !== 'REMOVED');
            }
            
            const orderedNodeNames = orderNodesByGroups(filteredNodeNames);
            const nodes = orderedNodeNames.map(name => ({name}));
            const links = [];
            
            transitions.forEach((value, key) => {
                const [source, target] = key.split(' -> ');
                
                if (!showRemoved && (source === 'REMOVED' || target === 'REMOVED')) {
                    return;
                }
                
                const sourceIndex = nodes.findIndex(n => n.name === source);
                const targetIndex = nodes.findIndex(n => n.name === target);
                
                if (sourceIndex >= 0 && targetIndex >= 0) {
                    links.push({
                        source: sourceIndex,
                        target: targetIndex,
                        value: value
                    });
                }
            });
            
            if (links.length === 0) {
                g.append('text')
                    .attr('x', width / 2)
                    .attr('y', height / 2)
                    .attr('text-anchor', 'middle')
                    .style('font-size', '16px')
                    .style('fill', '#666')
                    .text('No status transitions found');
                return;
            }
            
            // Function to detect cycles using DFS
            function detectCycles(graph) {
                const visited = new Set();
                const recursionStack = new Set();
                const cycles = [];
                
                function dfs(node) {
                    if (recursionStack.has(node)) {
                        cycles.push(node);
                        return true;
                    }
                    if (visited.has(node)) return false;
                    
                    visited.add(node);
                    recursionStack.add(node);
                    
                    if (graph.has(node)) {
                        for (let neighbor of graph.get(node)) {
                            if (dfs(neighbor)) {
                                cycles.push(node);
                                return true;
                            }
                        }
                    }
                    
                    recursionStack.delete(node);
                    return false;
                }
                
                const nodeSet = new Set();
                graph.forEach((targets, source) => {
                    nodeSet.add(source);
                    targets.forEach(target => nodeSet.add(target));
                });
                
                for (let node of nodeSet) {
                    if (!visited.has(node)) {
                        dfs(node);
                    }
                }
                
                return cycles;
            }
            
            // Function to create adjacency list from links
            function createAdjacencyList(linkData) {
                const graph = new Map();
                linkData.forEach(link => {
                    const sourceId = typeof link.source === 'object' ? link.source.name : nodes[link.source].name;
                    const targetId = typeof link.target === 'object' ? link.target.name : nodes[link.target].name;
                    
                    if (!graph.has(sourceId)) {
                        graph.set(sourceId, []);
                    }
                    graph.get(sourceId).push(targetId);
                });
                return graph;
            }
            
            // Function to attempt breaking cycles by removing minimum value links
            function breakCycles(linkData, maxIterations = 50) {
                let currentLinks = [...linkData];
                let iteration = 0;
                
                while (iteration < maxIterations) {
                    const graph = createAdjacencyList(currentLinks);
                    const cycles = detectCycles(graph);
                    
                    if (cycles.length === 0) {
                        console.log(`Cycles resolved after ${iteration} iterations`);
                        break;
                    }
                    
                    console.log(`Iteration ${iteration + 1}: Found ${cycles.length} nodes in cycles:`, cycles);
                    
                    // Try multiple strategies to break cycles
                    let linkRemoved = false;
                    
                    // Strategy 1: Find links that are part of cycles and remove the one with minimum value
                    const cycleSet = new Set(cycles);
                    const cycleLinks = currentLinks.filter(link => {
                        const sourceId = typeof link.source === 'object' ? link.source.name : nodes[link.source].name;
                        const targetId = typeof link.target === 'object' ? link.target.name : nodes[link.target].name;
                        return cycleSet.has(sourceId) && cycleSet.has(targetId);
                    });
                    
                    if (cycleLinks.length > 0) {
                        // Sort by value (ascending) and then by source-target pair to have deterministic removal
                        cycleLinks.sort((a, b) => {
                            if (a.value !== b.value) return a.value - b.value;
                            const sourceA = typeof a.source === 'object' ? a.source.name : nodes[a.source].name;
                            const targetA = typeof a.target === 'object' ? a.target.name : nodes[a.target].name;
                            const sourceB = typeof b.source === 'object' ? b.source.name : nodes[b.source].name;
                            const targetB = typeof b.target === 'object' ? b.target.name : nodes[b.target].name;
                            return `${sourceA}->${targetA}`.localeCompare(`${sourceB}->${targetB}`);
                        });
                        
                        const linkToRemove = cycleLinks[0];
                        const sourceId = typeof linkToRemove.source === 'object' ? linkToRemove.source.name : nodes[linkToRemove.source].name;
                        const targetId = typeof linkToRemove.target === 'object' ? linkToRemove.target.name : nodes[linkToRemove.target].name;
                        
                        console.log(`Removing link: ${sourceId} -> ${targetId} (value: ${linkToRemove.value})`);
                        
                        currentLinks = currentLinks.filter(link => link !== linkToRemove);
                        linkRemoved = true;
                    }
                    
                    // Strategy 2: If we're getting stuck, remove ALL links with value 1 that involve cyclic nodes
                    if (!linkRemoved && iteration > 20) {
                        const smallValueLinks = currentLinks.filter(link => {
                            if (link.value > 1) return false;
                            const sourceId = typeof link.source === 'object' ? link.source.name : nodes[link.source].name;
                            const targetId = typeof link.target === 'object' ? link.target.name : nodes[link.target].name;
                            return cycleSet.has(sourceId) || cycleSet.has(targetId);
                        });
                        
                        if (smallValueLinks.length > 0) {
                            console.log(`Removing ${smallValueLinks.length} low-value links involving cyclic nodes`);
                            currentLinks = currentLinks.filter(link => !smallValueLinks.includes(link));
                            linkRemoved = true;
                        }
                    }
                    
                    // Strategy 3: If still stuck, remove random cyclic links
                    if (!linkRemoved && iteration > 30) {
                        if (cycleLinks.length > 0) {
                            const randomIndex = Math.floor(Math.random() * Math.min(5, cycleLinks.length));
                            const linkToRemove = cycleLinks[randomIndex];
                            const sourceId = typeof linkToRemove.source === 'object' ? linkToRemove.source.name : nodes[linkToRemove.source].name;
                            const targetId = typeof linkToRemove.target === 'object' ? linkToRemove.target.name : nodes[linkToRemove.target].name;
                            
                            console.log(`Random removal: ${sourceId} -> ${targetId} (value: ${linkToRemove.value})`);
                            currentLinks = currentLinks.filter(link => link !== linkToRemove);
                            linkRemoved = true;
                        }
                    }
                    
                    if (!linkRemoved) {
                        console.log('No cycle links found to remove, breaking');
                        break;
                    }
                    
                    iteration++;
                }
                
                if (iteration >= maxIterations) {
                    console.warn('Max iterations reached, some cycles may remain');
                    
                    // Final aggressive strategy: Remove all remaining cycle links
                    const finalGraph = createAdjacencyList(currentLinks);
                    const finalCycles = detectCycles(finalGraph);
                    if (finalCycles.length > 0) {
                        const finalCycleSet = new Set(finalCycles);
                        const remainingCycleLinks = currentLinks.filter(link => {
                            const sourceId = typeof link.source === 'object' ? link.source.name : nodes[link.source].name;
                            const targetId = typeof link.target === 'object' ? link.target.name : nodes[link.target].name;
                            return finalCycleSet.has(sourceId) && finalCycleSet.has(targetId);
                        });
                        
                        console.log(`Final cleanup: removing ${remainingCycleLinks.length} remaining cycle links`);
                        currentLinks = currentLinks.filter(link => !remainingCycleLinks.includes(link));
                    }
                }
                
                return currentLinks;
            }
            
            // Break cycles before creating sankey
            const finalLinks = breakCycles(links);
            
            console.log(`Final sankey: ${nodes.length} nodes, ${finalLinks.length} links`);
            
            const sankeyData = sankey({
                nodes: nodes.map(d => Object.assign({}, d)),
                links: finalLinks.map(d => Object.assign({}, d))
            });
            
            const tooltip = d3.select('body').append('div')
                .attr('class', 'tooltip')
                .style('opacity', 0);
            
            // Draw links
            const link = g.append('g')
                .selectAll('.link')
                .data(sankeyData.links)
                .enter().append('path')
                .attr('class', 'link')
                .attr('d', d3.sankeyLinkHorizontal())
                .style('stroke', d => getStatusColor(d.source.name))
                .style('stroke-width', d => Math.max(1, d.width))
                .style('fill', 'none')
                .style('stroke-opacity', 0.5)
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.source.name} → ${d.target.name}</strong><br/>Transitions: ${d.value}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                });
            
            // Draw nodes
            const node = g.append('g')
                .selectAll('.node')
                .data(sankeyData.nodes)
                .enter().append('g')
                .attr('class', 'node')
                .attr('transform', d => `translate(${d.x0},${d.y0})`);
            
            node.append('rect')
                .attr('height', d => d.y1 - d.y0)
                .attr('width', sankey.nodeWidth())
                .style('fill', d => getStatusColor(d.name))
                .style('stroke', '#000')
                .on('mouseover', function(event, d) {
                    tooltip.transition().duration(200).style('opacity', 0.9);
                    tooltip.html(`<strong>${d.name}</strong><br/>Total flow: ${d.value}`)
                        .style('left', (event.pageX + 10) + 'px')
                        .style('top', (event.pageY - 28) + 'px');
                })
                .on('mouseout', function() {
                    tooltip.transition().duration(500).style('opacity', 0);
                });
            
            node.append('text')
                .attr('x', -6)
                .attr('y', d => (d.y1 - d.y0) / 2)
                .attr('dy', '0.35em')
                .attr('text-anchor', 'end')
                .text(d => d.name)
                .filter(d => d.x0 < width / 2)
                .attr('x', 6 + sankey.nodeWidth())
                .attr('text-anchor', 'start');
        }
        """ 