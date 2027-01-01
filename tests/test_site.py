"""ALD Automotive (Ayvens) careers page: only Romanian vacancies that are not LPSC."""

import pytest

from scraper import site
from scraper.sources import SourceError

CAREERS = "https://www.ayvens.com/ro-ro/despre-noi/cariere/careers-overview"
JOB = "https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/Bucharest/"


def card(slug, title, location, day="29-12-2026"):
    return (
        f'<a target="_blank" href="{JOB}{slug}">'
        f'<div><span class="x"><span class="y">{title}</span>'
        '<dl><dt><span class="z">Department</span></dt><dd><div class="d">Accounting</div></dd>'
        f'<dt><span class="z">Location</span></dt><dd><div class="d">{location}</div></dd>'
        f'<dt><span class="z">Date posted</span></dt><dd><div class="d">{day}</div></dd>'
        '</dl></span></div></a>'
    )


PAGE = ('<section id="Vacancy List"><ul>'
        + card("Contract-Management-Analyst_JR_10041231-2", "Contract Management Analyst", "Bucharest, Romania", "07-09-2026")
        + card("Financial-Controller_JR_10043025", "Financial Controller", "LPSC - Bucharest, Romania")
        + card("Billing_JR_1", "Billing &amp; Accounts", "Madrid, Spain")
        + card("Contract-Management-Analyst_JR_10041231-2", "dup", "Bucharest, Romania")
        + '</ul></section>')


class Resp:
    def __init__(self, text="", status=200):
        self.text, self.status_code = text, status


def test_parses_every_vacancy_once_with_its_location():
    vacancies = site.parse_vacancies(PAGE)
    assert [v["title"] for v in vacancies] == ["Contract Management Analyst", "Financial Controller", "Billing & Accounts"]
    assert vacancies[1]["location"] == "LPSC - Bucharest, Romania"


@pytest.mark.parametrize("location, alds", [
    ("Bucharest, Romania", True),
    ("București, România", True),
    ("LPSC - Bucharest, Romania", False),   # LeasePlan Service Center: another company
    ("Madrid, Spain", False),
])
def test_which_vacancies_are_alds(location, alds):
    assert site.is_alds({"location": location}) is alds


def test_city_from_the_location():
    assert site.city("Bucharest, Romania") == "București"
    assert site.city("Cluj-Napoca, Romania") == "Cluj-Napoca"


def test_fetch_jobs_keeps_only_alds_and_old_jobs_stay(monkeypatch):
    monkeypatch.setattr(site.fetch, "get", lambda url, label="", headers=None: Resp(PAGE))
    assert site.fetch_jobs({"url": CAREERS}) == [{
        "url": JOB + "Contract-Management-Analyst_JR_10041231-2", "title": "Contract Management Analyst",
        "location": ["București"], "workmode": "on-site"}]  # posted 07-09-2026: no 180-day rule


def test_only_lpsc_vacancies_is_a_clear_zero(monkeypatch):
    page = card("Financial-Controller_JR_10043025", "Financial Controller", "LPSC - Bucharest, Romania")
    monkeypatch.setattr(site.fetch, "get", lambda url, label="", headers=None: Resp(page))
    assert site.fetch_jobs({"url": CAREERS}) == []


def test_page_without_job_links_is_an_error(monkeypatch):
    monkeypatch.setattr(site.fetch, "get", lambda url, label="", headers=None: Resp("<html>redesign</html>"))
    with pytest.raises(SourceError):
        site.fetch_jobs({"url": CAREERS})


def test_http_error_is_an_error_and_workday_is_never_called(monkeypatch):
    calls = []

    def get(url, label="", headers=None):
        calls.append(url)
        return Resp("", 429)

    monkeypatch.setattr(site.fetch, "get", get)
    with pytest.raises(SourceError):
        site.fetch_jobs({"url": CAREERS})
    assert calls == [CAREERS]
