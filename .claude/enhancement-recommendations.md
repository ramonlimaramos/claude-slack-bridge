# Claude Code Configuration Enhancement Recommendations

Generated: 2026-01-21

## 🎯 High-Impact Additions

### 1. **Add Hooks for Automation**
Add to `settings.local.json`:

```json
{
  "permissions": { ... },
  "hooks": {
    "pre_tool_call": {
      "Bash(git *)": "git status"
    },
    "post_tool_call": {
      "Write(*)": "poe check",
      "Edit(*)": "poe check"
    },
    "user_prompt_submit": "echo '🚀 Starting task...'"
  }
}
```

**Benefits:** Automatic code quality checks, git awareness, task tracking

### 2. **Model Preferences Configuration**
Add model defaults for different task types:

```json
{
  "permissions": { ... },
  "model": {
    "default": "sonnet",
    "agents": {
      "Explore": "haiku",
      "feature-implementer": "opus"
    }
  }
}
```

### 3. **Create Code Review Agent**
Add `.claude/agents/code-reviewer.md`:

```markdown
---
name: code-reviewer
description: Reviews code changes for quality, security, and adherence to Divergence standards
model: sonnet
color: blue
---

You are a code reviewer for the Divergence project. Review code changes against:
- CLAUDE.md guidelines
- .clinerules senior engineer standards
- Security checklist (SQL injection, PII, auth)
- Performance patterns (async, DB queries)
- Test coverage requirements

Provide actionable feedback with line-specific recommendations.
```

### 4. **Add Quick Start Snippets**
Create `.claude/snippets.json`:

```json
{
  "test": "uv run pytest tests/unit_tests/{{file_path}} -v",
  "check": "poe check && poe fix",
  "migration": "uv run alembic revision --autogenerate -m \"{{message}}\"",
  "dev": "poe dev"
}
```

### 5. **Session Templates**
Create `.claude/templates/`:
- `bug-fix.md` - Template for bug fix workflows
- `new-agent.md` - Template for creating new LangGraph agents
- `api-endpoint.md` - Template for adding FastAPI endpoints

### 6. **Enhanced Permissions**
Add more granular permissions:

```json
{
  "permissions": {
    "allow": [
      "Bash(uv run pytest:*)",
      "Bash(poe *:*)",
      "Bash(git add:*)",
      "Bash(git commit:*)",
      "Bash(git push:*)",
      "Bash(alembic:*)",
      "WebFetch(domain:code-patterns.podium.com)",
      "WebFetch(domain:docs.python.org)",
      "WebFetch(domain:langchain-ai.github.io)"
    ],
    "ask": [
      "Bash(git push *:master)",
      "Bash(rm -rf:*)",
      "Bash(alembic downgrade:*)"
    ]
  }
}
```

### 7. **Add Testing Agent**
Create `.claude/agents/test-runner.md`:

```markdown
---
name: test-runner
description: Runs tests, analyzes failures, and suggests fixes
model: haiku
color: green
---

Run pytest tests and analyze failures. For each failure:
1. Show the failing test and error
2. Identify root cause
3. Suggest specific fix with file/line reference
4. Re-run to verify
```

### 8. **Database Migration Helper**
Create `.claude/prompts/migration-checklist.md`:

```markdown
# Database Migration Checklist

Before creating migration:
- [ ] Read existing schema in relevant tables
- [ ] Check for existing constraints/indexes
- [ ] Plan backward compatibility
- [ ] Consider data migration needs

After creating migration:
- [ ] Review generated SQL
- [ ] Test `upgrade` locally
- [ ] Test `downgrade` (rollback)
- [ ] Update models in `src/divergence/models/`
- [ ] Run `poe db-reset` to verify
```

### 9. **Context Configuration**
Add to `settings.local.json`:

```json
{
  "context": {
    "always_include": [
      "CLAUDE.md",
      ".clinerules",
      "langgraph.json"
    ],
    "exclude_patterns": [
      "*.pyc",
      "__pycache__",
      ".venv",
      "*.log"
    ]
  }
}
```

### 10. **Agent Workflow Templates**
Create `.claude/prompts/agent-patterns/`:
- `react-agent.md` - ReACT pattern template
- `supervisor-agent.md` - Supervisor pattern template
- `tool-calling.md` - Tool integration patterns

## 📊 Priority Order

**Do First (Immediate Value):**
1. Add hooks for automatic `poe check` after edits
2. Add code-reviewer agent
3. Enhance permissions with ask list for dangerous operations

**Do Next (High Value):**
4. Add snippets for common commands
5. Create session templates
6. Add test-runner agent

**Do Later (Nice to Have):**
7. Database migration checklist
8. Agent workflow templates
9. Context configuration
10. Model preferences

## 🔧 Quick Win Commands

Add these to your workflow:
```bash
# Create templates directory
mkdir -p .claude/templates .claude/prompts/agent-patterns

# Back up current config
cp .claude/settings.local.json .claude/settings.local.json.backup
```

## Current Configuration Summary

### Existing Setup
- ✅ Custom agents: feature-planner-divergence, feature-planner, feature-implementer
- ✅ Permission allowlist for common commands
- ✅ Prompt templates: feature_ask.md, plan_ask.md
- ✅ Features plan directory
- ✅ Assets folder with documentation

### Missing/Can Add
- ⚠️ No hooks configured
- ⚠️ No code-reviewer agent
- ⚠️ No test-runner agent
- ⚠️ No snippets
- ⚠️ No session templates
- ⚠️ No context configuration
- ⚠️ No migration helpers

## Implementation Notes

When implementing these enhancements:
1. Always back up `settings.local.json` before modifying
2. Test hooks incrementally (add one at a time)
3. Keep agent descriptions focused and specific
4. Use haiku for quick tasks, sonnet for complex work, opus for critical planning
5. Reference existing patterns in CLAUDE.md and .clinerules
