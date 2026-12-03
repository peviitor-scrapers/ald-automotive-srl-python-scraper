import unittest
from datetime import date, timedelta
from unittest import mock

from scraper import api, index, workday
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


class TestUnavailableSource(unittest.TestCase):
    def test_find_jobs_none_when_source_unavailable(self):
        with mock.patch.object(workday, "_request", side_effect=OSError("offline")):
            self.assertIsNone(workday.find_jobs())

    def test_find_jobs_none_on_bad_payload(self):
        with mock.patch.object(workday, "_request", return_value={}):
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
