"""Validarea URL-urilor de joburi publicate.

Un job poate fi:
  - `active` — pagina raspunde si nu contine markeri de expirare;
  - `expired` — 404/410 sau pagina contine un marker configurat;
  - `error` — verificarea nu a putut fi facuta (retea, 403, 405 etc.).
"""

import urllib.error
import urllib.request
from datetime import date

from .config import scraper_config

USER_AGENT = scraper_config["userAgent"]
TIMEOUT = 30
EXPIRED_MARKERS = [str(marker).lower() for marker in scraper_config.get("expiredMarkers") or []]


def validate_job(job, prefix=None, max_age_days=None):
    """Verifica un job din sursa inainte de publicare.

    Intoarce lista de erori; o lista goala inseamna ca jobul poate fi urcat.
    Verificarile sunt deterministe (fara retea), ca un job valid sa nu fie
    respins din cauza unei erori temporare.
    """
    errors = []
    url = str(job.get("url") or "").strip()
    title = " ".join(str(job.get("title") or "").split())
    if not url.startswith("https://"):
        errors.append("URL invalid")
    if prefix and not url.startswith(prefix):
        errors.append("URL in afara sursei")
    if len(title) < 3:
        errors.append("titlu lipsa sau prea scurt")

    published = job.get("date")
    if published:
        try:
            parsed = date.fromisoformat(str(published)[:10])
        except ValueError:
            errors.append("data publicarii invalida")
        else:
            if max_age_days and (date.today() - parsed).days > int(max_age_days):
                errors.append(f"mai vechi de {max_age_days} zile")

    location = job.get("location")
    if location is not None:
        values = location if isinstance(location, list) else [location]
        if not any(str(value).strip() for value in values):
            errors.append("locatie lipsa")
    return errors



def _status_result(url, status):
    return {"url": url, "status": status}


def validate_by_head(url):
    """Verificare rapida: 404/410 inseamna expirat."""
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return {"url": url, "status": "active", "http_status": response.status}
    except urllib.error.HTTPError as exc:
        status = "expired" if exc.code in (404, 410) else "error"
        return {"url": url, "status": status, "http_status": exc.code}
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return _status_result(url, "error") | {"error": str(exc)}


def validate_by_content(url):
    """Verificare pe continut: status 404/410 sau markeri de expirare."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            body = response.read().decode("utf-8", "replace").lower()
            http_status = response.status
    except urllib.error.HTTPError as exc:
        status = "expired" if exc.code in (404, 410) else "error"
        return {"url": url, "status": status, "http_status": exc.code}
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return _status_result(url, "error") | {"error": str(exc)}
    if any(marker in body for marker in EXPIRED_MARKERS):
        return {"url": url, "status": "expired", "http_status": http_status}
    return {"url": url, "status": "active", "http_status": http_status}
