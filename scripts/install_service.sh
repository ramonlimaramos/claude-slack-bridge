#!/bin/bash
# Install claude-slack-bridge as a launchd service

set -e

echo "Installing claude-slack-bridge service..."

# Get current user and home directory
USER_NAME=$(whoami)
HOME_DIR="$HOME"

# Project directory (assumes script is run from project root or scripts/)
if [ -f "scripts/install_service.sh" ]; then
    PROJECT_DIR="$(pwd)"
elif [ -f "../launchd/com.user.claude-slack-bridge.plist" ]; then
    PROJECT_DIR="$(cd .. && pwd)"
else
    echo "Error: Cannot determine project directory"
    echo "Please run this script from the project root: ./scripts/install_service.sh"
    exit 1
fi

# Path to plist template
PLIST_TEMPLATE="$PROJECT_DIR/launchd/com.user.claude-slack-bridge.plist"
PLIST_DEST="$HOME_DIR/Library/LaunchAgents/com.user.claude-slack-bridge.plist"

# Check if template exists
if [ ! -f "$PLIST_TEMPLATE" ]; then
    echo "Error: Plist template not found at $PLIST_TEMPLATE"
    exit 1
fi

# Check if environment variables are set (read from .env or settings.local.json)
if [ -z "$SLACK_BOT_TOKEN" ] || [ -z "$SLACK_APP_TOKEN" ] || [ -z "$ALLOWED_SLACK_USER_IDS" ]; then
    echo "Error: Required environment variables not set"
    echo ""
    echo "Please set the following environment variables:"
    echo "  - SLACK_BOT_TOKEN"
    echo "  - SLACK_APP_TOKEN"
    echo "  - ALLOWED_SLACK_USER_IDS"
    echo "  - CLAUDE_WORK_DIR"
    echo "  - CLAUDE_CLI_PATH (optional)"
    echo ""
    echo "You can set them in .claude/settings.local.json or export them before running this script."
    exit 1
fi

echo "Creating plist with your configuration..."

# Find uv path
UV_PATH=$(which uv)
if [ -z "$UV_PATH" ]; then
    echo "Error: uv not found in PATH"
    echo "Please install uv: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Find Claude CLI path if not set
if [ -z "$CLAUDE_CLI_PATH" ]; then
    echo "CLAUDE_CLI_PATH not set, attempting to auto-detect..."
    if [ -f "$HOME_DIR/.asdf/shims/claude" ]; then
        CLAUDE_CLI_PATH="$HOME_DIR/.asdf/shims/claude"
    elif [ -f "/usr/local/bin/claude" ]; then
        CLAUDE_CLI_PATH="/usr/local/bin/claude"
    else
        echo "Error: Could not find Claude CLI"
        echo "Please set CLAUDE_CLI_PATH environment variable"
        exit 1
    fi
    echo "Found Claude CLI at: $CLAUDE_CLI_PATH"
fi

# Create plist with actual values
sed -e "s|/Users/YOUR_USERNAME|$HOME_DIR|g" \
    -e "s|YOUR_SLACK_BOT_TOKEN|$SLACK_BOT_TOKEN|g" \
    -e "s|YOUR_SLACK_APP_TOKEN|$SLACK_APP_TOKEN|g" \
    -e "s|YOUR_USER_ID|$ALLOWED_SLACK_USER_IDS|g" \
    -e "s|/Users/YOUR_USERNAME/Developer/your-project|${CLAUDE_WORK_DIR:-$HOME_DIR/Developer}|g" \
    -e "s|/Users/YOUR_USERNAME/.asdf/installs/nodejs/20.5.1/bin/claude|$CLAUDE_CLI_PATH|g" \
    -e "s|/Users/YOUR_USERNAME/.local/bin/uv|$UV_PATH|g" \
    -e "s|/Users/YOUR_USERNAME/Developer/personal/python/claude-slack-bridge|$PROJECT_DIR|g" \
    "$PLIST_TEMPLATE" > "$PLIST_DEST"

echo "Plist created at: $PLIST_DEST"

# Create logs directory
mkdir -p "$HOME_DIR/.claude-slack-bridge/logs"

# Load the service
echo "Loading service..."
launchctl load -w "$PLIST_DEST"

# Wait a moment for service to start
sleep 2

# Check if service is running
if launchctl list | grep -q "claude-slack-bridge"; then
    echo ""
    echo "✓ Service installed and started successfully!"
    echo ""
    echo "Service management commands:"
    echo "  Status:    launchctl list | grep claude-slack-bridge"
    echo "  Logs:      tail -f ~/.claude-slack-bridge/logs/bot.log"
    echo "  Stop:      launchctl unload ~/Library/LaunchAgents/com.user.claude-slack-bridge.plist"
    echo "  Start:     launchctl load ~/Library/LaunchAgents/com.user.claude-slack-bridge.plist"
    echo "  Uninstall: ./scripts/uninstall_service.sh"
    echo ""
else
    echo ""
    echo "⚠ Service may not have started correctly"
    echo "Check logs: tail -f ~/.claude-slack-bridge/logs/stderr.log"
    echo ""
fi
