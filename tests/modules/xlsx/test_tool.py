"""Tests for tool.py: XlsxResult model and xlsx_enhancer input validation."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from modules.xlsx.tool import XlsxResult, xlsx_enhancer

# The @tool decorator wraps the function; access the raw function via _tool_func
_xlsx_enhancer = xlsx_enhancer._tool_func


# ---------------------------------------------------------------------------
# XlsxResult
# ---------------------------------------------------------------------------


class TestXlsxResult:
    def test_success(self):
        r = XlsxResult(success=True, output_path="/tmp/out.xlsx")
        assert r.success is True
        assert r.output_path == "/tmp/out.xlsx"
        assert r.error is None

    def test_error(self):
        r = XlsxResult(success=False, error="something broke")
        assert r.success is False
        assert r.output_path is None
        assert r.error == "something broke"

    def test_model_dump_keys(self):
        r = XlsxResult(success=True, output_path="/tmp/out.xlsx")
        d = r.model_dump()
        assert set(d.keys()) == {"success", "output_path", "error"}


# ---------------------------------------------------------------------------
# xlsx_enhancer — input validation (runs before any AWS call)
# ---------------------------------------------------------------------------


class TestXlsxEnhancerValidation:
    def test_file_not_found(self, tmp_path):
        result = _xlsx_enhancer(
            input_file=str(tmp_path / "missing.xlsx"),
            output_file=str(tmp_path / "out.xlsx"),
        )
        assert result["success"] is False
        assert "not found" in result["error"]

    def test_wrong_extension(self, tmp_path):
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("a,b,c")
        result = _xlsx_enhancer(
            input_file=str(csv_file),
            output_file=str(tmp_path / "out.xlsx"),
        )
        assert result["success"] is False
        assert ".csv" in result["error"]

    @patch("modules.xlsx.tool.AgentCoreCodeInterpreter")
    @patch("modules.xlsx.tool.SandboxIO")
    @patch("modules.xlsx.tool.create_agent")
    def test_instructions_appended(self, mock_agent_factory, mock_sandbox_cls, mock_ci, tmp_xlsx):
        mock_sandbox = MagicMock()
        mock_sandbox_cls.return_value = mock_sandbox
        mock_sandbox.verify_exists.return_value = True

        mock_agent = MagicMock()
        mock_agent_factory.return_value = mock_agent

        result = _xlsx_enhancer(
            input_file=str(tmp_xlsx),
            output_file=str(tmp_xlsx.parent / "out.xlsx"),
            instructions="Add a pivot table",
        )

        # The agent should have been called with a prompt containing the instructions
        call_args = mock_agent.call_args[0][0]
        assert "Add a pivot table" in call_args
