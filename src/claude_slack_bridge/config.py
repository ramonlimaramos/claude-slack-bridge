"""Configuration loading and validation."""

import os
from dataclasses import dataclass
from pathlib import Path


class ConfigurationError(Exception):
    """Raised when configuration is invalid or incomplete."""

    pass


@dataclass
class Config:
    """Application configuration loaded from environment variables."""

    slack_bot_token: str
    slack_app_token: str
    allowed_user_ids: list[str]
    claude_work_dir: Path
    claude_cli_path: Path
    log_level: str

    @classmethod
    def from_environment(cls) -> "Config":
        """Load and validate configuration from environment variables.

        Returns:
            Config: Validated configuration object

        Raises:
            ConfigurationError: If required variables are missing or invalid
        """
        # Load required environment variables
        slack_bot_token = os.getenv("SLACK_BOT_TOKEN")
        if not slack_bot_token:
            raise ConfigurationError(
                "SLACK_BOT_TOKEN environment variable is required. "
                "Get your bot token from https://api.slack.com/apps"
            )

        if not slack_bot_token.startswith("xoxb-"):
            raise ConfigurationError(
                "SLACK_BOT_TOKEN must start with 'xoxb-'. "
                "Make sure you're using a bot token, not a user token."
            )

        slack_app_token = os.getenv("SLACK_APP_TOKEN")
        if not slack_app_token:
            raise ConfigurationError(
                "SLACK_APP_TOKEN environment variable is required for Socket Mode. "
                "Generate an app-level token at https://api.slack.com/apps"
            )

        if not slack_app_token.startswith("xapp-"):
            raise ConfigurationError(
                "SLACK_APP_TOKEN must start with 'xapp-'. "
                "Make sure you're using an app-level token for Socket Mode."
            )

        # Parse allowed user IDs
        allowed_user_ids_str = os.getenv("ALLOWED_SLACK_USER_IDS")
        if not allowed_user_ids_str:
            raise ConfigurationError(
                "ALLOWED_SLACK_USER_IDS environment variable is required. "
                "Provide a comma-separated list of Slack user IDs (e.g., U01234ABCDE,U56789FGHIJ). "
                "Find your user ID in Slack profile settings."
            )

        allowed_user_ids = [uid.strip() for uid in allowed_user_ids_str.split(",") if uid.strip()]
        if not allowed_user_ids:
            raise ConfigurationError("ALLOWED_SLACK_USER_IDS must contain at least one user ID")

        # Validate and resolve Claude work directory
        claude_work_dir_str = os.getenv("CLAUDE_WORK_DIR")
        if not claude_work_dir_str:
            raise ConfigurationError(
                "CLAUDE_WORK_DIR environment variable is required. "
                "Set this to the directory where Claude CLI commands should execute "
                "(e.g., /Users/yourusername/Developer/your-project)"
            )

        claude_work_dir = Path(claude_work_dir_str).expanduser().resolve()
        if not claude_work_dir.exists():
            raise ConfigurationError(
                f"CLAUDE_WORK_DIR does not exist: {claude_work_dir}. "
                "Create the directory or update the environment variable."
            )

        if not claude_work_dir.is_dir():
            raise ConfigurationError(f"CLAUDE_WORK_DIR is not a directory: {claude_work_dir}")

        if not os.access(claude_work_dir, os.R_OK):
            raise ConfigurationError(
                f"CLAUDE_WORK_DIR is not readable: {claude_work_dir}. Check directory permissions."
            )

        # Find Claude CLI executable
        claude_cli_path_str = os.getenv("CLAUDE_CLI_PATH")
        if claude_cli_path_str:
            claude_cli_path = Path(claude_cli_path_str).expanduser().resolve()
            if not claude_cli_path.exists():
                raise ConfigurationError(f"CLAUDE_CLI_PATH does not exist: {claude_cli_path}")
            if not os.access(claude_cli_path, os.X_OK):
                raise ConfigurationError(f"CLAUDE_CLI_PATH is not executable: {claude_cli_path}")
        else:
            # Search common locations
            claude_cli_path = cls._find_claude_cli()
            if not claude_cli_path:
                raise ConfigurationError(
                    "Could not find Claude CLI executable. "
                    "Either set CLAUDE_CLI_PATH environment variable or install Claude CLI "
                    "in a standard location (e.g., ~/.asdf/installs/nodejs/*/bin/claude)"
                )

        # Get log level
        log_level = os.getenv("LOG_LEVEL", "INFO").upper()
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if log_level not in valid_levels:
            raise ConfigurationError(f"LOG_LEVEL must be one of {valid_levels}, got: {log_level}")

        return cls(
            slack_bot_token=slack_bot_token,
            slack_app_token=slack_app_token,
            allowed_user_ids=allowed_user_ids,
            claude_work_dir=claude_work_dir,
            claude_cli_path=claude_cli_path,
            log_level=log_level,
        )

    @staticmethod
    def _find_claude_cli() -> Path | None:
        """Search for Claude CLI in common installation locations.

        Returns:
            Path to Claude CLI executable, or None if not found
        """
        search_paths = [
            # asdf-managed Node.js installations
            Path.home() / ".asdf" / "installs" / "nodejs",
            # Standard locations
            Path("/usr/local/bin"),
            Path("/opt/homebrew/bin"),
            # User bin
            Path.home() / ".local" / "bin",
            Path.home() / "bin",
        ]

        for search_path in search_paths:
            if not search_path.exists():
                continue

            # For asdf, search recursively in version subdirectories
            if "asdf" in str(search_path):
                for claude_path in search_path.rglob("claude"):
                    if claude_path.is_file() and os.access(claude_path, os.X_OK):
                        return claude_path
            else:
                # For standard locations, check directly
                claude_path = search_path / "claude"
                if claude_path.is_file() and os.access(claude_path, os.X_OK):
                    return claude_path

        return None
