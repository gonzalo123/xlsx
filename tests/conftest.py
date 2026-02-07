import base64
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# Minimal valid xlsx (ZIP with PK header) — just the magic bytes + enough to pass validation
XLSX_MAGIC = b"PK\x03\x04"


@pytest.fixture
def tmp_xlsx(tmp_path: Path) -> Path:
    """Create a minimal .xlsx file with valid PK magic bytes."""
    p = tmp_path / "sample.xlsx"
    p.write_bytes(XLSX_MAGIC + b"\x00" * 100)
    return p


@pytest.fixture
def tmp_xlsx_b64() -> str:
    """Base64-encoded bytes that start with PK magic."""
    raw = XLSX_MAGIC + b"\x00" * 100
    return base64.b64encode(raw).decode()


@pytest.fixture
def mock_client():
    """A MagicMock standing in for BedrockAgentCoreCodeInterpreterClient."""
    return MagicMock()


def make_stream_result(text: str) -> dict:
    """Build a bedrock stream response dict containing the given text."""
    return {
        "stream": [
            {
                "result": {
                    "content": [
                        {"type": "text", "text": text},
                    ]
                }
            }
        ]
    }
