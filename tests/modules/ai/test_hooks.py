"""Tests for ToolProgressHook."""

import time
from unittest.mock import MagicMock, patch

from modules.ai.hooks import ToolProgressHook


class TestToolProgressHook:
    def test_register_hooks(self):
        hook = ToolProgressHook()
        registry = MagicMock()
        hook.register_hooks(registry)
        assert registry.add_callback.call_count == 2

    def test_on_tool_start_records_time(self):
        hook = ToolProgressHook()
        event = MagicMock()
        event.tool_use = {"name": "code_interpreter"}
        with patch("modules.ai.hooks.time.time", return_value=1000.0):
            hook.on_tool_start(event)
        assert hook._start_time == 1000.0

    def test_on_tool_end_logs_elapsed(self):
        hook = ToolProgressHook()
        hook._start_time = 1000.0

        event = MagicMock()
        event.tool_use = {"name": "code_interpreter"}

        with patch("modules.ai.hooks.time.time", return_value=1003.5):
            with patch("modules.ai.hooks.logger") as mock_logger:
                hook.on_tool_end(event)
                mock_logger.info.assert_called_once()
                log_msg = mock_logger.info.call_args[0]
                assert "3.5" in log_msg[0] % log_msg[1:]

    def test_unknown_tool_name(self):
        hook = ToolProgressHook()
        event = MagicMock()
        event.tool_use = {}
        with patch("modules.ai.hooks.time.time", return_value=1000.0):
            hook.on_tool_start(event)
        # Should use "unknown" as fallback — no exception raised
