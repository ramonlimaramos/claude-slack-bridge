"""Slack bot setup and event handlers."""

import logging
from collections.abc import Callable

import httpx
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk.errors import SlackApiError

from claude_slack_bridge.claude_manager import ClaudeManager, ProcessTimeoutError
from claude_slack_bridge.config import Config
from claude_slack_bridge.utils import (
    SlackErrorHandler,
    create_temp_file,
    format_code_blocks,
    log_command_audit,
    safe_delete_file,
    should_upload_as_file,
)

logger = logging.getLogger(__name__)


class SlackBot:
    """Slack bot with Socket Mode support and user authorization."""

    def __init__(self, config: Config):
        """Initialize Slack bot.

        Args:
            config: Application configuration
        """
        self.config = config
        self.app = App(token=config.slack_bot_token)
        self.claude_manager = ClaudeManager(config)
        self._setup_error_handler()
        self._setup_middleware()
        self._setup_handlers()

    def _setup_error_handler(self) -> None:
        """Set up Slack error notification handler."""
        # Get first admin user for error notifications
        admin_user_id = self.config.allowed_user_ids[0]

        # Add Slack error handler to root logger
        slack_handler = SlackErrorHandler(self.app.client, admin_user_id)
        slack_handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        logging.getLogger().addHandler(slack_handler)
        logger.info(f"Slack error notifications enabled for user {admin_user_id}")

    def _setup_middleware(self) -> None:
        """Set up middleware for user authorization."""

        @self.app.middleware
        def authorize_user(body: dict, next: Callable) -> None:
            """Check if user is authorized to use the bot.

            Args:
                body: Request body from Slack
                next: Next middleware/handler in chain
            """
            # Extract user ID from different event types
            user_id = None

            # Try event structure first (for messages and mentions)
            if "event" in body:
                user_id = body["event"].get("user")

            # Fallback to top-level user (for some interactive events)
            if not user_id and "user" in body:
                if isinstance(body["user"], dict):
                    user_id = body["user"].get("id")
                else:
                    user_id = body["user"]

            if not user_id:
                logger.warning(f"Could not extract user ID from event: {body.get('type')}")
                return next()

            # Check authorization
            if user_id not in self.config.allowed_user_ids:
                logger.warning(
                    f"Unauthorized access attempt by user {user_id}",
                    extra={"user_id": user_id, "event_type": body.get("type")},
                )

                # Try to send rejection message
                try:
                    if "event" in body and body["event"].get("type") == "message":
                        channel = body["event"].get("channel")
                        if channel:
                            self.app.client.chat_postMessage(
                                channel=channel,
                                text="Sorry, you're not authorized to use this bot.",
                            )
                except SlackApiError as e:
                    logger.error(f"Failed to send unauthorized message: {e}")

                return  # Stop processing

            # User is authorized
            logger.debug(f"Authorized user {user_id}")
            next()

    def _setup_handlers(self) -> None:
        """Set up event handlers for DMs and mentions."""

        @self.app.message()
        def handle_message(message: dict, say: Callable) -> None:
            """Handle direct messages to the bot.

            Args:
                message: Message event from Slack
                say: Function to send a message
            """
            # Only respond to DMs (channel IDs starting with 'D')
            channel = message.get("channel", "")
            if not channel.startswith("D"):
                return  # Ignore non-DM messages

            user_id = message.get("user")
            text = message.get("text", "")

            logger.info(
                "Received DM from user",
                extra={"user_id": user_id, "message_length": len(text), "channel": channel},
            )

            # Execute Claude command and send response
            self._execute_and_respond(text, say, channel, user_id)

        @self.app.event("app_mention")
        def handle_mention(event: dict, say: Callable) -> None:
            """Handle @mentions of the bot in channels.

            Args:
                event: Mention event from Slack
                say: Function to send a message
            """
            user_id = event.get("user")
            text = event.get("text", "")
            channel = event.get("channel")
            thread_ts = event.get("thread_ts") or event.get("ts")  # Reply in thread

            # Remove bot mention from text
            # Slack format: <@BOTID> message text
            cleaned_text = text
            if "<@" in text:
                # Extract just the message part after mention
                parts = text.split(">", 1)
                if len(parts) > 1:
                    cleaned_text = parts[1].strip()

            logger.info(
                "Received mention in channel",
                extra={
                    "user_id": user_id,
                    "channel": channel,
                    "message_length": len(cleaned_text),
                    "in_thread": thread_ts != event.get("ts"),
                },
            )

            # Create threaded say function
            def threaded_say(text: str, **kwargs):
                return say(text=text, thread_ts=thread_ts, **kwargs)

            # Execute Claude command and send response
            self._execute_and_respond(cleaned_text, threaded_say, channel, user_id)

    def _execute_and_respond(self, command: str, say: Callable, channel: str, user_id: str) -> None:
        """Execute Claude command and send formatted response.

        Args:
            command: Command text to send to Claude
            say: Function to send messages
            channel: Slack channel ID
            user_id: User ID who sent the command
        """
        import time

        start_time = time.time()

        try:
            # Execute Claude command
            logger.info("Executing Claude command", extra={"user_id": user_id})
            return_code, stdout, stderr = self.claude_manager.execute_command(command)

            duration = time.time() - start_time

            # Handle success
            if return_code == 0 and stdout:
                self._send_response(stdout, say, channel)
                log_command_audit(user_id, command, duration, "success", len(stdout))
            elif return_code == 0 and not stdout:
                # No output
                say("Command completed but produced no output.")
                log_command_audit(user_id, command, duration, "success", 0)
            else:
                # Non-zero return code
                error_msg = (
                    stderr[:100] if stderr else f"Command failed with exit code {return_code}"
                )
                say(f"Claude CLI error: {error_msg}")
                logger.warning(
                    "Claude command failed",
                    extra={"return_code": return_code, "user_id": user_id},
                )
                log_command_audit(user_id, command, duration, "error", 0)

        except ProcessTimeoutError:
            duration = time.time() - start_time
            logger.error("Command timeout", extra={"user_id": user_id})
            say("Command timed out after 5 minutes. Try a shorter task or check bot logs.")
            log_command_audit(user_id, command, duration, "timeout", 0)

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"Unexpected error executing command: {e}", exc_info=True)
            say("An unexpected error occurred. Please check bot logs or contact admin.")
            log_command_audit(user_id, command, duration, "exception", 0)

    def _send_response(self, output: str, say: Callable, channel: str) -> None:
        """Send formatted response to Slack.

        Args:
            output: Output text from Claude
            say: Function to send messages
            channel: Slack channel ID
        """
        try:
            # Format code blocks
            formatted_output = format_code_blocks(output)

            # Check if output is too large for inline message
            if should_upload_as_file(formatted_output):
                self._upload_as_file(formatted_output, channel)
            else:
                # Send as regular message
                say(formatted_output)

        except Exception as e:
            logger.error(f"Error sending response: {e}", exc_info=True)
            say("Failed to send response. Check bot logs.")

    def _upload_as_file(self, content: str, channel: str) -> None:
        """Upload large output as a file.

        Uses new Slack file upload API (3-step workflow).

        Args:
            content: Content to upload
            channel: Slack channel ID
        """
        temp_file = None
        try:
            # Create temp file
            temp_file = create_temp_file(content, "txt")
            file_size = temp_file.stat().st_size

            logger.info(
                "Uploading large output as file",
                extra={"file_size": file_size, "channel": channel},
            )

            # Step 1: Get upload URL
            response = self.app.client.files_getUploadURLExternal(
                filename="claude_output.txt",
                length=file_size,
            )

            upload_url = response["upload_url"]
            file_id = response["file_id"]

            # Step 2: Upload file contents
            with open(temp_file, "rb") as f:
                httpx.post(upload_url, content=f.read(), timeout=30.0)

            # Step 3: Complete upload
            self.app.client.files_completeUploadExternal(
                files=[{"id": file_id, "title": "Claude Output"}],
                channel_id=channel,
            )

            logger.info("File upload complete", extra={"file_id": file_id})

            # Send notification message
            self.app.client.chat_postMessage(
                channel=channel,
                text="Output was too large, uploaded as file.",
            )

        except Exception as e:
            logger.error(f"File upload failed: {e}", exc_info=True)
            # Fallback: send truncated message
            truncated = content[:3000]
            self.app.client.chat_postMessage(
                channel=channel,
                text=f"Output too large (file upload failed). First 3000 chars:\n\n{truncated}...",
            )

        finally:
            # Clean up temp file
            if temp_file:
                safe_delete_file(temp_file)

    def start(self) -> None:
        """Start the bot using Socket Mode.

        This method blocks until the bot is stopped.
        """
        logger.info("Starting Socket Mode handler...")
        logger.info(f"Authorized users: {', '.join(self.config.allowed_user_ids)}")

        handler = SocketModeHandler(self.app, self.config.slack_app_token)

        try:
            handler.start()
        except KeyboardInterrupt:
            logger.info("Received interrupt signal, shutting down...")
        except Exception as e:
            logger.error(f"Bot error: {e}", exc_info=True)
            raise
        finally:
            handler.close()
            logger.info("Socket Mode connection closed")
