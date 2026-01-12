/**
 * TradeSentinel - Dashboard Module
 * Real-time updates and dashboard-specific functionality
 */

const Dashboard = {
    // Configuration
    config: {
        refreshInterval: 30000, // 30 seconds
        animationDuration: 300,
        maxRecentAlerts: 5,
        maxTrendDays: 30
    },

    // State
    state: {
        isLoading: false,
        lastUpdate: null,
        autoRefresh: true,
        refreshTimer: null,
        websocket: null,
        stats: null,
        trends: [],
        recentAlerts: []
    },

    // Initialize dashboard
    async init() {
        console.log('🚀 Initializing Dashboard...');

        // Load initial data
        await this.loadAllData();

        // Start auto-refresh
        this.startAutoRefresh();

        // Initialize real-time connection (if available)
        this.initializeWebSocket();

        // Bind dashboard-specific events
        this.bindEvents();

        console.log('✅ Dashboard initialized');
    },

    // Bind events
    bindEvents() {
        // Time range selector for trends
        document.querySelectorAll('[data-range]').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const range = e.target.dataset.range;
                this.updateTrendsRange(range);
            });
        });

        // Stat card clicks
        document.querySelectorAll('.stat-card').forEach(card => {
            card.addEventListener('click', () => {
                const type = card.querySelector('.stat-icon').classList[1];
                this.handleStatCardClick(type);
            });
        });

        // Auto-refresh toggle
        document.getElementById('autoRefreshToggle')?.addEventListener('change', (e) => {
            this.state.autoRefresh = e.target.checked;
            if (this.state.autoRefresh) {
                this.startAutoRefresh();
            } else {
                this.stopAutoRefresh();
            }
        });
    },

    // Load all dashboard data
    async loadAllData() {
        this.setLoading(true);

        try {
            const [stats, trends] = await Promise.all([
                api.getDashboardStats(),
                api.getFraudTrends(this.config.maxTrendDays)
            ]);

            this.state.stats = stats;
            this.state.trends = trends;
            this.state.lastUpdate = new Date();

            // Update UI
            this.updateStatsCards(stats);
            this.updateAlertsBadge(stats.total_alerts);
            this.updateRecentAlerts(stats.recent_alerts || []);
            this.updateModelStatus(stats.model_loaded);

            // Update charts
            this.updateCharts(stats, trends);

            this.showLastUpdateTime();

        } catch (error) {
            console.error('Dashboard load error:', error);
            this.showError('Failed to load dashboard data');
        } finally {
            this.setLoading(false);
        }
    },

    // Update stats cards with animation
    updateStatsCards(stats) {
        this.animateValue('totalTrades', stats.total_trades || 0);
        this.animateValue('totalAlerts', stats.total_alerts || 0);
        this.animatePercentage('fraudRate', stats.fraud_rate || 0);
        this.animateValue('avgRiskScore', stats.avg_risk_score || 0, 1);
    },

    // Animate number value
    animateValue(elementId, targetValue, decimals = 0) {
        const element = document.getElementById(elementId);
        if (!element) return;

        const startValue = parseFloat(element.textContent.replace(/[^0-9.-]/g, '')) || 0;
        const duration = this.config.animationDuration;
        const startTime = performance.now();

        const animate = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);

            // Easing function
            const easeOutQuart = 1 - Math.pow(1 - progress, 4);
            const currentValue = startValue + (targetValue - startValue) * easeOutQuart;

            element.textContent = decimals > 0
                ? currentValue.toFixed(decimals)
                : Math.round(currentValue).toLocaleString();

            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        };

        requestAnimationFrame(animate);
    },

    // Animate percentage
    animatePercentage(elementId, targetValue) {
        const element = document.getElementById(elementId);
        if (!element) return;

        const startValue = parseFloat(element.textContent) || 0;
        const duration = this.config.animationDuration;
        const startTime = performance.now();

        const animate = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            const easeOutQuart = 1 - Math.pow(1 - progress, 4);
            const currentValue = startValue + (targetValue - startValue) * easeOutQuart;

            element.textContent = `${currentValue.toFixed(1)}%`;

            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        };

        requestAnimationFrame(animate);
    },

    // Update alerts badge
    updateAlertsBadge(count) {
        const badge = document.getElementById('alertBadge');
        if (badge) {
            badge.textContent = count;
            badge.classList.toggle('hidden', count === 0);

            // Pulse animation for new alerts
            if (count > 0) {
                badge.classList.add('pulse');
                setTimeout(() => badge.classList.remove('pulse'), 1000);
            }
        }
    },

    // Update recent alerts list
    updateRecentAlerts(alerts) {
        const container = document.getElementById('recentAlerts');
        if (!container) return;

        this.state.recentAlerts = alerts;

        if (alerts.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-shield-alt"></i>
                    <p>No recent alerts</p>
                    <span>Your trading platform is secure</span>
                </div>
            `;
            return;
        }

        container.innerHTML = alerts.slice(0, this.config.maxRecentAlerts).map((alert, index) => `
            <div class="alert-item ${alert.alert_level}" 
                 style="animation-delay: ${index * 50}ms"
                 onclick="Dashboard.viewAlertDetail(${alert.alert_id})">
                <div class="alert-icon">
                    <i class="fas fa-${this.getAlertIcon(alert.alert_level)}"></i>
                </div>
                <div class="alert-info">
                    <span class="alert-title">${alert.username} - ${alert.stock_symbol}</span>
                    <div class="alert-meta">
                        <span><i class="fas fa-${alert.trade_type === 'BUY' ? 'arrow-up' : 'arrow-down'}"></i> ${alert.trade_type}</span>
                        <span>${this.formatCurrency(alert.total_value)}</span>
                        <span>${this.formatTimeAgo(alert.created_at)}</span>
                    </div>
                </div>
                <div class="alert-score-badge">
                    <span class="score">${Math.round(alert.risk_score)}</span>
                    <span class="label">Risk</span>
                </div>
            </div>
        `).join('');
    },

    // Get alert icon based on level
    getAlertIcon(level) {
        const icons = {
            'critical': 'skull-crossbones',
            'high': 'exclamation-triangle',
            'medium': 'exclamation-circle',
            'low': 'info-circle'
        };
        return icons[level] || 'bell';
    },

    // Update model status indicator
    updateModelStatus(isLoaded) {
        const statusBadge = document.querySelector('#modelStatus .status-badge');
        const statusDot = document.querySelector('.status-dot');

        if (statusBadge) {
            statusBadge.textContent = isLoaded ? 'Online' : 'Offline';
            statusBadge.className = `status-badge ${isLoaded ? 'online' : 'offline'}`;
        }

        if (statusDot) {
            statusDot.className = `status-dot ${isLoaded ? 'online' : 'offline'}`;
        }
    },

    // Update all charts
    updateCharts(stats, trends) {
        // Update trends chart
        if (typeof chartFunctions !== 'undefined') {
            chartFunctions.initTrendsChart(trends);
            chartFunctions.initAlertsChart(stats.alerts_by_level || {});
        }

        // Update threat breakdown bars
        this.updateThreatBars(stats);
    },

    // Update threat breakdown progress bars
    updateThreatBars(stats) {
        const alertsByLevel = stats.alerts_by_level || {};
        const total = Object.values(alertsByLevel).reduce((a, b) => a + b, 0) || 1;

        // Update individual threat type counts and bars
        // This would need actual data from the API
        const threatTypes = ['wash', 'volume', 'timing', 'rapid'];
        threatTypes.forEach(type => {
            const countEl = document.getElementById(`${type}Count`);
            const barEl = document.querySelector(`.threat-icon.${type}`)?.closest('.threat-item')?.querySelector('.threat-fill');

            if (countEl) {
                // Placeholder - API should provide this breakdown
                const count = Math.floor(Math.random() * 50);
                countEl.textContent = count;
            }
        });
    },

    // Update trends with different time range
    async updateTrendsRange(range) {
        // Update active button
        document.querySelectorAll('.chart-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.range === range);
        });

        const days = range === '7d' ? 7 : range === '30d' ? 30 : 90;

        try {
            const trends = await api.getFraudTrends(days);
            this.state.trends = trends;

            if (typeof chartFunctions !== 'undefined') {
                chartFunctions.initTrendsChart(trends);
            }
        } catch (error) {
            console.error('Error updating trends:', error);
        }
    },

    // Handle stat card click
    handleStatCardClick(type) {
        const pageMap = {
            'trades': 'trades',
            'alerts': 'alerts',
            'fraud': 'alerts',
            'risk': 'analytics'
        };

        const page = pageMap[type];
        if (page && typeof App !== 'undefined') {
            App.navigateTo(page);
        }
    },

    // View alert detail
    async viewAlertDetail(alertId) {
        if (typeof App !== 'undefined') {
            App.viewAlert(alertId);
        }
    },

    // Auto-refresh functionality
    startAutoRefresh() {
        if (this.state.refreshTimer) {
            clearInterval(this.state.refreshTimer);
        }

        this.state.refreshTimer = setInterval(() => {
            if (this.state.autoRefresh && !document.hidden) {
                this.refresh();
            }
        }, this.config.refreshInterval);

        console.log(`🔄 Auto-refresh started (${this.config.refreshInterval / 1000}s)`);
    },

    stopAutoRefresh() {
        if (this.state.refreshTimer) {
            clearInterval(this.state.refreshTimer);
            this.state.refreshTimer = null;
        }
        console.log('⏸️ Auto-refresh stopped');
    },

    // Manual refresh
    async refresh() {
        const refreshBtn = document.getElementById('refreshBtn');
        if (refreshBtn) {
            refreshBtn.classList.add('spinning');
        }

        await this.loadAllData();

        if (refreshBtn) {
            setTimeout(() => refreshBtn.classList.remove('spinning'), 500);
        }
    },

    // WebSocket for real-time updates
    initializeWebSocket() {
        const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${wsProtocol}//localhost:8000/ws`;

        try {
            console.log('📡 Connecting to WebSocket...');
            this.state.websocket = new WebSocket(wsUrl);

            this.state.websocket.onopen = () => {
                console.log('✅ WebSocket connected');
                this.updateConnectionStatus(true);

                // Subscribe to all channels
                this.state.websocket.send(JSON.stringify({
                    type: 'subscribe',
                    rooms: ['alerts', 'dashboard', 'trades']
                }));

                // Start heartbeat
                this.startHeartbeat();
            };

            this.state.websocket.onmessage = (event) => {
                this.handleWebSocketMessage(event);
            };

            this.state.websocket.onclose = (event) => {
                console.log('🔌 WebSocket disconnected');
                this.updateConnectionStatus(false);
                this.stopHeartbeat();

                // Attempt reconnection after 5 seconds
                setTimeout(() => {
                    if (this.state.autoRefresh) {
                        console.log('🔄 Attempting WebSocket reconnection...');
                        this.initializeWebSocket();
                    }
                }, 5000);
            };

            this.state.websocket.onerror = (error) => {
                console.error('❌ WebSocket error:', error);
                this.updateConnectionStatus(false);
            };

        } catch (error) {
            console.log('WebSocket not available, using polling');
            this.updateConnectionStatus(false);
        }
    },

    // Start heartbeat to keep connection alive
    startHeartbeat() {
        if (this.state.heartbeatTimer) {
            clearInterval(this.state.heartbeatTimer);
        }

        this.state.heartbeatTimer = setInterval(() => {
            if (this.state.websocket && this.state.websocket.readyState === WebSocket.OPEN) {
                this.state.websocket.send(JSON.stringify({ type: 'ping' }));
            }
        }, 25000); // Ping every 25 seconds
    },

    // Stop heartbeat
    stopHeartbeat() {
        if (this.state.heartbeatTimer) {
            clearInterval(this.state.heartbeatTimer);
            this.state.heartbeatTimer = null;
        }
    },

    // Update connection status indicator
    updateConnectionStatus(connected) {
        const indicator = document.getElementById('wsStatus');
        if (indicator) {
            indicator.className = `ws-status ${connected ? 'connected' : 'disconnected'}`;
            indicator.title = connected ? 'Real-time connected' : 'Disconnected (polling mode)';
        }
    },

    handleWebSocketMessage(event) {
        try {
            const data = JSON.parse(event.data);
            console.log('📨 WebSocket message:', data.type);

            switch (data.type) {
                case 'new_alert':
                    this.handleNewAlert(data.alert);
                    break;
                case 'stats_update':
                    this.updateStatsCards(data.stats);
                    break;
                case 'trade_analyzed':
                    this.handleTradeAnalyzed(data);
                    break;
                case 'pong':
                    // Heartbeat response, connection is alive
                    break;
                case 'connection_established':
                    console.log('🎉 Real-time stream connected:', data.rooms);
                    break;
                case 'subscribed':
                    console.log('📬 Subscribed to:', data.rooms);
                    break;
            }
        } catch (error) {
            console.error('Error parsing WebSocket message:', error);
        }
    },


    // Handle new alert in real-time
    handleNewAlert(alert) {
        // Add to recent alerts
        this.state.recentAlerts.unshift(alert);
        this.state.recentAlerts = this.state.recentAlerts.slice(0, this.config.maxRecentAlerts);

        // Update UI
        this.updateRecentAlerts(this.state.recentAlerts);
        this.updateAlertsBadge(this.state.stats?.total_alerts + 1 || 1);

        // Show notification
        this.showNotification('New Alert', `${alert.alert_level.toUpperCase()}: ${alert.username}`, alert.alert_level);
    },

    // Show notification
    showNotification(title, message, level = 'info') {
        if (typeof App !== 'undefined' && App.showToast) {
            App.showToast(level === 'critical' ? 'error' : 'warning', title, message);
        }

        // Browser notification
        if (Notification.permission === 'granted') {
            new Notification(title, { body: message });
        }
    },

    // Loading state
    setLoading(isLoading) {
        this.state.isLoading = isLoading;
        document.body.classList.toggle('loading', isLoading);
    },

    // Show last update time
    showLastUpdateTime() {
        const element = document.getElementById('lastUpdate');
        if (element && this.state.lastUpdate) {
            element.textContent = `Last updated: ${this.formatTime(this.state.lastUpdate)}`;
        }
    },

    // Show error
    showError(message) {
        if (typeof App !== 'undefined' && App.showToast) {
            App.showToast('error', 'Error', message);
        } else {
            console.error(message);
        }
    },

    // Utility: Format currency
    formatCurrency(value) {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD',
            minimumFractionDigits: 0,
            maximumFractionDigits: 0
        }).format(value || 0);
    },

    // Utility: Format time
    formatTime(date) {
        return new Date(date).toLocaleTimeString('en-US', {
            hour: '2-digit',
            minute: '2-digit'
        });
    },

    // Utility: Format time ago
    formatTimeAgo(timestamp) {
        const now = new Date();
        const date = new Date(timestamp);
        const seconds = Math.floor((now - date) / 1000);

        if (seconds < 60) return 'Just now';
        if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
        if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
        return `${Math.floor(seconds / 86400)}d ago`;
    },

    // Cleanup
    destroy() {
        this.stopAutoRefresh();
        if (this.state.websocket) {
            this.state.websocket.close();
        }
    }
};

// Export for global access
window.Dashboard = Dashboard;

// Auto-initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    // Only init if on dashboard page
    if (document.getElementById('page-dashboard')) {
        Dashboard.init();
    }
});
