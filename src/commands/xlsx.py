import click

from pathlib import Path

from modules.ai.agent_factory import create_agent
from modules.ai.hooks import ToolProgressHook
from modules.xlsx.tool import xlsx_enhancer

ORCHESTRATOR_PROMPT = """You are an assistant that processes Excel files.
When asked to process an xlsx file, use the xlsx_enhancer tool with the provided input and output paths.
"""


@click.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.argument("output_file", type=click.Path(), required=False)
def run(input_file: str, output_file: str | None):
    if not output_file:
        p = Path(input_file)
        output_file = str(p.parent / f"enhanced_{p.name}")
    agent = create_agent(
        system_prompt=ORCHESTRATOR_PROMPT,
        tools=[xlsx_enhancer],
        hooks=[ToolProgressHook()],
    )

    response = agent(
        f"Process the Excel file at {input_file} and save the enhanced version to {output_file}"
    )
    click.echo(f"Done: {str(response)}")
