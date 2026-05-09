from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.config.settings import settings
from src.scrapers.dou_scraper import DouScraper
from src.services.google_sheets_service import GoogleSheetsService
from src.services.vacancy_filter import is_relevant_vacancy


def setup_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def save_raw_vacancies(vacancies: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(vacancies, file, ensure_ascii=False, indent=2)


def run(dry_run: bool = False) -> list[dict]:
    scraper = DouScraper(
        source_url=settings.dou_analyst_url,
        timeout=settings.request_timeout,
        request_delay_seconds=settings.request_delay_seconds,
    )
    vacancies = scraper.scrape(max_vacancies=settings.max_vacancies)
    relevant_vacancies = [
        vacancy for vacancy in vacancies if is_relevant_vacancy(vacancy, settings.city_filter)
    ]
    relevant_vacancies.sort(key=lambda vacancy: vacancy.get("pablic_data", ""), reverse=True)
    save_raw_vacancies(relevant_vacancies, settings.raw_data_path)

    logging.info(
        "Collected %s vacancies, %s passed filters",
        len(vacancies),
        len(relevant_vacancies),
    )
    if dry_run:
        return relevant_vacancies

    sheets = GoogleSheetsService(
        spreadsheet_id=settings.google_sheet_id,
        service_account_file=settings.google_service_account_file,
        worksheet_name=settings.worksheet_name,
    )
    sheets.sync_vacancies(relevant_vacancies)
    return relevant_vacancies


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scrape relevant DOU Analyst vacancies.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Save JSON locally but skip Google Sheets upload.",
    )
    return parser.parse_args()


def main() -> None:
    setup_logging()
    args = parse_args()
    run(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
