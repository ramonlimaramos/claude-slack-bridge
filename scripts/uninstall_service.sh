#!/bin/bash
# Uninstall claude-slack-bridge launchd service

set -e

echo "Uninstalling claude-slack-bridge service..."

HOME_DIR="$HOME"
PLIST_PATH="$HOME_DIR/Library/LaunchAgents/com.user.claude-slack-bridge.plist"

if [ ! -f "$PLIST_PATH" ]; then
    echo "Service not installed (plist not found at $PLIST_PATH)"
    exit 0
fi

# Unload the service
echo "Unloading service..."
launchctl unload "$PLIST_PATH" 2>/dev/null || true

# Wait a moment
sleep 1

# Remove the plist
echo "Removing plist..."
rm "$PLIST_PATH"

echo ""
echo "✓ Service uninstalled successfully!"
echo ""
echo "Note: Logs are preserved at ~/.claude-slack-bridge/logs/"
echo "To remove logs: rm -rf ~/.claude-slack-bridge/"
echo ""
