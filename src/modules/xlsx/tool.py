"""XLSX enhancement tool for the strands agent-as-tool pattern.

Usage from an orchestrator agent:

    from modules.xlsx.tool import xlsx_enhancer

    orchestrator = Agent(
        system_prompt="...",
        tools=[xlsx_enhancer],
    )
"""

import logging
from pathlib import Path

from pydantic import BaseModel
from strands import tool
from strands_tools.code_interpreter import AgentCoreCodeInterpreter

from modules.ai.agent_factory import create_agent
from modules.xlsx.prompts import SANDBOX_INPUT, SANDBOX_OUTPUT, SYSTEM_PROMPT, USER_PROMPT
from modules.xlsx.sandbox_io import SandboxIO, SandboxIOError
from settings import AWS_REGION, Models

logger = logging.getLogger(__name__)


class XlsxResult(BaseModel):
    success: bool
    output_path: str | None = None
    error: str | None = None


@tool
def xlsx_enhancer(input_file: str, output_file: str, instructions: str = "") -> dict:
    """Enhance an Excel file with professional formatting, dashboards, charts, and analysis sheets.

    Takes a raw .xlsx file and produces an enhanced version with a Dashboard,
    formatted Data sheet, executive summary, and analysis sheets with charts.
    All numeric values use Excel formulas (never hardcoded Python calculations).

    Args:
        input_file: Absolute path to the input .xlsx file to process.
        output_file: Absolute path where the enhanced .xlsx file should be saved.
        instructions: Optional extra instructions to customize the type of analysis or formatting.

    Returns:
        dict with keys: success (bool), output_path (str|None), error (str|None).
    """
    input_path = Path(input_file)
    output_path = Path(output_file)

    if not input_path.exists():
        logger.warning("Input file not found: %s", input_file)
        return XlsxResult(success=False, error=f"Input file not found: {input_file}").model_dump()

    if input_path.suffix.lower() != ".xlsx":
        logger.warning("Invalid file extension: %s", input_path.suffix)
        return XlsxResult(success=False, error=f"Input file must be .xlsx, got: {input_path.suffix}").model_dump()

    user_prompt = USER_PROMPT
    if instructions.strip():
        user_prompt = f"{USER_PROMPT}\n\n## Additional Instructions\n{instructions}"

    try:
        code_tool = AgentCoreCodeInterpreter(region=AWS_REGION)
        sandbox = SandboxIO(code_tool)

        # 1. Upload
        sandbox.upload(input_path, SANDBOX_INPUT)

        # 2. Run the inner XLSX agent
        agent = create_agent(
            system_prompt=SYSTEM_PROMPT,
            model=Models.CLAUDE_46_OPUS,
            tools=[code_tool.code_interpreter],
        )
        response = agent(user_prompt)
        logger.debug("XLSX agent response: %s", str(response)[:200])

        # 3. Download (raises SandboxIOError if file missing or invalid)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        sandbox.download(SANDBOX_OUTPUT, output_path)

        return XlsxResult(success=True, output_path=str(output_path)).model_dump()

    except SandboxIOError as e:
        logger.error("Sandbox I/O failed: %s", e)
        return XlsxResult(success=False, error=f"Sandbox I/O failed: {e}").model_dump()
    except Exception as e:
        logger.exception("Unexpected error in xlsx_enhancer")
        return XlsxResult(success=False, error=f"{type(e).__name__}: {e}").model_dump()
