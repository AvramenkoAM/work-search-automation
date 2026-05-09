from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

import schedule

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.main import run, setup_logging


def main() -> None:
    setup_logging()
    schedule.every().day.at("09:00").do(run)
    logging.info("Scheduler started. Job will run every day at 09:00 local time.")
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
