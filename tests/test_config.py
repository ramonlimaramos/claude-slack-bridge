"""Tests for configuration loading and validation."""

import os
from pathlib import Path
from unittest.mock import patch

import pytest

from claude_slack_bridge.config import Config, ConfigurationError


@pytest.fixture
def valid_env_vars(tmp_path):
    """Provide valid environment variables for testing."""
    work_dir = tmp_path / "work"
    work_dir.mkdir()

    cli_path = tmp_path / "claude"
    cli_path.touch(mode=0o755)

    return {
        "SLACK_BOT_TOKEN": "xoxb-test-token",
        "SLACK_APP_TOKEN": "xapp-test-token",
        "ALLOWED_SLACK_USER_IDS": "U01234ABCDE,U56789FGHIJ",
        "CLAUDE_WORK_DIR": str(work_dir),
        "CLAUDE_CLI_PATH": str(cli_path),
        "LOG_LEVEL": "INFO",
    }


def test_successful_config_loading(valid_env_vars):
    """Test that config loads successfully with all valid variables."""
    with patch.dict(os.environ, valid_env_vars, clear=True):
        config = Config.from_environment()

        assert config.slack_bot_token == "xoxb-test-token"
        assert config.slack_app_token == "xapp-test-token"
        assert config.allowed_user_ids == ["U01234ABCDE", "U56789FGHIJ"]
        assert config.claude_work_dir == Path(valid_env_vars["CLAUDE_WORK_DIR"])
        assert config.claude_cli_path == Path(valid_env_vars["CLAUDE_CLI_PATH"])
        assert config.log_level == "INFO"


def test_missing_slack_bot_token(valid_env_vars):
    """Test that missing SLACK_BOT_TOKEN raises ConfigurationError."""
    env = valid_env_vars.copy()
    del env["SLACK_BOT_TOKEN"]

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="SLACK_BOT_TOKEN.*required"):
            Config.from_environment()


def test_invalid_slack_bot_token_prefix(valid_env_vars):
    """Test that SLACK_BOT_TOKEN with wrong prefix raises error."""
    env = valid_env_vars.copy()
    env["SLACK_BOT_TOKEN"] = "xoxp-wrong-prefix"

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="must start with 'xoxb-'"):
            Config.from_environment()


def test_missing_slack_app_token(valid_env_vars):
    """Test that missing SLACK_APP_TOKEN raises ConfigurationError."""
    env = valid_env_vars.copy()
    del env["SLACK_APP_TOKEN"]

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="SLACK_APP_TOKEN.*required"):
            Config.from_environment()


def test_invalid_slack_app_token_prefix(valid_env_vars):
    """Test that SLACK_APP_TOKEN with wrong prefix raises error."""
    env = valid_env_vars.copy()
    env["SLACK_APP_TOKEN"] = "xoxb-wrong-prefix"

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="must start with 'xapp-'"):
            Config.from_environment()


def test_missing_allowed_user_ids(valid_env_vars):
    """Test that missing ALLOWED_SLACK_USER_IDS raises error."""
    env = valid_env_vars.copy()
    del env["ALLOWED_SLACK_USER_IDS"]

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="ALLOWED_SLACK_USER_IDS.*required"):
            Config.from_environment()


def test_user_id_parsing_single(valid_env_vars):
    """Test parsing single user ID."""
    env = valid_env_vars.copy()
    env["ALLOWED_SLACK_USER_IDS"] = "U01234ABCDE"

    with patch.dict(os.environ, env, clear=True):
        config = Config.from_environment()
        assert config.allowed_user_ids == ["U01234ABCDE"]


def test_user_id_parsing_multiple_with_whitespace(valid_env_vars):
    """Test parsing multiple user IDs with various whitespace."""
    env = valid_env_vars.copy()
    env["ALLOWED_SLACK_USER_IDS"] = "U01234ABCDE , U56789FGHIJ  ,  UABCDEFGHIJ"

    with patch.dict(os.environ, env, clear=True):
        config = Config.from_environment()
        assert config.allowed_user_ids == ["U01234ABCDE", "U56789FGHIJ", "UABCDEFGHIJ"]


def test_user_id_parsing_empty_string(valid_env_vars):
    """Test that empty user ID string raises error."""
    env = valid_env_vars.copy()
    env["ALLOWED_SLACK_USER_IDS"] = "   ,  ,  "

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="at least one user ID"):
            Config.from_environment()


def test_missing_work_dir(valid_env_vars):
    """Test that missing CLAUDE_WORK_DIR raises error."""
    env = valid_env_vars.copy()
    del env["CLAUDE_WORK_DIR"]

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="CLAUDE_WORK_DIR.*required"):
            Config.from_environment()


def test_nonexistent_work_dir(valid_env_vars):
    """Test that nonexistent work directory raises error."""
    env = valid_env_vars.copy()
    env["CLAUDE_WORK_DIR"] = "/nonexistent/directory"

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="does not exist"):
            Config.from_environment()


def test_work_dir_is_file(valid_env_vars, tmp_path):
    """Test that work directory pointing to a file raises error."""
    file_path = tmp_path / "file.txt"
    file_path.touch()

    env = valid_env_vars.copy()
    env["CLAUDE_WORK_DIR"] = str(file_path)

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="not a directory"):
            Config.from_environment()


def test_explicit_cli_path_not_found(valid_env_vars):
    """Test that explicit CLI path that doesn't exist raises error."""
    env = valid_env_vars.copy()
    env["CLAUDE_CLI_PATH"] = "/nonexistent/claude"

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="does not exist"):
            Config.from_environment()


def test_cli_path_not_executable(valid_env_vars, tmp_path):
    """Test that non-executable CLI path raises error."""
    cli_path = tmp_path / "claude"
    cli_path.touch()

    env = valid_env_vars.copy()
    env["CLAUDE_CLI_PATH"] = str(cli_path)

    # Mock os.access to return False for X_OK check
    def mock_access(path, mode):
        if mode == os.X_OK and str(path) == str(cli_path):
            return False
        return True

    with patch.dict(os.environ, env, clear=True):
        with patch("os.access", side_effect=mock_access):
            with pytest.raises(ConfigurationError, match="not executable"):
                Config.from_environment()


def test_auto_find_cli_path(valid_env_vars):
    """Test automatic Claude CLI path detection."""
    env = valid_env_vars.copy()
    del env["CLAUDE_CLI_PATH"]

    # Mock _find_claude_cli to return a valid path
    with patch.dict(os.environ, env, clear=True):
        with patch.object(
            Config, "_find_claude_cli", return_value=Path(valid_env_vars["CLAUDE_CLI_PATH"])
        ):
            config = Config.from_environment()
            assert config.claude_cli_path == Path(valid_env_vars["CLAUDE_CLI_PATH"])


def test_auto_find_cli_path_not_found(valid_env_vars):
    """Test error when Claude CLI cannot be found automatically."""
    env = valid_env_vars.copy()
    del env["CLAUDE_CLI_PATH"]

    with patch.dict(os.environ, env, clear=True):
        with patch.object(Config, "_find_claude_cli", return_value=None):
            with pytest.raises(ConfigurationError, match="Could not find Claude CLI"):
                Config.from_environment()


def test_log_level_default(valid_env_vars):
    """Test that LOG_LEVEL defaults to INFO."""
    env = valid_env_vars.copy()
    del env["LOG_LEVEL"]

    with patch.dict(os.environ, env, clear=True):
        config = Config.from_environment()
        assert config.log_level == "INFO"


def test_log_level_valid_values(valid_env_vars):
    """Test various valid log levels."""
    for level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
        env = valid_env_vars.copy()
        env["LOG_LEVEL"] = level

        with patch.dict(os.environ, env, clear=True):
            config = Config.from_environment()
            assert config.log_level == level


def test_log_level_case_insensitive(valid_env_vars):
    """Test that log level is case insensitive."""
    env = valid_env_vars.copy()
    env["LOG_LEVEL"] = "debug"

    with patch.dict(os.environ, env, clear=True):
        config = Config.from_environment()
        assert config.log_level == "DEBUG"


def test_log_level_invalid(valid_env_vars):
    """Test that invalid log level raises error."""
    env = valid_env_vars.copy()
    env["LOG_LEVEL"] = "INVALID"

    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ConfigurationError, match="LOG_LEVEL must be one of"):
            Config.from_environment()
