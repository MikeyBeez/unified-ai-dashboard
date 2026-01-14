// WebSocket Client for Real-time Updates
class DashboardWebSocket {
    constructor() {
        this.ws = null;
        this.reconnectInterval = 5000;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 10;
        this.subscriptions = new Set();
        this.eventHandlers = new Map();
        this.isConnected = false;
        
        // Initialize default handlers
        this.setupDefaultHandlers();
    }
    
    connect() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws`;
        
        console.log('Connecting to WebSocket:', wsUrl);
        
        try {
            this.ws = new WebSocket(wsUrl);
            
            this.ws.onopen = () => this.onOpen();
            this.ws.onmessage = (event) => this.onMessage(event);
            this.ws.onclose = () => this.onClose();
            this.ws.onerror = (error) => this.onError(error);
        } catch (error) {
            console.error('WebSocket connection error:', error);
            this.scheduleReconnect();
        }
    }
    
    onOpen() {
        console.log('WebSocket connected');
        this.isConnected = true;
        this.reconnectAttempts = 0;
        
        // Update UI to show connected status
        this.updateConnectionStatus('connected');
        
        // Resubscribe to all channels
        this.subscriptions.forEach(channel => {
            this.subscribe(channel);
        });
        
        // Start heartbeat
        this.startHeartbeat();
    }
    
    onMessage(event) {
        try {
            const data = JSON.parse(event.data);
            console.log('WebSocket message:', data);
            
            // Handle different message types
            if (data.type && this.eventHandlers.has(data.type)) {
                this.eventHandlers.get(data.type)(data);
            }
            
            // Handle channel-specific messages
            if (data.channel && this.eventHandlers.has(data.channel)) {
                this.eventHandlers.get(data.channel)(data);
            }
        } catch (error) {
            console.error('Error parsing WebSocket message:', error);
        }
    }
    
    onClose() {
        console.log('WebSocket disconnected');
        this.isConnected = false;
        this.updateConnectionStatus('disconnected');
        this.stopHeartbeat();
        this.scheduleReconnect();
    }
    
    onError(error) {
        console.error('WebSocket error:', error);
        this.updateConnectionStatus('error');
    }
    
    subscribe(channel) {
        this.subscriptions.add(channel);
        
        if (this.isConnected) {
            this.send({
                type: 'subscribe',
                channel: channel
            });
        }
    }
    
    unsubscribe(channel) {
        this.subscriptions.delete(channel);
        
        if (this.isConnected) {
            this.send({
                type: 'unsubscribe',
                channel: channel
            });
        }
    }
    
    send(data) {
        if (this.isConnected && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(data));
        } else {
            console.warn('WebSocket not connected, cannot send:', data);
        }
    }
    
    on(event, handler) {
        this.eventHandlers.set(event, handler);
    }
    
    off(event) {
        this.eventHandlers.delete(event);
    }
    
    scheduleReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('Max reconnection attempts reached');
            this.updateConnectionStatus('failed');
            return;
        }
        
        this.reconnectAttempts++;
        console.log(`Reconnecting in ${this.reconnectInterval}ms... (attempt ${this.reconnectAttempts})`);
        
        setTimeout(() => {
            this.connect();
        }, this.reconnectInterval);
    }
    
    startHeartbeat() {
        this.heartbeatInterval = setInterval(() => {
            this.send({ type: 'ping' });
        }, 30000); // Ping every 30 seconds
    }
    
    stopHeartbeat() {
        if (this.heartbeatInterval) {
            clearInterval(this.heartbeatInterval);
            this.heartbeatInterval = null;
        }
    }
    
    updateConnectionStatus(status) {
        const indicator = document.querySelector('.refresh-dot');
        const text = document.querySelector('.refresh-indicator span');
        
        if (indicator && text) {
            switch (status) {
                case 'connected':
                    indicator.style.background = '#00ff88';
                    text.textContent = 'Live Updates';
                    break;
                case 'disconnected':
                    indicator.style.background = '#ffaa00';
                    text.textContent = 'Reconnecting...';
                    break;
                case 'error':
                case 'failed':
                    indicator.style.background = '#ff4444';
                    text.textContent = 'Connection Failed';
                    break;
            }
        }
    }
    
    setupDefaultHandlers() {
        // Connection status
        this.on('connection', (data) => {
            console.log('Connection established:', data.client_id);
        });
        
        // Subscription confirmations
        this.on('subscription', (data) => {
            console.log(`${data.status} channel:`, data.channel);
        });
        
        // System status updates
        this.on('system_status', (data) => {
            if (data.type === 'status_update') {
                this.handleSystemStatusUpdate(data);
            }
        });
        
        // Task updates
        this.on('task_updates', (data) => {
            if (data.type === 'task_update') {
                this.handleTaskUpdate(data);
            }
        });
        
        // Execution output
        this.on('execution_output', (data) => {
            if (data.type === 'execution_output') {
                this.handleExecutionOutput(data);
            }
        });
        
        // Queue statistics
        this.on('queue_stats', (data) => {
            if (data.type === 'queue_stats') {
                this.handleQueueStats(data);
            }
        });
        
        // Alerts
        this.on('alerts', (data) => {
            if (data.type === 'alert') {
                this.handleAlert(data);
            }
        });
    }
    
    handleSystemStatusUpdate(data) {
        // Update system status in UI
        const { service_id, status } = data;
        
        if (service_id === 'cortex') {
            updateSystemStatus('cortex', status.status || 'offline', status);
        } else if (service_id === 'nexus') {
            updateSystemStatus('nexus', status.status || 'offline', status);
        }
    }
    
    handleTaskUpdate(data) {
        const { task } = data;
        
        // Update task in the UI
        if (window.allTasks) {
            window.allTasks.set(task.id, task);
        }
        
        // Refresh the execution queue display
        if (window.updateExecutionQueue) {
            const tasks = Array.from(window.allTasks.values());
            window.updateExecutionQueue(tasks);
        }
        
        // Show notification for completed tasks
        if (task.status === 'completed' || task.status === 'failed') {
            this.showNotification(
                `Task ${task.status}`,
                task.description,
                task.status === 'completed' ? 'success' : 'error'
            );
        }
    }
    
    handleExecutionOutput(data) {
        const { task_id, output_type, output } = data;
        
        // Find the task detail element
        const taskElement = document.getElementById(`task-${task_id}`);
        if (!taskElement) return;
        
        // Find or create output section
        let outputSection = taskElement.querySelector(`.${output_type}-output`);
        if (!outputSection) {
            const outputContainer = document.createElement('div');
            outputContainer.className = 'output-section';
            outputContainer.innerHTML = `
                <div class="output-label">${output_type === 'stdout' ? 'Standard Output:' : 'Error Output:'}</div>
                <div class="task-output ${output_type}-output" style="${output_type === 'stderr' ? 'color: #ff6666;' : ''}"></div>
            `;
            taskElement.appendChild(outputContainer);
            outputSection = outputContainer.querySelector(`.${output_type}-output`);
        }
        
        // Append output (streaming)
        outputSection.textContent += output;
        outputSection.scrollTop = outputSection.scrollHeight;
    }
    
    handleQueueStats(data) {
        const { stats } = data;
        
        // Update queue statistics in UI
        if (window.updateQueueStats) {
            window.updateQueueStats(stats);
        }
    }
    
    handleAlert(data) {
        const { level, message, details } = data;
        
        // Show notification
        this.showNotification(
            `System Alert: ${level}`,
            message,
            level
        );
        
        // Log to console with details
        console[level === 'error' ? 'error' : 'warn']('System Alert:', message, details);
    }
    
    showNotification(title, message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <div class="notification-title">${title}</div>
            <div class="notification-message">${message}</div>
        `;
        
        // Add styles if not already present
        if (!document.getElementById('notification-styles')) {
            const style = document.createElement('style');
            style.id = 'notification-styles';
            style.textContent = `
                .notification {
                    position: fixed;
                    top: 20px;
                    right: 20px;
                    background: #1a1a1a;
                    border: 2px solid #333;
                    border-radius: 8px;
                    padding: 16px 20px;
                    max-width: 400px;
                    box-shadow: 0 4px 20px rgba(0,0,0,0.5);
                    z-index: 1000;
                    animation: slideIn 0.3s ease-out;
                }
                
                @keyframes slideIn {
                    from {
                        transform: translateX(100%);
                        opacity: 0;
                    }
                    to {
                        transform: translateX(0);
                        opacity: 1;
                    }
                }
                
                .notification-success {
                    border-color: #00ff88;
                }
                
                .notification-error {
                    border-color: #ff4444;
                }
                
                .notification-warning {
                    border-color: #ffaa00;
                }
                
                .notification-title {
                    font-weight: bold;
                    margin-bottom: 5px;
                }
                
                .notification-message {
                    font-size: 14px;
                    color: #ccc;
                }
            `;
            document.head.appendChild(style);
        }
        
        // Add to document
        document.body.appendChild(notification);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            notification.style.animation = 'slideIn 0.3s ease-out reverse';
            setTimeout(() => {
                notification.remove();
            }, 300);
        }, 5000);
    }
    
    disconnect() {
        this.stopHeartbeat();
        if (this.ws) {
            this.ws.close();
        }
    }
}

// Initialize WebSocket when DOM is ready
let dashboardWS = null;

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeWebSocket);
} else {
    initializeWebSocket();
}

function initializeWebSocket() {
    dashboardWS = new DashboardWebSocket();
    dashboardWS.connect();
    
    // Subscribe to all channels
    dashboardWS.subscribe('system_status');
    dashboardWS.subscribe('task_updates');
    dashboardWS.subscribe('execution_output');
    dashboardWS.subscribe('queue_stats');
    dashboardWS.subscribe('alerts');
    
    // Make it globally available
    window.dashboardWS = dashboardWS;
}
