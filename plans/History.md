# Codebase History & Patterns

## Past Plans

No previous planning directories found. This is a greenfield project.

## Codebase Architecture

### Project Structure

This is a new Python project initialized with minimal structure:

```
/Users/ramonramos/Developer/personal/python/claude-slack-bridge/
├── .claude/                    # Claude Code configuration directory
│   ├── agents/
│   ├── assets/
│   ├── commands/
│   ├── prompts/
│   ├── skills/
│   ├── templates/
│   ├── enhancement-recommendations.md
│   ├── feature_ask.md
│   ├── plan_ask.md
│   └── settings.local.json     # Local permissions/env config
├── plans/                      # Planning workspace (current directory)
└── CLAUDE.md                   # Development guidance for Claude Code
```

**Key observations:**
- Not yet a git repository
- No source code files exist yet
- `.claude/` directory contains Claude Code configuration
- `CLAUDE.md` provides development patterns (copied from divergence template)

### Tech Stack

| Category | Technology | Version | Notes |
|----------|------------|---------|-------|
| Language | Python | >=3.12 | Expected based on CLAUDE.md |
| Package Manager | uv | - | Specified in CLAUDE.md for running scripts |
| Task Runner | poe | - | Specified for dev tasks (check, fix) |
| Testing | pytest | - | Expected testing framework |
| Not yet determined | Slack SDK | TBD | Need to choose library |
| Not yet determined | Process management | TBD | For daemon service |

## Established Patterns

### Claude Code Plugin System (exp-slack)

**Location:** `~/.claude/plugins/marketplaces/podium-plugins/experimental/exp-slack/`

**Architecture:**
```
exp-slack/
├── README.md                        # Comprehensive documentation
├── .claude-plugin/plugin.json      # Plugin metadata
└── skills/slack/
    └── scripts/
        ├── slack_send.py           # Send messages (OAuth user token)
        ├── slack_read.py           # Read channel history
        ├── slack_thread.py         # Thread operations
        ├── slack_search.py         # Message search
        ├── slack_react.py          # Emoji reactions
        ├── slack_activity.py       # Recent activity tracking
        └── utils/                  # Shared utilities
            ├── auth.py             # OAuth 2.0 flow + macOS Keychain
            ├── api.py              # Slack API wrapper with rate limiting
            ├── resolver.py         # Unified target resolution
            ├── user_cache.py       # User ID caching
            ├── rate_limiter.py     # Client-side rate limiting
            └── ...
```

**Key Patterns:**
1. **PEP 723 Script Format** - All scripts use `#!/usr/bin/env -S uv run --script` with inline dependencies
2. **Cyclopts CLI Framework** - Command-line argument parsing
3. **OAuth User Tokens** - Uses user tokens (xoxp-*), not bot tokens (xoxb-*)
4. **macOS Keychain Storage** - Secure token storage via `/usr/bin/security` commands
5. **JSON Output Format** - All scripts output JSON for agent consumption
6. **Tiered Caching** - Local file cache + Meta API cache with TTL management
7. **Client-Side Rate Limiting** - Proactive throttling to avoid 429 errors
8. **Permission Hook System** - `.claude/hooks/slack-permission.py` for write operation control

**Authentication Flow:**
- OAuth 2.0 with localhost HTTPS callback server (port 9876)
- Self-signed certificate generation using openssl
- Token stored in Keychain service: `claude-starter-slack-user`
- Required scopes: channels:read, groups:read, chat:write, reactions:write, search:read, users:read

**Configuration:**
- Uses environment variables: `SLACK_CLIENT_ID`, `SLACK_CLIENT_SECRET`
- Permission modes: ask (default), allow, smart (context-aware)
- Smart mode uses `~/.cache/claude-starter-slack/recent_dms.json` for disambiguation

### LangGraph Agent Pattern (divergence)

**Location:** `/Users/ramonramos/Developer/podium-github/divergence/`

**Architecture:**
```
divergence/
├── langgraph.json              # Agent registry and configuration
├── pyproject.toml              # Python dependencies (uv-based)
├── poe_tasks.toml              # Task definitions (lint, format, check)
└── src/
    ├── divergence/
    │   └── agents/
    │       └── jerry/          # Example agent
    │           ├── graph.py    # StateGraph definition
    │           ├── nodes.py    # Agent nodes
    │           ├── state.py    # State schemas
    │           └── configuration.py
    └── api/
        └── main.py             # FastAPI app entry point
```

**Key Patterns:**
1. **LangGraph StateGraph** - State-based agent orchestration
2. **Node-Based Architecture** - Each agent operation is a node function
3. **Input/Output/State Schemas** - Separate schemas for boundaries and internal state
4. **Configuration Objects** - Agent-specific configuration classes
5. **Tool Registry Pattern** - Centralized tool management
6. **FastAPI Integration** - HTTP endpoint exposure via `langgraph.json` http config

**Dependencies:**
- langgraph==1.0.5
- langchain==1.0.3
- FastAPI for HTTP layer
- PostgreSQL for checkpoint storage (langgraph-checkpoint-postgres)

**Development Commands:**
```bash
uv run pytest tests/           # Run tests
poe dev                        # Start LangGraph Studio
poe check                      # Lint/format/spell check
poe fix                        # Auto-fix issues
```

### Configuration Patterns

**Claude Code Settings** (`~/.claude/settings.local.json` pattern):
```json
{
  "permissions": {
    "allow": ["Bash(uv run:*)"],
    "deny": [],
    "ask": []
  },
  "env": {
    "SLACK_CLIENT_ID": "...",
    "SLACK_CLIENT_SECRET": "..."
  }
}
```

**Project-Specific Settings** (`.claude/settings.local.json`):
- Used for project-specific environment variables
- Permission allowlists for autonomous operation
- Not committed to version control (contains secrets)

## Environment Configuration

### Available Environment Variables

**Current:**
- `SLACK_BOT_TOKEN` - Set in `~/.zshrc` (xoxb-***)
  - This is a BOT token, different from user tokens used by exp-slack
  - May need conversion or parallel user token setup

**Expected for exp-slack pattern:**
- `SLACK_CLIENT_ID` - OAuth client ID
- `SLACK_CLIENT_SECRET` - OAuth client secret
- `SLACK_PERMISSION_MODE` - Permission control (ask/allow/smart)

### Claude CLI

**Installation:**
- Found at: `/Users/ramonramos/.asdf/installs/nodejs/20.5.1/bin/claude`
- Managed via asdf (Node.js installation)
- No `claude-code` command found (uses `claude` directly)

## Recent Activity

This is a new project with no git history yet. The `.claude/` directory was recently initialized with:
- Configuration files copied from divergence template
- Basic project structure
- CLAUDE.md with Python/uv development patterns

## Data Layer

Not yet implemented. Future considerations:
- No database required initially (stateless message bridge)
- May need persistent storage for:
  - Message history/context
  - Session state
  - Configuration

## Lessons from History

### From exp-slack Plugin Development

**What Worked Well:**
1. **PEP 723 inline dependencies** - Self-contained scripts that work anywhere
2. **JSON output format** - Easy for agents to parse and use
3. **Tiered caching** - Dramatic performance improvement for user/channel resolution
4. **Permission hook system** - Flexible control over dangerous operations
5. **macOS Keychain integration** - Secure credential storage
6. **Client-side rate limiting** - Prevents hitting Slack API limits

**Challenges Encountered:**
1. **Slack API limitations:**
   - `conversations.list` returns hundreds of channels with no filtering
   - No way to get unread counts without calling `conversations.info` per channel
   - Rate limits vary by method (some only 1 call/minute)
2. **Name resolution complexity** - Required multiple fallback strategies (Meta API → DM cache → Slack search)
3. **OAuth complexity** - Self-signed certificates cause browser warnings

**Patterns to Follow:**
- Use OAuth user tokens (xoxp-*) for "as user" functionality, not bot tokens
- Implement caching from day 1 for any repeated API calls
- Output JSON for all CLI tools to enable agent consumption
- Use macOS Keychain for secure credential storage
- Implement permission hooks for any write operations

### From divergence LangGraph Project

**What Worked Well:**
1. **StateGraph pattern** - Clear state transitions, easy to debug
2. **Node-based architecture** - Composable, testable agent operations
3. **uv package manager** - Fast, reliable dependency management
4. **poe task runner** - Consistent dev experience across projects

**Configuration Patterns:**
- Use `pyproject.toml` for Python dependencies
- Use `poe_tasks.toml` for dev commands
- Keep `.env.example` for required environment variables
- Use `.claude/settings.local.json` for Claude-specific config

## Relevant Existing Code

### Slack Integration Examples

**exp-slack OAuth implementation:** `/Users/ramonramos/.claude/plugins/marketplaces/podium-plugins/experimental/exp-slack/skills/slack/scripts/utils/auth.py`
- Complete OAuth 2.0 flow with HTTPS callback
- Keychain storage helpers
- Environment variable configuration

**exp-slack API wrapper:** `/Users/ramonramos/.claude/plugins/marketplaces/podium-plugins/experimental/exp-slack/skills/slack/scripts/utils/api.py`
- Rate limiting implementation
- Error handling patterns
- Slack API call wrappers

### Python Project Structure Examples

**divergence pyproject.toml:** `/Users/ramonramos/Developer/podium-github/divergence/pyproject.toml`
- uv dependency management
- ruff linting configuration
- pytest configuration
- CLI entry point pattern

**divergence agent structure:** `/Users/ramonramos/Developer/podium-github/divergence/src/divergence/agents/jerry/`
- LangGraph StateGraph usage
- Node function patterns
- State schema definitions

## Token Considerations

**Current Setup:**
- `SLACK_BOT_TOKEN` (xoxb-*) is set in `~/.zshrc`
- This is a bot token, suitable for receiving messages as a bot
- For Claude Code control, may need to use a different pattern

**Options:**
1. Use existing bot token for receiving messages, spawn Claude sessions
2. Follow exp-slack pattern with OAuth user tokens for full integration
3. Hybrid approach: bot token for Slack Events API, subprocess for Claude CLI

## Action Items for Planning Phase

Based on this history research:

1. **Decide on Slack integration approach:**
   - Bot token + Events API vs OAuth user token
   - Real-time vs polling
   - Webhook receiver vs WebSocket

2. **Choose Python project structure:**
   - Follow divergence pattern (LangGraph-based)?
   - Simple daemon service?
   - CLI tool with systemd/launchd?

3. **Determine Claude CLI interaction pattern:**
   - Subprocess spawning
   - Session management
   - Input/output streaming

4. **Configuration strategy:**
   - Environment variables vs config files
   - Secret management (Keychain vs .env)
   - Project-specific vs global config

5. **Permission and security:**
   - How to control what Slack users can do
   - Rate limiting strategy
   - Audit logging
