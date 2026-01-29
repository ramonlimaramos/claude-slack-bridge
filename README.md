# Claude Slack Bridge

A Python-based Slack bot that enables remote control of Claude Code CLI via Slack from anywhere. Send commands to Claude from your smartphone or any device with Slack access.

## Features

- **Remote Claude Access**: Control Claude Code CLI from anywhere via Slack
- **Socket Mode**: No public webhooks needed, works behind NAT/firewall
- **User Authorization**: Restrict access to specific Slack users
- **Real-time Feedback**: Get status updates and formatted responses
- **Background Service**: Runs as launchd daemon on macOS

## Prerequisites

- **Python 3.12+**: Required for modern Python features
- **uv**: Fast Python package manager ([installation guide](https://github.com/astral-sh/uv))
- **Claude Code CLI**: Installed and configured
- **Slack Workspace**: Admin access to create a Slack app

## Installation

### 1. Clone and Install Dependencies

```bash
cd ~/Developer/personal/python/claude-slack-bridge
uv sync
```

### 2. Set Up Slack App

1. Go to [https://api.slack.com/apps](https://api.slack.com/apps) and create a new app
2. Enable **Socket Mode** in app settings
3. Generate an **App-Level Token** (with `connections:write` scope)
   - This will be your `SLACK_APP_TOKEN` (starts with `xapp-`)
4. Add Bot Token Scopes under "OAuth & Permissions":
   - `app_mentions:read` - Read when bot is mentioned
   - `channels:history` - Read channel messages
   - `chat:write` - Send messages
   - `files:write` - Upload files
   - `im:history` - Read DM history
   - `im:write` - Write DMs
5. Install app to your workspace and copy the **Bot User OAuth Token**
   - This will be your `SLACK_BOT_TOKEN` (starts with `xoxb-`)
6. Subscribe to bot events:
   - `app_mention` - When someone mentions your bot
   - `message.im` - Direct messages to your bot

### 3. Get Your Slack User ID

1. In Slack, click your profile picture
2. Select "Profile"
3. Click the three dots menu and select "Copy member ID"
4. Save this ID for `ALLOWED_SLACK_USER_IDS`

### 4. Configure Environment Variables

Create `.claude/settings.local.json`:

```json
{
  "environment": {
    "SLACK_BOT_TOKEN": "xoxb-your-bot-token",
    "SLACK_APP_TOKEN": "xapp-your-app-token",
    "ALLOWED_SLACK_USER_IDS": "U01234ABCDE",
    "CLAUDE_WORK_DIR": "/Users/yourusername/Developer/your-project",
    "CLAUDE_CLI_PATH": "/Users/yourusername/.asdf/installs/nodejs/20.5.1/bin/claude",
    "LOG_LEVEL": "INFO"
  }
}
```

Or use environment variables directly:

```bash
export SLACK_BOT_TOKEN="xoxb-your-bot-token"
export SLACK_APP_TOKEN="xapp-your-app-token"
export ALLOWED_SLACK_USER_IDS="U01234ABCDE,U56789FGHIJ"
export CLAUDE_WORK_DIR="$HOME/Developer/your-project"
export LOG_LEVEL="INFO"
# CLAUDE_CLI_PATH is optional - will auto-detect if not set
```

See `.env.example` for full configuration options.

## Usage

### Running Manually (Development)

```bash
# Using uv run
uv run python -m claude_slack_bridge

# Or install and use the command
uv run claude-slack-bridge
```

### Testing Configuration

```bash
# Run tests
uv run poe test

# Check code quality
uv run poe check

# Auto-fix code issues
uv run poe fix
```

## Configuration

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `SLACK_BOT_TOKEN` | Bot User OAuth Token from Slack app | `xoxb-123-456-abc` |
| `SLACK_APP_TOKEN` | App-Level Token for Socket Mode | `xapp-1-ABC-123-xyz` |
| `ALLOWED_SLACK_USER_IDS` | Comma-separated Slack user IDs | `U01234ABCDE,U56789FGHIJ` |
| `CLAUDE_WORK_DIR` | Directory where Claude CLI executes | `/Users/you/Developer/project` |

### Optional Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `CLAUDE_CLI_PATH` | Path to Claude CLI executable | Auto-detected |
| `LOG_LEVEL` | Logging verbosity | `INFO` |

## Development

### Project Structure

```
claude-slack-bridge/
├── src/claude_slack_bridge/
│   ├── __init__.py          # Package metadata
│   ├── __main__.py          # Entry point
│   ├── config.py            # Configuration loading
│   ├── utils.py             # Logging and utilities
│   ├── bot.py               # Slack bot (coming in Phase 2)
│   └── claude_manager.py    # Claude CLI management (Phase 3)
├── tests/                   # Test suite
├── pyproject.toml          # Project dependencies
├── poe_tasks.toml          # Development tasks
└── pytest.ini              # Test configuration
```

### Development Commands

```bash
# Install dependencies
uv sync

# Run tests
uv run poe test

# Check code quality (lint + format check)
uv run poe check

# Auto-fix issues
uv run poe fix

# Run bot manually
uv run python -m claude_slack_bridge
```

## Running as a Service

### Install as launchd Service (macOS)

The bot can run as a background service that starts automatically:

```bash
# Set environment variables first
export SLACK_BOT_TOKEN="xoxb-your-token"
export SLACK_APP_TOKEN="xapp-your-token"
export ALLOWED_SLACK_USER_IDS="U01234ABCDE"
export CLAUDE_WORK_DIR="$HOME/Developer/your-project"

# Install and start service
./scripts/install_service.sh
```

### Service Management

```bash
# Check service status
launchctl list | grep claude-slack-bridge

# View logs
tail -f ~/.claude-slack-bridge/logs/bot.log
tail -f ~/.claude-slack-bridge/logs/audit.log

# Stop service
launchctl unload ~/Library/LaunchAgents/com.user.claude-slack-bridge.plist

# Start service
launchctl load ~/Library/LaunchAgents/com.user.claude-slack-bridge.plist

# Restart service
launchctl unload ~/Library/LaunchAgents/com.user.claude-slack-bridge.plist && \
launchctl load ~/Library/LaunchAgents/com.user.claude-slack-bridge.plist

# Uninstall service
./scripts/uninstall_service.sh
```

## Logs

Application logs are written to `~/.claude-slack-bridge/logs/` with automatic rotation (10MB per file, 5 backups):

- `bot.log` - General application logs
- `audit.log` - Command execution audit trail
- `stdout.log` - Standard output (when running as service)
- `stderr.log` - Standard error (when running as service)

View logs in real-time:

```bash
tail -f ~/.claude-slack-bridge/logs/bot.log
tail -f ~/.claude-slack-bridge/logs/audit.log
```

## Troubleshooting

### Configuration Errors

If you see configuration errors, check:

1. All required environment variables are set
2. Slack tokens have correct prefixes (`xoxb-` and `xapp-`)
3. User IDs are correct (copy from Slack profile)
4. `CLAUDE_WORK_DIR` exists and is readable
5. `CLAUDE_CLI_PATH` exists and is executable (or omit to auto-detect)

### Testing Configuration

Run the bot manually to test configuration:

```bash
uv run python -m claude_slack_bridge
```

You should see:

```
Claude Slack Bridge starting...
Version: 0.1.0
Working directory: /path/to/your/work/dir
Claude CLI: /path/to/claude
Allowed users: 1 user(s)
```

## Roadmap

- [x] **Phase 1**: Foundation & Configuration
- [x] **Phase 2**: Core Slack Bot & Authorization
- [x] **Phase 3**: Claude CLI Integration & Response Formatting
- [ ] **Phase 4**: Enhanced UX with Status Updates (optional)
- [x] **Phase 5**: Production Readiness (launchd service)

## License

MIT

## Contributing

This is a personal project, but contributions and feedback are welcome!
