"""Utility functions for formatting and logging."""

import logging
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging(log_level: str = "INFO") -> None:
    """Set up logging configuration with file rotation.

    Creates ~/.claude-slack-bridge/logs/ directory and configures logging
    with rotating file handler (10MB per file, 5 backups).

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Create logs directory
    log_dir = Path.home() / ".claude-slack-bridge" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / "bot.log"

    # Create formatter
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Create rotating file handler (10MB max, 5 backups)
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    root_logger.addHandler(file_handler)

    # Also log to console for development
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # Set up audit logger (separate file)
    audit_logger = logging.getLogger("audit")
    audit_logger.setLevel(logging.INFO)
    audit_logger.propagate = False  # Don't propagate to root logger

    audit_file = log_dir / "audit.log"
    audit_handler = RotatingFileHandler(
        audit_file,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding="utf-8",
    )
    audit_formatter = logging.Formatter(
        fmt="%(asctime)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    audit_handler.setFormatter(audit_formatter)
    audit_logger.addHandler(audit_handler)

    # Log startup message
    logger = logging.getLogger(__name__)
    logger.info(f"Logging initialized at {log_level} level")
    logger.info(f"Log file: {log_file}")
    logger.info(f"Audit log: {audit_file}")


def log_command_audit(
    user_id: str, command: str, duration: float, status: str, output_size: int
) -> None:
    """Log command execution to audit log.

    Args:
        user_id: Slack user ID who executed command
        command: Command text (first 100 chars)
        duration: Execution duration in seconds
        status: Status (success, timeout, error)
        output_size: Size of output in characters
    """
    audit_logger = logging.getLogger("audit")
    command_preview = command[:100] if len(command) > 100 else command
    audit_logger.info(
        f"{user_id} | {command_preview} | {duration:.2f}s | {status} | {output_size} chars"
    )


def format_code_blocks(text: str) -> str:
    """Format code blocks for Slack display.

    Ensures proper Slack markdown formatting for triple-backtick code blocks
    with language hints.

    Args:
        text: Text potentially containing code blocks

    Returns:
        Formatted text with proper Slack markdown
    """
    # Slack supports triple backticks with language hints
    # No transformation needed - Claude output should already be properly formatted
    return text


def should_upload_as_file(text: str) -> bool:
    """Check if text should be uploaded as a file instead of inline message.

    Args:
        text: Text to check

    Returns:
        True if text should be uploaded as file (exceeds 4000 chars)
    """
    # Slack recommends keeping messages under 4000 characters
    # for better display and performance
    return len(text) > 4000


def create_temp_file(content: str, extension: str = "txt") -> Path:
    """Create a temporary file with content.

    Args:
        content: Content to write to file
        extension: File extension (without dot)

    Returns:
        Path to created temp file
    """
    # Create temp directory in ~/.claude-slack-bridge/temp/
    temp_dir = Path.home() / ".claude-slack-bridge" / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    # Create unique filename with timestamp
    timestamp = int(time.time() * 1000)
    temp_file = temp_dir / f"output_{timestamp}.{extension}"

    # Write content
    temp_file.write_text(content, encoding="utf-8")

    return temp_file


def safe_delete_file(path: Path) -> None:
    """Safely delete a file with error handling.

    Args:
        path: Path to file to delete
    """
    try:
        if path.exists():
            path.unlink()
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Failed to delete temp file {path}: {e}")


class SlackErrorHandler(logging.Handler):
    """Custom logging handler that sends ERROR/CRITICAL logs to Slack."""

    def __init__(self, slack_client, admin_user_id: str):
        """Initialize Slack error handler.

        Args:
            slack_client: Slack client for sending messages
            admin_user_id: User ID to receive error notifications
        """
        super().__init__(level=logging.ERROR)
        self.slack_client = slack_client
        self.admin_user_id = admin_user_id
        self.last_error_time = 0
        self.error_count = 0
        self.last_error_message = ""

    def emit(self, record: logging.LogRecord) -> None:
        """Send error log record to Slack.

        Implements rate limiting (max 1 per minute) and groups similar errors.

        Args:
            record: Log record to send
        """
        try:
            current_time = time.time()
            error_message = self.format(record)

            # Rate limiting: max 1 error per minute
            if current_time - self.last_error_time < 60:
                # Group similar errors
                if error_message == self.last_error_message:
                    self.error_count += 1
                    return
                # Different error but within rate limit
                return

            # Send notification
            count_suffix = f" (occurred {self.error_count + 1}x)" if self.error_count > 0 else ""

            self.slack_client.chat_postMessage(
                channel=self.admin_user_id,
                text=f"Bot Error{count_suffix}:\n```\n{error_message[:500]}\n```",
            )

            # Reset rate limit tracking
            self.last_error_time = current_time
            self.last_error_message = error_message
            self.error_count = 0

        except Exception:
            # Silently fail - don't want error handler to crash the bot
            # Fall back to file-only logging
            pass
