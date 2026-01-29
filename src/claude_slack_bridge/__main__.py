"""Entry point for claude-slack-bridge."""

import logging
import sys

from claude_slack_bridge.bot import SlackBot
from claude_slack_bridge.config import Config, ConfigurationError
from claude_slack_bridge.utils import setup_logging


def main() -> int:
    """Main entry point for the application."""
    try:
        # Load configuration
        config = Config.from_environment()

        # Set up logging
        setup_logging(config.log_level)
        logger = logging.getLogger(__name__)

        # Log startup information
        logger.info("Claude Slack Bridge starting...")
        logger.info("Version: 0.1.0")
        logger.info(f"Working directory: {config.claude_work_dir}")
        logger.info(f"Claude CLI: {config.claude_cli_path}")
        logger.info(f"Allowed users: {len(config.allowed_user_ids)} user(s)")

        # Create and start bot
        bot = SlackBot(config)
        logger.info("Bot initialized successfully")

        # Start Socket Mode (blocks until shutdown)
        bot.start()

        logger.info("Exiting gracefully")
        return 0

    except ConfigurationError as e:
        # Configuration errors should be user-friendly
        print(f"Configuration Error: {e}", file=sys.stderr)
        print("\nPlease check your environment variables and try again.", file=sys.stderr)
        print("See .env.example for required configuration.", file=sys.stderr)
        return 1

    except Exception as e:
        # Unexpected errors
        print(f"Unexpected error: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
