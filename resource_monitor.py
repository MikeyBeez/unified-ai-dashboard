"""Resource Monitoring for Dashboard"""
import psutil
import asyncio
from datetime import datetime
import json
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class ResourceMonitor:
    """Monitor system resources and service performance"""
    
    def __init__(self, history_size: int = 100):
        self.history_size = history_size
        self.cpu_history = []
        self.memory_history = []
        self.disk_history = []
        self.network_history = []
        self.process_stats = {}
        self.last_network = None
        self.monitoring = False
        
    async def start_monitoring(self, interval: int = 5):
        """Start monitoring resources"""
        self.monitoring = True
        logger.info("Starting resource monitoring")
        
        while self.monitoring:
            try:
                await self.collect_metrics()
                await asyncio.sleep(interval)
            except Exception as e:
                logger.error(f"Error collecting metrics: {e}")
                await asyncio.sleep(interval)
                
    def stop_monitoring(self):
        """Stop monitoring"""
        self.monitoring = False
        logger.info("Stopped resource monitoring")
        
    async def collect_metrics(self):
        """Collect current resource metrics"""
        timestamp = datetime.now().isoformat()
        
        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_per_core = psutil.cpu_percent(interval=1, percpu=True)
        self.cpu_history.append({
            "timestamp": timestamp,
            "total": cpu_percent,
            "per_core": cpu_per_core
        })
        
        # Memory metrics
        memory = psutil.virtual_memory()
        swap = psutil.swap_memory()
        self.memory_history.append({
            "timestamp": timestamp,
            "total": memory.total,
            "available": memory.available,
            "percent": memory.percent,
            "used": memory.used,
            "swap_percent": swap.percent
        })
        
        # Disk metrics
        disk = psutil.disk_usage('/')
        disk_io = psutil.disk_io_counters()
        self.disk_history.append({
            "timestamp": timestamp,
            "total": disk.total,
            "used": disk.used,
            "free": disk.free,
            "percent": disk.percent,
            "read_bytes": disk_io.read_bytes if disk_io else 0,
            "write_bytes": disk_io.write_bytes if disk_io else 0
        })
        
        # Network metrics
        network = psutil.net_io_counters()
        if self.last_network:
            bytes_sent_per_sec = network.bytes_sent - self.last_network.bytes_sent
            bytes_recv_per_sec = network.bytes_recv - self.last_network.bytes_recv
        else:
            bytes_sent_per_sec = 0
            bytes_recv_per_sec = 0
            
        self.network_history.append({
            "timestamp": timestamp,
            "bytes_sent_per_sec": bytes_sent_per_sec,
            "bytes_recv_per_sec": bytes_recv_per_sec,
            "packets_sent": network.packets_sent,
            "packets_recv": network.packets_recv
        })
        self.last_network = network
        
        # Process-specific stats
        await self.collect_process_stats()
        
        # Trim history
        self._trim_history()
        
        # Broadcast updates if WebSocket manager available
        try:
            from websocket_manager import broadcast_queue_stats
            await broadcast_queue_stats({
                "resources": self.get_current_stats()
            })
        except ImportError:
            pass
            
    async def collect_process_stats(self):
        """Collect stats for specific processes"""
        target_processes = ['python', 'node', 'uvicorn']
        
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
            try:
                pinfo = proc.info
                if any(target in pinfo['name'].lower() for target in target_processes):
                    self.process_stats[pinfo['pid']] = {
                        "name": pinfo['name'],
                        "cpu_percent": pinfo['cpu_percent'],
                        "memory_mb": pinfo['memory_info'].rss / 1024 / 1024 if pinfo['memory_info'] else 0,
                        "timestamp": datetime.now().isoformat()
                    }
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
                
    def _trim_history(self):
        """Keep history within size limits"""
        if len(self.cpu_history) > self.history_size:
            self.cpu_history = self.cpu_history[-self.history_size:]
        if len(self.memory_history) > self.history_size:
            self.memory_history = self.memory_history[-self.history_size:]
        if len(self.disk_history) > self.history_size:
            self.disk_history = self.disk_history[-self.history_size:]
        if len(self.network_history) > self.history_size:
            self.network_history = self.network_history[-self.history_size:]
            
    def get_current_stats(self) -> Dict:
        """Get current resource statistics"""
        return {
            "cpu": self.cpu_history[-1] if self.cpu_history else None,
            "memory": self.memory_history[-1] if self.memory_history else None,
            "disk": self.disk_history[-1] if self.disk_history else None,
            "network": self.network_history[-1] if self.network_history else None,
            "processes": list(self.process_stats.values())
        }
        
    def get_history(self, metric: str, points: int = 50) -> List[Dict]:
        """Get historical data for a metric"""
        histories = {
            "cpu": self.cpu_history,
            "memory": self.memory_history,
            "disk": self.disk_history,
            "network": self.network_history
        }
        
        history = histories.get(metric, [])
        if len(history) <= points:
            return history
            
        # Sample evenly from history
        step = len(history) / points
        sampled = []
        for i in range(points):
            idx = int(i * step)
            if idx < len(history):
                sampled.append(history[idx])
                
        return sampled
        
    def get_alerts(self) -> List[Dict]:
        """Check for resource alerts"""
        alerts = []
        
        if self.cpu_history and self.cpu_history[-1]['total'] > 90:
            alerts.append({
                "level": "warning",
                "type": "cpu",
                "message": f"High CPU usage: {self.cpu_history[-1]['total']:.1f}%"
            })
            
        if self.memory_history and self.memory_history[-1]['percent'] > 85:
            alerts.append({
                "level": "warning",
                "type": "memory",
                "message": f"High memory usage: {self.memory_history[-1]['percent']:.1f}%"
            })
            
        if self.disk_history and self.disk_history[-1]['percent'] > 90:
            alerts.append({
                "level": "critical",
                "type": "disk",
                "message": f"Low disk space: {self.disk_history[-1]['percent']:.1f}% used"
            })
            
        return alerts

# Global monitor instance
monitor = ResourceMonitor()

# API endpoints for resource data
async def get_resource_stats():
    """Get current resource statistics"""
    return {
        "current": monitor.get_current_stats(),
        "alerts": monitor.get_alerts()
    }
    
async def get_resource_history(metric: str, points: int = 50):
    """Get historical resource data"""
    return {
        "metric": metric,
        "data": monitor.get_history(metric, points)
    }
