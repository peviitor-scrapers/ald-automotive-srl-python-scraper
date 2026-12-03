"""Refacerea documentului de companie in company core (recuperare dupa dezastru).

Rulare:
  python -m scraper.recover --dry-run
  python -m scraper.recover
"""

import argparse
import datetime
import json
import sys

from . import api
from .config import company_config


def company_document():
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    return {
        "id": company_config["id"],
        "company": company_config["company"],
        "brand": company_config.get("brand"),
        "status": company_config.get("status") or "activ",
        "location": company_config.get("location") or [],
        "website": company_config.get("website") or [],
        "career": company_config.get("career") or [],
        "scraperFile": company_config.get("scraperFile"),
        "lastScraped": today,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Reface compania in company core")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    cif = company_config["id"]
    document = company_document()
    current = api.get_company(cif)
    print("Stare curenta:", json.dumps(current, ensure_ascii=False) if current else "lipseste")
    print("Stare dorita:", json.dumps(document, ensure_ascii=False))
    if args.dry_run:
        print("DRY RUN - nu s-a modificat nimic.")
        return 0

    api.upsert_company(document)
    restored = api.get_company(cif)
    if not restored:
        print("EROARE: compania nu apare in company core dupa upsert.")
        return 1
    print("OK: compania a fost refacuta in company core.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
