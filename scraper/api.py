"""Acces la API-ul public peviitor.ro (v1).

Operatii:
  - citirea joburilor publicate pentru un CIF;
  - urcarea joburilor (`POST /scraper/jobs/upload/`);
  - stergerea joburilor expirate (`DELETE /scraper/jobs/delete/`);
  - upsert de companie (`PUT /firme/company/add/`).

Toate cererile folosesc API-ul public, fara autentificare.
"""

import json
import urllib.error
import urllib.request

from .config import scraper_config

API_BASE = scraper_config["apiBase"]
USER_AGENT = scraper_config["userAgent"]
TIMEOUT = 30


def _request(url, method="GET", payload=None):
    data = None
    headers = {"User-Agent": USER_AGENT}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.status, response.read().decode("utf-8", "replace")


def query_jobs(cif):
    """Joburile publicate deja pe peviitor pentru CIF-ul dat."""
    try:
        _, body = _request(f"{API_BASE}/scraper/jobs/?cif={cif}&rows=500")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return []
        raise
    try:
        payload = json.loads(body)
    except ValueError:
        return []
    return [doc for doc in (payload.get("data") or [])
            if isinstance(doc, dict) and doc.get("url")]


def upload_jobs(jobs):
    """Upsert pentru lista de joburi; intoarce raspunsul API."""
    _, body = _request(f"{API_BASE}/scraper/jobs/upload/", method="POST", payload=jobs)
    return body


def get_company(cif):
    """Documentul de companie din company core, sau None."""
    try:
        _, body = _request(f"{API_BASE}/firme/company/?cif={cif}")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    try:
        payload = json.loads(body)
    except ValueError:
        return None
    rows = payload.get("data") or []
    return rows[0] if rows else None


def delete_job(url):
    """Sterge un job dupa URL (idempotent: 404 inseamna deja sters)."""
    try:
        _request(f"{API_BASE}/scraper/jobs/delete/", method="DELETE", payload={"url": url})
        return True
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return True
        raise


def job_url_status(url):
    """Codul HTTP pentru un URL de job (0 daca cererea a esuat)."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, OSError, ValueError):
        return 0


def stale_urls(existing, fresh_urls, prefix):
    """URL-urile existente, din sursa noastra, care nu mai apar in sursa."""
    return [
        str(doc["url"])
        for doc in existing
        if str(doc.get("url") or "").startswith(prefix)
        and str(doc.get("url")) not in fresh_urls
    ]


def cleanup_stale(cif, fresh_urls, prefix, verify=True, dry_run=False):
    """Sterge joburile sursei noastre care nu mai exista in sursa curenta.

    Se apeleaza numai dupa ce citirea sursei a reusit, ca o eroare temporara
    de retea sa nu goleasca joburile valide din peviitor. Cu `verify=True`,
    un URL inca listat dar care raspunde 404/410 este si el considerat expirat.
    """
    existing = query_jobs(cif)
    stale = stale_urls(existing, fresh_urls, prefix)
    if verify:
        for doc in existing:
            url = str(doc.get("url") or "")
            if not url.startswith(prefix) or url in stale:
                continue
            if job_url_status(url) in (404, 410):
                stale.append(url)
    if dry_run:
        return stale, []
    deleted, failed = [], []
    for url in stale:
        try:
            delete_job(url)
            deleted.append(url)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            failed.append((url, str(exc)))
    return deleted, failed


def upsert_company(company):
    """Creeaza/actualizeaza documentul de companie in company core."""
    _, body = _request(f"{API_BASE}/firme/company/add/", method="PUT", payload=company)
    try:
        payload = json.loads(body)
    except ValueError:
        payload = {}
    if payload.get("success") is False:
        raise RuntimeError(f"Company upsert failed: {body}")
    return body
