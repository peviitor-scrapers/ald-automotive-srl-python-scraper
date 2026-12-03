"""Generarea paginii de prezentare pentru GitHub Pages.

Produce `docs/jobs.md` si `docs/index.html` dupa fiecare rulare reusita.
"""

import datetime
import html as H

_OPTIONAL_FIELDS = ("brand", "website", "career", "scraperFile")


def _iso_timestamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_jobs_markdown(company, jobs, generated_at=None):
    lines = [f"# {company.get('company', '')}\n", "## Date companie\n",
             "| Camp | Valoare |", "|------|---------|",
             f"| CIF | {company.get('id', '')} |"]
    for field in _OPTIONAL_FIELDS:
        value = company.get(field)
        if not value:
            continue
        if isinstance(value, list):
            value = value[0]
        lines.append(f"| {field.capitalize()} | {value} |")
    lines.append(f"| LastScraped | {company.get('lastScraped', '')} |")
    lines.append("")
    lines.append(f"## Joburi ({len(jobs)})\n")
    if not jobs:
        lines.append("_Niciun job gasit._\n")
    for job in jobs:
        lines.append(f"### {job.get('title', '')}\n")
        lines.append(f"- **URL**: [{job.get('url', '')}]({job.get('url', '')})")
        if job.get("location"):
            lines.append(f"- **Locatie**: {', '.join(job['location'])}")
        if job.get("workmode"):
            lines.append(f"- **Regim**: {job.get('workmode')}")
        lines.append("")
    lines.append("---")
    lines.append(f"_Generat la {generated_at or _iso_timestamp()}_")
    return "\n".join(lines) + "\n"


def _link(value):
    if isinstance(value, list):
        value = value[0] if value else ""
    if not value:
        return ""
    safe = H.escape(str(value))
    return f'<a href="{safe}">{safe}</a>'


def generate_index_html(company, jobs, generated_at=None):
    rows = []
    for job in jobs:
        locations = ", ".join(job.get("location") or [])
        rows.append(
            "<tr><td><a href=\"{url}\">{title}</a></td><td>{loc}</td><td>{mode}</td></tr>".format(
                url=H.escape(job.get("url", "")),
                title=H.escape(job.get("title", "")),
                loc=H.escape(locations),
                mode=H.escape(job.get("workmode") or ""),
            )
        )
    table = (
        "<table><thead><tr><th>Job</th><th>Locatie</th><th>Regim</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
        if rows else "<p class=\"empty\">Niciun job activ in acest moment.</p>"
    )
    details = []
    for field, label in (("brand", "Brand"), ("website", "Website"), ("career", "Cariere"),
                         ("scraperFile", "Scraper")):
        value = company.get(field)
        if value:
            details.append(f"<li><strong>{label}:</strong> {_link(value)}</li>")
    return f"""<!DOCTYPE html>
<html lang="ro">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{H.escape(company.get('company', ''))} - joburi</title>
<style>
  :root {{ --bg:#0c0d10; --card:#15161b; --line:#26272f; --ink:#eceef1; --dim:#9a9fac; --accent:#e0122a; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; }}
  main {{ max-width:900px; margin:0 auto; padding:2.5rem 1.25rem 4rem; }}
  header {{ border-bottom:2px solid var(--line); padding-bottom:1.25rem; margin-bottom:1.5rem; }}
  h1 {{ margin:0 0 .35rem; font-size:1.6rem; }}
  .tag {{ display:inline-block; border:1px solid var(--accent); color:var(--accent); border-radius:3px; padding:.2rem .6rem; font-size:.72rem; letter-spacing:.08em; text-transform:uppercase; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:4px; padding:1.25rem; margin-bottom:1rem; }}
  h2 {{ font-size:.85rem; text-transform:uppercase; letter-spacing:.08em; color:var(--dim); margin:0 0 1rem; }}
  ul {{ list-style:none; padding:0; margin:0; }}
  li {{ padding:.25rem 0; color:var(--dim); overflow-wrap:anywhere; }}
  strong {{ color:var(--ink); }}
  a {{ color:var(--accent); }}
  table {{ width:100%; border-collapse:collapse; font-size:.92rem; }}
  th, td {{ text-align:left; padding:.55rem .4rem; border-bottom:1px solid var(--line); }}
  th {{ color:var(--dim); font-weight:600; }}
  .empty {{ color:var(--dim); }}
  footer {{ color:var(--dim); font-size:.78rem; margin-top:1.5rem; }}
</style>
</head>
<body>
<main>
  <header>
    <span class="tag">peviitor.ro</span>
    <h1>{H.escape(company.get('company', ''))}</h1>
    <p>CIF {H.escape(company.get('id', ''))}</p>
  </header>
  <section class="card">
    <h2>Date companie</h2>
    <ul>{''.join(details)}</ul>
  </section>
  <section class="card">
    <h2>Joburi ({len(jobs)})</h2>
    {table}
  </section>
  <footer>Ultima actualizare: {H.escape(company.get('lastScraped') or '')} · generat la {H.escape(generated_at or _iso_timestamp())}<br>
  Lista completa: <a href="jobs.md">jobs.md</a></footer>
</main>
</body>
</html>
"""
