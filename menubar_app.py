#!/usr/bin/env python3
"""
AI Dashboard Menu Bar App
Provides quick access to the Unified AI Dashboard from the macOS menu bar
"""
import rumps
import webbrowser
import subprocess
import requests
import json
from datetime import datetime

class AIStatusBarApp(rumps.App):
    def __init__(self):
        super(AIStatusBarApp, self).__init__(
            "AI",
            icon="🤖",
            quit_button="Quit AI Dashboard"
        )
        
        # Dashboard URL
        self.dashboard_url = "http://localhost:8200"
        
        # Service status
        self.cortex_status = "Unknown"
        self.nexus_status = "Unknown"
        
        # Update timer
        self.timer = rumps.Timer(self.update_status, 10)
        self.timer.start()
        
        # Initial update
        self.update_status(None)
    
    def update_status(self, _):
        """Update service status"""
        try:
            response = requests.get(f"{self.dashboard_url}/api/services", timeout=2)
            if response.status_code == 200:
                services = response.json()
                
                # Update status
                self.cortex_status = services.get('cortex', {}).get('status', 'offline')
                self.nexus_status = services.get('nexus', {}).get('status', 'offline')
                
                # Update icon based on status
                if self.cortex_status == 'online' and self.nexus_status == 'online':
                    self.icon = "🟢"
                elif self.cortex_status == 'online' or self.nexus_status == 'online':
                    self.icon = "🟡"
                else:
                    self.icon = "🔴"
            else:
                self.icon = "🔴"
                self.cortex_status = "Offline"
                self.nexus_status = "Offline"
        except:
            self.icon = "🔴"
            self.cortex_status = "Offline"
            self.nexus_status = "Offline"
    
    @rumps.clicked("Open Dashboard")
    def open_dashboard(self, _):
        """Open the dashboard in browser"""
        webbrowser.open(self.dashboard_url)
    
    @rumps.clicked("Status")
    def show_status(self, _):
        """Show service status"""
        status_window = rumps.Window(
            message=f"Service Status\n\nCortex_2: {self.cortex_status}\nNexus_3: {self.nexus_status}\n\nDashboard: {self.dashboard_url}",
            title="AI System Status",
            ok="OK",
            cancel=None
        )
        status_window.run()
    
    @rumps.separator
    @rumps.clicked("Create Test Task")
    def create_test_task(self, _):
        """Create a test task via Nexus"""
        try:
            response = requests.post(
                f"{self.dashboard_url}/api/nexus/tasks",
                json={
                    "type": "generation",
                    "description": "Test from Menu Bar",
                    "parameters": {
                        "command": "echo",
                        "args": ["Hello from Menu Bar!"],
                        "capture_output": True
                    },
                    "priority": 5
                },
                timeout=5
            )
            
            if response.status_code == 200:
                rumps.notification(
                    "Task Created",
                    "AI Dashboard",
                    "Test task submitted successfully"
                )
            else:
                rumps.notification(
                    "Task Failed",
                    "AI Dashboard",
                    "Failed to create test task"
                )
        except Exception as e:
            rumps.notification(
                "Error",
                "AI Dashboard",
                str(e)
            )
    
    @rumps.separator
    @rumps.clicked("Start All Services")
    def start_services(self, _):
        """Start all AI services"""
        try:
            # Start Cortex_2
            subprocess.run([
                "launchctl", "load", "-w",
                f"{os.path.expanduser('~')}/Library/LaunchAgents/com.mikeybee.cortex2.plist"
            ])
            
            # Start Nexus_3
            subprocess.run([
                "launchctl", "load", "-w",
                f"{os.path.expanduser('~')}/Library/LaunchAgents/com.mikeybee.nexus3.plist"
            ])
            
            rumps.notification(
                "Services Started",
                "AI Dashboard",
                "Starting Cortex_2 and Nexus_3..."
            )
        except Exception as e:
            rumps.notification(
                "Error",
                "AI Dashboard",
                f"Failed to start services: {str(e)}"
            )
    
    @rumps.clicked("Stop All Services")
    def stop_services(self, _):
        """Stop all AI services"""
        try:
            # Stop Cortex_2
            subprocess.run([
                "launchctl", "unload",
                f"{os.path.expanduser('~')}/Library/LaunchAgents/com.mikeybee.cortex2.plist"
            ])
            
            # Stop Nexus_3
            subprocess.run([
                "launchctl", "unload",
                f"{os.path.expanduser('~')}/Library/LaunchAgents/com.mikeybee.nexus3.plist"
            ])
            
            rumps.notification(
                "Services Stopped",
                "AI Dashboard",
                "Stopped Cortex_2 and Nexus_3"
            )
        except Exception as e:
            rumps.notification(
                "Error",
                "AI Dashboard",
                f"Failed to stop services: {str(e)}"
            )
    
    @rumps.separator
    @rumps.clicked("View Logs")
    def view_logs(self, _):
        """Open Console app to view logs"""
        subprocess.run(["open", "/System/Applications/Utilities/Console.app"])
        rumps.notification(
            "Logs",
            "AI Dashboard",
            "Opening Console app for logs"
        )


if __name__ == "__main__":
    import os
    
    # Add rumps to requirements if not present
    try:
        import rumps
    except ImportError:
        print("Installing rumps...")
        subprocess.run([sys.executable, "-m", "pip", "install", "rumps"])
        import rumps
    
    AIStatusBarApp().run()
