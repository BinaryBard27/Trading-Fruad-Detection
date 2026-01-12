/**
 * TradeSentinel - Charts Module
 * Advanced Chart.js configurations and visualization utilities
 */

// ==================== Chart.js Global Configuration ====================
Chart.defaults.color = '#94a3b8';
Chart.defaults.borderColor = 'rgba(255, 255, 255, 0.08)';
Chart.defaults.font.family = 'Inter, -apple-system, BlinkMacSystemFont, sans-serif';
Chart.defaults.font.size = 12;
Chart.defaults.responsive = true;
Chart.defaults.maintainAspectRatio = false;

// ==================== Color Palette ====================
const ChartColors = {
    // Primary palette
    primary: '#6366f1',
    primaryLight: 'rgba(99, 102, 241, 0.2)',
    primaryGlow: 'rgba(99, 102, 241, 0.4)',

    // Accent colors
    cyan: '#06b6d4',
    cyanLight: 'rgba(6, 182, 212, 0.2)',
    purple: '#a855f7',
    purpleLight: 'rgba(168, 85, 247, 0.2)',
    pink: '#ec4899',
    pinkLight: 'rgba(236, 72, 153, 0.2)',

    // Status colors
    success: '#10b981',
    successLight: 'rgba(16, 185, 129, 0.2)',
    warning: '#f59e0b',
    warningLight: 'rgba(245, 158, 11, 0.2)',
    danger: '#ef4444',
    dangerLight: 'rgba(239, 68, 68, 0.2)',
    info: '#3b82f6',
    infoLight: 'rgba(59, 130, 246, 0.2)',

    // Alert levels
    alertCritical: '#ef4444',
    alertHigh: '#f97316',
    alertMedium: '#eab308',
    alertLow: '#22c55e',

    // Background
    bgCard: 'rgba(26, 26, 36, 0.8)',
    bgTertiary: '#1a1a24',
    gridLine: 'rgba(255, 255, 255, 0.05)',

    // Gradients
    gradients: {
        primary: ['#6366f1', '#a855f7'],
        cyan: ['#06b6d4', '#3b82f6'],
        danger: ['#ef4444', '#f97316'],
        success: ['#10b981', '#22c55e']
    }
};

// ==================== Tooltip Configuration ====================
const tooltipConfig = {
    backgroundColor: 'rgba(17, 17, 24, 0.95)',
    titleColor: '#f8fafc',
    bodyColor: '#94a3b8',
    borderColor: 'rgba(255, 255, 255, 0.1)',
    borderWidth: 1,
    padding: 12,
    cornerRadius: 8,
    displayColors: true,
    boxPadding: 4
};

// ==================== Chart Instances ====================
let chartInstances = {
    trends: null,
    alerts: null,
    riskDistribution: null,
    tradeVolume: null
};

// ==================== Trends Line Chart ====================
function initTrendsChart(data = []) {
    const ctx = document.getElementById('trendsChart');
    if (!ctx) return null;

    // Destroy existing chart
    if (chartInstances.trends) {
        chartInstances.trends.destroy();
    }

    // Prepare data
    const labels = data.map(d => formatChartDate(d.date));
    const totalTrades = data.map(d => d.total_trades || 0);
    const fraudTrades = data.map(d => d.fraudulent_trades || 0);

    // Create gradient
    const ctxCanvas = ctx.getContext('2d');
    const gradientPrimary = ctxCanvas.createLinearGradient(0, 0, 0, 280);
    gradientPrimary.addColorStop(0, ChartColors.primaryLight);
    gradientPrimary.addColorStop(1, 'transparent');

    const gradientDanger = ctxCanvas.createLinearGradient(0, 0, 0, 280);
    gradientDanger.addColorStop(0, ChartColors.dangerLight);
    gradientDanger.addColorStop(1, 'transparent');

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
                            const label = context.dataset.label;
                            const value = context.raw.toLocaleString();
                            return `${label}: ${value}`;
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
                        color: ChartColors.gridLine,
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
                    'rgba(100, 100, 100, 0.3)',
                    'rgba(100, 100, 100, 0.3)',
                    'rgba(100, 100, 100, 0.3)',
                    'rgba(100, 100, 100, 0.3)'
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
                duration: 750,
                easing: 'easeOutQuart'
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
        <div class="legend-item" data-level="${level.key}">
            <span class="legend-dot" style="background: ${level.color}"></span>
            <span class="legend-label">${level.label}</span>
            <span class="legend-value">${data[level.key] || 0}</span>
        </div>
    `).join('');
}

function addDoughnutCenterText(canvas, total) {
    // This would be a custom plugin, simplified version:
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
        <div style="font-size: 2rem; font-weight: 700; color: #f8fafc;">${total}</div>
        <div style="font-size: 0.75rem; color: #64748b; text-transform: uppercase;">Total Alerts</div>
    `;
}

// ==================== Risk Score Gauge ====================
function updateRiskGauge(score) {
    const gauge = document.getElementById('riskGauge');
    const value = document.getElementById('riskValue');

    if (!gauge || !value) return;

    const normalizedScore = Math.min(Math.max(score, 0), 100);
    value.textContent = Math.round(normalizedScore);

    // Determine color based on score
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

    // Animate the gauge
    const degrees = normalizedScore * 3.6;
    gauge.style.background = `conic-gradient(
        ${color} 0deg,
        ${color} ${degrees}deg,
        rgba(255, 255, 255, 0.1) ${degrees}deg,
        rgba(255, 255, 255, 0.1) 360deg
    )`;

    // Update value color
    value.style.color = color;
}

// ==================== Mini Sparkline Charts ====================
function createSparkline(containerId, data, color = ChartColors.primary) {
    const container = document.getElementById(containerId);
    if (!container || !data || data.length === 0) return;

    // Create or get canvas
    let canvas = container.querySelector('canvas');
    if (!canvas) {
        canvas = document.createElement('canvas');
        container.appendChild(canvas);
    }

    const ctx = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;
    const width = container.offsetWidth;
    const height = container.offsetHeight || 40;

    canvas.width = width * dpr;
    canvas.height = height * dpr;
    canvas.style.width = width + 'px';
    canvas.style.height = height + 'px';
    ctx.scale(dpr, dpr);

    // Calculate bounds
    const max = Math.max(...data);
    const min = Math.min(...data);
    const range = max - min || 1;
    const padding = 2;

    // Clear canvas
    ctx.clearRect(0, 0, width, height);

    // Draw line
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    data.forEach((value, index) => {
        const x = (index / (data.length - 1)) * (width - padding * 2) + padding;
        const y = height - padding - ((value - min) / range) * (height - padding * 2);

        if (index === 0) {
            ctx.moveTo(x, y);
        } else {
            ctx.lineTo(x, y);
        }
    });

    ctx.stroke();

    // Add gradient fill
    ctx.lineTo(width - padding, height);
    ctx.lineTo(padding, height);
    ctx.closePath();

    const gradient = ctx.createLinearGradient(0, 0, 0, height);
    gradient.addColorStop(0, color.replace(')', ', 0.3)').replace('rgb', 'rgba').replace('#', 'rgba('));
    gradient.addColorStop(1, 'transparent');

    // Parse hex color for gradient
    if (color.startsWith('#')) {
        const r = parseInt(color.slice(1, 3), 16);
        const g = parseInt(color.slice(3, 5), 16);
        const b = parseInt(color.slice(5, 7), 16);
        ctx.fillStyle = `rgba(${r}, ${g}, ${b}, 0.15)`;
    } else {
        ctx.fillStyle = gradient;
    }

    ctx.fill();

    // Draw end point
    const lastX = width - padding;
    const lastY = height - padding - ((data[data.length - 1] - min) / range) * (height - padding * 2);

    ctx.beginPath();
    ctx.arc(lastX, lastY, 3, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
}

// ==================== Bar Chart for Trade Volume ====================
function initTradeVolumeChart(data = []) {
    const ctx = document.getElementById('tradeVolumeChart');
    if (!ctx) return null;

    if (chartInstances.tradeVolume) {
        chartInstances.tradeVolume.destroy();
    }

    const labels = data.map(d => d.hour || d.label);
    const values = data.map(d => d.volume || d.value);

    chartInstances.tradeVolume = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Trade Volume',
                data: values,
                backgroundColor: ChartColors.primaryLight,
                borderColor: ChartColors.primary,
                borderWidth: 1,
                borderRadius: 4,
                hoverBackgroundColor: ChartColors.primary
            }]
        },
        options: {
            plugins: {
                legend: {
                    display: false
                },
                tooltip: tooltipConfig
            },
            scales: {
                x: {
                    grid: {
                        display: false
                    }
                },
                y: {
                    grid: {
                        color: ChartColors.gridLine
                    },
                    beginAtZero: true
                }
            }
        }
    });

    return chartInstances.tradeVolume;
}

// ==================== Utility Functions ====================
function formatChartDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

function generateMockTrendData(days = 30) {
    const data = [];
    const now = new Date();

    for (let i = days - 1; i >= 0; i--) {
        const date = new Date(now);
        date.setDate(date.getDate() - i);

        const totalTrades = Math.floor(Math.random() * 500) + 200;
        const fraudRate = Math.random() * 0.15;
        const fraudulentTrades = Math.floor(totalTrades * fraudRate);

        data.push({
            date: date.toISOString().split('T')[0],
            total_trades: totalTrades,
            fraudulent_trades: fraudulentTrades,
            fraud_rate: fraudRate * 100
        });
    }

    return data;
}

function destroyAllCharts() {
    Object.values(chartInstances).forEach(chart => {
        if (chart) chart.destroy();
    });
    chartInstances = {
        trends: null,
        alerts: null,
        riskDistribution: null,
        tradeVolume: null
    };
}

// ==================== Export Chart Functions ====================
const chartFunctions = {
    // Initialization
    initTrendsChart,
    initAlertsChart,
    initTradeVolumeChart,

    // Updates
    updateRiskGauge,
    updateAlertsLegend,
    createSparkline,

    // Utilities
    formatChartDate,
    generateMockTrendData,
    destroyAllCharts,

    // Colors
    colors: ChartColors,
    chartInstances
};

// Export to window
window.chartFunctions = chartFunctions;
window.ChartColors = ChartColors;
