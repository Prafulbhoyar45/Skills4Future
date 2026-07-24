"""Windows-safe wrapper for the ingestion CLI (sets SelectorEventLoop for psycopg async).
Usage: python scripts/run_cli.py <subcommand> [args...]"""

import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
from app.ingestion.cli.main import main

raise SystemExit(main(sys.argv[1:]))
