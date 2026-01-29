# Project Context

## Overview

Building a Python-based Slack bot that enables remote control of this Mac via Slack, specifically to send commands to Claude Code CLI from a smartphone or other devices with Slack access.

## Goals

**Primary Goal:** Enable sending natural language commands to Claude Code CLI through Slack from anywhere.

**Use Cases:**
- Send coding tasks to Claude from phone while away from desk
- Monitor Claude Code's progress and outputs via Slack
- Start long-running development sessions remotely
- Get notifications when tasks complete

## Constraints

### Technical Constraints
- **Platform:** macOS (Darwin 24.6.0)
- **Python Version:** >=3.12 (per CLAUDE.md)
- **Package Manager:** uv (fast, modern dependency management)
- **Claude CLI:** Available at `/Users/ramonramos/.asdf/installs/nodejs/20.5.1/bin/claude`
- **Authentication:** SLACK_BOT_TOKEN already configured in ~/.zshrc (xoxb-* format)

### Security Constraints
- Must control who can send commands (authentication/authorization)
- Should not expose sensitive information in Slack messages
- Need to handle credentials securely (Keychain vs environment variables)
- Rate limiting to prevent abuse

### Operational Constraints
- Should run as a background service (daemon)
- Must handle reconnections gracefully
- Should persist across Mac reboots (launchd integration)
- Needs to handle Claude CLI session lifecycle

## Technology Stack

### Confirmed Choices
- **Language:** Python 3.12+
- **Slack Library:** slack-bolt (official Slack framework with 2,657 code examples)
  - Socket Mode for simplified local development (no public URL needed)
  - Built-in support for bot tokens (xoxb-*)
  - Event-driven architecture
- **Package Management:** uv (per CLAUDE.md standards)
- **Task Runner:** poe (for dev commands like check, fix)
- **Testing:** pytest

### Library Rationale: slack-bolt vs python-slack-sdk

**Why slack-bolt:**
- Higher-level framework designed specifically for building Slack bots
- Socket Mode support eliminates need for public webhooks
- Perfect fit for bot token (xoxb-*) usage
- Built-in event handling patterns
- 2,657 code examples vs 2,820 for lower-level SDK

**Socket Mode Benefits:**
- No need to expose public HTTPS endpoint
- Works behind NAT/firewall (ideal for home Mac)
- Simpler setup than Events API with webhooks
- Real-time bidirectional communication
- Requires app-level token (xapp-*) in addition to bot token

## Architecture Approach

### Pattern Choice: Simple Bot Service (Not LangGraph)

**Rationale:**
- LangGraph is overkill for this use case (message relay + subprocess management)
- No need for complex state machine or multi-agent orchestration
- Keep It Simple: Slack event → spawn Claude CLI → stream output back
- Easier to debug and maintain

### Core Components

1. **Slack Bot (slack-bolt + Socket Mode)**
   - Receives messages via Socket Mode WebSocket
   - Parses commands from authorized users
   - Sends responses/updates back to Slack

2. **Claude CLI Manager**
   - Spawns Claude CLI subprocess with proper arguments
   - Manages stdin/stdout/stderr streaming
   - Handles session lifecycle (start, monitor, cleanup)
   - Captures output and sends to Slack in real-time or chunks

3. **Permission System**
   - Simple allowlist of Slack user IDs who can send commands
   - Configured in project settings (not hardcoded)

4. **Service Wrapper**
   - launchd plist for macOS daemon integration
   - Auto-restart on failure
   - Launch at system startup

## Success Criteria

### Must Have (MVP)
- [ ] Receive Slack messages from authorized users
- [ ] Parse simple commands (e.g., "@bot run tests")
- [ ] Spawn Claude CLI with the command as input
- [ ] Stream Claude's output back to Slack (threaded conversation)
- [ ] Handle errors gracefully with user-friendly messages

### Should Have
- [ ] Run as background daemon (launchd)
- [ ] Persist across reboots
- [ ] Handle concurrent sessions (multiple users or tasks)
- [ ] Show progress indicators (typing indicator, periodic updates)
- [ ] Allow canceling/interrupting running tasks

### Nice to Have
- [ ] Store command history
- [ ] Provide shortcuts for common commands
- [ ] Send notifications when long-running tasks complete
- [ ] Support file uploads (send files to Claude)
- [ ] Retrieve generated files from Claude output

## Key Decisions from History.md

1. **Bot Token Usage:** Using existing SLACK_BOT_TOKEN (xoxb-*) - appropriate for bot functionality
2. **Project Structure:** Follow divergence patterns (pyproject.toml, poe_tasks.toml)
3. **Configuration:** Use .claude/settings.local.json for secrets and env vars
4. **Not Replicating:** exp-slack OAuth user token pattern (that's for "act as user" scenarios)

## Open Questions

See Questions.md for architectural decisions requiring user input.

## Development Workflow

Based on CLAUDE.md and divergence patterns:

```bash
# Development
uv run python -m claude_slack_bridge  # Run the bot

# Testing
uv run pytest tests/

# Code Quality
poe check  # Lint, format, spell check
poe fix    # Auto-fix issues

# Service Management (future)
launchctl load ~/Library/LaunchAgents/com.user.claude-slack-bridge.plist
launchctl unload ~/Library/LaunchAgents/com.user.claude-slack-bridge.plist
```

## Environment Variables

**Required:**
- `SLACK_BOT_TOKEN` - Bot token (already set in ~/.zshrc)
- `SLACK_APP_TOKEN` - App-level token for Socket Mode (needs to be generated)

**Optional:**
- `CLAUDE_CLI_PATH` - Path to claude executable (defaults to detected path)
- `ALLOWED_SLACK_USER_IDS` - Comma-separated list of authorized user IDs
- `LOG_LEVEL` - Logging verbosity (default: INFO)

## References

- [slack-bolt documentation](https://github.com/slackapi/bolt-python)
- [Slack Socket Mode guide](https://api.slack.com/apis/connections/socket)
- [exp-slack plugin patterns](~/.claude/plugins/marketplaces/podium-plugins/experimental/exp-slack/)
- [divergence project structure](~/Developer/podium-github/divergence/)
