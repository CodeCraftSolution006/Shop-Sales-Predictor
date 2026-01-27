/**
 * APEX PRODUCT ENGINE - High Precision Forecasts
 */

let forecastChart;
let historyDates = [];
let historyValues = [];
let currentForecastValues = [];

async function initProductPage(name, datasetId) {
    const dataContainer = document.getElementById('productForecastData');
    if (!dataContainer) return;

    historyDates = JSON.parse(dataContainer.dataset.dates || '[]');
    historyValues = JSON.parse(dataContainer.dataset.values || '[]');

    initForecastChart();

    // Initial load: 30 days (Non-blocking for better perceived performance)
    loadForecast('30d', null, name, datasetId);

    // Dynamic Price Comparison Controller initialization
    const baseInput = document.getElementById('base-price-input');
    const targetInput = document.getElementById('target-price-input');

    // Set currency symbols
    const symbol = (window.CURRENCY_MAP && window.currentCurrency) ? window.CURRENCY_MAP[window.currentCurrency].symbol : '$';
    const s1 = document.getElementById('base-currency-symbol');
    const s2 = document.getElementById('target-currency-symbol');
    if (s1) s1.innerText = symbol;
    if (s2) s2.innerText = symbol;

    const computeScenario = () => {
        const base = parseFloat(baseInput.value);
        const target = parseFloat(targetInput.value);

        if (!isNaN(base) && !isNaN(target) && base > 0) {
            const diffPercent = ((target - base) / base) * 100;
            const multiplier = target / base;

            document.getElementById('price-delta-percent').innerText = (diffPercent >= 0 ? '+' : '') + diffPercent.toFixed(1) + '%';
            document.getElementById('price-delta-percent').className = diffPercent >= 0 ? 'text-xl font-black text-teal-400' : 'text-xl font-black text-rose-400';

            updateScenarioUI(multiplier);
        } else {
            document.getElementById('price-delta-percent').innerText = '0%';
            document.getElementById('price-delta-percent').className = 'text-xl font-black text-white';
            updateScenarioUI(1);
        }
    };

    if (baseInput) baseInput.addEventListener('input', computeScenario);
    if (targetInput) targetInput.addEventListener('input', computeScenario);
}

function initForecastChart() {
    const ctx = document.getElementById('forecastChart')?.getContext('2d');
    if (!ctx) return;

    forecastChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: historyDates,
            datasets: [
                {
                    label: 'Historical Data',
                    data: historyValues,
                    borderColor: '#8b5cf6',
                    backgroundColor: 'rgba(139, 92, 246, 0.05)',
                    fill: true,
                    tension: 0.4,
                    borderWidth: 3,
                    pointRadius: 0
                },
                {
                    label: 'AI Forecast',
                    data: [],
                    borderColor: '#00d4aa',
                    backgroundColor: 'rgba(0, 212, 170, 0.1)',
                    fill: true,
                    tension: 0.4,
                    borderWidth: 4,
                    borderDash: [5, 5],
                    pointRadius: 4,
                    pointBackgroundColor: '#00d4aa',
                    pointBorderColor: '#fff',
                    pointBorderWidth: 2
                },
                {
                    label: 'Price Strategy Analysis',
                    data: [],
                    borderColor: '#fbbf24',
                    backgroundColor: 'rgba(251, 191, 36, 0.05)',
                    fill: false,
                    tension: 0.4,
                    borderWidth: 2,
                    borderDash: [2, 2],
                    pointRadius: 3,
                    hidden: true
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    align: 'end',
                    labels: { color: '#94a3b8', font: { weight: 'bold' }, usePointStyle: true }
                },
                tooltip: {
                    backgroundColor: '#020617',
                    padding: 12,
                    displayColors: true,
                    usePointStyle: true,
                    callbacks: {
                        label: function (context) {
                            return context.dataset.label + ': ' + window.formatPrice(context.parsed.y);
                        }
                    }
                }
            },
            scales: {
                x: { grid: { display: false }, ticks: { color: '#64748b' } },
                y: { grid: { color: 'rgba(255,255,255,0.02)' }, ticks: { color: '#64748b' } }
            }
        }
    });

    if (historyValues.length > 0) {
        const avg = historyValues.reduce((a, b) => a + b, 0) / historyValues.length;
        const avgEl = document.getElementById('avg-rev');
        if (avgEl) avgEl.innerText = window.formatPrice(avg);
    }
}

async function loadForecast(period, evt, nameArg, datasetIdArg = '') {
    const name = nameArg || window.productName;
    const datasetId = datasetIdArg || window.productDatasetId;

    window.setEngineLoading(true);

    if (evt) {
        const btns = document.querySelectorAll('.period-btn');
        btns.forEach(b => {
            b.classList.remove('bg-teal-400/10', 'text-teal-400', 'border', 'border-teal-400/20', 'shadow-lg', 'shadow-teal-500/10');
            b.classList.add('text-slate-400');
        });
        evt.currentTarget.classList.add('bg-teal-400/10', 'text-teal-400', 'border', 'border-teal-400/20', 'shadow-lg', 'shadow-teal-500/10');
        evt.currentTarget.classList.remove('text-slate-400');
    }

    try {
        const response = await fetch(`/api/forecast/${encodeURIComponent(name)}?period=${period}&dataset_id=${datasetId}`);
        const data = await response.json();

        const forecastDates = data.map(d => d.date);
        currentForecastValues = data.map(d => d.value);

        const combinedLabels = [...historyDates, ...forecastDates];
        const alignedForecast = new Array(historyDates.length).fill(null).concat(currentForecastValues);

        if (historyValues.length > 0) {
            alignedForecast[historyDates.length - 1] = historyValues[historyValues.length - 1];
        }

        if (forecastChart) {
            forecastChart.data.labels = combinedLabels;
            forecastChart.data.datasets[1].data = alignedForecast;

            // Sync scenario if active
            const baseInput = document.getElementById('base-price-input');
            const targetInput = document.getElementById('target-price-input');
            if (baseInput && targetInput) {
                const base = parseFloat(baseInput.value);
                const target = parseFloat(targetInput.value);
                if (!isNaN(base) && !isNaN(target) && base > 0) {
                    updateScenarioUI(target / base, false);
                }
            }

            forecastChart.update('active');
        }

    } catch (err) {
        window.showNotification("Predictive AI failed to generate vector maps. Retrying...", "Calculation Error", "error");
    } finally {
        window.setEngineLoading(false);
    }
}

function updateScenarioUI(multiplier, shouldUpdateChart = true) {
    if (!forecastChart || currentForecastValues.length === 0) return;

    const scenarioValues = currentForecastValues.map(v => v * multiplier);
    const alignedScenario = new Array(historyDates.length).fill(null).concat(scenarioValues);

    if (historyValues.length > 0) {
        alignedScenario[historyDates.length - 1] = historyValues[historyValues.length - 1];
    }

    forecastChart.data.datasets[2].data = alignedScenario;
    forecastChart.data.datasets[2].hidden = (multiplier === 1);

    if (shouldUpdateChart) {
        forecastChart.update('none');
    }

    const totalSimulated = scenarioValues.reduce((a, b) => a + b, 0);
    const totalOriginal = currentForecastValues.reduce((a, b) => a + b, 0);
    const diff = totalSimulated - totalOriginal;

    const impactEl = document.getElementById('scenario-impact-value');
    if (impactEl) {
        impactEl.innerText = (diff >= 0 ? '+' : '') + window.formatPrice(Math.abs(diff));
        if (diff < 0) impactEl.innerText = '-' + impactEl.innerText;
        impactEl.className = diff >= 0 ? 'text-xl font-black text-teal-400' : 'text-xl font-black text-rose-400';
    }
}
