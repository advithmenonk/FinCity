// Function to get data from your Flask backend
async function fetchTransactionData() {
    // Replace with your Flask API endpoint
    const response = await fetch('http://127.0.0.1:5000/api/data');
    const data = await response.json();
    return data;
}

// Function to transform backend data for Chart.js and apply multi-building logic
function processDataForChart(data) {
    const labels = [];
    const spendingData = [];
    const colors = {
        'Housing': '#2E5A8E',
        'Groceries': '#3E8E2E',
        'Transport': '#8E2E2E',
        'Utilities': '#6E2E8E',
        'Savings': '#7C6E2E'
    };
    
    // Check if debt exists and add a special "cloud" data point
    const debtData = { x: 0, y: 0, pointStyle: 'triangle', rotation: 180 }; // This is just a placeholder, actual cloud rendering will be different.
    if (data.debt_total > 0) {
        // You'll need to figure out how to represent clouds. A simple solution is a separate chart series.
    }

    // Process spending to create buildings
    data.spending_by_category.forEach(item => {
        // Here's the multi-building logic
        if (item.total_spent > 1000) { // Threshold for multi-building
            const numBuildings = Math.ceil(item.total_spent / 1000);
            for (let i = 0; i < numBuildings; i++) {
                labels.push(`${item.category} ${i + 1}`);
                spendingData.push(1000); // Or the remainder for the last one
            }
        } else {
            labels.push(item.category);
            spendingData.push(item.total_spent);
        }
    });

    return { labels, spendingData, colors };
}

// Function to render the Chart.js visualization
async function renderChart() {
    const rawData = await fetchTransactionData();
    const processedData = processDataForChart(rawData);
    
    const ctx = document.getElementById('cityChart').getContext('2d');
    
    // Custom Chart.js Plugin to draw clouds
    const cloudPlugin = {
        id: 'cloudPlugin',
        afterDraw(chart) {
            const ctx = chart.ctx;
            const meta = chart.getDatasetMeta(0);
            const { scales: { x, y } } = chart;
            
            // This is the simplified cloud logic. 
            // For the image, you would need to draw an SVG or use a more complex plugin.
            if (rawData.debt_total > 0) {
                const cloudImage = new Image();
                cloudImage.src = 'cloud-image.png'; // You need to have this image
                ctx.drawImage(cloudImage, x.getPixelForValue(0), y.getPixelForValue(rawData.debt_total), 100, 100);
            }
        }
    };

    const myChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: processedData.labels,
            datasets: [{
                label: 'Spending',
                data: processedData.spendingData,
                backgroundColor: processedData.spendingData.map(val => {
                    // Assign colors based on category from processedData.labels
                    const category = processedData.labels.find(label => label.startsWith(label.split(' ')[0]));
                    return processedData.colors[category.split(' ')[0]];
                }),
            }]
        },
        options: {
            // ... (options for scales, tooltips, etc.)
        },
        plugins: [cloudPlugin]
    });
}

// Call the function to start the process
renderChart();