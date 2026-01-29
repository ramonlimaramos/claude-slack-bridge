Please implement the feature described below following all guidelines in CLAUDE.md and .clinerules

_YOU SHOULD CODE ONLY WHAT IS PLANNED IN THE CODING SESSIONS PLAN_

Coding Session Plan: @.claude/prompts/features_plan/{{FILENAME}}

Before starting:

1. Confirm you've read the project rules from CLAUDE.md
2. Review the related files listed in the Context section
3. Ask any clarifying questions if the requirements are ambiguous

Execution checklist:

- [ ] Follow code style and patterns from CLAUDE.md
- [ ] Implement all requirements listed
- [ ] Write comprehensive unit tests in `tests/unit_tests/` mirroring `src/` structure
- [ ] Add Python type hints where applicable
- [ ] Use pytest with asyncio support for async code
- [ ] Mock external services (clients in `src/api/clients/`) - avoid hitting real APIs in tests
- [ ] Follow DRY principle and reuse existing code/tools when possible
- [ ] Ensure the best usage of design patterns (ReACT, Supervisor pattern for agents)
- [ ] Ensure best performance by applying BigO analysis
- [ ] Run `poe check` to verify formatting, linting, and spelling
- [ ] Create Alembic migrations if database schema changes are needed
- [ ] Ensure no breaking changes to existing features
- [ ] If modifying agents, read the agent's README.md first for context

Let me know when you're ready to start or if you need clarification on any requirement.
