#!/usr/bin/env python3
"""
Setup and launch Unified AI Dashboard using Nexus_3 execution queue
"""
import requests
import json
import time
import os

NEXUS_URL = "http://localhost:8100"
DASHBOARD_DIR = "/Users/bard/Code/unified_ai_dashboard"

def create_task(description, command, args=None, priority=5, working_directory=None):
    """Create a task in Nexus_3"""
    task_data = {
        "type": "generation",
        "description": description,
        "parameters": {
            "command": command,
            "args": args or [],
            "capture_output": True,
            "working_directory": working_directory
        },
        "priority": priority
    }
    
    try:
        response = requests.post(f"{NEXUS_URL}/tasks", json=task_data)
        if response.status_code == 200:
            result = response.json()
            print(f"✓ Created task: {description} (ID: {result['id']})")
            return result['id']
        else:
            print(f"✗ Failed to create task: {description}")
            return None
    except Exception as e:
        print(f"✗ Error creating task: {e}")
        return None

def wait_for_task(task_id, timeout=60):
    """Wait for a task to complete"""
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            response = requests.get(f"{NEXUS_URL}/tasks/{task_id}")
            if response.status_code == 200:
                task = response.json()
                if task['status'] in ['completed', 'failed']:
                    return task
        except:
            pass
        time.sleep(1)
    return None

def main():
    print("Setting up Unified AI Dashboard via Nexus_3...")
    print(f"Dashboard directory: {DASHBOARD_DIR}")
    print()
    
    # Check if Nexus is running
    try:
        response = requests.get(f"{NEXUS_URL}/health")
        if response.status_code != 200:
            print("✗ Nexus_3 is not running!")
            print("Please start it first: cd /Users/bard/Code/nexus_3 && make service-start")
            return
    except:
        print("✗ Cannot connect to Nexus_3!")
        print("Please start it first: cd /Users/bard/Code/nexus_3 && make service-start")
        return
    
    print("✓ Nexus_3 is running")
    print()
    
    # Task 1: Create virtual environment
    print("Step 1: Creating virtual environment...")
    task_id = create_task(
        "Create Python virtual environment",
        "python3",
        ["-m", "venv", ".venv"],
        priority=9,
        working_directory=DASHBOARD_DIR
    )
    if task_id:
        task = wait_for_task(task_id)
        if task and task['status'] == 'completed':
            print("✓ Virtual environment created")
        else:
            print("✗ Failed to create virtual environment")
            return
    
    # Task 2: Install dependencies
    print("\nStep 2: Installing dependencies...")
    task_id = create_task(
        "Install Python dependencies",
        f"{DASHBOARD_DIR}/.venv/bin/pip",
        ["install", "-r", "requirements.txt"],
        priority=9,
        working_directory=DASHBOARD_DIR
    )
    if task_id:
        task = wait_for_task(task_id, timeout=120)
        if task and task['status'] == 'completed':
            print("✓ Dependencies installed")
        else:
            print("✗ Failed to install dependencies")
            return
    
    # Task 3: Create logs directory
    print("\nStep 3: Creating logs directory...")
    task_id = create_task(
        "Create logs directory",
        "mkdir",
        ["-p", "logs"],
        priority=8,
        working_directory=DASHBOARD_DIR
    )
    if task_id:
        task = wait_for_task(task_id)
        if task and task['status'] == 'completed':
            print("✓ Logs directory created")
    
    # Task 4: Install launchctl service
    print("\nStep 4: Installing launchctl service...")
    task_id = create_task(
        "Copy plist to LaunchAgents",
        "cp",
        [
            f"{DASHBOARD_DIR}/com.mikeybee.unified_ai_dashboard.plist",
            f"{os.path.expanduser('~')}/Library/LaunchAgents/"
        ],
        priority=8
    )
    if task_id:
        task = wait_for_task(task_id)
        if task and task['status'] == 'completed':
            print("✓ Service plist copied")
    
    # Task 5: Load the service
    print("\nStep 5: Starting dashboard service...")
    task_id = create_task(
        "Load dashboard service",
        "launchctl",
        [
            "load", "-w",
            f"{os.path.expanduser('~')}/Library/LaunchAgents/com.mikeybee.unified_ai_dashboard.plist"
        ],
        priority=9
    )
    if task_id:
        task = wait_for_task(task_id)
        if task and task['status'] == 'completed':
            print("✓ Dashboard service started")
    
    # Task 6: Open dashboard in browser
    print("\nStep 6: Opening dashboard...")
    time.sleep(3)  # Give service time to start
    task_id = create_task(
        "Open dashboard in browser",
        "open",
        ["http://localhost:8200"],
        priority=5
    )
    if task_id:
        task = wait_for_task(task_id)
        if task and task['status'] == 'completed':
            print("✓ Dashboard opened in browser")
    
    print("\n" + "="*50)
    print("✅ Unified AI Dashboard setup complete!")
    print("\nDashboard URL: http://localhost:8200")
    print("\nService management:")
    print("  Status: launchctl list | grep unified_ai_dashboard")
    print("  Logs:   tail -f", f"{DASHBOARD_DIR}/logs/dashboard.log")
    print("\nTo run the menu bar app:")
    print(f"  {DASHBOARD_DIR}/.venv/bin/python {DASHBOARD_DIR}/menubar_app.py")
    print("="*50)

if __name__ == "__main__":
    main()
