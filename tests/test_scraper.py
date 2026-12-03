import unittest
from datetime import date, timedelta
from unittest import mock

from scraper import api, index, job_validator, workday
from scraper.config import company_config, scraper_config


class TestConfig(unittest.TestCase):
    def test_company_identity(self):
        self.assertEqual(company_config["id"], "17043227")
        self.assertEqual(company_config["company"], "ALD AUTOMOTIVE SRL")
        self.assertEqual(company_config["brand"], "Ayvens")
        self.assertEqual(scraper_config["source"], "workday")

    def test_prefix_is_workday_job_url(self):
        self.assertTrue(scraper_config["jobDetailsPrefix"].startswith(
            "https://ayvens.wd3.myworkdayjobs.com/"))


class TestLocationFilter(unittest.TestCase):
    def test_accepts_romanian_locations(self):
        self.assertTrue(workday.in_romania({"locationsText": "Bucharest"}))
        self.assertTrue(workday.in_romania({"locationsText": "LPSC - Bucharest"}))
        self.assertTrue(workday.in_romania({"locationsText": "Romania"}))

    def test_rejects_other_locations(self):
        self.assertFalse(workday.in_romania({"locationsText": "Amsterdam"}))
        self.assertFalse(workday.in_romania({"locationsText": "2 Locations"}))


class TestRelativeDate(unittest.TestCase):
    def test_relative_text(self):
        self.assertEqual(workday.relative_date("Posted Today"), date.today())
        self.assertEqual(workday.relative_date("Posted Yesterday"),
                         date.today() - timedelta(days=1))
        self.assertEqual(workday.relative_date("Posted 6 Days Ago"),
                         date.today() - timedelta(days=6))
        self.assertEqual(workday.relative_date("Posted 30+ Days Ago"),
                         date.today() - timedelta(days=30))
        self.assertIsNone(workday.relative_date(""))

    def test_detail_failure_falls_back_to_relative(self):
        posting = {"title": "Test", "externalPath": "/job/Bucharest/Test_JR_1",
                   "postedOn": "Posted 6 Days Ago"}
        with mock.patch.object(workday, "DETAIL_DELAY", 0), \
                mock.patch.object(workday, "_request", side_effect=OSError("offline")):
            self.assertEqual(workday.posted_date(posting),
                             date.today() - timedelta(days=6))


def careers_html(location="LPSC - Bucharest, Romania", day=None):
    day = day or date.today()
    stamp = day.strftime("%d-%m-%Y")
    return (
        '<section id="Vacancy List"><ul>'
        '<a target="_blank" href="https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/Bucharest/Billing_JR_1">'
        '<div><span class="x khnPcz"><span class="y sc-mva0qe-0 e">Billing &amp; Accounts</span>'
        '<dl><dt><span class="z">Department</span></dt><dd><div class="d">Accounting</div></dd>'
        '<dt><span class="z">Location</span></dt><dd><div class="d">%s</div></dd>'
        '<dt><span class="z">Date posted</span></dt><dd><div class="d">%s</div></dd>'
        '</dl></span></div></a></ul></section>' % (location, stamp)
    )


class TestCareersPage(unittest.TestCase):
    def test_parse_careers_filters_romania(self):
        jobs = workday.parse_careers(careers_html())
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Billing & Accounts")
        self.assertEqual(jobs[0]["date"], date.today().isoformat())
        self.assertEqual(jobs[0]["url"],
                         "https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/Bucharest/Billing_JR_1")

    def test_parse_careers_skips_other_countries(self):
        self.assertEqual(workday.parse_careers(careers_html("Amsterdam, Netherlands")), [])

    def test_parse_careers_skips_expired(self):
        old = date.today() - timedelta(days=200)
        self.assertEqual(workday.parse_careers(careers_html(day=old)), [])

    def test_find_jobs_prefers_careers_page(self):
        with mock.patch.object(workday, "_get_html", return_value=careers_html()):
            jobs = workday.find_jobs()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Billing & Accounts")


class TestValidation(unittest.TestCase):
    def job(self, **overrides):
        job = {
            "title": "Credit Analyst",
            "url": "https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/Bucharest/Credit_JR_1",
            "date": date.today().isoformat(),
        }
        job.update(overrides)
        return job

    def test_accepts_valid_job(self):
        self.assertEqual(job_validator.validate_job(
            self.job(), scraper_config["jobDetailsPrefix"], 180), [])

    def test_rejects_foreign_url(self):
        errors = job_validator.validate_job(
            self.job(url="https://example.com/job/1"),
            scraper_config["jobDetailsPrefix"], 180)
        self.assertIn("URL in afara sursei", errors)

    def test_rejects_old_job(self):
        old = (date.today() - timedelta(days=200)).isoformat()
        errors = job_validator.validate_job(
            self.job(date=old), scraper_config["jobDetailsPrefix"], 180)
        self.assertIn("mai vechi de 180 zile", errors)

    def test_rejects_short_title(self):
        errors = job_validator.validate_job(
            self.job(title=" "), scraper_config["jobDetailsPrefix"], 180)
        self.assertIn("titlu lipsa sau prea scurt", errors)


class TestUnavailableSource(unittest.TestCase):
    def test_find_jobs_falls_back_to_workday_api(self):
        payload = {
            "jobPostings": [{
                "title": "Credit Analyst",
                "externalPath": "/job/Bucharest/Credit-Analyst_JR_1",
                "locationsText": "Bucharest",
                "postedOn": "Posted 1 Day Ago",
            }],
            "total": 1,
        }
        with mock.patch.object(workday, "_get_html", side_effect=OSError("offline")), \
                mock.patch.object(workday, "_request", return_value=payload):
            jobs = workday.find_jobs()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Credit Analyst")

    def test_find_jobs_none_when_source_unavailable(self):
        with mock.patch.object(workday, "_get_html", side_effect=OSError("offline")), \
                mock.patch.object(workday, "_request", side_effect=OSError("offline")):
            self.assertIsNone(workday.find_jobs())

    def test_find_jobs_none_on_bad_payload(self):
        with mock.patch.object(workday, "_get_html", side_effect=OSError("offline")), \
                mock.patch.object(workday, "_request", return_value={}):
            self.assertIsNone(workday.find_jobs())


class TestMapping(unittest.TestCase):
    def test_map_to_job(self):
        job = index.map_to_job(
            {"title": "Credit Analyst", "url": "https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/x",
              "date": "2026-11-30"},
            "2026-12-03T12:00:00Z",
        )
        self.assertEqual(job["cif"], "17043227")
        self.assertEqual(job["company"], "ALD AUTOMOTIVE SRL")
        self.assertEqual(job["location"], ["București"])
        self.assertEqual(job["status"], "scraped")


class TestCleanup(unittest.TestCase):
    def test_only_our_prefix(self):
        existing = [
            {"url": "https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/vechi"},
            {"url": "https://mediere.anofm.ro/app/module/mediere/job/1"},
        ]
        stale = api.stale_urls(existing, set(), scraper_config["jobDetailsPrefix"])
        self.assertEqual(stale, [existing[0]["url"]])


if __name__ == "__main__":
    unittest.main()
