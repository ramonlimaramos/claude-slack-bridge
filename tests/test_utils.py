"""Tests for utility functions."""

from pathlib import Path

from claude_slack_bridge.utils import (
    create_temp_file,
    format_code_blocks,
    safe_delete_file,
    should_upload_as_file,
)


def test_format_code_blocks_passthrough():
    """Test that format_code_blocks preserves text."""
    text = "```python\nprint('hello')\n```"
    result = format_code_blocks(text)
    assert result == text


def test_format_code_blocks_with_regular_text():
    """Test formatting with mixed content."""
    text = "Here is some code:\n```python\nprint('hello')\n```\nAnd some more text."
    result = format_code_blocks(text)
    assert result == text


def test_should_upload_as_file_small():
    """Test that small text is not uploaded as file."""
    text = "a" * 100
    assert not should_upload_as_file(text)


def test_should_upload_as_file_medium():
    """Test that medium text under threshold is not uploaded."""
    text = "a" * 3999
    assert not should_upload_as_file(text)


def test_should_upload_as_file_large():
    """Test that large text is uploaded as file."""
    text = "a" * 4001
    assert should_upload_as_file(text)


def test_should_upload_as_file_exactly_threshold():
    """Test threshold boundary."""
    text = "a" * 4000
    assert not should_upload_as_file(text)


def test_create_temp_file():
    """Test temp file creation."""
    content = "test content\nline 2"

    temp_file = create_temp_file(content, "txt")

    try:
        # Verify file exists
        assert temp_file.exists()

        # Verify file is in correct directory
        assert ".claude-slack-bridge/temp" in str(temp_file)

        # Verify content
        assert temp_file.read_text() == content

        # Verify extension
        assert temp_file.suffix == ".txt"

    finally:
        # Clean up
        if temp_file.exists():
            temp_file.unlink()


def test_create_temp_file_with_different_extension():
    """Test temp file with different extension."""
    content = "log content"

    temp_file = create_temp_file(content, "log")

    try:
        assert temp_file.exists()
        assert temp_file.suffix == ".log"
        assert temp_file.read_text() == content

    finally:
        if temp_file.exists():
            temp_file.unlink()


def test_create_temp_file_creates_directory():
    """Test that temp directory is created if it doesn't exist."""
    import shutil

    temp_dir = Path.home() / ".claude-slack-bridge" / "temp"

    # Remove temp directory if it exists
    if temp_dir.exists():
        shutil.rmtree(temp_dir)

    # Create temp file
    temp_file = create_temp_file("test", "txt")

    try:
        # Verify directory was created
        assert temp_dir.exists()
        assert temp_dir.is_dir()

    finally:
        if temp_file.exists():
            temp_file.unlink()


def test_safe_delete_file_existing():
    """Test safe deletion of existing file."""
    # Create a temp file
    temp_file = create_temp_file("test", "txt")
    assert temp_file.exists()

    # Delete it
    safe_delete_file(temp_file)

    # Verify deletion
    assert not temp_file.exists()


def test_safe_delete_file_nonexistent():
    """Test safe deletion of nonexistent file doesn't raise error."""
    nonexistent = Path("/tmp/nonexistent_file_12345.txt")

    # Should not raise exception
    safe_delete_file(nonexistent)


def test_safe_delete_file_with_permission_error(tmp_path, monkeypatch):
    """Test safe deletion handles permission errors gracefully."""
    temp_file = tmp_path / "test.txt"
    temp_file.write_text("test")

    # Mock unlink to raise PermissionError
    original_unlink = Path.unlink

    def mock_unlink(self, *args, **kwargs):
        if self == temp_file:
            raise PermissionError("Permission denied")
        return original_unlink(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", mock_unlink)

    # Should not raise exception, just log warning
    safe_delete_file(temp_file)
