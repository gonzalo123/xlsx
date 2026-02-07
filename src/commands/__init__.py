from .xlsx import run as xlsx


def setup_commands(cli):
    cli.add_command(cmd=xlsx, name="xlsx")
