# Test Plan

Generated from Audit.md validation findings and Plan.md implementation phases.

---

## Pre-Implementation Verification

Assumptions to verify before writing code. These should be tested manually or via simple scripts before starting Phase 1.

### Critical Validations

- [ ] **Claude CLI Interface**
  - [ ] Verify Claude CLI is executable at configured path: `/Users/ramonramos/.asdf/installs/nodejs/20.5.1/bin/claude`
  - [ ] Confirm `--print` flag works: `claude --print "test" 2>&1 | head`
  - [ ] Test positional argument: `claude --print "hello world"`
  - [ ] Test stdin input: `echo "test prompt" | claude --print`
  - [ ] Verify output format is parseable (not interactive prompts)
  - [ ] Check output buffering behavior (does output arrive in real-time or all at once?)
  - [ ] Test with working directory: Run from different directories to ensure cwd parameter works

- [ ] **Slack API Access**
  - [ ] Verify SLACK_BOT_TOKEN is valid and not expired
  - [ ] Confirm bot is installed in test Slack workspace
  - [ ] Generate SLACK_APP_TOKEN with `connections:write` scope
  - [ ] Test Socket Mode is enabled in Slack app configuration
  - [ ] Verify bot has required OAuth scopes: `app_mentions:read`, `chat:write`, `im:history`, `im:read`
  - [ ] Test new file upload API is accessible: `files.getUploadURLExternal`, `files.completeUploadExternal`

- [ ] **Python Environment**
  - [ ] Verify Python 3.12+ is available (check with uv or asdf)
  - [ ] Confirm uv is installed and working: `uv --version`
  - [ ] Test uv can create virtualenv: `uv venv .venv`
  - [ ] Verify poethepoet can be installed: `uv add --dev poethepoet`

- [ ] **macOS System**
  - [ ] Check ~/Library/LaunchAgents/ directory exists and is writable
  - [ ] Verify launchctl is available: `which launchctl`
  - [ ] Test launchd environment variable passing with simple test plist
  - [ ] Confirm log directory can be created: `mkdir -p ~/.claude-slack-bridge/logs`

- [ ] **Network and Connectivity**
  - [ ] Verify internet connectivity for Slack WebSocket
  - [ ] Confirm no corporate proxy blocking Socket Mode
  - [ ] Test DNS resolution for Slack domains

---

## Phase 1: Foundation & Configuration

### Unit Tests (test_config.py)

**Configuration Loading:**
- [ ] Test successful config loading with all required environment variables set
- [ ] Test missing SLACK_BOT_TOKEN raises clear error
- [ ] Test missing SLACK_APP_TOKEN raises clear error
- [ ] Test missing ALLOWED_SLACK_USER_IDS raises clear error
- [ ] Test empty ALLOWED_SLACK_USER_IDS raises error
- [ ] Test optional CLAUDE_CLI_PATH defaults to search behavior
- [ ] Test optional LOG_LEVEL defaults to INFO

**User ID Parsing:**
- [ ] Test single user ID: `ALLOWED_SLACK_USER_IDS="U123"`
- [ ] Test multiple user IDs: `ALLOWED_SLACK_USER_IDS="U123,U456,U789"`
- [ ] Test user IDs with whitespace: `ALLOWED_SLACK_USER_IDS="U123, U456 , U789"`
- [ ] Test empty strings in list are filtered out
- [ ] Test invalid format (non-Slack ID pattern) logs warning

**Working Directory Validation:**
- [ ] Test valid CLAUDE_WORK_DIR that exists and is readable
- [ ] Test CLAUDE_WORK_DIR doesn't exist raises error
- [ ] Test CLAUDE_WORK_DIR is file (not directory) raises error
- [ ] Test CLAUDE_WORK_DIR with no read permission raises error
- [ ] Test CLAUDE_WORK_DIR with tilde expansion: `~/Developer`
- [ ] Test CLAUDE_WORK_DIR defaults to home directory if not set

**Claude CLI Path Discovery:**
- [ ] Test explicit CLAUDE_CLI_PATH is used when provided
- [ ] Test search finds claude in common locations (asdf, homebrew, /usr/local/bin)
- [ ] Test no claude found raises clear error with search paths listed
- [ ] Test found path is verified as executable
- [ ] Test non-executable path raises error

### Unit Tests (test_utils.py)

**Logging Setup:**
- [ ] Test log directory creation: `~/.claude-slack-bridge/logs/`
- [ ] Test RotatingFileHandler configured with 10MB, 5 backups
- [ ] Test log format includes timestamp, level, module, message
- [ ] Test log level respects LOG_LEVEL environment variable
- [ ] Test multiple calls to setup_logging() don't duplicate handlers

### Integration Tests (Phase 1)

- [ ] Install dependencies: `uv sync` completes without errors
- [ ] Run code quality check: `poe check` passes on clean code
- [ ] Run tests: `poe test` executes all Phase 1 tests
- [ ] Run bot entry point: `python -m claude_slack_bridge` starts, validates config, logs startup, exits gracefully
- [ ] Test with intentionally missing SLACK_BOT_TOKEN - verify clear error message
- [ ] Test with invalid CLAUDE_WORK_DIR - verify actionable error message
- [ ] Verify logs written to `~/.claude-slack-bridge/logs/bot.log`

---

## Phase 2: Core Slack Bot & Authorization

### Unit Tests (test_bot.py)

**Authorization Middleware:**
- [ ] Test authorized user ID in ALLOWED_SLACK_USER_IDS passes through
- [ ] Test unauthorized user ID returns rejection message
- [ ] Test authorization check logs both success and failure
- [ ] Test rejection message is user-friendly: "Sorry, you're not authorized to use this bot."
- [ ] Test middleware extracts user ID from message event correctly
- [ ] Test middleware extracts user ID from app_mention event correctly

**DM Message Handling:**
- [ ] Test DM message (channel starts with 'D') is processed
- [ ] Test channel message (channel starts with 'C') without mention is ignored
- [ ] Test message text extraction from DM event
- [ ] Test acknowledgment sent: "Received your command: [first 50 chars]..."
- [ ] Test long message truncated in acknowledgment
- [ ] Test received message logged with timestamp, user ID, message text

**@Mention Handling:**
- [ ] Test app_mention event in channel is processed
- [ ] Test bot mention is removed from message text (e.g., `<@U123>` stripped)
- [ ] Test multiple mentions handled (bot mention removed, other mentions preserved)
- [ ] Test reply uses thread_ts (threaded response)
- [ ] Test threaded acknowledgment: "Processing your request..."
- [ ] Test mention logged with timestamp, user ID, channel, message text

**Message Filtering:**
- [ ] Test helper function detects DM channel: `channel.startswith('D')`
- [ ] Test helper function detects public channel: `channel.startswith('C')`
- [ ] Test helper function detects private channel: `channel.startswith('G')`
- [ ] Test group DM handling (if supported)

**Graceful Shutdown:**
- [ ] Test SIGTERM handler registered
- [ ] Test SIGINT (Ctrl+C) handler registered
- [ ] Test shutdown closes Socket Mode connection
- [ ] Test shutdown logs "Shutting down gracefully..." message
- [ ] Test shutdown doesn't raise exceptions

### Integration Tests (Phase 2)

**Slack Workspace Testing:**
- [ ] Bot connects to Slack via Socket Mode successfully
- [ ] Connection established message appears in logs
- [ ] Bot appears online in Slack workspace

**DM Interaction:**
- [ ] Send DM to bot from authorized user - receive acknowledgment
- [ ] Verify acknowledgment appears within 2 seconds
- [ ] Check logs show received command with user ID and text
- [ ] Send DM from unauthorized user (different Slack account if available) - receive rejection
- [ ] Verify rejection message is immediate and clear

**Channel Mention Interaction:**
- [ ] @mention bot in public channel - receive threaded acknowledgment
- [ ] Verify response is in thread (not top-level message)
- [ ] Check logs show mention event with channel ID
- [ ] Test mention in private channel (if bot added)
- [ ] Test mention with additional text: `@bot please help with this task`
- [ ] Verify bot mention is stripped from logged command

**Reconnection and Reliability:**
- [ ] Disconnect network - bot logs disconnection
- [ ] Reconnect network - bot reconnects automatically
- [ ] Send message after reconnection - bot responds
- [ ] Check logs show reconnection event

**Graceful Shutdown:**
- [ ] Run bot, send Ctrl+C - bot shuts down cleanly
- [ ] Verify no error stack traces in shutdown
- [ ] Check final log message: "Bot stopped"
- [ ] Verify Socket Mode connection closed gracefully

---

## Phase 3: Claude CLI Integration & Response Formatting

### Phase 3.1: Claude Subprocess Management

#### Unit Tests (test_claude_manager.py)

**Subprocess Execution (Mocked):**
- [ ] Test successful command execution with mock subprocess
- [ ] Test return value is tuple: `(return_code, stdout, stderr)`
- [ ] Test stdout captured correctly
- [ ] Test stderr captured correctly
- [ ] Test return_code is 0 for success
- [ ] Test command execution logged with start time, duration, return code

**Error Handling:**
- [ ] Test timeout (mock long-running process) raises ProcessTimeoutError
- [ ] Test timeout terminates subprocess gracefully
- [ ] Test Claude CLI not found at configured path raises FileNotFoundError
- [ ] Test non-executable CLI path raises PermissionError
- [ ] Test non-zero exit code returns error info (return_code, stdout, stderr)
- [ ] Test working directory not accessible raises error
- [ ] Test working directory validation before spawning process

**Working Directory:**
- [ ] Test subprocess spawned with correct cwd parameter
- [ ] Test relative paths in output use correct working directory context
- [ ] Test working directory logged in execution log

#### Integration Tests (Phase 3.1)

**Real Claude CLI Execution:**
- [ ] Execute simple command: "What is 2+2?"
- [ ] Verify stdout contains response
- [ ] Verify stderr is empty (or contains only informational messages)
- [ ] Verify return code is 0
- [ ] Check execution completes within reasonable time (<30 seconds)

**Claude CLI Interface:**
- [ ] Test invocation with stdin pipe: `echo "test" | claude --print`
- [ ] Test output format is clean text (no interactive prompts)
- [ ] Test working directory respected (create file, verify location)
- [ ] Test error handling: invalid prompt, Claude API error (mock or force)
- [ ] Test timeout with deliberately long prompt (>5 minutes)

**Edge Cases:**
- [ ] Test command with special characters: quotes, newlines, unicode
- [ ] Test very long command (>1000 characters)
- [ ] Test command that produces large output (>100KB)
- [ ] Test command that produces no output
- [ ] Test concurrent execution (multiple commands at once)

---

### Phase 3.2: Response Formatting & Integration

#### Unit Tests (test_utils.py)

**Code Block Formatting:**
- [ ] Test plain text without code blocks passes through
- [ ] Test code block with language hint preserved: ` ```python\ncode\n``` `
- [ ] Test code block without language hint: ` ```\ncode\n``` `
- [ ] Test multiple code blocks in single message
- [ ] Test inline code (single backticks) not treated as block
- [ ] Test malformed code blocks handled gracefully

**File Upload Decision:**
- [ ] Test `should_upload_as_file("short text")` returns False
- [ ] Test `should_upload_as_file("x" * 4001)` returns True (over 4000 char threshold)
- [ ] Test threshold exactly at 4000 characters
- [ ] Test unicode characters counted correctly (not bytes)

**Temp File Operations:**
- [ ] Test `create_temp_file(content, ".txt")` creates file in `~/.claude-slack-bridge/temp/`
- [ ] Test temp file contains correct content
- [ ] Test temp file path returned is absolute
- [ ] Test temp directory created if doesn't exist
- [ ] Test `safe_delete_file(path)` removes file
- [ ] Test `safe_delete_file(nonexistent)` doesn't raise error
- [ ] Test cleanup of temp files after use

#### Unit Tests (test_bot.py)

**End-to-End Flow (Mocked Claude):**
- [ ] Test DM → mock Claude success → formatted response sent
- [ ] Test @mention → mock Claude success → threaded response sent
- [ ] Test error scenarios → user-friendly error message sent
- [ ] Test timeout → timeout message sent to user
- [ ] Test file upload threshold → file uploaded instead of message

**Error Message Templates:**
- [ ] Test timeout error message: "Command timed out after 5 minutes..."
- [ ] Test Claude CLI error message: "Claude CLI failed with error: [stderr]"
- [ ] Test unexpected error message: "An unexpected error occurred..."
- [ ] Test error messages don't include stack traces
- [ ] Test error messages include actionable guidance

**File Upload Integration (Mocked):**
- [ ] Test large output triggers file upload workflow
- [ ] Test `files.getUploadURLExternal` called with correct params
- [ ] Test file uploaded to returned URL
- [ ] Test `files.completeUploadExternal` called to finalize
- [ ] Test thread_ts passed for channel uploads
- [ ] Test temp file cleaned up after upload
- [ ] Test upload failure falls back to truncated message

#### Integration Tests (Phase 3.2)

**End-to-End Slack Interaction:**
- [ ] Send simple command via DM: "Say hello"
- [ ] Receive formatted response with Claude's output
- [ ] Verify response time is reasonable (<60 seconds)
- [ ] Check logs show command execution and response

**Code Block Formatting:**
- [ ] Send command that generates code: "Write a Python hello world"
- [ ] Verify response contains properly formatted code block with syntax highlighting
- [ ] Test markdown rendering in Slack (view in Slack client)

**File Upload:**
- [ ] Send command that generates long output (>4000 chars): "List 100 Python best practices"
- [ ] Verify output uploaded as file
- [ ] Download file from Slack and verify content
- [ ] Test file uploaded to correct channel/thread
- [ ] Verify message sent: "Output was too large, uploaded as file"

**Error Handling:**
- [ ] Send command that causes Claude CLI error (intentionally bad prompt)
- [ ] Verify user receives error message (not crash)
- [ ] Verify bot continues running (handles next command)
- [ ] Check logs contain full error details for debugging
- [ ] Test timeout by forcing long-running command (if possible)

**Edge Cases:**
- [ ] Send command with special characters: `"What is 'hello' + \"world\"?"`
- [ ] Send command with unicode emoji: "Explain this: 🚀"
- [ ] Send very long command (>2000 characters) via DM
- [ ] Send multiple commands in rapid succession (within 10 seconds)
- [ ] Verify responses arrive in correct order or handling is clear

---

## Phase 4: Enhanced UX with Status Updates

### Unit Tests (test_claude_manager.py)

**Async Execution:**
- [ ] Test `execute_with_updates()` is async function
- [ ] Test callback invoked periodically during execution
- [ ] Test callback receives status updates with elapsed time
- [ ] Test callback called on completion with final status
- [ ] Test multiple concurrent executions don't interfere

**Status Update Timing:**
- [ ] Test callback not invoked for commands <10 seconds (too fast)
- [ ] Test callback invoked at ~15 second intervals
- [ ] Test callback stops after completion
- [ ] Test callback handles exceptions gracefully

### Unit Tests (test_bot.py)

**Status Message Updates:**
- [ ] Test initial acknowledgment message sent immediately
- [ ] Test `client.chat_update()` called for status updates
- [ ] Test status message text updated: "⏳ Still working... 30s elapsed"
- [ ] Test final status message: "✓ Complete"
- [ ] Test thread_ts preserved in updates

**Rate Limiting:**
- [ ] Test updates throttled to max 1 per 15 seconds
- [ ] Test pending update skipped if previous update still in progress
- [ ] Test rate limit error handled gracefully (backoff and retry)

**Typing Indicator:**
- [ ] Test reaction added (⏳ emoji) for fast commands
- [ ] Test reaction removed after completion
- [ ] Test reaction not added for commands >10 seconds (status message used instead)

### Integration Tests (Phase 4)

**Quick Commands:**
- [ ] Send quick command (expected <10 seconds): "What is Python?"
- [ ] Verify typing indicator (⏳ emoji) appears immediately
- [ ] Verify no status message updates
- [ ] Verify final response replaces indicator

**Long-Running Commands:**
- [ ] Send long command (expected >30 seconds): "Explain Python asyncio in detail"
- [ ] Verify initial status message: "⏳ Running your command..."
- [ ] Verify status update at ~15 seconds: "⏳ Still working... 15s elapsed"
- [ ] Verify status update at ~30 seconds: "⏳ Still working... 30s elapsed"
- [ ] Verify final status: "✓ Complete"
- [ ] Verify full output sent after status update

**Status Updates in Threads:**
- [ ] @mention bot in channel with long command
- [ ] Verify all status updates remain in thread
- [ ] Verify final response in same thread
- [ ] Check no top-level messages after initial mention

**Rate Limit Handling:**
- [ ] Send multiple long commands concurrently (stress test)
- [ ] Verify no rate limit errors in logs
- [ ] Verify all status updates eventually sent
- [ ] Check Slack doesn't throttle bot

**Edge Cases:**
- [ ] Command completes between status updates - verify final message sent immediately
- [ ] Command times out - verify status updates stop and timeout message sent
- [ ] Network interruption during status update - verify graceful handling
- [ ] User sends second command while first is running - verify status updates don't mix

---

## Phase 5: Production Readiness

### Phase 5.1: Enhanced Logging & Error Notifications

#### Unit Tests (test_utils.py)

**Audit Logging:**
- [ ] Test audit log format: `timestamp | user_id | command | duration | status | output_summary`
- [ ] Test audit log written to separate file: `~/.claude-slack-bridge/logs/audit.log`
- [ ] Test audit log uses same rotation (10MB, 5 backups)
- [ ] Test command start logged immediately
- [ ] Test command completion logged with duration
- [ ] Test errors logged with status and error message

**Slack Error Handler:**
- [ ] Test ERROR level message triggers Slack DM
- [ ] Test CRITICAL level message triggers Slack DM
- [ ] Test INFO/DEBUG levels don't trigger Slack DM
- [ ] Test DM sent to first user in ALLOWED_SLACK_USER_IDS
- [ ] Test error message includes context (timestamp, error type, message)

**Rate Limiting (Slack Errors):**
- [ ] Test max 1 error notification per minute
- [ ] Test rapid errors (10 in 10 seconds) only send 1 notification
- [ ] Test similar errors grouped: "5 similar errors in the last minute"
- [ ] Test rate limit counter resets after 1 minute

**Fallback Handling:**
- [ ] Test Slack handler failure falls back to file-only logging
- [ ] Test Slack handler wrapped in try/except
- [ ] Test no infinite loops if Slack handler errors repeatedly
- [ ] Test fallback logged to file: "Failed to send error notification to Slack"

#### Integration Tests (Phase 5.1)

**Audit Logging:**
- [ ] Execute several commands via Slack
- [ ] Verify audit.log contains all commands with complete details
- [ ] Check audit log is parseable (CSV-like format)
- [ ] Verify timestamps are accurate
- [ ] Verify output summaries are reasonable length (first 100 chars)

**Error Notifications:**
- [ ] Trigger ERROR by causing intentional failure (invalid Claude CLI path)
- [ ] Verify Slack DM received by admin user
- [ ] Check DM content is clear and actionable
- [ ] Verify error also logged to file
- [ ] Test CRITICAL error sends urgent notification

**Rate Limiting:**
- [ ] Trigger 10 errors rapidly (spam invalid commands)
- [ ] Verify only 1-2 Slack notifications sent
- [ ] Check logs show all errors despite rate limiting
- [ ] Wait 2 minutes, trigger another error - verify new notification sent

**Fallback Testing:**
- [ ] Temporarily invalidate Slack token (or disconnect network)
- [ ] Trigger error that should notify Slack
- [ ] Verify error logged to file despite Slack failure
- [ ] Verify no crash or exception propagation
- [ ] Check logs show "Failed to send error notification"

---

### Phase 5.2: launchd Service Integration

#### Unit Tests

**Plist Generation (if scripted):**
- [ ] Test plist contains correct Label
- [ ] Test ProgramArguments includes full path to uv and python
- [ ] Test WorkingDirectory points to project root
- [ ] Test EnvironmentVariables includes all required keys
- [ ] Test RunAtLoad is true
- [ ] Test KeepAlive is true
- [ ] Test StandardOutPath and StandardErrorPath set

**Installation Script:**
- [ ] Test script validates environment variables set in plist
- [ ] Test script validates paths exist (Claude CLI, work directory)
- [ ] Test script copies plist to ~/Library/LaunchAgents/
- [ ] Test script sets plist permissions to 600 (owner only)
- [ ] Test script loads service with launchctl
- [ ] Test script checks service status and reports success/failure

**Uninstallation Script:**
- [ ] Test script unloads service gracefully
- [ ] Test script removes plist file
- [ ] Test script confirms removal

#### Integration Tests (Phase 5.2)

**Service Installation:**
- [ ] Run `scripts/install_service.sh`
- [ ] Verify script completes without errors
- [ ] Check `launchctl list | grep claude-slack-bridge` shows service running
- [ ] Verify plist file exists in ~/Library/LaunchAgents/
- [ ] Check plist permissions are 600: `ls -l ~/Library/LaunchAgents/com.user.claude-slack-bridge.plist`

**Service Operation:**
- [ ] Bot connects to Slack automatically after installation
- [ ] Send test command via Slack - verify bot responds
- [ ] Check logs in `~/.claude-slack-bridge/logs/bot.log`
- [ ] Verify stdout/stderr redirected to launchd logs

**Environment Variables:**
- [ ] Verify bot loads SLACK_BOT_TOKEN from plist
- [ ] Verify SLACK_APP_TOKEN, ALLOWED_SLACK_USER_IDS, CLAUDE_WORK_DIR loaded
- [ ] Verify CLAUDE_CLI_PATH used from plist (not shell PATH)
- [ ] Test bot behavior is identical to manual execution

**Service Restart:**
- [ ] Stop service: `launchctl unload ...`
- [ ] Verify bot disconnects from Slack
- [ ] Start service: `launchctl load ...`
- [ ] Verify bot reconnects automatically
- [ ] Send test command - verify functionality restored

**Reboot Survival:**
- [ ] Reboot Mac (if safe to do so)
- [ ] After reboot, check `launchctl list` for service
- [ ] Verify service started automatically (RunAtLoad)
- [ ] Send test command - verify bot operational
- [ ] Check uptime in logs matches system boot time

**Service Uninstallation:**
- [ ] Run `scripts/uninstall_service.sh`
- [ ] Verify service removed from `launchctl list`
- [ ] Check plist file removed from ~/Library/LaunchAgents/
- [ ] Verify bot no longer responds in Slack

---

### Phase 5.3: Production Testing & Validation

#### Failure Scenario Testing

**Process Failure:**
- [ ] Kill bot process: `kill -9 <pid>`
- [ ] Verify launchd restarts bot automatically within 30 seconds
- [ ] Check bot reconnects to Slack
- [ ] Send test command - verify functionality restored
- [ ] Verify restart logged

**Network Disconnection:**
- [ ] Disconnect network (turn off Wi-Fi)
- [ ] Verify bot logs disconnection
- [ ] Reconnect network
- [ ] Verify bot reconnects automatically
- [ ] Send test command - verify functionality restored
- [ ] Check reconnection logged with timestamp

**Invalid Commands:**
- [ ] Send nonsensical command: "aosidjfoasidjf"
- [ ] Verify bot handles gracefully (no crash)
- [ ] Verify error message sent to user
- [ ] Verify bot continues processing next command

**Unauthorized Access:**
- [ ] Send command from unauthorized user (different Slack account)
- [ ] Verify rejection message immediate
- [ ] Verify unauthorized attempt logged
- [ ] Verify bot security intact (no command execution)

**Timeout Scenario:**
- [ ] Send command expected to timeout (>5 minutes)
- [ ] Verify status updates continue until timeout
- [ ] Verify timeout message sent at 5 minutes
- [ ] Verify subprocess terminated cleanly
- [ ] Verify bot remains operational after timeout

#### Edge Case Testing

**Special Characters:**
- [ ] Send command with single quotes: "What's Python?"
- [ ] Send command with double quotes: "Explain \"asyncio\""
- [ ] Send command with backticks: "What is `print()`?"
- [ ] Send command with newlines (multi-line paste)
- [ ] Send command with unicode emoji: "🐍 Python 🚀"
- [ ] Send command with escaped characters: "Explain \n \t \\"

**Long Messages:**
- [ ] Send 1000 character command via DM
- [ ] Send 2000 character command via @mention
- [ ] Send 4000 character command (Slack's limit)
- [ ] Verify all processed correctly without truncation

**Concurrent Commands:**
- [ ] Send 10 commands rapidly from same user
- [ ] Verify all commands processed
- [ ] Verify responses arrive (may be out of order)
- [ ] Check no process leaks: `ps aux | grep claude`
- [ ] Verify no errors in logs

**Threading Edge Cases:**
- [ ] @mention bot in existing thread (not top-level)
- [ ] Verify bot responds in same thread
- [ ] Send DM, then @mention - verify separate threads
- [ ] @mention in multiple channels simultaneously

#### Load Testing

**Sustained Usage:**
- [ ] Send 10 commands over 10 minutes
- [ ] Monitor CPU usage (Activity Monitor)
- [ ] Monitor memory usage - check for leaks
- [ ] Verify no degradation in response time
- [ ] Check log files don't grow excessively

**Rapid Fire:**
- [ ] Send 20 commands as fast as possible
- [ ] Verify bot doesn't rate limit or error
- [ ] Verify all commands eventually processed
- [ ] Check Slack rate limit not hit
- [ ] Verify no process accumulation

**Large Outputs:**
- [ ] Generate 10 commands producing >4000 char outputs
- [ ] Verify all uploaded as files successfully
- [ ] Check temp directory cleaned up
- [ ] Monitor disk space usage
- [ ] Verify no file descriptor leaks

#### Operational Validation

**Log Rotation:**
- [ ] Generate >15MB of logs (run commands continuously)
- [ ] Verify bot.log rotates to bot.log.1
- [ ] Verify old backups deleted (only 5 kept)
- [ ] Check audit.log also rotates independently
- [ ] Verify total disk usage stays under 120MB (60MB × 2 log types)

**Audit Log Completeness:**
- [ ] Execute diverse set of commands over 1 hour
- [ ] Check audit.log for completeness (no missing entries)
- [ ] Verify all fields populated correctly
- [ ] Test audit log can be parsed programmatically (CSV parsing)

**Error Notification Testing:**
- [ ] Trigger ERROR level event (e.g., force Claude CLI failure)
- [ ] Verify Slack DM received immediately
- [ ] Check DM content is actionable
- [ ] Trigger 5 errors rapidly - verify rate limiting works
- [ ] Wait 2 minutes - trigger another error - verify new notification

**Documentation Accuracy:**
- [ ] Follow README setup instructions from scratch on fresh Mac (if possible)
- [ ] Verify all steps work as documented
- [ ] Test troubleshooting section procedures
- [ ] Verify .env.example has all required variables
- [ ] Check all command examples in docs are accurate

#### Long-Term Stability

**24-Hour Test:**
- [ ] Let bot run for 24 hours unattended
- [ ] Send commands periodically (manual or scripted)
- [ ] Check for any crashes or restarts
- [ ] Verify memory doesn't grow unbounded
- [ ] Review logs for any warnings or errors
- [ ] Confirm bot still responsive at end of period

**7-Day Test (Optional for Production):**
- [ ] Let bot run for 1 week
- [ ] Use naturally over the week
- [ ] Check launchd didn't disable service (too many restarts)
- [ ] Verify log rotation working over extended period
- [ ] Confirm no degradation in performance

---

## Regression Testing

Existing functionality that must continue working after each phase.

### After Phase 2

- [ ] Config loading still validates correctly
- [ ] Logging still works to file

### After Phase 3

- [ ] Slack connection still works
- [ ] Authorization still prevents unauthorized access
- [ ] DM and @mention patterns still work
- [ ] Status updates from Phase 4 don't break basic responses

### After Phase 4

- [ ] Simple responses (without status updates) still work
- [ ] File uploads still work
- [ ] Error handling still graceful

### After Phase 5

- [ ] Manual execution (non-daemon) still works for debugging
- [ ] All previous features work in daemon mode
- [ ] Logs still readable and useful
- [ ] Service can be stopped and started without issue

---

## Performance Benchmarks

Establish baseline performance expectations.

### Response Time Benchmarks

- [ ] Simple command (DM): Acknowledge within 1 second
- [ ] Simple command (DM): Final response within 30 seconds
- [ ] Simple command (@mention): Threaded response within 30 seconds
- [ ] Complex command: First status update within 15 seconds
- [ ] File upload: Complete within 10 seconds of Claude response

### Resource Usage Benchmarks

- [ ] Idle memory usage: <50MB
- [ ] Active processing: <200MB
- [ ] CPU usage (idle): <1%
- [ ] CPU usage (processing): <20% (average over 1 minute)
- [ ] Log file growth: <1MB per day (typical usage)

### Concurrency Benchmarks

- [ ] 5 concurrent commands: All complete successfully
- [ ] 10 concurrent commands: All complete successfully (may take longer)
- [ ] Process count: No more than N+1 claude processes (N = concurrent commands)

---

## Security Testing

Verify security measures are effective.

### Authorization

- [ ] Unauthorized user cannot execute commands
- [ ] Unauthorized user cannot bypass with specially crafted messages
- [ ] Authorization logged for audit trail
- [ ] Empty ALLOWED_SLACK_USER_IDS prevents all access

### Secrets Management

- [ ] Tokens not logged in plaintext
- [ ] Plist file permissions restrict access (600)
- [ ] Error messages don't leak sensitive info
- [ ] Audit logs don't expose full bot token

### Command Injection

- [ ] Special characters in commands don't cause shell injection
- [ ] Commands executed via subprocess (not shell) - verify no shell=True
- [ ] Claude CLI receives exact user input (no interpolation)

---

## Monitoring Checklist

Operational monitoring procedures to establish.

### Daily Checks (First Week)

- [ ] Bot online in Slack
- [ ] Recent activity in logs
- [ ] No error notifications received
- [ ] Service running: `launchctl list | grep claude-slack-bridge`

### Weekly Checks (After First Week)

- [ ] Log rotation working correctly
- [ ] Disk usage reasonable (<200MB)
- [ ] No memory leaks (check Memory in Activity Monitor)
- [ ] Audit log completeness

### Monthly Checks

- [ ] Review error patterns in logs
- [ ] Check for any recurring issues
- [ ] Verify Slack tokens haven't expired
- [ ] Update dependencies: `uv sync --upgrade`

### Incident Response

- [ ] Bot not responding: Check launchd status, restart if needed
- [ ] Slack error notification: Review logs at `~/.claude-slack-bridge/logs/bot.log`
- [ ] Claude CLI issues: Test manually with `claude --print "test"`
- [ ] Service won't start: Check plist environment variables

---

## Test Automation

Opportunities for test automation.

### Automated Unit Tests

- [ ] All test_config.py tests run with pytest
- [ ] All test_utils.py tests run with pytest
- [ ] All test_bot.py tests run with pytest
- [ ] All test_claude_manager.py tests run with pytest
- [ ] CI/CD integration (GitHub Actions if applicable)

### Automated Integration Tests

- [ ] Script to send test commands via Slack API
- [ ] Script to verify responses received
- [ ] Script to check service status
- [ ] Script to validate log files

### Performance Monitoring

- [ ] Script to measure response times
- [ ] Script to check resource usage
- [ ] Script to validate log rotation

---

## Test Report Template

After completing each phase, document results:

```markdown
## Phase X Test Report

**Date:** YYYY-MM-DD
**Tester:** Name
**Environment:** macOS version, Python version, uv version

### Unit Tests
- Total: X
- Passed: X
- Failed: X
- Skipped: X

### Integration Tests
- Total: X
- Passed: X
- Failed: X

### Issues Found
1. [Description] - Severity: High/Medium/Low - Status: Fixed/Open

### Performance Observations
- Response time: X seconds (avg)
- Memory usage: X MB
- CPU usage: X %

### Recommendations
- [Any issues or improvements identified]

### Sign-off
Ready to proceed to Phase X+1: Yes/No
```

---

## Success Criteria Summary

The project is considered fully tested and production-ready when:

- [ ] All unit tests pass (100% of implemented tests)
- [ ] All integration tests pass
- [ ] All failure scenarios handled gracefully
- [ ] All edge cases tested without crashes
- [ ] Load testing shows acceptable performance
- [ ] 24-hour stability test passed
- [ ] Security testing shows no vulnerabilities
- [ ] Documentation validated against actual implementation
- [ ] Monitoring procedures established and documented
- [ ] At least one successful reboot survival test
- [ ] Test report completed for Phase 5.3

---

## Notes

- **Testing Philosophy:** Test early, test often. Each phase should be fully tested before proceeding.
- **Manual vs Automated:** Phases 1-3 focus on unit tests (automated). Phases 4-5 include significant manual testing.
- **Slack Workspace:** Use dedicated test workspace to avoid spamming production channels.
- **Claude API Costs:** Be mindful of API usage during testing. Use simple/short prompts where possible.
- **Destructive Tests:** Some tests (kill process, network disconnect, reboot) may briefly interrupt service.
- **Test Data:** Keep test commands simple and deterministic where possible for reproducibility.
- **Documentation:** Update this test plan as new edge cases or scenarios are discovered during implementation.
