"""Tests for Claude CLI subprocess management."""

import subprocess
from unittest.mock import Mock, patch

import pytest

from claude_slack_bridge.claude_manager import ClaudeManager, ProcessTimeoutError
from claude_slack_bridge.config import Config


@pytest.fixture
def mock_config(tmp_path):
    """Create a mock configuration for testing."""
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    cli_path = tmp_path / "claude"
    cli_path.touch(mode=0o755)

    return Config(
        slack_bot_token="xoxb-test",
        slack_app_token="xapp-test",
        allowed_user_ids=["U123"],
        claude_work_dir=work_dir,
        claude_cli_path=cli_path,
        log_level="INFO",
    )


def test_claude_manager_initialization(mock_config):
    """Test that Claude manager initializes correctly."""
    manager = ClaudeManager(mock_config)
    assert manager.config == mock_config


def test_validation_fails_missing_cli(mock_config, tmp_path):
    """Test validation fails when Claude CLI doesn't exist."""
    mock_config.claude_cli_path = tmp_path / "nonexistent"

    with pytest.raises(FileNotFoundError, match="Claude CLI not found"):
        ClaudeManager(mock_config)


def test_validation_fails_missing_work_dir(mock_config, tmp_path):
    """Test validation fails when work directory doesn't exist."""
    mock_config.claude_work_dir = tmp_path / "nonexistent"

    with pytest.raises(FileNotFoundError, match="Working directory not found"):
        ClaudeManager(mock_config)


def test_validation_fails_work_dir_is_file(mock_config, tmp_path):
    """Test validation fails when work directory is a file."""
    file_path = tmp_path / "file"
    file_path.touch()
    mock_config.claude_work_dir = file_path

    with pytest.raises(NotADirectoryError, match="not a directory"):
        ClaudeManager(mock_config)


def test_execute_command_success(mock_config):
    """Test successful command execution."""
    manager = ClaudeManager(mock_config)

    mock_process = Mock()
    mock_process.communicate.return_value = ("output text", "")
    mock_process.returncode = 0

    with patch("subprocess.Popen", return_value=mock_process):
        return_code, stdout, stderr = manager.execute_command("test command")

        assert return_code == 0
        assert stdout == "output text"
        assert stderr == ""

        # Verify command was called correctly
        mock_process.communicate.assert_called_once()
        call_args = mock_process.communicate.call_args
        assert call_args[1]["input"] == "test command"


def test_execute_command_with_stderr(mock_config):
    """Test command execution with stderr output."""
    manager = ClaudeManager(mock_config)

    mock_process = Mock()
    mock_process.communicate.return_value = ("output", "error message")
    mock_process.returncode = 1

    with patch("subprocess.Popen", return_value=mock_process):
        return_code, stdout, stderr = manager.execute_command("test")

        assert return_code == 1
        assert stdout == "output"
        assert stderr == "error message"


def test_execute_command_timeout(mock_config):
    """Test command timeout handling."""
    manager = ClaudeManager(mock_config)

    mock_process = Mock()
    # First communicate() times out, second (after kill) returns empty
    mock_process.communicate.side_effect = [
        subprocess.TimeoutExpired(cmd="claude", timeout=1),
        ("", ""),  # After kill
    ]
    mock_process.kill = Mock()

    with patch("subprocess.Popen", return_value=mock_process):
        with pytest.raises(ProcessTimeoutError, match="exceeded.*timeout"):
            manager.execute_command("long running command", timeout=1)

        # Verify process was killed
        mock_process.kill.assert_called_once()
        # communicate() should be called twice (initial + after kill)
        assert mock_process.communicate.call_count == 2


def test_execute_command_file_not_found(mock_config):
    """Test handling when Claude CLI is not found during execution."""
    manager = ClaudeManager(mock_config)

    with patch("subprocess.Popen", side_effect=FileNotFoundError("not found")):
        with pytest.raises(subprocess.SubprocessError, match="Failed to execute"):
            manager.execute_command("test")


def test_execute_command_permission_denied(mock_config):
    """Test handling permission denied error."""
    manager = ClaudeManager(mock_config)

    with patch("subprocess.Popen", side_effect=PermissionError("permission denied")):
        with pytest.raises(subprocess.SubprocessError, match="Permission denied"):
            manager.execute_command("test")


def test_execute_command_working_directory(mock_config):
    """Test that command executes in correct working directory."""
    manager = ClaudeManager(mock_config)

    mock_process = Mock()
    mock_process.communicate.return_value = ("", "")
    mock_process.returncode = 0

    with patch("subprocess.Popen", return_value=mock_process) as mock_popen:
        manager.execute_command("test")

        # Verify cwd was set correctly
        call_args = mock_popen.call_args
        assert call_args[1]["cwd"] == str(mock_config.claude_work_dir)


def test_execute_command_uses_print_flag(mock_config):
    """Test that --print flag is used in command."""
    manager = ClaudeManager(mock_config)

    mock_process = Mock()
    mock_process.communicate.return_value = ("", "")
    mock_process.returncode = 0

    with patch("subprocess.Popen", return_value=mock_process) as mock_popen:
        manager.execute_command("test")

        # Verify --print flag is in command
        cmd = mock_popen.call_args[0][0]
        assert "--print" in cmd
        assert str(mock_config.claude_cli_path) in cmd
