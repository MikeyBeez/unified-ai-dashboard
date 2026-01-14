// Push Notification Support for Dashboard
class NotificationManager {
    constructor() {
        this.permission = Notification.permission || 'default';
        this.enabled = false;
        this.init();
    }
    
    async init() {
        // Check if notifications are supported
        if (!('Notification' in window)) {
            console.warn('This browser does not support notifications');
            return;
        }
        
        // Request permission if not already granted
        if (this.permission === 'default') {
            await this.requestPermission();
        }
        
        this.enabled = this.permission === 'granted';
        this.updateUI();
    }
    
    async requestPermission() {
        try {
            this.permission = await Notification.requestPermission();
            this.enabled = this.permission === 'granted';
            this.updateUI();
            
            if (this.enabled) {
                this.showNotification('Notifications Enabled', {
                    body: 'You will now receive updates from the AI Dashboard',
                    icon: '/static/icon.png',
                    tag: 'permission-granted'
                });
            }
        } catch (error) {
            console.error('Failed to request notification permission:', error);
        }
    }
    
    showNotification(title, options = {}) {
        if (!this.enabled) return;
        
        const defaultOptions = {
            icon: '/static/icon.png',
            badge: '/static/badge.png',
            vibrate: [200, 100, 200],
            requireInteraction: false,
            silent: false,
            timestamp: Date.now()
        };
        
        const notification = new Notification(title, { ...defaultOptions, ...options });
        
        // Handle notification click
        notification.onclick = (event) => {
            event.preventDefault();
            window.focus();
            notification.close();
            
            // Handle specific actions based on tag
            if (options.tag === 'task-completed' && options.data?.taskId) {
                // Scroll to the task
                const taskElement = document.getElementById(`task-${options.data.taskId}`);
                if (taskElement) {
                    taskElement.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }
            }
        };
        
        return notification;
    }
    
    updateUI() {
        // Add notification toggle to the controls
        const controls = document.querySelector('.controls');
        if (!controls || document.getElementById('notificationToggle')) return;
        
        const toggleBtn = document.createElement('button');
        toggleBtn.id = 'notificationToggle';
        toggleBtn.className = 'btn btn-secondary';
        toggleBtn.innerHTML = `
            <span>${this.getIcon()}</span> Notifications
        `;
        toggleBtn.onclick = () => this.toggle();
        
        controls.insertBefore(toggleBtn, controls.firstChild);
    }
    
    getIcon() {
        if (!('Notification' in window)) return '❌';
        if (this.permission === 'denied') return '🚫';
        if (this.permission === 'default') return '❓';
        return this.enabled ? '🔔' : '🔕';
    }
    
    async toggle() {
        if (this.permission === 'denied') {
            alert('Notifications are blocked. Please enable them in your browser settings.');
            return;
        }
        
        if (this.permission === 'default') {
            await this.requestPermission();
            return;
        }
        
        this.enabled = !this.enabled;
        this.updateUI();
        
        if (this.enabled) {
            this.showNotification('Notifications Enabled', {
                body: 'You will receive updates for important events',
                tag: 'toggle-enabled'
            });
        }
    }
    
    // Integration with WebSocket events
    setupWebSocketHandlers() {
        if (!window.dashboardWS) return;
        
        // Task completion notifications
        window.dashboardWS.on('task_completed', (data) => {
            if (!this.enabled) return;
            
            const task = data.task;
            this.showNotification(`Task ${task.status}: ${task.description}`, {
                body: `Task completed in ${task.execution_time?.toFixed(2)}s`,
                icon: task.status === 'completed' ? '/static/success.png' : '/static/error.png',
                tag: 'task-completed',
                data: { taskId: task.id }
            });
        });
        
        // System alerts
        window.dashboardWS.on('alert', (data) => {
            if (!this.enabled) return;
            
            const { level, message } = data;
            if (level === 'critical' || level === 'error') {
                this.showNotification(`System Alert: ${level.toUpperCase()}`, {
                    body: message,
                    icon: '/static/alert.png',
                    tag: 'system-alert',
                    requireInteraction: level === 'critical'
                });
            }
        });
        
        // Service status changes
        window.dashboardWS.on('service_status_change', (data) => {
            if (!this.enabled) return;
            
            const { service, oldStatus, newStatus } = data;
            if (oldStatus !== newStatus && (newStatus === 'offline' || oldStatus === 'offline')) {
                this.showNotification(`Service ${service}: ${newStatus}`, {
                    body: `${service} is now ${newStatus}`,
                    icon: newStatus === 'online' ? '/static/online.png' : '/static/offline.png',
                    tag: 'service-status'
                });
            }
        });
    }
}

// Initialize notification manager
let notificationManager = null;

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        notificationManager = new NotificationManager();
        
        // Setup WebSocket handlers when ready
        setTimeout(() => {
            notificationManager.setupWebSocketHandlers();
        }, 1000);
    });
} else {
    notificationManager = new NotificationManager();
    notificationManager.setupWebSocketHandlers();
}

// Export for global access
window.notificationManager = notificationManager;
