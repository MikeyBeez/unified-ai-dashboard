#!/bin/bash
# Install the Unified AI Dashboard as a service

PLIST_NAME="com.mikeybee.unified_ai_dashboard"
PLIST_FILE="${PLIST_NAME}.plist"
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"

echo "Installing Unified AI Dashboard service..."

# Create LaunchAgents directory if it doesn't exist
mkdir -p "$LAUNCH_AGENTS_DIR"

# Copy plist file
cp "$PLIST_FILE" "$LAUNCH_AGENTS_DIR/"

# Load the service
echo "Loading service..."
launchctl load -w "$LAUNCH_AGENTS_DIR/$PLIST_FILE"

# Check if service is running
sleep 2
if launchctl list | grep -q "$PLIST_NAME"; then
    echo "✓ Service installed and running!"
    echo ""
    echo "Dashboard available at: http://localhost:8200"
    echo ""
    echo "Service management commands:"
    echo "  Status: launchctl list | grep $PLIST_NAME"
    echo "  Stop:   launchctl unload $LAUNCH_AGENTS_DIR/$PLIST_FILE"
    echo "  Start:  launchctl load $LAUNCH_AGENTS_DIR/$PLIST_FILE"
    echo "  Logs:   tail -f logs/dashboard.log"
else
    echo "✗ Failed to start service"
    echo "Check logs at: logs/dashboard-error.log"
fi
