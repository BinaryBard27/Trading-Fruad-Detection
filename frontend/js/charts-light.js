/**
 * TradeSentinel - Charts (Light Theme)
 * Chart.js configurations optimized for light theme
 */

// Chart.js global defaults for light theme
Chart.defaults.color = '#6b7280';
Chart.defaults.borderColor = '#e5e7eb';
Chart.defaults.font.family = 'Inter, -apple-system, BlinkMacSystemFont, sans-serif';
Chart.defaults.font.size = 12;
Chart.defaults.responsive = true;
Chart.defaults.maintainAspectRatio = false;

// Light theme color palette
const ChartColors = {
    // Primary (Cloudflare Orange)
    primary: '#f6821f',
    primaryLight: 'rgba(246, 130, 31, 0.2)',
    primaryGlow: 'rgba(246, 130, 31, 0.4)',

    // Accent colors
    blue: '#2563eb',
    blueLight: 'rgba(37, 99, 235, 0.2)',
    purple: '#7c3aed',
    purpleLight: 'rgba(124, 58, 237, 0.2)',

    // Status colors
    success: '#059669',
    successLight: 'rgba(5, 150, 105, 0.2)',
    warning: '#d97706',
    warningLight: 'rgba(217, 119, 6, 0.2)',
    danger: '#dc2626',
    dangerLight: 'rgba(220, 38, 38, 0.2)',

    // Alert levels
    alertCritical: '#dc2626',
    alertHigh: '#ea580c',
    alertMedium: '#ca8a04',
    alertLow: '#16a34a',

    // Grays
    gray: '#6b7280',
    grayLight: '#f3f4f6',
    border: '#e5e7eb',

    // Gradients
    gradients: {
        primary: ['#f6821f', '#ff6b00'],
        blue: ['#2563eb', '#1d4ed8']
    }
};

// Tooltip configuration
const tooltipConfig = {
    backgroundColor: '#1f2937',
    titleColor: '#ffffff',
    bodyColor: '#d1d5db',
    borderColor: 'rgba(255, 255, 255, 0.1)',
    borderWidth: 1,
    padding: 12,
    cornerRadius: 8,
    displayColors: true,
    boxPadding: 4
};

// Chart instances
let chartInstances = {
    trends: null,
    alerts: null
};

// ==================== Trends Line Chart ====================
function initTrendsChart(data = []) {
    const ctx = document.getElementById('trendsChart');
    if (!ctx) return null;

    if (chartInstances.trends) {
        chartInstances.trends.destroy();
    }

    const labels = data.map(d => formatChartDate(d.date));
    const totalTrades = data.map(d => d.total_trades || 0);
    const fraudTrades = data.map(d => d.fraudulent_trades || 0);

    const ctxCanvas = ctx.getContext('2d');

    // Gradient for primary line
    const gradientPrimary = ctxCanvas.createLinearGradient(0, 0, 0, 280);
    gradientPrimary.addColorStop(0, ChartColors.primaryLight);
    gradientPrimary.addColorStop(1, 'rgba(246, 130, 31, 0.01)');

    // Gradient for danger line
    const gradientDanger = ctxCanvas.createLinearGradient(0, 0, 0, 280);
    gradientDanger.addColorStop(0, ChartColors.dangerLight);
    gradientDanger.addColorStop(1, 'rgba(220, 38, 38, 0.01)');

    chartInstances.trends = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Total Trades',
                    data: totalTrades,
                    borderColor: ChartColors.primary,
                    backgroundColor: gradientPrimary,
                    fill: true,
                    tension: 0.4,
                    borderWidth: 2,
                    pointRadius: 0,
                    pointHoverRadius: 6,
                    pointHoverBorderWidth: 2,
                    pointHoverBackgroundColor: ChartColors.primary,
                    pointHoverBorderColor: '#ffffff'
                },
                {
                    label: 'Fraudulent',
                    data: fraudTrades,
                    borderColor: ChartColors.danger,
                    backgroundColor: gradientDanger,
                    fill: true,
                    tension: 0.4,
                    borderWidth: 2,
                    pointRadius: 0,
                    pointHoverRadius: 6,
                    pointHoverBorderWidth: 2,
                    pointHoverBackgroundColor: ChartColors.danger,
                    pointHoverBorderColor: '#ffffff'
                }
            ]
        },
        options: {
            interaction: {
                mode: 'index',
                intersect: false
            },
            plugins: {
                legend: {
                    position: 'top',
                    align: 'end',
                    labels: {
                        boxWidth: 12,
                        boxHeight: 12,
                        borderRadius: 3,
                        useBorderRadius: true,
                        padding: 20,
                        font: {
                            size: 12,
                            weight: 500
                        }
                    }
                },
                tooltip: {
                    ...tooltipConfig,
                    callbacks: {
                        title: (items) => `Date: ${items[0].label}`,
                        label: (context) => {
                            const value = context.raw.toLocaleString();
                            return `${context.dataset.label}: ${value}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        maxTicksLimit: 7,
                        font: {
                            size: 11
                        }
                    }
                },
                y: {
                    grid: {
                        color: '#f3f4f6',
                        drawBorder: false
                    },
                    beginAtZero: true,
                    ticks: {
                        precision: 0,
                        font: {
                            size: 11
                        }
                    }
                }
            },
            animation: {
                duration: 750,
                easing: 'easeOutQuart'
            }
        }
    });

    return chartInstances.trends;
}

// ==================== Alerts Doughnut Chart ====================
function initAlertsChart(data = { critical: 0, high: 0, medium: 0, low: 0 }) {
    const ctx = document.getElementById('alertsChart');
    if (!ctx) return null;

    if (chartInstances.alerts) {
        chartInstances.alerts.destroy();
    }

    const chartData = [
        data.critical || 0,
        data.high || 0,
        data.medium || 0,
        data.low || 0
    ];

    const hasData = chartData.some(v => v > 0);

    chartInstances.alerts = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Critical', 'High', 'Medium', 'Low'],
            datasets: [{
                data: hasData ? chartData : [1, 1, 1, 1],
                backgroundColor: hasData ? [
                    ChartColors.alertCritical,
                    ChartColors.alertHigh,
                    ChartColors.alertMedium,
                    ChartColors.alertLow
                ] : [
                    '#e5e7eb',
                    '#e5e7eb',
                    '#e5e7eb',
                    '#e5e7eb'
                ],
                borderWidth: 0,
                hoverOffset: 10,
                hoverBorderWidth: 2,
                hoverBorderColor: '#ffffff'
            }]
        },
        options: {
            cutout: '72%',
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    ...tooltipConfig,
                    enabled: hasData,
                    callbacks: {
                        label: (context) => {
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = total > 0 ? ((context.raw / total) * 100).toFixed(1) : 0;
                            return `${context.label}: ${context.raw} (${percentage}%)`;
                        }
                    }
                }
            },
            animation: {
                animateRotate: true,
                animateScale: true,
                duration: 750
            }
        }
    });

    // Update legend
    updateAlertsLegend(data);

    // Add center text
    addDoughnutCenterText(ctx, hasData ? chartData.reduce((a, b) => a + b, 0) : 0);

    return chartInstances.alerts;
}

function updateAlertsLegend(data) {
    const container = document.getElementById('alertsLegend');
    if (!container) return;

    const levels = [
        { key: 'critical', label: 'Critical', color: ChartColors.alertCritical },
        { key: 'high', label: 'High', color: ChartColors.alertHigh },
        { key: 'medium', label: 'Medium', color: ChartColors.alertMedium },
        { key: 'low', label: 'Low', color: ChartColors.alertLow }
    ];

    container.innerHTML = levels.map(level => `
        <div class="legend-item">
            <span class="legend-dot" style="background: ${level.color}"></span>
            <span>${level.label}: ${data[level.key] || 0}</span>
        </div>
    `).join('');
}

function addDoughnutCenterText(canvas, total) {
    const parent = canvas.parentElement;
    let centerText = parent.querySelector('.doughnut-center');

    if (!centerText) {
        centerText = document.createElement('div');
        centerText.className = 'doughnut-center';
        centerText.style.cssText = `
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            text-align: center;
            pointer-events: none;
        `;
        parent.style.position = 'relative';
        parent.appendChild(centerText);
    }

    centerText.innerHTML = `
        <div style="font-size: 2rem; font-weight: 700; color: #1f2937;">${total}</div>
        <div style="font-size: 0.75rem; color: #6b7280; text-transform: uppercase;">Total Alerts</div>
    `;
}

// ==================== Risk Score Gauge ====================
function updateRiskGauge(score) {
    const gauge = document.getElementById('riskGauge');
    const value = document.getElementById('riskValue');

    if (!gauge || !value) return;

    const normalizedScore = Math.min(Math.max(score, 0), 100);
    value.textContent = Math.round(normalizedScore);

    let color;
    if (normalizedScore >= 80) {
        color = ChartColors.alertCritical;
    } else if (normalizedScore >= 60) {
        color = ChartColors.alertHigh;
    } else if (normalizedScore >= 40) {
        color = ChartColors.alertMedium;
    } else {
        color = ChartColors.alertLow;
    }

    const degrees = normalizedScore * 3.6;
    gauge.style.background = `conic-gradient(
        ${color} 0deg,
        ${color} ${degrees}deg,
        #e5e7eb ${degrees}deg,
        #e5e7eb 360deg
    )`;

    value.style.color = color;
}

// ==================== Utility Functions ====================
function formatChartDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

function destroyAllCharts() {
    Object.values(chartInstances).forEach(chart => {
        if (chart) chart.destroy();
    });
    chartInstances = { trends: null, alerts: null };
}

// Export chart functions
const chartFunctions = {
    initTrendsChart,
    initAlertsChart,
    updateRiskGauge,
    updateAlertsLegend,
    destroyAllCharts,
    colors: ChartColors,
    chartInstances
};

window.chartFunctions = chartFunctions;
window.ChartColors = ChartColors;
