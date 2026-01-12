/**
 * TradeSentinel - API Service
 * Comprehensive API integration with error handling and caching
 */

const API_BASE = 'http://localhost:8000';

class ApiService {
    constructor() {
        this.token = localStorage.getItem('token');
        this.cache = new Map();
        this.cacheDuration = 30000; // 30 seconds
        this.pendingRequests = new Map();
    }

    // ==================== Core Request Methods ====================

    // Set authorization header
    getHeaders(contentType = 'application/json') {
        const headers = {
            'Content-Type': contentType
        };
        if (this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }
        return headers;
    }

    // Generic API request handler with caching and deduplication
    async request(endpoint, options = {}, useCache = false) {
        const cacheKey = `${options.method || 'GET'}-${endpoint}`;

        // Check cache for GET requests
        if (useCache && (!options.method || options.method === 'GET')) {
            const cached = this.getFromCache(cacheKey);
            if (cached) return cached;
        }

        // Deduplicate concurrent identical requests
        if (this.pendingRequests.has(cacheKey)) {
            return this.pendingRequests.get(cacheKey);
        }

        const requestPromise = this.executeRequest(endpoint, options, cacheKey, useCache);
        this.pendingRequests.set(cacheKey, requestPromise);

        try {
            return await requestPromise;
        } finally {
            this.pendingRequests.delete(cacheKey);
        }
    }

    async executeRequest(endpoint, options, cacheKey, useCache) {
        try {
            const response = await fetch(`${API_BASE}${endpoint}`, {
                ...options,
                headers: this.getHeaders()
            });

            // Handle authentication errors
            if (response.status === 401) {
                this.handleAuthError();
                throw new Error('Session expired. Please login again.');
            }

            // Handle other HTTP errors
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || `Request failed: ${response.status}`);
            }

            const data = await response.json();

            // Cache successful GET responses
            if (useCache && (!options.method || options.method === 'GET')) {
                this.setCache(cacheKey, data);
            }

            return data;

        } catch (error) {
            console.error(`API Error [${endpoint}]:`, error);
            throw error;
        }
    }

    // Cache management
    getFromCache(key) {
        const cached = this.cache.get(key);
        if (cached && Date.now() - cached.timestamp < this.cacheDuration) {
            return cached.data;
        }
        this.cache.delete(key);
        return null;
    }

    setCache(key, data) {
        this.cache.set(key, {
            data,
            timestamp: Date.now()
        });
    }

    clearCache() {
        this.cache.clear();
    }

    // Handle authentication errors
    handleAuthError() {
        this.token = null;
        localStorage.removeItem('token');
        // Redirect to login if not already there
        if (!window.location.pathname.includes('login')) {
            window.location.href = 'login.html';
        }
    }

    // ==================== Authentication ====================

    async login(username, password) {
        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);

        const response = await fetch(`${API_BASE}/api/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: formData
        });

        if (!response.ok) {
            const error = await response.json().catch(() => ({}));
            throw new Error(error.detail || 'Invalid credentials');
        }

        const data = await response.json();
        this.token = data.access_token;
        localStorage.setItem('token', this.token);
        this.clearCache();
        return data;
    }

    async register(userData) {
        return this.request('/api/auth/register', {
            method: 'POST',
            body: JSON.stringify(userData)
        });
    }

    async getCurrentUser() {
        return this.request('/api/auth/me', {}, true);
    }

    logout() {
        this.token = null;
        localStorage.removeItem('token');
        this.clearCache();
        window.location.href = 'login.html';
    }

    isAuthenticated() {
        return !!this.token;
    }

    // ==================== Dashboard & Statistics ====================

    async getDashboardStats() {
        return this.request('/api/dashboard/stats', {}, true);
    }

    async getFraudTrends(days = 30) {
        return this.request(`/api/dashboard/trends?days=${days}`, {}, true);
    }

    // ==================== Health Check ====================

    async getHealth() {
        return this.request('/health');
    }

    async checkConnection() {
        try {
            await this.getHealth();
            return true;
        } catch {
            return false;
        }
    }

    // ==================== Trades ====================

    async getTrades(params = {}) {
        const queryString = this.buildQueryString(params);
        return this.request(`/api/trades${queryString}`, {}, true);
    }

    async getTrade(tradeId) {
        return this.request(`/api/trades/${tradeId}`, {}, true);
    }

    async createTrade(tradeData) {
        this.clearCache(); // Invalidate cache
        return this.request('/api/trades', {
            method: 'POST',
            body: JSON.stringify(tradeData)
        });
    }

    async getTradeHistory(userId, limit = 50) {
        return this.request(`/api/trades?user_id=${userId}&limit=${limit}`, {}, true);
    }

    // ==================== Alerts ====================

    async getAlerts(params = {}) {
        const queryString = this.buildQueryString(params);
        return this.request(`/api/alerts${queryString}`, {}, true);
    }

    async getAlert(alertId) {
        return this.request(`/api/alerts/${alertId}`, {}, true);
    }

    async updateAlert(alertId, data) {
        this.clearCache(); // Invalidate cache
        return this.request(`/api/alerts/${alertId}`, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    async getAlertsByLevel(level) {
        return this.getAlerts({ alert_level: level });
    }

    async getPendingAlerts() {
        return this.getAlerts({ reviewed: 'false' });
    }

    async markAlertReviewed(alertId, notes = '') {
        return this.updateAlert(alertId, {
            reviewed: true,
            reviewer_notes: notes,
            reviewed_at: new Date().toISOString()
        });
    }

    // ==================== Users ====================

    async getUsers(params = {}) {
        const queryString = this.buildQueryString(params);
        return this.request(`/api/users${queryString}`, {}, true);
    }

    async getUser(userId) {
        return this.request(`/api/users/${userId}`, {}, true);
    }

    async getUserBehavior(userId) {
        return this.request(`/api/users/${userId}/behavior`, {}, true);
    }

    async searchUsers(query) {
        return this.getUsers({ search: query });
    }

    async getUsersByRisk(riskProfile) {
        return this.getUsers({ risk_profile: riskProfile });
    }

    // ==================== Stocks ====================

    async getStocks(params = {}) {
        const queryString = this.buildQueryString(params);
        return this.request(`/api/stocks${queryString}`, {}, true);
    }

    async getStock(stockId) {
        return this.request(`/api/stocks/${stockId}`, {}, true);
    }

    async getStocksBySector(sector) {
        return this.getStocks({ sector });
    }

    // ==================== Fraud Analysis ====================

    async analyzeTrade(tradeData) {
        return this.request('/api/analyze', {
            method: 'POST',
            body: JSON.stringify(tradeData)
        });
    }

    async batchAnalyze(trades) {
        const results = await Promise.all(
            trades.map(trade => this.analyzeTrade(trade))
        );
        return results;
    }

    // ==================== Model Management ====================

    async getModelStatus() {
        return this.request('/api/model/status', {}, true);
    }

    async trainModel() {
        this.clearCache();
        return this.request('/api/model/train', {
            method: 'POST'
        });
    }

    // ==================== Utility Methods ====================

    buildQueryString(params) {
        const filtered = Object.entries(params)
            .filter(([_, value]) => value !== '' && value !== null && value !== undefined);

        if (filtered.length === 0) return '';

        return '?' + filtered
            .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(value)}`)
            .join('&');
    }

    // Retry logic for failed requests
    async retryRequest(endpoint, options, maxRetries = 3) {
        let lastError;

        for (let i = 0; i < maxRetries; i++) {
            try {
                return await this.request(endpoint, options);
            } catch (error) {
                lastError = error;
                // Wait before retrying (exponential backoff)
                await new Promise(resolve => setTimeout(resolve, Math.pow(2, i) * 1000));
            }
        }

        throw lastError;
    }

    // Batch multiple API calls
    async batchRequest(requests) {
        return Promise.all(
            requests.map(({ endpoint, options }) =>
                this.request(endpoint, options)
            )
        );
    }

    // Subscribe to real-time updates (placeholder for WebSocket)
    subscribe(event, callback) {
        // Would be implemented with WebSocket
        console.log(`Subscribed to ${event}`);
    }

    unsubscribe(event) {
        console.log(`Unsubscribed from ${event}`);
    }
}

// Export singleton instance
const api = new ApiService();

// Also export class for testing
window.ApiService = ApiService;
window.api = api;
