"""Command-line entry point."""

import logging
import os
from datetime import UTC, datetime

import typer
from pydantic import HttpUrl, ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from tender_watch import __version__
from tender_watch.collectors import registry
from tender_watch.config import ConfigError, get_secrets, get_settings
from tender_watch.logging_setup import setup_logging
from tender_watch.models.schemas import TenderCreate
from tender_watch.storage.models import PipelineRunORM
from tender_watch.storage.repository import TenderRepository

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


def _to_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    # A date without a time stays open until the end of that day
    if len(value) == 10:
        value += "T23:59:00"
    return datetime.fromisoformat(value)


@app.command()
def collect() -> None:
    """Collect tender listings, save them and record the run."""
    setup_logging(get_settings().logging)
    engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///data/tenders.db"))
    started = datetime.now(UTC)
    found = created = updated = skipped = 0
    error: str | None = None

    try:
        items = registry.run(doc_limit=0)  # listings only, no PDF downloads
        found = len(items)
        with Session(engine) as session:
            repo = TenderRepository(session)
            for item in items:
                try:
                    data = TenderCreate(
                        source=item.source,
                        external_id=item.tender_number,
                        title=item.title[:500],
                        organization=item.department,
                        published_at=_to_datetime(item.published_at),
                        deadline=_to_datetime(item.closing_at),
                        url=HttpUrl(item.detail_url) if item.detail_url else None,
                    )
                except ValueError as exc:
                    logger.warning("Skipped %s: %s", item.tender_number, exc)
                    skipped += 1
                    continue
                _, is_new = repo.upsert(data)
                created += is_new
                updated += not is_new
            session.commit()
        if not found:
            error = "No tenders found. Check the log for source errors."
    except Exception as exc:
        logger.exception("Collection failed")
        error = str(exc)

    with Session(engine) as session:
        session.add(
            PipelineRunORM(
                started_at=started,
                stage="collect",
                status="failed" if error else "success",
                error=error,
            )
        )
        session.commit()

    typer.echo(f"Found {found}: {created} new, {updated} updated, {skipped} skipped")
    if error:
        typer.echo(error, err=True)
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
