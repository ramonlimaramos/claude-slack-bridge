# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Common Development Commands

### Python Commands/Scripts
```bash
# Run a python script
uv run python some_script.py
# Run inline code
uv run python -c "print('Hello, world!')"
# Compile specific file
uv run python -m compile some_script.py
```

### Development Server
```bash
# Start LangGraph in development mode with LangGraph Studio
poe dev
```

### Testing
```bash
# Run all unit tests
uv run pytest tests/
```

### Code Quality
```bash
# Fix formatting and linting errors
poe fix

# Check for formatting, linting, and spelling errors
poe check
```

See also poe_tasks.toml for additional commands.

## Architecture Overview

### Core Service
Divergence is a suite of AI agents powering Podium's AI Employee communications. It uses LangGraph for agent orchestration and FastAPI for HTTP endpoints.

### Agent Architecture
The system consists of multiple specialized agents defined in `langgraph.json`. Each agent has a README.md with more information about its purpose and usage. The most commonly used agents are:

- **jerry**: Main customer service agent that generates responses
- **playbooks**: Additional customer service agent focused on organizational structure of agent instructions.
- **trainer**: Autonomous agent behavior refinement using ReACT approach
- **config_supervisor**: Supervisor agent, for delegating CRUD operations to policy, procedure, and intervention managers

## Development Guidelines

### Testing Strategy
- Unit tests in `tests/unit_tests/` mirror the `src/` structure
- Use pytest with asyncio support (configured in `pytest.ini`)

### Writing Code Guidelines
- Optimize code for readability and modularity
- When possible, follow the DRY principle
- Aim to re-use existing code and tools when possible
