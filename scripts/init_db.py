"""Create data/tenders.db and apply all migrations."""

from alembic import command
from alembic.config import Config

from tender_watch.storage.database import DB_PATH, PROJECT_ROOT


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    alembic_ini = PROJECT_ROOT / "alembic.ini"

    if not alembic_ini.exists():
        raise FileNotFoundError(f"Alembic configuration not found: {alembic_ini}")

    cfg = Config(str(alembic_ini))

    cfg.set_main_option(
        "script_location",
        str(PROJECT_ROOT / "src" / "tender_watch" / "storage" / "migrations"),
    )

    command.upgrade(cfg, "head")

    print(f"Database ready at {DB_PATH}")


if __name__ == "__main__":
    main()
