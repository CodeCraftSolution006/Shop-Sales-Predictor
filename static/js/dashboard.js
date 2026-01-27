/**
 * APEX DASHBOARD ENGINE - v2.0 Global Analytics
 */

// Global Chart Config
Chart.defaults.color = '#94a3b8';
Chart.defaults.font.family = "'Outfit', sans-serif";
Chart.defaults.font.size = 11;

let revenueChartInstance;
let distributionChartInstance;
let miniChartInstances = [];

async function initDashboard(datasetId) {
    const mainCanvas = document.getElementById('mainRevenueChart');
    if (!mainCanvas) {
        console.log("No dashboard active. Waiting for ingestion selection.");
        return;
    }
    const ctxMain = mainCanvas.getContext('2d');

    window.setEngineLoading(true);

    // Initialize Main Chart
    revenueChartInstance = new Chart(ctxMain, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'Recorded Flux',
                    data: [],
                    borderColor: '#00d4aa',
                    backgroundColor: createGradient(ctxMain, 'rgba(0, 212, 170, 0.1)'),
                    fill: true,
                    tension: 0.45,
                    borderWidth: 3,
                    pointRadius: 0,
                    pointHoverRadius: 6,
                    pointHoverBackgroundColor: '#00d4aa',
                    pointHoverBorderColor: '#fff',
                    pointHoverBorderWidth: 2
                },
                {
                    label: 'Engine Projection',
                    data: [],
                    borderColor: '#0ea5e9',
                    backgroundColor: createGradient(ctxMain, 'rgba(14, 165, 233, 0.05)'),
                    fill: true,
                    tension: 0.45,
                    borderWidth: 2,
                    borderDash: [5, 5],
                    pointRadius: 0
                }
            ]
        },
        options: getChartOptions()
    });

    // Initialize Mini Charts
    initMiniGraphs();
    initDistributionChart();

    // Data Sync
    await syncDashboardData(datasetId);
    window.setEngineLoading(false);
}

async function syncDashboardData(datasetId, period = '30d') {
    if (!datasetId && window.currentDatasetId) datasetId = window.currentDatasetId;
    if (!datasetId) return;

    window.setEngineLoading(true);

    try {
        const response = await fetch(`/api/stats/summary?dataset_id=${datasetId}&period=${period}`);
        const data = await response.json();

        // Update Stats
        const revEl = document.getElementById('stat-total-revenue');
        if (revEl) {
            revEl.innerText = window.formatPrice(data.total_revenue);
            revEl.classList.add('animate-up');
        }

        const subtitle = document.getElementById('revenue-subtitle');
        if (subtitle) {
            const timeLabels = { '7d': 'Last 7 Cycles', '30d': 'Monthly Analysis', '90d': 'Quarterly Benchmark' };
            subtitle.innerText = `Indexing: ${timeLabels[period] || 'Monthly Analysis'}`;
        }

        // Update Chart
        if (data.main_chart && data.main_chart.labels.length > 0) {
            revenueChartInstance.data.labels = data.main_chart.labels;
            revenueChartInstance.data.datasets[0].data = data.main_chart.data;

            // Sync actual forecast from API
            await syncGlobalForecast(datasetId, period);
        }

        // Update Distribution Chart
        if (data.top_data && distributionChartInstance) {
            distributionChartInstance.data.datasets[0].data = data.top_data.values;
            distributionChartInstance.data.labels = data.top_data.labels;
            distributionChartInstance.update();

            // Update Share Bar Metrics
            const total = data.top_data.values.reduce((a, b) => a + b, 0);
            if (total > 0) {
                const topVal = data.top_data.values[0];
                const share = Math.round((topVal / total) * 100);

                const shareText = document.getElementById('dominant-stream-text');
                const shareBar = document.getElementById('dominant-stream-bar');
                const shareVal = document.getElementById('dominant-stream-value');

                if (shareText) shareText.innerText = data.top_data.labels[0];
                if (shareBar) shareBar.style.width = `${share}%`;
                if (shareVal) shareVal.innerText = `${share}%`;
            }
        }

        // Update Mini Charts with a slice of data
        if (data.main_chart.data.length > 0) {
            miniChartInstances.forEach((chart, i) => {
                const slice = data.main_chart.data.slice(-(6 + i * 2));
                chart.data.datasets[0].data = slice;
                chart.data.labels = new Array(slice.length).fill('');
                chart.update();
            });
        }
        window.setEngineLoading(false);
    } catch (err) {
        window.setEngineLoading(false);
        window.showNotification("Critical failure during data synchronization. Please verify engine status.", "Sync Error", "error");
    }
}

async function syncGlobalForecast(datasetId, period = '7d') {
    try {
        const response = await fetch(`/api/forecast/global?dataset_id=${datasetId}&period=${period}`);
        const data = await response.json();

        if (data.length > 0) {
            const recordedLen = revenueChartInstance.data.datasets[0].data.length;
            const currentLabels = [...revenueChartInstance.data.labels];
            const newLabels = data.map(d => {
                const dt = new Date(d.date);
                return dt.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
            });

            revenueChartInstance.data.labels = [...currentLabels, ...newLabels];
            const alignedForecast = new Array(recordedLen - 1).fill(null);

            if (recordedLen > 0) {
                alignedForecast.push(revenueChartInstance.data.datasets[0].data[recordedLen - 1]);
            }

            const finalForecast = [...alignedForecast, ...data.map(d => d.value)];
            revenueChartInstance.data.datasets[1].data = finalForecast;
            revenueChartInstance.update();
        }
    } catch (err) {
        console.error("Global Forecast Failure:", err);
    }
}

function updateMainChartPeriod(period, evt) {
    if (evt) {
        evt.preventDefault();
        const btns = document.querySelectorAll('.period-filter-item');
        btns.forEach(b => {
            b.classList.remove('bg-teal-400/10', 'text-teal-400');
            b.classList.add('text-slate-400');
        });
        evt.currentTarget.classList.add('bg-teal-400/10', 'text-teal-400');
        evt.currentTarget.classList.remove('text-slate-400');
    }
    syncDashboardData(window.currentDatasetId, period);
}

// Helpers
function createGradient(ctx, color) {
    const gradient = ctx.createLinearGradient(0, 0, 0, 400);
    gradient.addColorStop(0, color);
    gradient.addColorStop(1, 'rgba(0,0,0,0)');
    return gradient;
}

function getChartOptions() {
    return {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: { display: false },
            tooltip: {
                backgroundColor: 'rgba(2, 6, 23, 0.9)',
                borderColor: 'rgba(255, 255, 255, 0.1)',
                borderWidth: 1,
                padding: 12,
                titleFont: { size: 10, weight: 'bold' },
                bodyFont: { size: 12 },
                cornerRadius: 8,
                displayColors: false,
                callbacks: {
                    label: function (context) {
                        return 'Value: ' + window.formatPrice(context.parsed.y);
                    }
                }
            }
        },
        scales: {
            x: {
                grid: { display: false },
                ticks: { color: '#475569', font: { size: 10 } }
            },
            y: {
                grid: { color: 'rgba(255,255,255,0.03)' },
                ticks: {
                    color: '#475569',
                    font: { size: 10 },
                    callback: v => window.formatPrice(v)
                }
            }
        }
    };
}

function initMiniGraphs() {
    ['miniChart1', 'miniChart2'].forEach((id, idx) => {
        const ctx = document.getElementById(id)?.getContext('2d');
        if (!ctx) return;
        const chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: Array(10).fill(''),
                datasets: [{
                    data: [],
                    borderColor: idx === 0 ? '#00d4aa' : '#0ea5e9',
                    borderWidth: 2,
                    pointRadius: 0,
                    tension: 0.4,
                    fill: false
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { x: { display: false }, y: { display: false } }
            }
        });
        miniChartInstances.push(chart);
    });
}

function initDistributionChart() {
    const ctx = document.getElementById('distributionChart')?.getContext('2d');
    if (!ctx) return;
    distributionChartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            datasets: [{
                data: [0, 0],
                backgroundColor: ['#00d4aa', '#0ea5e9', '#8b5cf6', '#3b82f6', '#ec4899'],
                borderWidth: 0,
                cutout: '80%',
                borderRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } }
        }
    });
}

function filterProductTable() {
    const q = document.getElementById('tableSearch').value.toLowerCase();
    const rows = document.querySelectorAll('#productTable tbody tr');
    rows.forEach(r => {
        const text = r.innerText.toLowerCase();
        r.style.display = text.includes(q) ? '' : 'none';
    });
}
