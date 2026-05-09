from src.services.id_generator import generate_vacancy_id
from src.services.vacancy_filter import (
    city_matches,
    contains_target_title,
    detect_booking,
    detect_language,
    detect_tools,
    is_relevant_vacancy,
)


def test_generate_vacancy_id_is_stable():
    url = "https://jobs.dou.ua/companies/example/vacancies/1/"
    assert generate_vacancy_id(url) == generate_vacancy_id(url)
    assert len(generate_vacancy_id(url)) == 32


def test_detect_tools_and_booking():
    text = "Потрібні SQL, Python, Power BI та досвід з бронюванням."
    assert detect_tools(text) == ["SQL", "Python", "Power BI"]
    assert detect_booking(text) == "бронювання"


def test_city_and_title_filters():
    assert contains_target_title("Junior Data Analyst")
    assert contains_target_title("Product Data Analyst")
    assert contains_target_title("Фінансовий аналітик")
    assert not contains_target_title("Financial Manager (Planning, Analytics)")
    assert not contains_target_title("Database Administrator")
    assert not contains_target_title("Senior Product Analyst")
    assert not contains_target_title("Strong Middle Business Analyst")
    assert city_matches("Київ, віддалено", "Kiev")
    assert city_matches("Kyiv, remote", "Kiev")
    assert city_matches("віддалено", "Kiev,віддалено")
    assert city_matches("Remote", ["Kiev", "віддалено"])
    assert not city_matches("Львів", "Kiev,віддалено")


def test_is_relevant_vacancy():
    vacancy = {
        "url": "https://jobs.dou.ua/test",
        "name_vacancies": "Data Analyst",
        "city": "Київ",
        "desctibe": "Опис вакансії без конкретного списку інструментів.",
    }
    assert is_relevant_vacancy(vacancy, "Kiev")


def test_detect_language():
    assert detect_language("We are looking for an analyst with SQL and Python.") == "english"
    assert detect_language("Шукаємо аналітика з досвідом роботи з даними.") == "ukrainian"
    assert detect_language("") == "unknown"
