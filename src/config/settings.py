from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


def normalize_google_sheet_id(value: str) -> str:
    value = value.strip()
    match = re.search(r"/spreadsheets/d/([^/]+)", value)
    return match.group(1) if match else value


@dataclass(frozen=True)
class Settings:
    dou_analyst_url: str = os.getenv(
        "DOU_ANALYST_URL", "https://jobs.dou.ua/vacancies/?category=Analyst"
    )
    city_filter: str = os.getenv("CITY_FILTER", "Kiev")
    google_sheet_id: str = normalize_google_sheet_id(os.getenv("GOOGLE_SHEET_ID", ""))
    worksheet_name: str = os.getenv("GOOGLE_WORKSHEET_NAME", "vacancies")
    google_service_account_file: str = os.getenv(
        "GOOGLE_SERVICE_ACCOUNT_FILE",
        str(ROOT_DIR / "credentials" / "google_service_account.json"),
    )
    raw_data_path: Path = Path(os.getenv("RAW_DATA_PATH", ROOT_DIR / "data" / "vacancies_raw.json"))
    request_timeout: int = int(os.getenv("REQUEST_TIMEOUT", "20"))
    request_delay_seconds: float = float(os.getenv("REQUEST_DELAY_SECONDS", "1.0"))
    max_vacancies: int = int(os.getenv("MAX_VACANCIES", "80"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
