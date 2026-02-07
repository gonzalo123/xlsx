"""Sandbox file I/O helper for AgentCoreCodeInterpreter.

Provides clean upload/download of binary files by accessing the underlying
bedrock_agentcore client, bypassing the strands FileContent model (text-only).
"""

import base64
import logging
import re
from pathlib import Path

from strands_tools.code_interpreter import AgentCoreCodeInterpreter

logger = logging.getLogger(__name__)


class SandboxIOError(Exception):
    """Raised when a sandbox file operation fails."""


class SandboxIO:
    """Wraps AgentCoreCodeInterpreter for clean binary file I/O.

    Upload:  client.upload_file(path, bytes) - native blob support, 1 call
    Download: client.invoke("readFiles") + parse stream blob - 1 call, no ast.literal_eval
    """

    def __init__(self, code_tool: AgentCoreCodeInterpreter):
        self._code_tool = code_tool

    def _get_client(self):
        """Get the underlying bedrock client from the active session."""
        session_name, error = self._code_tool._ensure_session(None)
        if error:
            raise SandboxIOError(f"Failed to ensure session: {error}")

        session_info = self._code_tool._sessions.get(session_name)
        if not session_info:
            raise SandboxIOError(f"Session '{session_name}' not found after ensure")

        return session_info.client

    def upload(self, local_path: Path, sandbox_name: str = "input.xlsx") -> None:
        """Upload a binary file to the sandbox in a single call."""
        if not local_path.exists():
            raise SandboxIOError(f"Input file not found: {local_path}")

        file_bytes = local_path.read_bytes()
        if not file_bytes:
            raise SandboxIOError(f"Input file is empty: {local_path}")

        client = self._get_client()
        client.upload_file(path=sandbox_name, content=file_bytes)
        logger.info("Uploaded %s (%d bytes) as %s", local_path.name, len(file_bytes), sandbox_name)

    def download(self, sandbox_name: str, local_path: Path) -> None:
        """Download a binary file from the sandbox.

        Encodes the file to base64 inside the sandbox via execute_code,
        then reads the b64 text from the stream output. This is reliable
        for binary files because we control the encoding.
        """
        client = self._get_client()

        # Encode to b64 in sandbox and print it
        result = client.execute_code(
            "import base64, os\n"
            f"p = '{sandbox_name}'\n"
            "if not os.path.exists(p):\n"
            f"    raise FileNotFoundError('{sandbox_name} not found')\n"
            "data = open(p, 'rb').read()\n"
            "if len(data) == 0:\n"
            f"    raise ValueError('{sandbox_name} is empty')\n"
            "print(base64.b64encode(data).decode())\n"
        )

        b64_text = _extract_stream_text(result)
        if not b64_text:
            raise SandboxIOError(f"No output when reading {sandbox_name}")

        b64_text = b64_text.strip()
        try:
            file_bytes = base64.b64decode(b64_text)
        except Exception as e:
            raise SandboxIOError(f"Failed to decode base64: {e}")

        if not file_bytes.startswith(b"PK\x03\x04"):
            raise SandboxIOError(
                f"Downloaded file is not a valid xlsx ({len(file_bytes)} bytes, "
                f"header: {file_bytes[:4]!r})"
            )

        local_path.write_bytes(file_bytes)
        logger.info("Downloaded %s (%d bytes) to %s", sandbox_name, len(file_bytes), local_path)

    def verify_exists(self, sandbox_name: str) -> bool:
        """Check if a file exists and has content in the sandbox."""
        client = self._get_client()
        code = (
            "import os\n"
            f"p = '{sandbox_name}'\n"
            "exists = os.path.exists(p)\n"
            "size = os.path.getsize(p) if exists else 0\n"
            "print(str(exists) + '|' + str(size))\n"
        )
        result = client.execute_code(code)
        text = _extract_stream_text(result)
        if text:
            match = re.search(r"True\|(\d+)", text)
            if match:
                size = int(match.group(1))
                logger.debug("File %s exists (%d bytes)", sandbox_name, size)
                return size > 0
        logger.warning("File %s not found in sandbox", sandbox_name)
        return False


def _extract_stream_text(result: dict) -> str | None:
    """Extract text content from a raw bedrock client stream response."""
    if "stream" not in result:
        return None
    for event in result["stream"]:
        if "result" in event:
            for item in event["result"].get("content", []):
                if item.get("type") == "text":
                    return item.get("text", "")
    return None
