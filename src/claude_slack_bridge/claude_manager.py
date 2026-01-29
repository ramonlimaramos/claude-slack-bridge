"""Claude CLI subprocess management."""

import logging
import subprocess
import time

from claude_slack_bridge.config import Config

logger = logging.getLogger(__name__)


class ProcessTimeoutError(Exception):
    """Raised when Claude CLI process exceeds timeout."""

    pass


class ClaudeManager:
    """Manages Claude CLI subprocess execution and output capture."""

    def __init__(self, config: Config):
        """Initialize Claude manager.

        Args:
            config: Application configuration
        """
        self.config = config
        self._validate_environment()

    def _validate_environment(self) -> None:
        """Validate that Claude CLI and working directory are accessible."""
        if not self.config.claude_cli_path.exists():
            raise FileNotFoundError(f"Claude CLI not found: {self.config.claude_cli_path}")

        if not self.config.claude_work_dir.exists():
            raise FileNotFoundError(f"Working directory not found: {self.config.claude_work_dir}")

        if not self.config.claude_work_dir.is_dir():
            raise NotADirectoryError(
                f"Working directory is not a directory: {self.config.claude_work_dir}"
            )

    def execute_command(self, command: str, timeout: int = 300) -> tuple[int, str, str]:
        """Execute a Claude CLI command and capture output.

        Args:
            command: Natural language command to send to Claude
            timeout: Maximum execution time in seconds (default: 5 minutes)

        Returns:
            Tuple of (return_code, stdout, stderr)

        Raises:
            ProcessTimeoutError: If command exceeds timeout
            subprocess.SubprocessError: If process fails to spawn
        """
        start_time = time.time()

        # Build Claude CLI command
        # Using --print flag for non-interactive output
        cmd = [str(self.config.claude_cli_path), "--print"]

        logger.info(
            "Executing Claude command",
            extra={
                "command_length": len(command),
                "work_dir": str(self.config.claude_work_dir),
                "timeout": timeout,
            },
        )

        try:
            # Spawn subprocess with stdin pipe
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(self.config.claude_work_dir),
                text=True,
                encoding="utf-8",
            )

            # Send command via stdin and wait for completion
            try:
                stdout, stderr = process.communicate(input=command, timeout=timeout)
                return_code = process.returncode
            except subprocess.TimeoutExpired as e:
                # Kill the process if it times out
                process.kill()
                process.communicate()  # Clean up
                duration = time.time() - start_time
                logger.error(
                    f"Claude command timed out after {duration:.1f}s",
                    extra={"timeout": timeout, "duration": duration},
                )
                raise ProcessTimeoutError(
                    f"Command execution exceeded {timeout} seconds timeout"
                ) from e

            duration = time.time() - start_time
            logger.info(
                "Claude command completed",
                extra={
                    "return_code": return_code,
                    "duration": duration,
                    "stdout_length": len(stdout),
                    "stderr_length": len(stderr),
                },
            )

            if return_code != 0:
                logger.warning(
                    f"Claude command failed with code {return_code}",
                    extra={
                        "return_code": return_code,
                        "stderr_preview": stderr[:200] if stderr else "",
                    },
                )

            return return_code, stdout, stderr

        except FileNotFoundError as e:
            logger.error(
                f"Claude CLI not found at {self.config.claude_cli_path}",
                exc_info=True,
            )
            raise subprocess.SubprocessError(f"Failed to execute Claude CLI: {e}") from e

        except PermissionError as e:
            logger.error(
                f"Permission denied executing Claude CLI: {self.config.claude_cli_path}",
                exc_info=True,
            )
            raise subprocess.SubprocessError(f"Permission denied: {e}") from e

        except Exception as e:
            logger.error(
                f"Unexpected error executing Claude command: {e}",
                exc_info=True,
            )
            raise
