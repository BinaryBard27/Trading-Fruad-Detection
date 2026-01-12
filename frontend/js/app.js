/**
 * TradeSentinel - Main Application Controller
 * Core application logic, navigation, and UI interactions
 */

document.addEventListener('DOMContentLoaded', () => {
    App.init();
});

const App = {
    // ==================== Configuration ====================
    config: {
        apiBase: 'http://localhost:8000',
        refreshInterval: 30000,
        toastDuration: 5000,
        animationSpeed: 300
    },

    // ==================== Application State ====================
    state: {
        currentPage: 'dashboard',
        user: null,
        isLoading: false,
        selectedAlert: null,
        filters: {
            alerts: { level: '', status: '' },
            trades: { type: '', fraud: '' },
            users: { search: '' },
            stocks: { sector: '' }
        }
    },

    // ==================== Initialization ====================
    async init() {
        console.log('🚀 Initializing TradeSentinel...');

        // Check authentication
        if (!this.checkAuth()) {
            return;
        }

        // Bind events
        this.bindGlobalEvents();
        this.bindNavigationEvents();
        this.bindFilterEvents();
        this.bindFormEvents();
        this.bindModalEvents();

        // Load user info
        await this.loadUserInfo();

        // Load initial page
        this.navigateTo('dashboard');

        // Start connection monitoring
        this.startConnectionMonitor();

        console.log('✅ TradeSentinel initialized');
    },

    // ==================== Authentication ====================
    checkAuth() {
        const token = localStorage.getItem('token');
        if (!token) {
            window.location.href = 'login.html';
            return false;
        }
        return true;
    },

    async loadUserInfo() {
        try {
            const user = await api.getCurrentUser();
            this.state.user = user;
            this.updateUserUI(user);
        } catch (error) {
            console.warn('Could not load user info:', error);
            // Use default values
            this.updateUserUI({ username: 'Admin', role: 'analyst' });
        }
    },

    updateUserUI(user) {
        const nameEl = document.getElementById('userName');
        const roleEl = document.getElementById('userRole');

        if (nameEl) nameEl.textContent = user.username || 'User';
        if (roleEl) roleEl.textContent = user.role || 'Analyst';
    },

    logout() {
        api.logout();
    },

    // ==================== Event Binding ====================
    bindGlobalEvents() {
        // Sidebar toggle
        document.getElementById('sidebarToggle')?.addEventListener('click', () => {
            document.getElementById('sidebar')?.classList.toggle('collapsed');
            localStorage.setItem('sidebarCollapsed',
                document.getElementById('sidebar')?.classList.contains('collapsed'));
        });

        // Restore sidebar state
        if (localStorage.getItem('sidebarCollapsed') === 'true') {
            document.getElementById('sidebar')?.classList.add('collapsed');
        }

        // Mobile menu
        document.getElementById('mobileMenuBtn')?.addEventListener('click', () => {
            document.getElementById('sidebar')?.classList.toggle('mobile-open');
        });

        // Close mobile menu on outside click
        document.addEventListener('click', (e) => {
            const sidebar = document.getElementById('sidebar');
            const mobileBtn = document.getElementById('mobileMenuBtn');
            if (sidebar?.classList.contains('mobile-open') &&
                !sidebar.contains(e.target) &&
                !mobileBtn?.contains(e.target)) {
                sidebar.classList.remove('mobile-open');
            }
        });

        // Refresh button
        document.getElementById('refreshBtn')?.addEventListener('click', () => {
            this.refreshCurrentPage();
        });

        // Logout button
        document.getElementById('logoutBtn')?.addEventListener('click', () => {
            this.logout();
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + R = Refresh
            if ((e.ctrlKey || e.metaKey) && e.key === 'r') {
                e.preventDefault();
                this.refreshCurrentPage();
            }
            // Escape = Close modal
            if (e.key === 'Escape') {
                this.closeModal();
            }
        });

        // Global search
        const searchInput = document.querySelector('.search-box input');
        searchInput?.addEventListener('input', this.debounce((e) => {
            this.handleGlobalSearch(e.target.value);
        }, 300));
    },

    bindNavigationEvents() {
        // Nav items
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                const page = item.dataset.page;
                if (page) this.navigateTo(page);
            });
        });

        // View all links
        document.querySelectorAll('.view-all').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const page = link.dataset.page;
                if (page) this.navigateTo(page);
            });
        });

        // Chart time range buttons
        document.querySelectorAll('.chart-btn[data-range]').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.chart-btn[data-range]').forEach(b =>
                    b.classList.remove('active'));
                btn.classList.add('active');
                this.loadTrendsData(btn.dataset.range);
            });
        });
    },

    bindFilterEvents() {
        // Alert filters
        document.getElementById('alertLevelFilter')?.addEventListener('change', (e) => {
            this.state.filters.alerts.level = e.target.value;
            this.loadAlerts();
        });

        document.getElementById('alertStatusFilter')?.addEventListener('change', (e) => {
            this.state.filters.alerts.status = e.target.value;
            this.loadAlerts();
        });

        // Trade filters
        document.getElementById('tradeTypeFilter')?.addEventListener('change', (e) => {
            this.state.filters.trades.type = e.target.value;
            this.loadTrades();
        });

        document.getElementById('fraudFilter')?.addEventListener('change', (e) => {
            this.state.filters.trades.fraud = e.target.value;
            this.loadTrades();
        });

        // User search
        document.getElementById('userSearch')?.addEventListener('input',
            this.debounce((e) => {
                this.state.filters.users.search = e.target.value;
                this.loadUsers();
            }, 300)
        );

        // Sector filter
        document.getElementById('sectorFilter')?.addEventListener('change', (e) => {
            this.state.filters.stocks.sector = e.target.value;
            this.loadStocks();
        });
    },

    bindFormEvents() {
        // Analyze form
        document.getElementById('analyzeForm')?.addEventListener('submit', (e) => {
            e.preventDefault();
            this.analyzeTrade();
        });

        // Train model button
        document.getElementById('trainModelBtn')?.addEventListener('click', () => {
            this.trainModel();
        });

        // Export buttons
        document.getElementById('exportAlerts')?.addEventListener('click', () => {
            this.exportData('alerts');
        });

        // New trade button
        document.getElementById('newTrade')?.addEventListener('click', () => {
            this.navigateTo('analyze');
        });
    },

    bindModalEvents() {
        document.getElementById('closeModal')?.addEventListener('click', () => {
            this.closeModal();
        });

        document.getElementById('modalCancel')?.addEventListener('click', () => {
            this.closeModal();
        });

        document.getElementById('markReviewed')?.addEventListener('click', () => {
            this.markAlertReviewed();
        });

        // Close on backdrop click
        document.getElementById('alertModal')?.addEventListener('click', (e) => {
            if (e.target.id === 'alertModal') {
                this.closeModal();
            }
        });
    },

    // ==================== Navigation ====================
    navigateTo(page) {
        this.state.currentPage = page;

        // Update nav items
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.toggle('active', item.dataset.page === page);
        });

        // Update breadcrumb
        const breadcrumb = document.getElementById('currentPage');
        if (breadcrumb) {
            breadcrumb.textContent = this.formatPageTitle(page);
        }

        // Show page content
        document.querySelectorAll('.page-content').forEach(content => {
            content.classList.remove('active');
        });

        const pageElement = document.getElementById(`page-${page}`);
        if (pageElement) {
            pageElement.classList.add('active');
        }

        // Load page data
        this.loadPageData(page);

        // Close mobile menu
        document.getElementById('sidebar')?.classList.remove('mobile-open');

        // Update URL hash
        window.location.hash = page;
    },

    formatPageTitle(page) {
        const titles = {
            dashboard: 'Dashboard',
            analytics: 'Analytics',
            alerts: 'Security Alerts',
            threats: 'Threat Intelligence',
            analyze: 'Analyze Trade',
            trades: 'Trade History',
            users: 'User Management',
            stocks: 'Stock Listings',
            model: 'ML Model',
            settings: 'Settings'
        };
        return titles[page] || page.charAt(0).toUpperCase() + page.slice(1);
    },

    loadPageData(page) {
        switch (page) {
            case 'dashboard':
                this.loadDashboard();
                break;
            case 'alerts':
                this.loadAlerts();
                break;
            case 'trades':
                this.loadTrades();
                break;
            case 'users':
                this.loadUsers();
                break;
            case 'stocks':
                this.loadStocks();
                break;
            case 'model':
                this.loadModelStatus();
                break;
        }
    },

    refreshCurrentPage() {
        const btn = document.getElementById('refreshBtn');
        if (btn) {
            btn.classList.add('spinning');
            btn.querySelector('i')?.classList.add('fa-spin');
        }

        this.loadPageData(this.state.currentPage);

        setTimeout(() => {
            if (btn) {
                btn.classList.remove('spinning');
                btn.querySelector('i')?.classList.remove('fa-spin');
            }
        }, 1000);
    },

    // ==================== Dashboard ====================
    async loadDashboard() {
        try {
            const [stats, trends] = await Promise.all([
                api.getDashboardStats(),
                api.getFraudTrends(30)
            ]);

            this.updateDashboardStats(stats);
            this.updateRecentAlerts(stats.recent_alerts || []);

            // Update charts
            if (typeof chartFunctions !== 'undefined') {
                chartFunctions.initTrendsChart(trends);
                chartFunctions.initAlertsChart(stats.alerts_by_level || {});
            }

            // Update alert badge
            this.updateAlertBadge(stats.total_alerts || 0);

        } catch (error) {
            console.error('Dashboard load error:', error);
            this.showToast('error', 'Error', 'Failed to load dashboard');
        }
    },

    updateDashboardStats(stats) {
        this.animateCounter('totalTrades', stats.total_trades || 0);
        this.animateCounter('totalAlerts', stats.total_alerts || 0);

        const fraudRateEl = document.getElementById('fraudRate');
        if (fraudRateEl) {
            fraudRateEl.textContent = `${(stats.fraud_rate || 0).toFixed(1)}%`;
        }

        const avgRiskEl = document.getElementById('avgRiskScore');
        if (avgRiskEl) {
            avgRiskEl.textContent = (stats.avg_risk_score || 0).toFixed(1);
        }

        // Model status
        const statusBadge = document.querySelector('#modelStatus .status-badge');
        if (statusBadge) {
            if (stats.model_loaded) {
                statusBadge.textContent = 'Online';
                statusBadge.className = 'status-badge online';
            } else {
                statusBadge.textContent = 'Offline';
                statusBadge.className = 'status-badge offline';
            }
        }

        // Update model features count
        const featuresEl = document.getElementById('modelFeatures');
        if (featuresEl && stats.feature_count) {
            featuresEl.textContent = stats.feature_count;
        }
    },

    animateCounter(elementId, targetValue) {
        const element = document.getElementById(elementId);
        if (!element) return;

        const startValue = parseInt(element.textContent.replace(/,/g, '')) || 0;
        const duration = 500;
        const startTime = performance.now();

        const animate = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3);
            const current = Math.round(startValue + (targetValue - startValue) * eased);

            element.textContent = current.toLocaleString();

            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        };

        requestAnimationFrame(animate);
    },

    updateRecentAlerts(alerts) {
        const container = document.getElementById('recentAlerts');
        if (!container) return;

        if (alerts.length === 0) {
            container.innerHTML = `
                <div class="empty-state" style="text-align: center; padding: 40px; color: var(--text-muted);">
                    <i class="fas fa-shield-alt" style="font-size: 2rem; margin-bottom: 12px; opacity: 0.5;"></i>
                    <p>No recent alerts</p>
                </div>
            `;
            return;
        }

        container.innerHTML = alerts.slice(0, 5).map(alert => `
            <div class="alert-item ${alert.alert_level}" onclick="App.viewAlert(${alert.alert_id})">
                <div class="alert-icon">
                    <i class="fas fa-exclamation-triangle"></i>
                </div>
                <div class="alert-info">
                    <span class="alert-title">${this.escapeHtml(alert.username)} - ${alert.stock_symbol}</span>
                    <div class="alert-meta">
                        <span>${alert.trade_type}</span>
                        <span>${this.formatCurrency(alert.total_value)}</span>
                    </div>
                </div>
                <span class="alert-score">${Math.round(alert.risk_score)}</span>
            </div>
        `).join('');
    },

    updateAlertBadge(count) {
        const badge = document.getElementById('alertBadge');
        if (badge) {
            badge.textContent = count;
            badge.style.display = count > 0 ? 'inline-flex' : 'none';
        }
    },

    async loadTrendsData(range) {
        const days = range === '7d' ? 7 : range === '30d' ? 30 : 90;
        try {
            const trends = await api.getFraudTrends(days);
            if (typeof chartFunctions !== 'undefined') {
                chartFunctions.initTrendsChart(trends);
            }
        } catch (error) {
            console.error('Error loading trends:', error);
        }
    },

    // ==================== Alerts ====================
    async loadAlerts() {
        try {
            const params = {};
            if (this.state.filters.alerts.level) {
                params.alert_level = this.state.filters.alerts.level;
            }
            if (this.state.filters.alerts.status) {
                params.reviewed = this.state.filters.alerts.status;
            }

            const alerts = await api.getAlerts(params);
            this.renderAlertsTable(alerts);
        } catch (error) {
            console.error('Error loading alerts:', error);
            this.showToast('error', 'Error', 'Failed to load alerts');
        }
    },

    renderAlertsTable(alerts) {
        const tbody = document.getElementById('alertsTableBody');
        if (!tbody) return;

        if (alerts.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="9" style="text-align: center; padding: 40px; color: var(--text-muted);">
                        No alerts found
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = alerts.map(alert => `
            <tr>
                <td>#${alert.alert_id}</td>
                <td><span class="status-pill ${alert.alert_level}">${alert.alert_level.toUpperCase()}</span></td>
                <td>${this.escapeHtml(alert.username)}</td>
                <td>${alert.stock_symbol}</td>
                <td><strong>${alert.risk_score.toFixed(1)}</strong></td>
                <td>${this.formatPatterns(alert.detected_patterns)}</td>
                <td>${this.formatDateTime(alert.created_at)}</td>
                <td><span class="status-pill ${alert.reviewed ? 'reviewed' : 'pending'}">${alert.reviewed ? 'Reviewed' : 'Pending'}</span></td>
                <td>
                    <div class="table-actions">
                        <button class="action-btn-sm" onclick="App.viewAlert(${alert.alert_id})" title="View">
                            <i class="fas fa-eye"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `).join('');
    },

    formatPatterns(patterns) {
        if (!patterns) return '-';
        const detected = Object.entries(patterns)
            .filter(([_, v]) => v)
            .map(([k]) => k.replace(/_/g, ' '));
        return detected.length > 0 ? detected.slice(0, 2).join(', ') : 'ML Detected';
    },

    async viewAlert(alertId) {
        try {
            const alert = await api.getAlert(alertId);
            this.state.selectedAlert = alert;
            this.showAlertModal(alert);
        } catch (error) {
            console.error('Error loading alert:', error);
            this.showToast('error', 'Error', 'Failed to load alert details');
        }
    },

    showAlertModal(alert) {
        const modal = document.getElementById('alertModal');
        const body = document.getElementById('alertModalBody');

        body.innerHTML = `
            <div style="display: grid; gap: 16px;">
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
                    <div style="background: var(--bg-tertiary); padding: 16px; border-radius: 8px;">
                        <div style="color: var(--text-muted); font-size: 0.85rem; margin-bottom: 4px;">Alert ID</div>
                        <div style="font-weight: 600;">#${alert.alert_id}</div>
                    </div>
                    <div style="background: var(--bg-tertiary); padding: 16px; border-radius: 8px;">
                        <div style="color: var(--text-muted); font-size: 0.85rem; margin-bottom: 4px;">Risk Score</div>
                        <div style="font-weight: 600; font-size: 1.5rem; color: var(--alert-${alert.alert_level});">${alert.risk_score.toFixed(1)}</div>
                    </div>
                </div>
                <div style="background: var(--bg-tertiary); padding: 16px; border-radius: 8px;">
                    <div style="color: var(--text-muted); font-size: 0.85rem; margin-bottom: 8px;">Trade Details</div>
                    <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px;">
                        <div>
                            <div style="color: var(--text-muted); font-size: 0.75rem;">User</div>
                            <div>${this.escapeHtml(alert.username)}</div>
                        </div>
                        <div>
                            <div style="color: var(--text-muted); font-size: 0.75rem;">Stock</div>
                            <div>${alert.stock_symbol}</div>
                        </div>
                        <div>
                            <div style="color: var(--text-muted); font-size: 0.75rem;">Type</div>
                            <div><span class="status-pill ${alert.trade_type?.toLowerCase()}">${alert.trade_type}</span></div>
                        </div>
                        <div>
                            <div style="color: var(--text-muted); font-size: 0.75rem;">Quantity</div>
                            <div>${this.formatNumber(alert.quantity)}</div>
                        </div>
                        <div>
                            <div style="color: var(--text-muted); font-size: 0.75rem;">Price</div>
                            <div>${this.formatCurrency(alert.price)}</div>
                        </div>
                        <div>
                            <div style="color: var(--text-muted); font-size: 0.75rem;">Total</div>
                            <div>${this.formatCurrency(alert.total_value)}</div>
                        </div>
                    </div>
                </div>
                <div style="background: var(--bg-tertiary); padding: 16px; border-radius: 8px;">
                    <div style="color: var(--text-muted); font-size: 0.85rem; margin-bottom: 8px;">Detected Patterns</div>
                    <div style="display: flex; flex-wrap: wrap; gap: 8px;">
                        ${this.renderPatternTags(alert.detected_patterns)}
                    </div>
                </div>
            </div>
        `;

        modal.classList.add('active');
    },

    renderPatternTags(patterns) {
        if (!patterns) return '<span style="color: var(--text-muted);">No specific patterns</span>';

        const patternLabels = {
            wash_trading: 'Wash Trading',
            volume_spike: 'Volume Spike',
            unusual_timing: 'Unusual Timing',
            rapid_trading: 'Rapid Trading'
        };

        return Object.entries(patterns).map(([key, detected]) => `
            <span style="
                display: inline-flex;
                align-items: center;
                gap: 6px;
                padding: 6px 12px;
                border-radius: 6px;
                font-size: 0.85rem;
                background: ${detected ? 'rgba(239, 68, 68, 0.15)' : 'rgba(34, 197, 94, 0.15)'};
                color: ${detected ? 'var(--danger)' : 'var(--success)'};
            ">
                <i class="fas fa-${detected ? 'exclamation-triangle' : 'check'}"></i>
                ${patternLabels[key] || key}
            </span>
        `).join('');
    },

    closeModal() {
        document.getElementById('alertModal')?.classList.remove('active');
        this.state.selectedAlert = null;
    },

    async markAlertReviewed() {
        if (!this.state.selectedAlert) return;

        try {
            await api.markAlertReviewed(this.state.selectedAlert.alert_id, 'Reviewed via dashboard');
            this.showToast('success', 'Success', 'Alert marked as reviewed');
            this.closeModal();
            this.loadAlerts();
            this.loadDashboard();
        } catch (error) {
            console.error('Error updating alert:', error);
            this.showToast('error', 'Error', 'Failed to update alert');
        }
    },

    // ==================== Trades ====================
    async loadTrades() {
        try {
            const params = {};
            if (this.state.filters.trades.fraud) {
                params.is_fraudulent = this.state.filters.trades.fraud;
            }

            let trades = await api.getTrades(params);

            // Client-side type filter
            if (this.state.filters.trades.type) {
                trades = trades.filter(t => t.trade_type === this.state.filters.trades.type);
            }

            this.renderTradesTable(trades);
        } catch (error) {
            console.error('Error loading trades:', error);
            this.showToast('error', 'Error', 'Failed to load trades');
        }
    },

    renderTradesTable(trades) {
        const tbody = document.getElementById('tradesTableBody');
        if (!tbody) return;

        if (trades.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="9" style="text-align: center; padding: 40px; color: var(--text-muted);">
                        No trades found
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = trades.slice(0, 100).map(trade => `
            <tr>
                <td>#${trade.trade_id}</td>
                <td>${this.escapeHtml(trade.username || `User ${trade.user_id}`)}</td>
                <td>${trade.stock_symbol || '-'}</td>
                <td><span class="status-pill ${trade.trade_type?.toLowerCase()}">${trade.trade_type}</span></td>
                <td>${this.formatNumber(trade.quantity)}</td>
                <td>${this.formatCurrency(trade.price)}</td>
                <td>${this.formatCurrency(trade.total_value)}</td>
                <td><span class="status-pill ${trade.is_fraudulent ? 'fraud' : 'normal'}">${trade.is_fraudulent ? 'Fraud' : 'Normal'}</span></td>
                <td>${this.formatDateTime(trade.timestamp)}</td>
            </tr>
        `).join('');
    },

    // ==================== Users ====================
    async loadUsers() {
        try {
            const params = { limit: 50 };
            if (this.state.filters.users.search) {
                params.search = this.state.filters.users.search;
            }

            const users = await api.getUsers(params);
            this.renderUsersTable(users);
        } catch (error) {
            console.error('Error loading users:', error);
            this.showToast('error', 'Error', 'Failed to load users');
        }
    },

    renderUsersTable(users) {
        const tbody = document.getElementById('usersTableBody');
        if (!tbody) return;

        if (users.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="8" style="text-align: center; padding: 40px; color: var(--text-muted);">
                        No users found
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = users.map(user => `
            <tr>
                <td>#${user.user_id}</td>
                <td>${this.escapeHtml(user.username)}</td>
                <td>${this.escapeHtml(user.email || '-')}</td>
                <td><span class="status-pill ${user.risk_profile || 'medium'}">${(user.risk_profile || 'N/A').toUpperCase()}</span></td>
                <td>${this.formatCurrency(user.typical_order_size || 0)}</td>
                <td>${user.typical_daily_trades || 0}</td>
                <td><span class="status-pill ${user.is_active !== false ? 'reviewed' : 'pending'}">${user.is_active !== false ? 'Active' : 'Inactive'}</span></td>
                <td>
                    <div class="table-actions">
                        <button class="action-btn-sm" onclick="App.viewUserBehavior(${user.user_id})" title="Behavior">
                            <i class="fas fa-chart-line"></i>
                        </button>
                    </div>
                </td>
            </tr>
        `).join('');
    },

    async viewUserBehavior(userId) {
        try {
            const behavior = await api.getUserBehavior(userId);
            this.showToast('info', 'User Behavior', JSON.stringify(behavior, null, 2).substring(0, 100) + '...');
        } catch (error) {
            console.error('Error loading user behavior:', error);
            this.showToast('error', 'Error', 'Failed to load user behavior');
        }
    },

    // ==================== Stocks ====================
    async loadStocks() {
        try {
            const params = {};
            if (this.state.filters.stocks.sector) {
                params.sector = this.state.filters.stocks.sector;
            }

            const stocks = await api.getStocks(params);
            this.renderStocksGrid(stocks);
        } catch (error) {
            console.error('Error loading stocks:', error);
            this.showToast('error', 'Error', 'Failed to load stocks');
        }
    },

    renderStocksGrid(stocks) {
        const grid = document.getElementById('stocksGrid');
        if (!grid) return;

        if (stocks.length === 0) {
            grid.innerHTML = `
                <div style="grid-column: 1 / -1; text-align: center; padding: 60px; color: var(--text-muted);">
                    No stocks found
                </div>
            `;
            return;
        }

        grid.innerHTML = stocks.map(stock => {
            const change = (Math.random() - 0.5) * 10;
            const isPositive = change >= 0;

            return `
                <div class="stock-card">
                    <div class="stock-header">
                        <div class="stock-symbol">${stock.symbol?.slice(0, 4) || 'N/A'}</div>
                        <div class="stock-info">
                            <h4>${stock.symbol}</h4>
                            <span>${this.escapeHtml(stock.company_name || stock.sector || 'Company')}</span>
                        </div>
                    </div>
                    <div class="stock-price">
                        <span class="price-value">${this.formatCurrency(stock.current_price || 0)}</span>
                        <span class="price-change ${isPositive ? 'positive' : 'negative'}">
                            <i class="fas fa-arrow-${isPositive ? 'up' : 'down'}"></i>
                            ${Math.abs(change).toFixed(2)}%
                        </span>
                    </div>
                </div>
            `;
        }).join('');
    },

    // ==================== Analysis ====================
    async analyzeTrade() {
        const userId = document.getElementById('analyzeUserId')?.value;
        const stockId = document.getElementById('analyzeStockId')?.value;
        const tradeType = document.getElementById('analyzeTradeType')?.value;
        const quantity = document.getElementById('analyzeQuantity')?.value;
        const price = document.getElementById('analyzePrice')?.value;

        if (!userId || !stockId || !quantity || !price) {
            this.showToast('warning', 'Validation', 'Please fill in all fields');
            return;
        }

        try {
            const startTime = performance.now();

            const result = await api.analyzeTrade({
                user_id: parseInt(userId),
                stock_id: parseInt(stockId),
                trade_type: tradeType,
                quantity: parseInt(quantity),
                price: parseFloat(price)
            });

            result.processing_time_ms = performance.now() - startTime;
            this.showAnalysisResult(result);

        } catch (error) {
            console.error('Error analyzing trade:', error);
            this.showToast('error', 'Error', 'Failed to analyze trade');
        }
    },

    showAnalysisResult(result) {
        const container = document.getElementById('analyzeResult');
        if (!container) return;

        container.style.display = 'block';

        // Update risk gauge
        if (typeof chartFunctions !== 'undefined') {
            chartFunctions.updateRiskGauge(result.risk_score || 0);
        }

        // Update values
        const fraudEl = document.getElementById('resultFraud');
        if (fraudEl) {
            fraudEl.innerHTML = result.is_fraud
                ? '<span style="color: var(--danger)">⚠️ YES</span>'
                : '<span style="color: var(--success)">✓ NO</span>';
        }

        const levelEl = document.getElementById('resultLevel');
        if (levelEl) {
            levelEl.innerHTML = `<span class="status-pill ${result.alert_level}">${(result.alert_level || 'unknown').toUpperCase()}</span>`;
        }

        const mlScoreEl = document.getElementById('resultMlScore');
        if (mlScoreEl) {
            mlScoreEl.textContent = (result.ml_score || 0).toFixed(4);
        }

        const timeEl = document.getElementById('analysisTime');
        if (timeEl) {
            timeEl.textContent = `Processed in ${(result.processing_time_ms || 0).toFixed(0)}ms`;
        }

        // Patterns
        const patternsEl = document.getElementById('detectedPatterns');
        if (patternsEl) {
            patternsEl.innerHTML = this.renderPatternTags(result.detected_patterns);
        }

        // Explanation
        const explanationEl = document.getElementById('resultExplanation');
        if (explanationEl) {
            explanationEl.innerHTML = `<strong>Analysis:</strong> ${this.escapeHtml(result.explanation || 'No explanation available')}`;
        }
    },

    // ==================== Model ====================
    async loadModelStatus() {
        try {
            const status = await api.getModelStatus();

            document.getElementById('configFeatures').textContent = status.feature_count || '-';

            const thresholdsCard = document.getElementById('thresholdsCard');
            if (thresholdsCard && status.thresholds) {
                thresholdsCard.innerHTML = Object.entries(status.thresholds).map(([key, value]) => `
                    <div class="config-item">
                        <span class="config-label">${key.replace(/_/g, ' ')}</span>
                        <span class="config-value">${value}</span>
                    </div>
                `).join('');
            }
        } catch (error) {
            console.error('Error loading model status:', error);
        }
    },

    async trainModel() {
        const btn = document.getElementById('trainModelBtn');
        const status = document.getElementById('trainingStatus');

        if (btn) btn.disabled = true;
        if (status) status.style.display = 'flex';

        try {
            await api.trainModel();
            this.showToast('success', 'Training Started', 'Model training initiated in background');

            setTimeout(() => {
                if (btn) btn.disabled = false;
                if (status) status.style.display = 'none';
                this.loadModelStatus();
            }, 5000);
        } catch (error) {
            console.error('Error training model:', error);
            this.showToast('error', 'Error', 'Failed to start training');
            if (btn) btn.disabled = false;
            if (status) status.style.display = 'none';
        }
    },

    // ==================== Utilities ====================
    formatCurrency(value) {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD',
            minimumFractionDigits: 2
        }).format(value || 0);
    },

    formatNumber(value) {
        return new Intl.NumberFormat('en-US').format(value || 0);
    },

    formatDateTime(timestamp) {
        if (!timestamp) return '-';
        return new Date(timestamp).toLocaleString('en-US', {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    },

    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    },

    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    // ==================== Toast Notifications ====================
    showToast(type, title, message) {
        const container = document.getElementById('toastContainer');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;

        const icons = {
            success: 'check-circle',
            error: 'exclamation-circle',
            warning: 'exclamation-triangle',
            info: 'info-circle'
        };

        toast.innerHTML = `
            <div class="toast-icon">
                <i class="fas fa-${icons[type] || icons.info}"></i>
            </div>
            <div class="toast-content">
                <span class="toast-title">${this.escapeHtml(title)}</span>
                <span class="toast-message">${this.escapeHtml(message)}</span>
            </div>
            <button class="toast-close">&times;</button>
        `;

        container.appendChild(toast);

        toast.querySelector('.toast-close')?.addEventListener('click', () => {
            toast.remove();
        });

        setTimeout(() => toast.remove(), this.config.toastDuration);
    },

    // ==================== Connection Monitor ====================
    startConnectionMonitor() {
        setInterval(async () => {
            try {
                const isConnected = await api.checkConnection();
                const statusEl = document.querySelector('.status-indicator');
                if (statusEl) {
                    if (isConnected) {
                        statusEl.innerHTML = '<span class="status-dot online"></span><span>System Online</span>';
                    } else {
                        statusEl.innerHTML = '<span class="status-dot offline"></span><span>Offline</span>';
                    }
                }
            } catch (e) {
                // Connection check failed
            }
        }, 60000); // Check every minute
    },

    // ==================== Export ====================
    exportData(type) {
        this.showToast('info', 'Export', `Exporting ${type} data...`);
        // Implementation would generate CSV/Excel file
    },

    handleGlobalSearch(query) {
        if (!query) return;
        console.log('Global search:', query);
        // Implementation would search across all entities
    }
};

// Export to window
window.App = App;
