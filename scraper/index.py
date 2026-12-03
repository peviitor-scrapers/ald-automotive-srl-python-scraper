"""Punctul de intrare al scraperului ALD AUTOMOTIVE SRL.

Flux:
  1. citeste joburile active din ATS-ul Workday al Ayvens;
  2. construieste payload-ul de joburi;
  3. cu `--upload`, urca joburile si sterge joburile expirate ale sursei;
  4. regenereaza `docs/jobs.md`, `docs/company.json` si `docs/index.html`.
"""

import argparse
import datetime
import json
import pathlib
import sys

from . import api
from .config import company_config, scraper_config
from .markdown_generator import generate_index_html, generate_jobs_markdown
from .workday import find_jobs

CIF = company_config["id"]
COMPANY = company_config["company"]
LOCATION = company_config["location"]
PREFIX = scraper_config["jobDetailsPrefix"]


def map_to_job(raw_job, scraped_at):
    return {
        "url": raw_job["url"],
        "title": raw_job["title"],
        "company": COMPANY,
        "cif": CIF,
        "location": raw_job.get("location") or list(LOCATION),
        "workmode": "on-site",
        "date": scraped_at,
        "status": "scraped",
    }


def company_document(scraped_at):
    return {
        "id": CIF,
        "company": COMPANY,
        "brand": company_config.get("brand"),
        "status": company_config.get("status") or "activ",
        "location": list(LOCATION),
        "website": company_config.get("website") or [],
        "career": company_config.get("career") or [],
        "scraperFile": company_config.get("scraperFile"),
        "lastScraped": scraped_at,
    }


def write_docs(root, jobs, scraped_at):
    company = company_document(scraped_at)
    docs = root / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "company.json").write_text(
        json.dumps(company, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (docs / "jobs.md").write_text(
        generate_jobs_markdown(company, jobs), encoding="utf-8")
    (docs / "index.html").write_text(
        generate_index_html(company, jobs), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Scraper ALD AUTOMOTIVE SRL pentru peviitor.ro",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--upload", action="store_true", help="urca joburile in peviitor")
    args = parser.parse_args(argv)

    root = pathlib.Path(__file__).resolve().parents[1]
    scraped_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    print(f"=== Sursa Workday (Ayvens), CIF {CIF} ===")
    jobs = find_jobs()
    if jobs is None:
        print("EROARE: sursa Workday nu poate fi citita.")
        print("Joburile existente nu au fost modificate.")
        return 1
    print(f"Joburi gasite: {len(jobs)}")
    for job in jobs:
        print(f"  - {job['title']} | {job.get('date', '')} | {job['url']}")

    payload = [map_to_job(job, scraped_at) for job in jobs]
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    fresh = {job["url"] for job in jobs}

    if args.upload:
        if payload:
            print("Uploading...")
            print(api.upload_jobs(payload))
        else:
            print("Niciun job nou - nu s-a urcat nimic.")
        deleted, failed = api.cleanup_stale(CIF, fresh, PREFIX)
        print(f"Joburi expirate sterse: {len(deleted)}")
        for url in deleted:
            print(f"  - {url}")
        for url, error in failed:
            print(f"  ! {url}: {error}")
    else:
        stale, _ = api.cleanup_stale(CIF, fresh, PREFIX, dry_run=True)
        print(f"DRY RUN - nimic trimis. Joburi expirate care ar fi sterse: {len(stale)}")
        for url in stale:
            print(f"  - {url}")

    write_docs(root, payload, scraped_at)
    print("Actualizat docs/ (company.json, jobs.md, index.html).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
