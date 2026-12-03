"""Citirea joburilor active ale ALD AUTOMOTIVE SRL (brand Ayvens) din Workday.

Sursa este endpointul public CXS al ATS-ului Workday al Ayvens:

  POST {cxsBase}/jobs   - lista paginata (maximum 20 de rezultate per cerere)
  GET  {cxsBase}{path}  - detaliul jobului, pentru data exacta `startDate`

Sunt pastrate numai joburile din Romania (`locationsText` contine Bucharest,
Bucuresti sau Romania) si cele publicate in ultimele `maxAgeDays` zile.

Daca lista nu poate fi citita, `find_jobs()` intoarce `None`; apelantul nu
sterge atunci joburile existente.
"""

import html as H
import json
import re
import time
import urllib.error
import urllib.request
from datetime import date, timedelta

from .config import scraper_config

CXS = scraper_config["cxsBase"]
SITE = scraper_config["siteBase"]
SEARCH_TEXT = scraper_config["searchText"]
PAGE_SIZE = int(scraper_config.get("pageSize") or 20)
DETAIL_DELAY = float(scraper_config.get("detailDelaySeconds") or 0)
MAX_AGE = int(scraper_config["maxAgeDays"])
USER_AGENT = scraper_config.get("workdayUserAgent") or scraper_config["userAgent"]

ROMANIA_MARKERS = ("bucharest", "bucuresti", "bucure\u0219ti", "romania", "rom\u00e2nia")


def clean(text):
    return H.unescape(" ".join(str(text or "").split())).strip()


def _request(url, payload=None, attempts=6):
    """Cerere JSON cu reincercari la 429/5xx (Workday limiteaza rata)."""
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if data:
        headers["Content-Type"] = "application/json"
    for attempt in range(attempts):
        request = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.loads(response.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == attempts - 1:
                raise
            time.sleep(10 * (attempt + 1))


def in_romania(posting):
    location = clean(posting.get("locationsText")).lower()
    return any(marker in location for marker in ROMANIA_MARKERS)


def relative_date(text):
    """Data aproximativa din textul relativ Workday (`Posted 6 Days Ago`)."""
    value = clean(text).lower()
    if not value:
        return None
    if "today" in value:
        return date.today()
    if "yesterday" in value:
        return date.today() - timedelta(days=1)
    match = re.search(r"(\d+)\+?\s*days?", value)
    if match:
        return date.today() - timedelta(days=int(match.group(1)))
    match = re.search(r"(\d+)\+?\s*months?", value)
    if match:
        return date.today() - timedelta(days=30 * int(match.group(1)))
    return None


def posted_date(posting):
    """Data absoluta din `startDate`; fallback pe textul relativ `postedOn`."""
    path = posting.get("externalPath")
    if path:
        if DETAIL_DELAY:
            time.sleep(DETAIL_DELAY)
        try:
            info = _request(CXS + path).get("jobPostingInfo") or {}
            raw = info.get("startDate")
            if raw:
                return date.fromisoformat(str(raw)[:10])
        except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError) as exc:
            print(f"  atentie: detaliu indisponibil pentru {clean(posting.get('title'))}: {exc}")
    return relative_date(posting.get("postedOn"))


def find_jobs():
    """Joburile active din Romania sau None daca sursa nu poate fi citita."""
    jobs, seen = [], set()
    try:
        offset = 0
        while True:
            payload = {
                "appliedFacets": {},
                "limit": PAGE_SIZE,
                "offset": offset,
                "searchText": SEARCH_TEXT,
            }
            response = _request(CXS + "/jobs", payload)
            postings = response.get("jobPostings")
            if not isinstance(postings, list):
                return None
            total = int(response.get("total") or 0)
            for posting in postings:
                if not isinstance(posting, dict):
                    continue
                path = posting.get("externalPath") or ""
                if not path or path in seen or not in_romania(posting):
                    continue
                published = posted_date(posting)
                if published is not None and (date.today() - published).days > MAX_AGE:
                    continue
                seen.add(path)
                jobs.append({
                    "title": clean(posting.get("title")),
                    "url": SITE + path,
                    "date": published.isoformat() if published else None,
                })
            if len(postings) < PAGE_SIZE or offset + PAGE_SIZE >= total:
                break
            offset += PAGE_SIZE
    except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError) as exc:
        print(f"AVERTISMENT: Workday indisponibil: {exc}")
        return None
    return jobs
