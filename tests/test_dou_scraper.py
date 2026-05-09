from bs4 import BeautifulSoup

from src.scrapers.dou_scraper import DouScraper


LISTING_HTML = """
<ul class="lt">
  <li class="l-vacancy">
    <div class="date">8 травня</div>
    <div class="title">
      <a class="vt" href="/companies/acme/vacancies/123/">Junior Data Analyst</a>
      <span>&nbsp;в&nbsp;</span>
      <a class="company" href="/companies/acme/">ACME</a>
      <span> Київ, віддалено</span>
    </div>
    <div class="sh-info">Потрібні SQL та Excel.</div>
  </li>
</ul>
"""

DETAIL_HTML = """
<html>
  <body>
    <h1 class="g-h2">Junior Data Analyst</h1>
    <div class="company-info"><a class="company" href="/companies/acme/">ACME</a></div>
    <div class="date">8 травня</div>
    <div class="place">Київ, віддалено</div>
    <div class="b-typo vacancy-section">Опис: SQL, Python, Excel. Є бронювання.</div>
    <a class="btn-apply" href="mailto:jobs@example.com">Відгукнутись</a>
  </body>
</html>
"""


def test_parse_preview():
    scraper = DouScraper("https://jobs.dou.ua/vacancies/?category=Analyst")
    soup = BeautifulSoup(LISTING_HTML, "lxml")
    preview = scraper._parse_preview(soup.select_one("li.l-vacancy"))

    assert preview.url == "https://jobs.dou.ua/companies/acme/vacancies/123/"
    assert preview.name == "Junior Data Analyst"
    assert preview.company_name == "ACME"
    assert "Київ" in preview.city
    assert preview.short_description == "Потрібні SQL та Excel."


def test_parse_detail_from_preview(monkeypatch):
    scraper = DouScraper("https://jobs.dou.ua/vacancies/?category=Analyst")
    soup = BeautifulSoup(LISTING_HTML, "lxml")
    preview = scraper._parse_preview(soup.select_one("li.l-vacancy"))

    class Response:
        text = DETAIL_HTML

        @staticmethod
        def raise_for_status():
            return None

    monkeypatch.setattr(scraper.session, "get", lambda *args, **kwargs: Response())
    vacancy = scraper.fetch_vacancy_details(preview)

    assert vacancy["name_vacancies"] == "Junior Data Analyst"
    assert vacancy["name_company"] == "ACME"
    assert vacancy["city"] == "Київ, віддалено"
    assert vacancy["booking"] == "бронювання"
    assert vacancy["language"] == "ukrainian"
    assert vacancy["tools"] == "SQL, Python, Excel"
    assert vacancy["url_job_application"] == "mailto:jobs@example.com"
