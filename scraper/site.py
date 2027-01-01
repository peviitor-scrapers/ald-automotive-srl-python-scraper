"""ALD AUTOMOTIVE SRL (CIF 17043227), brand Ayvens, București.

The Ayvens Romania careers page https://www.ayvens.com/ro-ro/despre-noi/cariere/careers-overview
is server-rendered: each vacancy is a link to its Workday posting
(https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/...) with Department, Location and
Date posted. Only this page is read: the Workday CXS API (the previous fallback) is not named
in Workday's robots.txt, so it is left alone.

Which jobs are ALD's (decision 2027-01-01): a vacancy in Romania whose location does NOT say
"LPSC". LPSC is LeasePlan Service Center, another company with its own CIF; its jobs are not
filed under ALD. robots.txt (checked 2027-01-01): the careers page is allowed.

Contract: see scraper/sources.py.
  * no Workday job link at all on the page     -> SourceError (the page changed)
  * vacancies, none of them ALD's              -> [] (no ALD opening right now)
"""

from __future__ import annotations

import html
import re

from . import fetch
from .sources import SourceError

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
ANCHOR_RE = re.compile(r'<a\b[^>]*href="(https://[^"]*myworkdayjobs\.com/[^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
ROMANIA_MARKERS = ("bucharest", "bucuresti", "bucurești", "romania", "românia")
LPSC_RE = re.compile(r"\bLPSC\b", re.I)


def clean(text) -> str:
    return html.unescape(" ".join(re.sub(r"<[^>]+>", " ", str(text or "")).split())).strip()


def detail(body: str, label: str) -> str:
    """The text of the <dd> that follows the <dt> label (Department, Location, Date posted)."""
    m = re.search(r"<dt>\s*<span[^>]*>%s</span>\s*</dt>\s*<dd>\s*<div[^>]*>(.*?)</div>" % re.escape(label),
                  body, re.S | re.I)
    return clean(m.group(1)) if m else ""


def parse_vacancies(page: str) -> list[dict]:
    """Every vacancy on the page, in Romania or not: url, title, location text."""
    found, seen = [], set()
    for url, body in ANCHOR_RE.findall(page):
        if url in seen:
            continue
        title = clean(body.split("<dl", 1)[0])
        if not title:
            continue
        seen.add(url)
        found.append({"url": url, "title": title, "location": detail(body, "Location")})
    return found


def is_alds(vacancy: dict) -> bool:
    location = vacancy["location"].lower()
    return any(m in location for m in ROMANIA_MARKERS) and not LPSC_RE.search(vacancy["location"])


def fetch_jobs(spec: dict) -> list[dict]:
    resp = fetch.get(spec["url"], label="site",
                     headers={"User-Agent": USER_AGENT, "Accept-Language": "ro-RO,ro;q=0.9,en;q=0.8"})
    if resp.status_code != 200:
        raise SourceError(f"site: HTTP {resp.status_code} for the Ayvens careers page")
    vacancies = parse_vacancies(resp.text)
    if not vacancies:
        raise SourceError("site: no Workday job link on the Ayvens careers page -- the page changed")
    return [{"url": v["url"], "title": v["title"], "location": [city(v["location"])], "workmode": "on-site"}
            for v in vacancies if is_alds(v)]


def city(location: str) -> str:
    """'Bucharest, Romania' -> 'București'; 'Cluj-Napoca, Romania' -> 'Cluj-Napoca'."""
    first = location.split(",")[0].strip()
    if first.lower() in ("bucharest", "bucuresti", "bucurești", "romania", "românia", ""):
        return "București"
    return first
