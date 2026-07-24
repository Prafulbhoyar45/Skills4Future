"""Enables ``python -m app.ingestion.cli <command>``."""

from app.ingestion.cli.main import main

if __name__ == "__main__":
    raise SystemExit(main())
