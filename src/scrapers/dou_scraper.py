from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass
from datetime import date
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from src.services.id_generator import generate_vacancy_id
from src.services.vacancy_filter import detect_booking, detect_language, detect_tools, normalize_text


LOGGER = logging.getLogger(__name__)

MONTHS_UA = {
    "січня": 1,
    "лютого": 2,
    "березня": 3,
    "квітня": 4,
    "травня": 5,
    "червня": 6,
    "липня": 7,
    "серпня": 8,
    "вересня": 9,
    "жовтня": 10,
    "листопада": 11,
    "грудня": 12,
}


@dataclass(frozen=True)
class VacancyPreview:
    url: str
    name: str
    company_name: str
    company_url: str
    city: str
    published_date: str
    short_description: str


class DouScraper:
    def __init__(
        self,
        source_url: str,
        timeout: int = 20,
        request_delay_seconds: float = 1.0,
        session: requests.Session | None = None,
    ) -> None:
        self.source_url = source_url
        self.timeout = timeout
        self.request_delay_seconds = request_delay_seconds
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
                )
            }
        )

    def scrape(self, max_vacancies: int = 80) -> list[dict]:
        previews = self.fetch_vacancy_previews()[:max_vacancies]
        LOGGER.info("Found %s DOU vacancy previews", len(previews))

        vacancies: list[dict] = []
        for index, preview in enumerate(previews, start=1):
            LOGGER.info("Parsing vacancy %s/%s: %s", index, len(previews), preview.name)
            try:
                vacancy = self.fetch_vacancy_details(preview)
                vacancies.append(vacancy)
            except requests.RequestException as exc:
                LOGGER.warning("Failed to fetch %s: %s", preview.url, exc)
            if self.request_delay_seconds:
                time.sleep(self.request_delay_seconds)
        return vacancies

    def fetch_vacancy_previews(self) -> list[VacancyPreview]:
        response = self.session.get(self.source_url, timeout=self.timeout)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "lxml")
        previews = [self._parse_preview(card) for card in soup.select("li.l-vacancy")]
        return [preview for preview in previews if preview is not None]

    def fetch_vacancy_details(self, preview: VacancyPreview) -> dict:
        response = self.session.get(preview.url, timeout=self.timeout)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "lxml")

        title = self._first_text(soup, "h1.g-h2, h1")
        name_vacancies = title or preview.name
        description = self._extract_description(soup) or preview.short_description
        full_text = f"{name_vacancies} {description}"
        salary = self._extract_salary(soup.get_text(" ", strip=True))
        city = preview.city
        company_name, company_url = preview.company_name, preview.company_url
        application_url = self._extract_application_url(soup, preview.url)
        published_date = self._extract_published_date(soup) or preview.published_date
        tools = detect_tools(full_text)

        return {
            "url": preview.url,
            "id_vacanci": generate_vacancy_id(preview.url),
            "name_vacancies": name_vacancies,
            "salary": salary,
            "city": city,
            "booking": detect_booking(full_text),
            "pablic_data": published_date,
            "language": detect_language(full_text),
            "tools": ", ".join(tools),
            "desctibe": description,
            "name_company": company_name,
            "url_company": company_url,
            "url_job_application": application_url,
        }

    def _parse_preview(self, card) -> VacancyPreview | None:
        title_link = card.select_one("a.vt")
        company_link = card.select_one("a.company")
        if not title_link or not title_link.get("href"):
            return None

        title_container = card.select_one(".title")
        title_text = normalize_text(title_container.get_text(" ", strip=True) if title_container else "")
        company_name = normalize_text(company_link.get_text(" ", strip=True) if company_link else "")
        city = self._city_from_title_line(title_text, title_link.get_text(" ", strip=True), company_name)
        published = self._parse_dou_date(self._first_card_text(card, ".date"))
        short_description = self._first_card_text(card, ".sh-info")

        return VacancyPreview(
            url=urljoin(self.source_url, title_link["href"]),
            name=normalize_text(title_link.get_text(" ", strip=True)),
            company_name=company_name,
            company_url=urljoin(self.source_url, company_link["href"]) if company_link and company_link.get("href") else "",
            city=city,
            published_date=published,
            short_description=short_description,
        )

    @staticmethod
    def _city_from_title_line(title_line: str, vacancy_name: str, company_name: str) -> str:
        line = title_line
        if vacancy_name:
            line = line.replace(vacancy_name, "", 1)
        if company_name:
            line = line.replace(company_name, "", 1)
        line = re.sub(r"\s+в\s+", " ", line)
        line = line.replace("\xa0", " ")
        return normalize_text(line.strip(" ,"))

    @staticmethod
    def _extract_description(soup: BeautifulSoup) -> str:
        container = soup.select_one(".b-typo.vacancy-section, div.b-typo")
        return normalize_text(container.get_text(" ", strip=True) if container else "")

    def _extract_application_url(self, soup: BeautifulSoup, vacancy_url: str) -> str:
        selectors = [
            "a.btn-apply",
            "a[href*='apply']",
            "a[href^='mailto:']",
            "a[href*='forms.gle']",
            "a[href*='docs.google.com/forms']",
        ]
        for selector in selectors:
            link = soup.select_one(selector)
            if link and link.get("href"):
                return urljoin(vacancy_url, link["href"])
        return vacancy_url

    @staticmethod
    def _extract_salary(text: str) -> int | None:
        match = re.search(r"\$?\s*(\d[\d\s]{2,})(?:\s*[-–]\s*\$?\s*(\d[\d\s]{2,}))?", text)
        if not match:
            return None
        values = [int(value.replace(" ", "")) for value in match.groups() if value]
        return max(values) if values else None

    def _extract_published_date(self, soup: BeautifulSoup) -> str:
        text = self._first_text(soup, ".date, .vacancy-date")
        return self._parse_dou_date(text)

    @staticmethod
    def _parse_dou_date(value: str) -> str:
        value = normalize_text(value).lower()
        match = re.search(r"(\d{1,2})\s+([а-яіїєґ]+)", value)
        if not match:
            return ""
        day = int(match.group(1))
        month = MONTHS_UA.get(match.group(2))
        if not month:
            return ""
        today = date.today()
        parsed = date(today.year, month, day)
        if parsed > today:
            parsed = date(today.year - 1, month, day)
        return parsed.isoformat()

    @staticmethod
    def _first_text(soup: BeautifulSoup, selector: str) -> str:
        element = soup.select_one(selector)
        return normalize_text(element.get_text(" ", strip=True) if element else "")

    @staticmethod
    def _first_card_text(card, selector: str) -> str:
        element = card.select_one(selector)
        return normalize_text(element.get_text(" ", strip=True) if element else "")
