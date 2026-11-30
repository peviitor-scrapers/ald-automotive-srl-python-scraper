#!/usr/bin/env python3
"""Scraper pentru ALD AUTOMOTIVE SRL (CIF 17043227), brand Ayvens - peviitor.ro.

Sursa: pagina oficiala de cariere Ayvens, ATS Workday
  https://www.ayvens.com/ro-ro/despre-noi/cariere/careers-overview
  https://ayvens.wd3.myworkdayjobs.com/AyvensCareers
Folosim endpointul public CXS al Workday (GET/POST, fara autentificare).
Site-ul declara explicit fuziunea LeasePlan Romania SRL cu ALD Automotive SRL si
CUI-ul RO 17043227, deci sursa apartine acestei firme.

Numai joburile cu locatia in București / Romania si data publicarii <= 180 zile.
"""

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone

CIF = "17043227"
COMPANY = "ALD AUTOMOTIVE SRL"
CXS = "https://ayvens.wd3.myworkdayjobs.com/wday/cxs/ayvens/AyvensCareers"
SITE = "https://ayvens.wd3.myworkdayjobs.com/AyvensCareers"
CAREERS = "https://www.ayvens.com/ro-ro/despre-noi/cariere/careers-overview"
UPLOAD_URL = "https://api.peviitor.ro/v1/scraper/jobs/upload/"
USER_AGENT = "ald-automotive-srl-python-scraper"
MAX_AGE = 180
LOCATION = "București"


def request(url, payload=None, attempts=6):
    """Workday limiteaza numarul de cereri; la 429/5xx reincercam cu pauza."""
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if data:
        headers["Content-Type"] = "application/json"
    for i in range(attempts):
        req = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or i == attempts - 1:
                raise
            time.sleep(10 * (i + 1))


def in_romania(job):
    loc = (job.get("locationsText") or "").lower()
    return "bucharest" in loc or "romania" in loc


def posted_date(job):
    """Data absoluta o luam din detaliul jobului (startDate), nu din textul relativ."""
    path = job.get("externalPath")
    if not path:
        return None
    time.sleep(1.5)  # Workday limiteaza rata cererilor
    try:
        info = (request(CXS + path).get("jobPostingInfo") or {})
    except urllib.error.HTTPError as exc:
        print(f"  atentie: detaliu indisponibil ({exc.code}) pentru {job.get('title')}")
        return None
    raw = info.get("startDate")
    if not raw:
        return None
    return date.fromisoformat(str(raw)[:10])


def find_jobs():
    """Workday CXS accepta maximum 20 de rezultate per request -> paginam."""
    jobs, seen = [], set()
    offset = 0
    while True:
        resp = request(CXS + "/jobs", {
            "appliedFacets": {}, "limit": 20, "offset": offset,
            "searchText": "Bucharest",
        })
        postings = resp.get("jobPostings") or []
        for posting in postings:
            path = posting.get("externalPath") or ""
            if not in_romania(posting) or not path or path in seen:
                continue
            seen.add(path)
            published = posted_date(posting)
            if published is None:
                print(f"  atentie: fara data pentru {posting.get('title')}")
                continue
            age = (date.today() - published).days
            if age > MAX_AGE:
                continue
            jobs.append({
                "title": posting.get("title", ""),
                "url": SITE + path,
                "date": published.isoformat(),
            })
        if len(postings) < 20:
            break
        offset += 20
    return jobs


def build_job(job, scraped_at):
    return {
        "url": job["url"],
        "title": job["title"],
        "company": COMPANY,
        "cif": CIF,
        "location": [LOCATION],
        "workmode": "on-site",
        "date": scraped_at,
        "status": "scraped",
    }

def upload(jobs):
    body = json.dumps(jobs, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        UPLOAD_URL, data=body, method="POST",
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def emit(jobs):
    print(json.dumps(jobs, indent=2, ensure_ascii=False))
    if args_upload:
        if jobs:
            print("Uploading...")
            print(upload(jobs))
        else:
            print("No jobs found - nothing to upload.")
    else:
        print("DRY RUN - nothing was sent. Run with --upload to send the jobs.")

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--upload", action="store_true")
    global args_upload
    args_upload = parser.parse_args().upload
    scraped_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"Sursa: {CAREERS}")
    jobs = find_jobs()
    print(f"Joburi proaspete gasite: {len(jobs)}")
    for job in jobs:
        print(f"  - {job['title']} | {job['date']} | {job['url']}")
    emit([build_job(j, scraped_at) for j in jobs])


if __name__ == "__main__":
    main()
