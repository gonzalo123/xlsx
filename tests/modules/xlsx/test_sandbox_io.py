"""Tests for sandbox_io: _extract_stream_text and SandboxIO class."""

import base64
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from conftest import XLSX_MAGIC, make_stream_result
from modules.xlsx.sandbox_io import SandboxIO, SandboxIOError, _extract_stream_text


# ---------------------------------------------------------------------------
# _extract_stream_text
# ---------------------------------------------------------------------------


class TestExtractStreamText:
    def test_valid_text(self):
        result = make_stream_result("hello world")
        assert _extract_stream_text(result) == "hello world"

    def test_missing_stream_key(self):
        assert _extract_stream_text({}) is None

    def test_empty_stream(self):
        assert _extract_stream_text({"stream": []}) is None

    def test_event_without_result(self):
        assert _extract_stream_text({"stream": [{"other": 1}]}) is None

    def test_result_without_text_items(self):
        result = {"stream": [{"result": {"content": [{"type": "image", "data": "..."}]}}]}
        assert _extract_stream_text(result) is None

    def test_empty_content_list(self):
        result = {"stream": [{"result": {"content": []}}]}
        assert _extract_stream_text(result) is None

    def test_returns_first_text_item(self):
        result = {
            "stream": [
                {
                    "result": {
                        "content": [
                            {"type": "text", "text": "first"},
                            {"type": "text", "text": "second"},
                        ]
                    }
                }
            ]
        }
        assert _extract_stream_text(result) == "first"


# ---------------------------------------------------------------------------
# SandboxIO
# ---------------------------------------------------------------------------


@pytest.fixture
def sandbox(mock_client):
    """SandboxIO with _get_client patched to return our mock."""
    code_tool = MagicMock()
    sio = SandboxIO(code_tool)
    sio._get_client = MagicMock(return_value=mock_client)
    return sio


class TestUpload:
    def test_file_not_found(self, sandbox, tmp_path):
        with pytest.raises(SandboxIOError, match="not found"):
            sandbox.upload(tmp_path / "nope.xlsx")

    def test_empty_file(self, sandbox, tmp_path):
        empty = tmp_path / "empty.xlsx"
        empty.write_bytes(b"")
        with pytest.raises(SandboxIOError, match="empty"):
            sandbox.upload(empty)

    def test_success(self, sandbox, mock_client, tmp_xlsx):
        sandbox.upload(tmp_xlsx, "input.xlsx")
        mock_client.upload_file.assert_called_once()
        call_kwargs = mock_client.upload_file.call_args
        assert call_kwargs.kwargs["path"] == "input.xlsx"
        assert call_kwargs.kwargs["content"].startswith(XLSX_MAGIC)


class TestDownload:
    def test_valid_xlsx(self, sandbox, mock_client, tmp_path, tmp_xlsx_b64):
        mock_client.execute_code.return_value = make_stream_result(tmp_xlsx_b64)
        out = tmp_path / "out.xlsx"
        sandbox.download("enhanced.xlsx", out)
        assert out.exists()
        assert out.read_bytes().startswith(XLSX_MAGIC)

    def test_no_stream_output(self, sandbox, mock_client, tmp_path):
        mock_client.execute_code.return_value = {}
        with pytest.raises(SandboxIOError, match="No output"):
            sandbox.download("enhanced.xlsx", tmp_path / "out.xlsx")

    def test_invalid_base64(self, sandbox, mock_client, tmp_path):
        mock_client.execute_code.return_value = make_stream_result("!!!not-b64!!!")
        with pytest.raises(SandboxIOError, match="decode base64"):
            sandbox.download("enhanced.xlsx", tmp_path / "out.xlsx")

    def test_not_xlsx_magic(self, sandbox, mock_client, tmp_path):
        bad_bytes = b"NOT_PK\x00\x00" + b"\x00" * 100
        b64 = base64.b64encode(bad_bytes).decode()
        mock_client.execute_code.return_value = make_stream_result(b64)
        with pytest.raises(SandboxIOError, match="not a valid xlsx"):
            sandbox.download("enhanced.xlsx", tmp_path / "out.xlsx")


class TestVerifyExists:
    def test_file_exists(self, sandbox, mock_client):
        mock_client.execute_code.return_value = make_stream_result("True|4567")
        assert sandbox.verify_exists("enhanced.xlsx") is True

    def test_file_missing(self, sandbox, mock_client):
        mock_client.execute_code.return_value = make_stream_result("False|0")
        assert sandbox.verify_exists("enhanced.xlsx") is False

    def test_empty_file(self, sandbox, mock_client):
        mock_client.execute_code.return_value = make_stream_result("True|0")
        assert sandbox.verify_exists("enhanced.xlsx") is False

    def test_no_output(self, sandbox, mock_client):
        mock_client.execute_code.return_value = {}
        assert sandbox.verify_exists("enhanced.xlsx") is False
