"""CLI pentru verificarea si curatarea joburilor publicate.

Rulare:
  python -m scraper.validate_jobs --mode content --dry-run
  python -m scraper.validate_jobs --mode content --delete
"""

import argparse
import sys

from . import api
from .config import company_config, scraper_config
from .job_validator import validate_by_content, validate_by_head


def main(argv=None):
    parser = argparse.ArgumentParser(description="Valideaza URL-urile joburilor din peviitor")
    parser.add_argument("--mode", default="head", choices=["head", "content"])
    parser.add_argument("--dry-run", action="store_true", help="Nu sterge nimic")
    parser.add_argument("--delete", action="store_true", help="Sterge joburile expirate")
    args = parser.parse_args(argv)

    cif = company_config["id"]
    prefix = scraper_config["jobDetailsPrefix"]
    docs = api.query_jobs(cif)
    print(f"Joburi publicate pentru CIF {cif}: {len(docs)}")

    invalid = []
    for index, doc in enumerate(docs, start=1):
        url = doc["url"]
        check = validate_by_content(url) if args.mode == "content" else validate_by_head(url)
        print(f"[{index}/{len(docs)}] {check['status'].upper()} - {url}")
        if check["status"] != "active":
            invalid.append(url)

    if not invalid:
        print("Toate URL-urile sunt valide.")
        return 0

    print(f"URL-uri invalide: {len(invalid)}")
    if args.dry_run:
        print("Dry run - nu s-a sters nimic.")
        return 0
    if not args.delete:
        print("Ruleaza din nou cu --delete pentru a sterge joburile expirate.")
        return 1

    deletable = [url for url in invalid if url.startswith(prefix)]
    skipped = [url for url in invalid if not url.startswith(prefix)]
    if skipped:
        print(f"Nu sterg {len(skipped)} URL-uri din alta sursa (in afara prefixului).")
    if not deletable:
        print("Niciun URL al acestei surse de sters.")
        return 0
    for url in deletable:
        try:
            api.delete_job(url)
            print(f"Sters: {url}")
        except Exception as exc:  # noqa: BLE001 - raportam si continuam
            print(f"Eroare la stergerea {url}: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
