import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

REQUIRED_FILES = [
    "README.md", "LICENSE", "CODE_OF_CONDUCT.md", "CONTRIBUTING.md",
    "SECURITY.md", "CHANGELOG.md", "requirements.txt",
    "scraper/__init__.py", "scraper/index.py", "scraper/workday.py",
    "scraper/api.py", "scraper/job_validator.py", "scraper/validate_jobs.py",
    "scraper/markdown_generator.py", "scraper/config/company.json",
    "scraper/config/scraper.json", "docs/index.html", "docs/jobs.md",
    "docs/company.json", "ai/README.md",
    ".github/workflows/job-seeker-ro-spider.yml",
    ".github/workflows/automation-testing.yml",
    ".github/workflows/job-deep-validate.yml",
    ".github/workflows/automation-template-sync-check.yml",
    ".github/workflows/job-recovery-from-disaster.yml",
]


class TestRepositoryStructure(unittest.TestCase):
    def test_required_files_exist(self):
        missing = [name for name in REQUIRED_FILES if not (ROOT / name).is_file()]
        self.assertEqual(missing, [])

    def test_no_legacy_root_scraper_module(self):
        self.assertFalse((ROOT / "scraper.py").exists())


if __name__ == "__main__":
    unittest.main()
