"""Command-line interface package for InnoResearcher."""

from __future__ import annotations

import typer
from rich.console import Console

from innoresearcher import __version__
from innoresearcher.cli.doctor import doctor
from innoresearcher.cli.run import run_command
from innoresearcher.core.logging import silence_default_stderr

silence_default_stderr()

app = typer.Typer(
    name="innoresearcher",
    help="InnoResearcher — Evidence-grounded Deep Research Engine.",
    no_args_is_help=True,
)
console = Console()

app.command("doctor")(doctor)
app.command("run")(run_command)


@app.command("version")
def version() -> None:
    """Print InnoResearcher version."""
    console.print(f"innoresearcher {__version__}")


__all__ = ["app", "version"]
