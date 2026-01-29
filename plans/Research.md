# Decision Impact Analysis

## Summary

All 11 architectural decisions have been made for the Claude Slack Bridge project. The decisions collectively define a straightforward, security-conscious bot that prioritizes simplicity and operational reliability. Key architectural choices include:

- **Interaction Model:** Hybrid DM + @mentions with threaded responses
- **Session Model:** Stateless, one-per-command Claude CLI invocations
- **Security:** Environment-based user allowlist with full command trust and audit logging
- **Operations:** launchd User Agent with file + Slack logging
- **Structure:** Flat module organization with focused single-purpose files

The decisions show strong alignment with the project's goals and constraints. Most decisions reduce complexity rather than add it, which is appropriate for a personal automation tool.

## Decision Analysis

### 1. Message Interaction Pattern - Hybrid (DM + Mentions)

**Decision Made:** Option C - Bot responds to DMs or when @mentioned in any channel

**Impact on Implementation:**
- Requires two slack-bolt event listeners: `@app.message()` for DMs and `@app.event("app_mention")` for mentions
- Must filter events to distinguish between DM and channel contexts
- Threading strategy needed: always reply in threads when @mentioned in channels
- Need to extract bot mention from message text before passing to Claude

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Accidentally responding to all channel messages | Medium | Implement strict event filtering, test in sandbox workspace |
| Message formatting differs between DM and mentions | Low | Normalize message text extraction with helper function |
| Users confused about when to DM vs mention | Low | Document usage pattern, bot can send help message |

**Dependencies:**
- Requires: Decision #3 (user authorization must work in both contexts)
- Enables: Flexible usage patterns for future collaborative features

---

### 2. Response Format - Hybrid Streaming

**Decision Made:** Option D - Stream brief status updates, final comprehensive response at end

**Impact on Implementation:**
- Need status update timer (check if task still running every 15-30 seconds)
- Requires tracking message state: initial ack, periodic updates, final response
- Must use Slack's `chat.update` API to edit status messages or post new messages in thread
- Buffering strategy for final output assembly
- Typing indicator for short tasks (<10 seconds estimated)

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Slack rate limits from frequent updates | Medium | Throttle updates to max 1 per 15 seconds, batch multiple changes |
| Users lose track of which message is final | Low | Use clear formatting: "✓ Complete:" prefix, different emoji for status vs final |
| Output arrives faster than update interval | Low | Send final response immediately on completion, cancel pending updates |

**Dependencies:**
- Requires: Decision #5 (session management affects output capture)
- Requires: Decision #9 (output formatting affects final response structure)
- Enables: Good UX for both quick and long-running tasks

---

### 3. User Authorization - Environment Variable

**Decision Made:** Option B - ALLOWED_SLACK_USER_IDS in environment variable

**Impact on Implementation:**
- Parse comma-separated user IDs from environment variable at startup
- Create middleware/decorator to check user ID before processing commands
- Reject unauthorized users with clear error message
- Store parsed list in application state (no per-request parsing)

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Typo in user ID silently blocks legitimate user | Medium | Add debug logging showing parsed IDs at startup, test with known IDs |
| Adding new user requires bot restart | Low | Acceptable for this use case, could add hot-reload later |
| Environment variable not set in launchd | High | Explicitly document in launchd plist, fail fast at startup if missing |

**Dependencies:**
- Requires: Decision #7 (launchd configuration must include environment variables)
- Blocks: All other features (nothing works until authorization is implemented)

**Critical Path Note:** This must be implemented first as foundational security layer.

---

### 4. Command Safety - No Restrictions

**Decision Made:** Option A - Trust authorized users completely, log all commands

**Impact on Implementation:**
- No command filtering or validation logic needed
- Implement comprehensive logging: timestamp, user ID, command text, output summary
- Pass user message directly to Claude CLI stdin
- Consider log rotation for long-term storage

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Authorized user accidentally runs destructive command | Low | Claude CLI has built-in permission prompts, audit logs help investigation |
| Audit logs grow very large | Medium | Implement log rotation (weekly/monthly), archive old logs |
| Sensitive info in commands appears in logs | Low | Document logging behavior, consider log file permissions (0600) |

**Dependencies:**
- Requires: Decision #3 (authorization layer is primary safety mechanism)
- Requires: Decision #8 (logging implementation must capture commands)
- Enables: Full flexibility in Claude CLI usage

---

### 5. Session Management - One Session Per Command

**Decision Made:** Option A - Spawn new Claude process for each message, no context retention

**Impact on Implementation:**
- Use `subprocess.Popen` or `asyncio.create_subprocess_exec` for each command
- No session state management needed
- Clean process lifecycle: spawn → monitor → cleanup
- Each invocation is independent: `claude --message "user command"`
- Working directory set per-process via `cwd` parameter

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Claude CLI startup overhead adds latency | Medium | Acceptable for remote usage, could measure and optimize later |
| Process zombies if cleanup fails | Low | Use context managers, implement signal handlers for graceful shutdown |
| Users expect conversation context across messages | Medium | Document behavior, could add "session mode" later if needed |

**Dependencies:**
- Requires: Decision #6 (working directory must be set per-process)
- Enables: Simple, stateless architecture with no session timeout handling

**Implementation Note:** Simplest to start with synchronous subprocess, can optimize with async later if needed.

---

### 6. Claude CLI Working Directory - Configurable

**Decision Made:** Option B - Set via CLAUDE_WORK_DIR environment variable

**Impact on Implementation:**
- Load `CLAUDE_WORK_DIR` from environment at startup
- Default to `~/Developer` or `~` if not set
- Pass as `cwd` parameter to subprocess calls
- Validate directory exists before spawning Claude process

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Directory doesn't exist or lacks permissions | Medium | Check directory existence at startup and per-command, fail with clear error |
| User forgets which directory bot is using | Low | Log working directory on startup, could add status command |
| Relative paths in Claude output are confusing | Low | Claude CLI handles this well, document in bot help |

**Dependencies:**
- Requires: Decision #5 (working directory passed to each spawned process)
- Enables: Flexible targeting of specific projects

**Configuration Note:** Add to .claude/settings.local.json as recommended environment variable pattern.

---

### 7. Daemon Service - launchd User Agent

**Decision Made:** Option B - Auto-start at login, restart on crash

**Impact on Implementation:**
- Create `~/Library/LaunchAgents/com.user.claude-slack-bridge.plist`
- Plist must include: environment variables (tokens, user IDs, work dir), stdout/stderr redirect, KeepAlive, RunAtLoad
- Script/Makefile to install/uninstall the plist
- Ensure bot handles SIGTERM gracefully for clean shutdown

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Environment variables not passed correctly | High | Test thoroughly, document in setup guide, provide sample plist |
| Bot restart loop if misconfigured | Medium | Add startup validation, launchd throttles restarts automatically |
| Difficult to debug issues in daemon mode | Medium | Redirect stdout/stderr to log files, provide manual run mode for debugging |

**Dependencies:**
- Requires: Decision #3 (environment variables must be in plist)
- Requires: Decision #8 (logging configured before daemonization)
- Enables: Reliable 24/7 operation and automatic recovery

**Critical Path Note:** Should be one of the last features implemented, after core functionality is stable.

---

### 8. Logging - Both File and Slack

**Decision Made:** Option D - Log to ~/.claude-slack-bridge/logs/, send critical errors to Slack

**Impact on Implementation:**
- Use Python's `logging` module with RotatingFileHandler
- Create log directory structure: `~/.claude-slack-bridge/logs/`
- Multiple log levels: DEBUG to file, INFO to file, ERROR to both file and Slack
- Custom Slack handler to send ERROR/CRITICAL messages as DMs to admin user(s)
- Log format: timestamp, level, module, message (and user_id, command for audit logs)

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Log spam to Slack becomes annoying | Medium | Rate-limit Slack error messages (max 1 per minute), group similar errors |
| Log directory fills up disk | Low | Use RotatingFileHandler with 10MB per file, keep 5 backups |
| Circular error if Slack handler fails | Medium | Wrap Slack handler in try/except, fall back to file-only logging |

**Dependencies:**
- Requires: Decision #3 (need to know which Slack user to DM for errors)
- Enables: Decision #7 (daemon mode requires reliable logging)
- Enables: Decision #4 (audit logging for commands)

**Implementation Priority:** Set up basic file logging early, add Slack error handler later.

---

### 9. Code Block Handling - Markdown with File Fallback

**Decision Made:** Option B with Option D fallback - Markdown code blocks, upload as file if over 3000 chars

**Impact on Implementation:**
- Detect code blocks in Claude output (look for triple backticks with language hints)
- Format Slack messages with proper code block syntax: \`\`\`language\n...\n\`\`\`
- Check message length before sending (Slack limit is ~4000 chars, use 3000 as threshold)
- If over threshold: save to temp file, use `files.upload` API, delete temp file
- Preserve syntax highlighting hints from Claude output

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Claude output format doesn't match expected markdown | Medium | Test with various Claude responses, handle plain text gracefully |
| File upload fails, user loses output | Low | Keep temp file on failure, include fallback to truncated message |
| Language hint detection is imperfect | Low | Default to plain text if language unclear, still readable |

**Dependencies:**
- Requires: Decision #2 (final response formatting)
- Enables: Good readability for code-heavy Claude responses

**Implementation Note:** Start with simple markdown formatting, add file upload later as enhancement.

---

### 10. Failure Recovery - Graceful Degradation

**Decision Made:** Option B - Catch errors, send error message to user, continue running

**Impact on Implementation:**
- Wrap all event handlers in try/except blocks
- Catch specific exceptions: subprocess failures, Slack API errors, timeout errors
- Send user-friendly error messages (not stack traces) to Slack
- Log full error details (including stack traces) to file
- Continue processing other messages after error

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Swallowing errors makes debugging harder | Medium | Always log full details to file, send summary to Slack |
| Bot enters degraded state after error | Low | Test error paths, validate state after exception handling |
| Generic error messages frustrate users | Low | Provide actionable guidance: "Try again" vs "Check logs" vs "Contact admin" |

**Dependencies:**
- Requires: Decision #8 (logging to capture full error details)
- Enables: Reliable service despite transient failures

**Implementation Priority:** Core error handling first, refine error messages over time.

---

### 11. Code Organization - Flat Module

**Decision Made:** Option B - Multiple files in single package with focused modules

**Impact on Implementation:**
- Create directory structure:
  ```
  src/claude_slack_bridge/
  ├── __init__.py          # Package initialization
  ├── __main__.py          # Entry point (python -m claude_slack_bridge)
  ├── bot.py               # Slack bot app setup, event handlers
  ├── claude_manager.py    # Subprocess management, output capture
  ├── config.py            # Environment variable loading, validation
  └── utils.py             # Formatting helpers, logging setup
  ```
- Clear separation of concerns: Slack logic separate from Claude logic
- Each module has single responsibility
- Easy to unit test each module independently

**Risks & Mitigations:**
| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Module boundaries become unclear over time | Low | Keep modules small, use clear naming, refactor if any file exceeds ~300 lines |
| Circular dependencies between modules | Low | Follow dependency hierarchy: bot → claude_manager → config/utils |
| Too many small files feels over-engineered | Low | Acceptable tradeoff for testability, can consolidate later if needed |

**Dependencies:**
- Enables: All other decisions (provides structure for implementation)
- Requires: Aligns with decision #7 (clear entry point for launchd)

**Implementation Priority:** Set up structure first, then implement features module by module.

---

## Cross-Cutting Concerns

### Environment Variable Management
Spans decisions #3, #6, #7: All configuration via environment variables creates single point of truth but requires careful launchd plist setup. **Recommendation:** Create validation function in config.py that checks all required variables at startup and fails fast with actionable error messages.

### Error Propagation
Decisions #8 and #10 work together: file logging captures details, Slack notifications alert user, graceful degradation keeps bot running. **Potential conflict:** Slack error handler could itself fail, creating silent failures. **Mitigation:** Wrap Slack handler in try/except with fallback to file-only.

### Output Size Handling
Decisions #2 and #9 both deal with large outputs: hybrid streaming gives status updates, file upload handles oversized final responses. **Integration point:** Status updates should mention if final response will be uploaded as file ("Response is large, will upload as file when complete").

### Security Boundaries
Decision #3 (authorization) and #4 (no command restrictions) create simple security model: binary access control, full trust once authorized. **Risk:** No defense in depth. **Acceptable because:** Single-user personal tool, Claude CLI has built-in safeguards, audit logging enables post-facto review.

### Operational Reliability
Decisions #7 (launchd), #8 (logging), #10 (error handling) form coherent operations strategy. **Critical dependency:** launchd environment variables must be correct or nothing works. **Recommendation:** Provide health check endpoint or status command to validate configuration.

## Recommendations for Planning

### Sequencing Based on Dependencies

**Phase 1: Foundation (Must implement first)**
1. Project structure (#11) - Set up module organization
2. Configuration loading (#3, #6) - Environment variables, validation
3. Basic Slack bot (#1) - Socket Mode connection, message receiving
4. User authorization (#3) - Access control middleware

**Phase 2: Core Functionality**
5. Claude subprocess management (#5, #6) - Spawn processes, capture output
6. Basic response formatting (#9) - Markdown code blocks
7. Simple error handling (#10) - Try/except around handlers
8. File logging (#8) - Rotating file handler

**Phase 3: Enhanced UX**
9. Hybrid response streaming (#2) - Status updates, final response
10. File upload for large outputs (#9) - Upload as fallback
11. Slack error notifications (#8) - DM critical errors

**Phase 4: Production Readiness**
12. launchd integration (#7) - Plist creation, service installation
13. Comprehensive logging (#4, #8) - Audit logs, command tracking
14. Production testing - Test daemon mode, failure scenarios

### Critical Path Items to Prioritize

1. **Environment variable configuration** (Decisions #3, #6, #7): Single point of failure for multiple features. Create comprehensive validation early.

2. **Subprocess management** (Decision #5): Core functionality, affects error handling and output capture. Get this solid before building on top of it.

3. **launchd environment passing** (Decision #7): High-risk integration point. Test early even if other features incomplete.

### Areas Requiring Early Validation

1. **Slack Socket Mode with bot token**: Verify SLACK_BOT_TOKEN and SLACK_APP_TOKEN work together, test reconnection behavior.

2. **Claude CLI invocation**: Test subprocess spawning with different working directories, validate output capture and error handling.

3. **launchd environment variables**: Create test plist early, verify environment variables pass through correctly.

4. **Slack message threading**: Test @mention responses in channels use threads correctly, validate DM behavior.

5. **Output size limits**: Test with various Claude output sizes to validate 3000-char threshold and file upload flow.

### Testing Strategy Recommendations

**Unit Tests (per Decision #11 structure):**
- `tests/test_config.py` - Environment variable parsing, validation
- `tests/test_claude_manager.py` - Subprocess management, output capture (mock subprocess)
- `tests/test_bot.py` - Message handling, authorization (mock Slack client)
- `tests/test_utils.py` - Formatting, logging helpers

**Integration Tests:**
- Slack bot receiving messages (use Slack test workspace)
- Claude CLI spawning and output capture (use actual Claude CLI)
- File upload to Slack (test with >3000 char outputs)

**End-to-End Tests:**
- Send DM, receive response
- @mention in channel, receive threaded response
- Unauthorized user, receive rejection
- Long-running command, receive status updates

**Production Validation:**
- launchd service starts and stays running
- Survives Mac reboot
- Handles network disconnection and reconnection
- Logs rotate correctly over time
