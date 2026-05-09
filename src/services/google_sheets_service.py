from __future__ import annotations

import logging
from pathlib import Path


LOGGER = logging.getLogger(__name__)
LAST_COLUMN = "M"
LANGUAGE_COLUMN_INDEX = 8

HEADERS = [
    "URL",
    "Vacancy ID",
    "Vacancy Name",
    "Salary",
    "City",
    "Booking",
    "Published Date",
    "Language",
    "Tools",
    "Description",
    "Company Name",
    "Company URL",
    "Application URL",
]

LEGACY_HEADERS = [header for header in HEADERS if header != "Language"]

FIELD_TO_HEADER = {
    "url": "URL",
    "id_vacanci": "Vacancy ID",
    "name_vacancies": "Vacancy Name",
    "salary": "Salary",
    "city": "City",
    "booking": "Booking",
    "pablic_data": "Published Date",
    "language": "Language",
    "tools": "Tools",
    "desctibe": "Description",
    "name_company": "Company Name",
    "url_company": "Company URL",
    "url_job_application": "Application URL",
}


class GoogleSheetsService:
    def __init__(
        self,
        spreadsheet_id: str,
        service_account_file: str,
        worksheet_name: str = "vacancies",
    ) -> None:
        self.spreadsheet_id = spreadsheet_id
        self.service_account_file = service_account_file
        self.worksheet_name = worksheet_name

    def is_configured(self) -> bool:
        return bool(self.spreadsheet_id and Path(self.service_account_file).exists())

    def sync_vacancies(self, vacancies: list[dict]) -> int:
        if not self.is_configured():
            LOGGER.info("Google Sheets is not configured; skipping upload")
            return 0

        import gspread

        client = gspread.service_account(filename=self.service_account_file)
        spreadsheet = client.open_by_key(self.spreadsheet_id)
        worksheet = self._get_or_create_worksheet(spreadsheet)
        self._ensure_headers(worksheet)

        existing_rows = self._existing_rows_by_id(worksheet)
        changed_count = 0
        new_rows = []
        for vacancy in vacancies:
            vacancy_id = vacancy.get("id_vacanci")
            row_values = self._vacancy_to_row(vacancy)
            existing = existing_rows.get(vacancy_id)
            if not existing:
                new_rows.append(row_values)
                continue
            row_number, current_values = existing
            padded_current = current_values + [""] * (len(row_values) - len(current_values))
            if padded_current[: len(row_values)] != [str(value or "") for value in row_values]:
                worksheet.update(f"A{row_number}:{LAST_COLUMN}{row_number}", [row_values])
                changed_count += 1

        if not new_rows:
            LOGGER.info("No new vacancies to append to Google Sheets; updated %s rows", changed_count)
            self._sort_by_published_date(worksheet)
            return changed_count

        worksheet.append_rows(new_rows, value_input_option="USER_ENTERED")
        self._sort_by_published_date(worksheet)
        LOGGER.info(
            "Appended %s new vacancies and updated %s rows in Google Sheets",
            len(new_rows),
            changed_count,
        )
        return len(new_rows) + changed_count

    def _get_or_create_worksheet(self, spreadsheet):
        try:
            return spreadsheet.worksheet(self.worksheet_name)
        except Exception:
            return spreadsheet.add_worksheet(
                title=self.worksheet_name,
                rows=1000,
                cols=len(HEADERS),
            )

    @staticmethod
    def _ensure_headers(worksheet) -> None:
        first_row = worksheet.row_values(1)
        if first_row == LEGACY_HEADERS:
            worksheet.insert_cols([["Language"]], col=LANGUAGE_COLUMN_INDEX)
            first_row = worksheet.row_values(1)
        if first_row != HEADERS:
            worksheet.update(f"A1:{LAST_COLUMN}1", [HEADERS])

    @staticmethod
    def _existing_rows_by_id(worksheet) -> dict[str, tuple[int, list[str]]]:
        values = worksheet.get_all_values()
        if not values:
            return {}
        try:
            vacancy_id_index = values[0].index("Vacancy ID")
        except ValueError:
            return {}
        rows_by_id = {}
        for row_number, row_values in enumerate(values[1:], start=2):
            if len(row_values) <= vacancy_id_index:
                continue
            vacancy_id = str(row_values[vacancy_id_index]).strip()
            if vacancy_id:
                rows_by_id[vacancy_id] = (row_number, row_values)
        return rows_by_id

    @staticmethod
    def _vacancy_to_row(vacancy: dict) -> list:
        return [vacancy.get(field, "") for field in FIELD_TO_HEADER]

    @staticmethod
    def _sort_by_published_date(worksheet) -> None:
        values = worksheet.get_all_values()
        if len(values) <= 2:
            return
        header, rows = values[0], values[1:]
        try:
            date_index = header.index("Published Date")
        except ValueError:
            return
        rows.sort(key=lambda row: row[date_index] if len(row) > date_index else "", reverse=True)
        padded_rows = [row + [""] * (len(HEADERS) - len(row)) for row in rows]
        worksheet.update(f"A2:{LAST_COLUMN}{len(padded_rows) + 1}", padded_rows)
