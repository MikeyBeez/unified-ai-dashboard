# Unified AI Dashboard

A centralized web dashboard for monitoring and controlling all AI systems (Cortex_2, Nexus_3, and future services).

## Features

- **Single Web Server**: One service running on port 8200 that proxies to all AI systems
- **Complete Transparency**: Real-time view of execution queue, command output, and system status
- **Module Management**: Load/unload modules across all systems from one interface
- **Menu Bar App**: Quick access from macOS menu bar with status indicators
- **Service Management**: Runs as a launchctl service with proper Python environment

## Architecture

```
Unified Dashboard (port 8200)
    ├── Proxy to Cortex_2 (port 8000)
    │   └── /api/cortex/* → http://localhost:8000/*
    ├── Proxy to Nexus_3 (port 8100)
    │   └── /api/nexus/* → http://localhost:8100/*
    └── Static Dashboard UI
        └── Real-time updates via polling
```

## Quick Start

### Option 1: Setup via Nexus_3 (Recommended)

If Nexus_3 is running, you can use it to set up the dashboard:

```bash
cd /Users/bard/Code/unified_ai_dashboard
python3 setup_via_nexus.py
```

This will use Nexus_3's execution queue to:
1. Create virtual environment
2. Install dependencies
3. Set up the service
4. Start the dashboard
5. Open it in your browser

### Option 2: Manual Setup

```bash
cd /Users/bard/Code/unified_ai_dashboard

# Setup
./setup.sh

# Install as service
./install_service.sh
```

## Access Points

- **Web Dashboard**: http://localhost:8200
- **Menu Bar App**: Run `./menubar_app.py` for quick access

## Menu Bar App

The menu bar app provides:
- 🟢 Green: All systems online
- 🟡 Yellow: Some systems online
- 🔴 Red: All systems offline

Features:
- Click to open dashboard
- View system status
- Create test tasks
- Start/stop all services

To run the menu bar app:
```bash
.venv/bin/python menubar_app.py
```

## Service Management

The dashboard runs as a launchctl service:

```bash
# Status
launchctl list | grep unified_ai_dashboard

# Logs
tail -f logs/dashboard.log

# Stop
launchctl unload ~/Library/LaunchAgents/com.mikeybee.unified_ai_dashboard.plist

# Start
launchctl load -w ~/Library/LaunchAgents/com.mikeybee.unified_ai_dashboard.plist
```

## API Endpoints

The dashboard provides proxy endpoints to all services:

- `/api/cortex/*` - Proxies to Cortex_2
- `/api/nexus/*` - Proxies to Nexus_3
- `/api/services` - Combined service status
- `/health` - Dashboard health check

## Dashboard Features

### Execution Queue Visualization
- Three priority lanes: Urgent, Normal, Batch
- Real-time task movement
- Click tasks to see full output

### Module Management
- See all available modules
- Load/unload with one click
- Module status indicators

### Command Transparency
- Full command line visibility
- Real-time stdout/stderr
- Error tracking
- Execution timing

## Requirements

- Python 3.8+
- macOS (for launchctl and menu bar app)
- Cortex_2 and Nexus_3 services

## Troubleshooting

If services show as offline:
1. Check if they're running:
   ```bash
   curl http://localhost:8000/health  # Cortex_2
   curl http://localhost:8100/health  # Nexus_3
   ```

2. Start them if needed:
   ```bash
   cd /Users/bard/Code/cortex_2 && make service-start
   cd /Users/bard/Code/nexus_3 && make service-start
   ```

3. Check dashboard logs:
   ```bash
   tail -f /Users/bard/Code/unified_ai_dashboard/logs/dashboard.log
   ```

## Development

To run in development mode:
```bash
source .venv/bin/activate
python server.py
```

## Future Enhancements

- WebSocket support for instant updates
- More services (Anna, etc.)
- Task creation UI
- Historical data and analytics
- System resource monitoring
