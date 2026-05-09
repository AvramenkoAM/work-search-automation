# Work Search Automation

Python pet project for automated job-market monitoring in Ukrainian Data, BI, and Business Analyst roles.

The project collects vacancies from job platforms, filters relevant analyst positions, normalizes the vacancy data, stores the results locally, and can sync the final dataset to Google Sheets. It is built as a portfolio project to demonstrate practical automation, scraping, data cleaning, API integration, and Docker-based deployment.

## What It Does

- Scrapes analyst vacancies from DOU Jobs.
- Extracts core vacancy fields: title, company, city, salary, publication date, description, tools, and application links.
- Filters vacancies by target analyst roles and preferred cities or remote format.
- Generates stable vacancy IDs from source URLs.
- Saves filtered vacancies to JSON.
- Syncs structured results to Google Sheets.
- Supports scheduled runs for regular vacancy monitoring.
- Includes unit tests for filtering and scraper behavior.

## Tech Stack

- Python 3
- Requests
- BeautifulSoup
- lxml
- gspread
- Google Service Account API
- python-dotenv
- schedule
- pytest
- Docker

## Project Structure

```text
work_search/
├── src/
│   ├── config/
│   │   ├── settings.py
│   │   └── tools.py
│   ├── scrapers/
│   │   ├── dou_scraper.py
│   │   ├── djinni_scraper.py
│   │   ├── robotaua_scraper.py
│   │   └── workua_scraper.py
│   ├── services/
│   │   ├── google_sheets_service.py
│   │   ├── id_generator.py
│   │   └── vacancy_filter.py
│   ├── main.py
│   └── scheduler.py
├── tests/
│   ├── test_dou_scraper.py
│   └── test_vacancy_filter.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
├── .env.example
└── README.md
```

## Vacancy Schema

Each vacancy is stored as a dictionary with the following fields:

```python
{
    "url": "string",
    "id_vacanci": "string",
    "name_vacancies": "string",
    "salary": "integer | None",
    "city": "string",
    "booking": "string",
    "pablic_data": "datetime string",
    "tools": "string",
    "desctibe": "string",
    "name_company": "string",
    "url_company": "string",
    "url_job_application": "string"
}
```

## Configuration

Create `.env` from `.env.example`:

```bash
cp .env.example .env
```

Main environment variables:

```env
DOU_ANALYST_URL=https://jobs.dou.ua/vacancies/?category=Analyst
CITY_FILTER=Kiev,Remote
GOOGLE_SHEET_ID=
GOOGLE_WORKSHEET_NAME=vacancies
GOOGLE_SERVICE_ACCOUNT_FILE=credentials/google_service_account.json
RAW_DATA_PATH=data/vacancies_raw.json
REQUEST_TIMEOUT=20
REQUEST_DELAY_SECONDS=1.0
MAX_VACANCIES=80
LOG_LEVEL=INFO
```

Google Sheets sync requires a Google service account JSON file. Keep credentials outside git.

## Run Locally

Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run scraper and save JSON without Google Sheets sync:

```bash
python src/main.py --dry-run
```

Run scraper with Google Sheets sync:

```bash
python src/main.py
```

## Run With Docker

```bash
docker compose up --build
```

The compose setup mounts the local `credentials/` directory into the container, so private service account files remain outside the image.

## Tests

Install dev dependencies:

```bash
pip install -r requirements-dev.txt
```

Run tests:

```bash
pytest
```

## Roadmap

- Add production-ready scrapers for Djinni, Work.ua, and Robota.ua.
- Add vacancy scoring by title, tools, city, and experience level.
- Add deduplication across multiple job sources.
- Add Telegram notifications for newly discovered relevant vacancies.
- Build a dashboard for market analytics: vacancy volume, top tools, active companies, remote share, and daily trends.

## Portfolio Focus

This project demonstrates:

- end-to-end Python automation;
- web scraping and HTML parsing;
- data normalization and filtering logic;
- API integration with Google Sheets;
- environment-based configuration;
- Dockerized execution;
- testable service-level code.
