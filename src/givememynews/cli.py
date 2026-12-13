## this is a tempory setup to test the project is working in phase 1

import typer
from pathlib import Path

app = typer.Typer(help="givememynews: your personalized news digest.")


@app.callback()
def main() -> None:
    """givememynews: your personalized news digest."""


@app.command()
def run(
    config: Path = typer.Option("config/config.yaml", help="Path to config file"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Write HTML locally instead of sending"),
) -> None:
    """Run the pipeline."""
    typer.echo(f"Running with config={config}, dry_run={dry_run}")


if __name__ == "__main__":
    app()