"""Tests for Slack bot functionality."""

from unittest.mock import Mock, patch

import pytest

from claude_slack_bridge.bot import SlackBot
from claude_slack_bridge.config import Config


@pytest.fixture
def mock_config(tmp_path):
    """Create a mock configuration for testing."""
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    cli_path = tmp_path / "claude"
    cli_path.touch(mode=0o755)

    return Config(
        slack_bot_token="xoxb-test-token",
        slack_app_token="xapp-test-token",
        allowed_user_ids=["U_AUTHORIZED"],
        claude_work_dir=work_dir,
        claude_cli_path=cli_path,
        log_level="INFO",
    )


def test_bot_initialization(mock_config):
    """Test that bot initializes correctly."""
    with patch("claude_slack_bridge.bot.App"):
        bot = SlackBot(mock_config)
        assert bot.config == mock_config


def test_authorization_middleware_setup(mock_config):
    """Test that authorization middleware is registered."""
    with patch("claude_slack_bridge.bot.App") as mock_app_class:
        mock_app = Mock()
        mock_app_class.return_value = mock_app

        SlackBot(mock_config)

        # Middleware should be registered
        mock_app.middleware.assert_called_once()


def test_message_handler_setup(mock_config):
    """Test that message handler is registered."""
    with patch("claude_slack_bridge.bot.App") as mock_app_class:
        mock_app = Mock()
        mock_app_class.return_value = mock_app

        SlackBot(mock_config)

        # Message handler should be registered
        mock_app.message.assert_called()


def test_mention_handler_setup(mock_config):
    """Test that mention handler is registered."""
    with patch("claude_slack_bridge.bot.App") as mock_app_class:
        mock_app = Mock()
        mock_app_class.return_value = mock_app

        SlackBot(mock_config)

        # Event handler for app_mention should be registered
        mock_app.event.assert_called_with("app_mention")


def test_bot_start_with_socket_mode(mock_config):
    """Test bot starts with Socket Mode handler."""
    with (
        patch("claude_slack_bridge.bot.App"),
        patch("claude_slack_bridge.bot.SocketModeHandler") as mock_handler_class,
    ):
        mock_handler = Mock()
        mock_handler_class.return_value = mock_handler

        bot = SlackBot(mock_config)
        mock_handler.start.side_effect = KeyboardInterrupt()  # Exit immediately

        bot.start()

        # Socket Mode handler should be created and started
        mock_handler_class.assert_called_once()
        mock_handler.start.assert_called_once()
        mock_handler.close.assert_called_once()


def test_bot_handles_unexpected_error(mock_config):
    """Test bot handles unexpected errors during start."""
    with (
        patch("claude_slack_bridge.bot.App"),
        patch("claude_slack_bridge.bot.SocketModeHandler") as mock_handler_class,
    ):
        mock_handler = Mock()
        mock_handler_class.return_value = mock_handler
        mock_handler.start.side_effect = Exception("Connection failed")

        bot = SlackBot(mock_config)

        with pytest.raises(Exception, match="Connection failed"):
            bot.start()

        # Handler should still be closed
        mock_handler.close.assert_called_once()


def test_config_passed_to_handlers(mock_config):
    """Test that configuration is accessible in bot instance."""
    with patch("claude_slack_bridge.bot.App"):
        bot = SlackBot(mock_config)

        assert bot.config.slack_bot_token == "xoxb-test-token"
        assert bot.config.slack_app_token == "xapp-test-token"
        assert "U_AUTHORIZED" in bot.config.allowed_user_ids
