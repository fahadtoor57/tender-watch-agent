"""Command-line entry point."""

import logging

import typer
from pydantic import ValidationError

from tender_watch import __version__
from tender_watch.config import ConfigError, get_secrets, get_settings
from tender_watch.logging_setup import setup_logging

app = typer.Typer(help="Tender Watch Agent", no_args_is_help=True)
logger = logging.getLogger("tender_watch.cli")


@app.command()
def version() -> None:
    """Show the version."""
    typer.echo(__version__)


@app.command()
def check() -> None:
    """Validate configuration and logging."""
    try:
        settings = get_settings()
        secrets = get_secrets()
    except (ConfigError, ValidationError) as exc:
        typer.echo(f"Configuration error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    log_file = setup_logging(settings.logging)
    logger.info("Configuration loaded for %s", settings.app.name)
    for name in ("datalab_api_key", "llm_api_key", "telegram_bot_token"):
        state = "set" if getattr(secrets, name).get_secret_value() else "not set"
        typer.echo(f"{name.upper()}: {state}")
    typer.echo(f"Log file: {log_file}")
    typer.echo("Foundation OK")


if __name__ == "__main__":
    app()
