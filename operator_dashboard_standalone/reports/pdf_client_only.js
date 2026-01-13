/**
 * Orion Tech Audits - Client-Only PDF Export Functionality
 * This file contains simplified PDF export functionality for the dashboard
 * Uses only html2pdf for PDF generation
 */

// Remove any existing event listeners from the PDF button to avoid conflicts
document.addEventListener('DOMContentLoaded', function() {
    // Find the button and clone it to remove all existing event listeners
    const downloadPdfBtn = document.getElementById('downloadPdfBtn');
    if (downloadPdfBtn) {
        const newButton = downloadPdfBtn.cloneNode(true);
        downloadPdfBtn.parentNode.replaceChild(newButton, downloadPdfBtn);
        
        // We'll add our event listener later in the code
        console.log('Removed old PDF button event listeners');
    }
});

// Use IIFE for better encapsulation and namespace protection
(function() {
    // Main PDF Export function using html2pdf
    function exportToPDF() {
        try {
            // Show loading toast
            const loadingToastId = showToast('Preparing PDF download, please wait...', 'info', 30000);
            
            // Get the active tab content
            const activeTab = document.querySelector('.tab-pane.active');
            if (!activeTab) {
                throw new Error('No active tab found');
            }
            
            // Check if we're on the Overview tab and prepare specific layout
            const isOverviewTab = activeTab.id === 'overview-tab-pane' || 
                                document.querySelector('.nav-link.active').textContent.includes('Overview');
            
            // Ensure all charts are fully rendered first
            setTimeout(() => {
                try {
                    // Create a clone of the tab content to modify for PDF export
                    const contentClone = activeTab.cloneNode(true);
                    
                    // Create a wrapper div for the PDF content
                    const pdfContainer = document.createElement('div');
                    pdfContainer.id = 'pdf-container';
                    pdfContainer.style.padding = '10px';
                    pdfContainer.style.backgroundColor = 'white';
                    pdfContainer.style.width = '100%';
                    
                    // Add a compact header with dashboard title and date
                    const header = document.createElement('div');
                    header.style.textAlign = 'center';
                    header.style.marginBottom = '10px';
                    
                    const title = document.createElement('h2');
                    title.textContent = 'Orion Tech - Operator and Fleet Analysis';
                    title.style.color = '#704089';
                    title.style.margin = '0 0 5px 0';
                    title.style.fontSize = '18px';
                    
                    const dateInfo = document.createElement('p');
                    const selectedDate = document.getElementById('dateFilter')?.value || '';
                    const division = document.getElementById('divisionFilter')?.options[
                        document.getElementById('divisionFilter')?.selectedIndex]?.text || 'All Divisions';
                    const provider = document.getElementById('providerFilter')?.options[
                        document.getElementById('providerFilter')?.selectedIndex]?.text || 'All Providers';
                    dateInfo.textContent = `Date: ${selectedDate} | Division: ${division} | Provider: ${provider}`;
                    dateInfo.style.color = '#666';
                    dateInfo.style.margin = '0 0 3px 0';
                    dateInfo.style.fontSize = '10px';
                    
                    const generatedInfo = document.createElement('p');
                    generatedInfo.textContent = `Generated: ${new Date().toLocaleString()}`;
                    generatedInfo.style.color = '#666';
                    generatedInfo.style.fontSize = '9px';
                    generatedInfo.style.margin = '0';
                    
                    header.appendChild(title);
                    header.appendChild(dateInfo);
                    header.appendChild(generatedInfo);
                    
                    pdfContainer.appendChild(header);
                    
                    // Add the tab content
                    pdfContainer.appendChild(contentClone);
                    
                    // If on overview tab, apply specific page break for layout
                    if (isOverviewTab) {
                        // Move the Top Changes content immediately after the title
                        const restructureTopChanges = () => {
                            const topChangesSection = contentClone.querySelector('#topChangesOverview');
                            if (!topChangesSection) return;
                            
                            // Get the dashboard card that contains everything
                            const dashboardCard = topChangesSection.closest('.dashboard-card');
                            if (!dashboardCard) return;
                            
                            // Get the title
                            const title = dashboardCard.querySelector('h4');
                            if (!title) return;
                            
                            // Create a new compact layout
                            const compactLayout = document.createElement('div');
                            compactLayout.style.padding = '0';
                            compactLayout.style.margin = '0';
                            
                            // Create a compact title container
                            const titleContainer = document.createElement('div');
                            titleContainer.style.padding = '2px';
                            titleContainer.style.margin = '0';
                            titleContainer.style.fontWeight = 'bold';
                            titleContainer.style.fontSize = '10pt';
                            titleContainer.textContent = title.textContent;
                            
                            // Add title container to compact layout
                            compactLayout.appendChild(titleContainer);
                            
                            // Add all the card content directly below the title
                            const contentRow = topChangesSection.querySelector('.row');
                            if (contentRow) {
                                contentRow.style.marginTop = '0';
                                contentRow.style.paddingTop = '0';
                                compactLayout.appendChild(contentRow);
                            }
                            
                            // Replace dashboard card contents with our compact layout
                            dashboardCard.innerHTML = '';
                            dashboardCard.appendChild(compactLayout);
                            dashboardCard.style.padding = '0';
                            dashboardCard.style.margin = '0';
                        };
                        
                        // Apply the restructuring
                        restructureTopChanges();
                        
                        // Force page breaks before Top Changes section
                        const topChangesSection = contentClone.querySelector('#topChangesOverview');
                        if (topChangesSection) {
                            const topChangesParent = topChangesSection.closest('.row');
                            if (topChangesParent) {
                                topChangesParent.style.pageBreakBefore = 'always';
                                
                                // Find and adjust the Top Changes title
                                const topChangesTitle = topChangesParent.querySelector('h4');
                                if (topChangesTitle) {
                                    topChangesTitle.style.margin = '0';
                                    topChangesTitle.style.padding = '0';
                                    topChangesTitle.style.fontSize = '12px';
                                    topChangesTitle.style.lineHeight = '1';
                                    
                                    // Find the parent dashboard-card and reduce its padding
                                    const dashboardCard = topChangesTitle.closest('.dashboard-card');
                                    if (dashboardCard) {
                                        dashboardCard.style.padding = '2px';
                                        dashboardCard.style.marginBottom = '0';
                                    }
                                }
                                
                                // Optimize the Top Changes section
                                const topChangesCards = topChangesSection.querySelectorAll('.card');
                                topChangesCards.forEach(card => {
                                    card.style.marginBottom = '2px';
                                    
                                    // Make card bodies more compact
                                    const cardBody = card.querySelector('.card-body');
                                    if (cardBody) {
                                        cardBody.style.padding = '2px';
                                        cardBody.style.fontSize = '7pt';
                                        
                                        // Limit number of items shown
                                        const items = cardBody.querySelectorAll('.d-flex');
                                        if (items.length > 5) {
                                            for (let i = 5; i < items.length; i++) {
                                                items[i].remove();
                                            }
                                        }
                                    }
                                    
                                    // Make card headers more compact
                                    const cardHeader = card.querySelector('.card-header');
                                    if (cardHeader) {
                                        cardHeader.style.padding = '2px 4px';
                                        cardHeader.style.fontSize = '8pt';
                                    }
                                });
                                
                                // More advanced change: move Top Changing Entities to be closer to Top Changes
                                const topChangingEntitiesSection = contentClone.querySelector('#topChangingEntitiesSection');
                                if (topChangingEntitiesSection) {
                                    topChangingEntitiesSection.style.pageBreakBefore = 'avoid';
                                    topChangingEntitiesSection.style.marginTop = '0';
                                    
                                    // Create a more compact version of Top Changing Entities section
                                    const compactEntitiesSection = () => {
                                        // Get the dashboard card
                                        const dashboardCard = topChangingEntitiesSection.querySelector('.dashboard-card');
                                        if (!dashboardCard) return;
                                        
                                        // Get the title
                                        const title = dashboardCard.querySelector('h4');
                                        if (!title) return;
                                        
                                        // Create a compact title
                                        const compactTitle = document.createElement('div');
                                        compactTitle.style.padding = '2px';
                                        compactTitle.style.margin = '0';
                                        compactTitle.style.fontWeight = 'bold';
                                        compactTitle.style.fontSize = '10pt';
                                        compactTitle.textContent = title.textContent;
                                        
                                        // Get the content (tabs and tab content)
                                        const tabsNav = dashboardCard.querySelector('.nav-tabs');
                                        const tabContent = dashboardCard.querySelector('.tab-content');
                                        
                                        // Create a new compact layout
                                        const compactLayout = document.createElement('div');
                                        compactLayout.style.padding = '0';
                                        compactLayout.style.margin = '0';
                                        
                                        // Add components to compact layout
                                        compactLayout.appendChild(compactTitle);
                                        if (tabsNav) {
                                            tabsNav.style.margin = '0';
                                            tabsNav.style.padding = '0';
                                            compactLayout.appendChild(tabsNav);
                                        }
                                        if (tabContent) {
                                            tabContent.style.margin = '0';
                                            tabContent.style.padding = '0';
                                            compactLayout.appendChild(tabContent);
                                        }
                                        
                                        // Replace dashboard card contents
                                        dashboardCard.innerHTML = '';
                                        dashboardCard.appendChild(compactLayout);
                                        dashboardCard.style.padding = '0';
                                        dashboardCard.style.margin = '0';
                                    };
                                    
                                    // Apply the compact layout
                                    compactEntitiesSection();
                                    
                                    // Make this section more compact
                                    const tabContent = topChangingEntitiesSection.querySelector('.tab-content');
                                    if (tabContent) {
                                        // Only display the active tab content to save space
                                        const inactiveTabs = tabContent.querySelectorAll('.tab-pane:not(.active)');
                                        inactiveTabs.forEach(tab => {
                                            tab.remove();
                                        });
                                        
                                        // Make card bodies more compact
                                        const cardBodies = tabContent.querySelectorAll('.card-body');
                                        cardBodies.forEach(body => {
                                            body.style.padding = '2px';
                                            body.style.fontSize = '7pt';
                                            
                                            // Limit number of items shown
                                            const items = body.querySelectorAll('.d-flex');
                                            if (items.length > 5) {
                                                for (let i = 5; i < items.length; i++) {
                                                    items[i].remove();
                                                }
                                            }
                                        });
                                    }
                                    
                                    // Simplify tab navigation
                                    const tabNav = topChangingEntitiesSection.querySelector('.nav-tabs');
                                    if (tabNav) {
                                        const inactiveNavItems = tabNav.querySelectorAll('.nav-item:not(:has(.active))');
                                        inactiveNavItems.forEach(item => {
                                            item.remove();
                                        });
                                    }
                                }
                            }
                        }
                    }
                    
                    // Remove elements with 'no-print' class
                    pdfContainer.querySelectorAll('.no-print').forEach(el => el.remove());
                    
                    // Hide empty messages
                    pdfContainer.querySelectorAll('.empty-data-message').forEach(el => {
                        if (el.style.display !== 'none') {
                            el.closest('.card, .dashboard-card, .chart-container').style.display = 'none';
                        }
                    });
                    
                    // Optimize for PDF layout
                    const optimizeForPDF = (container) => {
                        // Make all charts smaller
                        container.querySelectorAll('canvas').forEach(canvas => {
                            const parent = canvas.parentElement;
                            if (parent) {
                                parent.style.height = 'auto';
                                parent.style.maxHeight = '180px';
                                
                                // Apply even more aggressive sizing for second page elements
                                if (parent.closest('#topChangesOverview') || parent.closest('#topChangingEntitiesSection')) {
                                    parent.style.maxHeight = '120px';
                                }
                            }
                        });
                        
                        // Make headings more compact
                        container.querySelectorAll('h3, h4, h5').forEach(heading => {
                            heading.style.margin = '5px 0';
                            heading.style.fontSize = heading.tagName === 'H3' ? '16px' : 
                                                    heading.tagName === 'H4' ? '14px' : '12px';
                            
                            // Make headings on second page even smaller
                            if (heading.closest('#topChangesOverview') || heading.closest('#topChangingEntitiesSection')) {
                                heading.style.fontSize = heading.tagName === 'H3' ? '14px' : 
                                                        heading.tagName === 'H4' ? '12px' : '10px';
                                heading.style.margin = '2px 0';
                            }
                        });
                        
                        // Reduce card padding
                        container.querySelectorAll('.card, .card-body, .dashboard-card').forEach(card => {
                            card.style.padding = '8px';
                            card.style.marginBottom = '8px';
                            
                            // More aggressive reduction for second page
                            if (card.closest('#topChangesOverview') || card.closest('#topChangingEntitiesSection')) {
                                card.style.padding = '3px';
                                card.style.marginBottom = '3px';
                            }
                        });
                        
                        // Make tables more compact
                        container.querySelectorAll('table').forEach(table => {
                            table.style.fontSize = '9px';
                            table.querySelectorAll('th, td').forEach(cell => {
                                cell.style.padding = '3px';
                            });
                        });
                    };
                    
                    // Apply optimization
                    optimizeForPDF(contentClone);
                    
                    // Add page breaks to the PDF where needed
                    pdfContainer.querySelectorAll('.print-page-break').forEach(el => {
                        el.style.pageBreakBefore = 'always';
                        el.style.paddingTop = '10px';
                    });
                    
                    // Get tab name to use in the filename
                    const tabName = document.querySelector('.nav-link.active').textContent.trim().split(' ')[0];
                    const timestamp = new Date().toISOString().replace(/[:.]/g, '-').substring(0, 19);
                    const filename = `Orion_${tabName}_${timestamp}.pdf`;
                    
                    // Create a hidden container for PDF generation
                    const hiddenContainer = document.createElement('div');
                    hiddenContainer.id = 'hidden-pdf-container';
                    hiddenContainer.style.position = 'absolute';
                    hiddenContainer.style.left = '-9999px';
                    hiddenContainer.style.top = '0';
                    hiddenContainer.appendChild(pdfContainer);
                    document.body.appendChild(hiddenContainer);
                    
                    // Process all chart canvases in the PDF content and convert them to images
                    const chartCanvases = Array.from(contentClone.querySelectorAll('canvas'));
                    const chartPromises = chartCanvases.map(canvas => {
                        return new Promise((resolve) => {
                            const originalCanvas = document.getElementById(canvas.id);
                            if (!originalCanvas) {
                                resolve();
                                return;
                            }
                            
                            try {
                                // Create an image from the original canvas
                                const img = new Image();
                                img.onload = function() {
                                    // Replace canvas with image in clone
                                    const imgContainer = document.createElement('div');
                                    imgContainer.style.display = 'flex';
                                    imgContainer.style.justifyContent = 'center';
                                    imgContainer.style.alignItems = 'center';
                                    
                                    img.style.width = 'auto';
                                    img.style.maxWidth = '100%';
                                    img.style.maxHeight = '180px';
                                    
                                    // Check if this is a doughnut/pie chart and set aspect ratio
                                    if (canvas.id.includes('status') || canvas.id.includes('doughnut') || 
                                        canvas.parentElement.classList.contains('status-chart-column')) {
                                        img.style.width = '150px';
                                        img.style.height = '150px';
                                        img.style.aspectRatio = '1 / 1';
                                    }
                                    
                                    imgContainer.appendChild(img);
                                    canvas.parentNode.replaceChild(imgContainer, canvas);
                                    resolve();
                                };
                                img.onerror = function() {
                                    console.error('Failed to load chart image for', canvas.id);
                                    resolve();
                                };
                                img.src = originalCanvas.toDataURL('image/png');
                            } catch (e) {
                                console.error('Error creating image from canvas:', e);
                                resolve();
                            }
                        });
                    });
                    
                    // Wait for all chart canvas conversions to complete
                    Promise.all(chartPromises)
                        .then(() => {
                            // Add timeout to ensure rendering is complete
                            setTimeout(() => {
                                // Generate PDF using html2pdf
                                generatePDF(pdfContainer, filename, loadingToastId, hiddenContainer);
                            }, 1000);
                        })
                        .catch(error => {
                            console.error('Error processing charts:', error);
                            document.body.removeChild(hiddenContainer);
                            hideToast(loadingToastId);
                            showToast('Error preparing PDF: ' + error.message, 'error');
                        });
                } catch (innerError) {
                    console.error('Error in PDF preparation:', innerError);
                    hideToast(loadingToastId);
                    showToast('Error preparing PDF: ' + innerError.message, 'error');
                }
            }, 1000); // Wait 1 second for charts to render
        } catch (error) {
            console.error('Error exporting to PDF:', error);
            showToast('Error exporting to PDF: ' + error.message, 'error');
        }
    }
    
    // Function to generate PDF using html2pdf
    function generatePDF(pdfContainer, filename, loadingToastId, containerToRemove) {
        // Add custom CSS to optimize for PDF layout
        const style = document.createElement('style');
        style.textContent = `
            @media print {
                /* Overall structure */
                body, html {
                    margin: 0;
                    padding: 0;
                    font-size: 9pt !important;
                }
                .container {
                    width: 100% !important;
                    max-width: 100% !important;
                    padding: 0 !important;
                    margin: 0 !important;
                }
                
                /* Row and column layout */
                .row {
                    display: flex !important;
                    flex-wrap: wrap !important;
                    page-break-inside: avoid !important;
                    break-inside: avoid !important;
                    margin: 0 !important;
                    width: 100% !important;
                }
                
                /* Create a 2-column layout for key metrics on the same row */
                .row > .col-md-6 {
                    width: 50% !important;
                    flex: 0 0 50% !important;
                    max-width: 50% !important;
                    padding: 3px !important;
                }
                
                /* For smaller cards, go with 3 or 4 columns */
                .row > .col-md-4, .row > .col-md-3 {
                    width: 33% !important;
                    flex: 0 0 33% !important;
                    max-width: 33% !important;
                    padding: 3px !important;
                }
                
                /* For very small cards/elements */
                .col-sm-3, .col-sm-4, .col-3, .col-4 {
                    width: 25% !important;
                    flex: 0 0 25% !important;
                    max-width: 25% !important;
                    padding: 2px !important;
                }
                
                /* Chart and card sizing */
                .card, .chart-container, .dashboard-card {
                    page-break-inside: avoid !important;
                    break-inside: avoid !important;
                    margin-bottom: 5px !important;
                    border: 1px solid #ddd !important;
                    box-shadow: none !important;
                }
                
                /* Condensed cards */
                .card-body {
                    padding: 5px !important;
                }
                
                /* Special handling for chart containers */
                .chart-container {
                    height: auto !important;
                    max-height: 170px !important;
                    min-height: auto !important;
                }
                
                /* Maintain aspect ratio for canvas elements */
                canvas, img.chart-img {
                    max-height: 150px !important;
                    height: auto !important;
                    width: auto !important;
                    max-width: 100% !important;
                    object-fit: contain !important;
                    aspect-ratio: 1 / 1 !important; /* Force 1:1 aspect ratio for doughnut charts */
                }
                
                /* Status chart styling to keep proper proportions */
                .status-chart-column canvas,
                .status-chart-column img.chart-img {
                    aspect-ratio: 1 / 1 !important;
                    margin: 0 auto !important;
                    display: block !important;
                    width: 150px !important;
                    height: 150px !important;
                }
                
                /* Make status charts fit side by side */
                .status-charts-container .status-charts-row {
                    display: flex !important;
                    flex-direction: row !important;
                }
                .status-chart-column {
                    width: 50% !important;
                    flex: 0 0 50% !important;
                    padding: 2px !important;
                }
                
                /* Typography adjustments */
                h1 { font-size: 16pt !important; margin: 3px 0 !important; }
                h2 { font-size: 14pt !important; margin: 3px 0 !important; }
                h3 { font-size: 12pt !important; margin: 2px 0 !important; }
                h4 { font-size: 11pt !important; margin: 2px 0 !important; }
                h5 { font-size: 10pt !important; margin: 2px 0 !important; }
                p { margin-bottom: 2px !important; }
                
                /* Table adjustments */
                table {
                    font-size: 8pt !important;
                    width: 100% !important;
                    border-collapse: collapse !important;
                }
                th, td {
                    padding: 2px !important;
                }
                
                /* Hide unnecessary elements */
                .no-print, .nav-tabs, .filters-card, footer, .print-hide {
                    display: none !important;
                }
                
                /* Specific stats value sizing */
                .stats-value {
                    font-size: 16pt !important;
                    margin: 0 !important;
                }
                .stats-label {
                    font-size: 8pt !important;
                    margin: 0 !important;
                }
                .compare-value {
                    font-size: 8pt !important;
                    margin: 0 !important;
                }
                
                /* Page Break settings */
                .print-page-break {
                    page-break-before: always !important;
                    break-before: page !important;
                    display: block !important;
                    height: 5px !important; /* Small height to avoid extra space */
                    margin-top: 10px !important;
                }

                /* Overview specific optimizations */
                #topChangesOverview {
                    page-break-before: always !important;
                    break-before: page !important;
                    padding-top: 8px !important;
                }
                
                /* Keep Top Changes and Top Changing Entities together */
                #topChangesOverview,
                #topChangingEntitiesSection {
                    page-break-inside: avoid !important;
                    break-inside: avoid !important;
                }
                
                /* Remove the automatic page break before Top Changing Entities */
                #topChangingEntitiesSection {
                    page-break-before: avoid !important;
                    break-before: avoid !important;
                }
                
                /* Make the summary, status chart sections, and division chart stay on first page */
                #operatorSummary, 
                #vehicleSummary,
                .status-charts-container, 
                .division-chart-container {
                    page-break-inside: avoid !important;
                    break-inside: avoid !important;
                }

                /* Group the summary cards and division chart to stay together */
                #overview > .row:nth-child(1),
                #overview > .row:nth-child(2),
                #overview > .row:nth-child(3) {
                    page-break-after: avoid !important;
                    break-after: avoid !important;
                }

                /* Apply more condensed styles to elements on the second page */
                #topChangesOverview,
                #topChangingEntitiesSection {
                    padding: 0 !important;
                    margin: 0 !important;
                }
                
                /* Make all cards more compact on second page */
                #topChangesOverview .card,
                #topChangingEntitiesSection .card,
                #topChangesOverview .dashboard-card,
                #topChangingEntitiesSection .dashboard-card {
                    margin-bottom: 2px !important;
                    padding: 4px !important;
                }
                
                /* Reduce spacing around titles */
                #topChangesOverview h4,
                #topChangingEntitiesSection h4 {
                    margin: 0 0 2px 0 !important;
                    font-size: 10pt !important;
                }
                
                /* Shrink card body padding */
                #topChangesOverview .card-body,
                #topChangingEntitiesSection .card-body {
                    padding: 2px !important;
                }
                
                /* Reduce tab content spacing */
                #topChangingEntitiesSection .tab-content {
                    padding: 0 !important;
                }
                
                /* Make tabs more compact */
                #topChangingEntitiesSection .nav-tabs {
                    margin-bottom: 2px !important;
                }
                
                #topChangingEntitiesSection .nav-link {
                    padding: 2px 5px !important;
                    font-size: 8pt !important;
                }
                
                /* Remove margins from content containers */
                #topChangesOverview .row,
                #topChangingEntitiesSection .row {
                    margin: 0 !important;
                }
                
                /* Use a more compact layout for Top Changes section */
                #topChangesOverview .col-md-3 {
                    width: 25% !important;
                    padding: 2px !important;
                }
                
                /* Reduce list item spacing */
                #topChangesOverview .d-flex,
                #topChangingEntitiesSection .d-flex {
                    margin-bottom: 1px !important;
                    font-size: 7pt !important;
                }

                /* Specifically target dashboard cards in Top Changes section */
                #topChangesOverview > .dashboard-card {
                    padding: 2px !important;
                    margin: 0 !important;
                }
                
                /* Remove spacing between title and content in Top Changes */
                #topChangesOverview h4 {
                    margin: 0 !important;
                    padding: 0 !important;
                    font-size: 10pt !important;
                    line-height: 1 !important;
                }
                
                /* Ensure Top Changes row has almost no vertical space */
                #topChangesOverview > .row {
                    margin-top: 0 !important;
                    padding-top: 0 !important;
                }
                
                /* Make sure the contents of Top Changes Overview appear right after the title */
                #topChangesOverview > .dashboard-card > .row {
                    margin-top: 0 !important;
                }
            }
        `;
        pdfContainer.appendChild(style);
        
        // Configure PDF options
        const options = {
            margin: [3, 4, 4, 4], // Minimal margins [top, right, bottom, left]
            filename: filename,
            image: { type: 'jpeg', quality: 0.98 },
            html2canvas: { 
                scale: 2,
                useCORS: true,
                allowTaint: true,
                foreignObjectRendering: false,
                logging: false
            },
            jsPDF: { 
                unit: 'mm', 
                format: 'a4', 
                orientation: 'portrait',
                compress: true,
                hotfixes: ['px_scaling']
            },
            pagebreak: { 
                mode: ['avoid-all', 'css', 'legacy'],
                before: ['#topChangesOverview'], // Only force page break before Top Changes section
                avoid: [
                    '.row', 
                    '.chart-container', 
                    '.card', 
                    '.dashboard-card', 
                    'canvas', 
                    'table', 
                    'h4', 
                    '.status-charts-container', 
                    '.division-chart-container',
                    '#topChangingEntitiesSection' // Keep top changing entities with top changes
                ]
            }
        };
        
        // Generate PDF using html2pdf
        html2pdf()
            .from(pdfContainer)
            .set(options)
            .save()
            .then(() => {
                // Clean up
                if (containerToRemove && document.body.contains(containerToRemove)) {
                    document.body.removeChild(containerToRemove);
                }
                hideToast(loadingToastId);
                showToast(`PDF "${filename}" has been downloaded`, 'success');
            })
            .catch(error => {
                console.error('Error generating PDF:', error);
                if (containerToRemove && document.body.contains(containerToRemove)) {
                    document.body.removeChild(containerToRemove);
                }
                hideToast(loadingToastId);
                showToast('Error generating PDF: ' + error.message, 'error');
            });
    }
    
    // Helper function to check if html2pdf is available
    function checkPdfLibrary() {
        return typeof html2pdf !== 'undefined';
    }
    
    // Expose the exportToPDF function to global scope
    window.exportToPDF = exportToPDF;
    
    // Attach event listener to the download PDF button
    document.addEventListener('DOMContentLoaded', function() {
        const downloadPdfBtn = document.getElementById('downloadPdfBtn');
        if (downloadPdfBtn) {
            // First, clone the button to remove all existing event listeners
            const newButton = downloadPdfBtn.cloneNode(true);
            downloadPdfBtn.parentNode.replaceChild(newButton, downloadPdfBtn);
            
            // Set up the new button with our event listener
            newButton.innerHTML = '<i class="fas fa-file-pdf me-2"></i>Download PDF';
            newButton.title = 'Download the current tab as PDF';
            
            // Check if html2pdf is loaded before attaching event listener
            if (checkPdfLibrary()) {
                newButton.addEventListener('click', exportToPDF);
                console.log('PDF export button ready');
            } else {
                console.error('PDF Export library (html2pdf) not loaded');
                newButton.addEventListener('click', function() {
                    showToast('PDF Export unavailable: html2pdf.js is not loaded', 'error');
                });
            }
        }
    });
})(); 