# VERIFY - checklist inainte de push

1. `python -m unittest discover -s tests -v` trece.
2. `python -m scraper.index` (dry-run) listeaza joburile active si joburile
   expirate care ar fi sterse.
3. `python -m scraper.validate_jobs --mode content --dry-run` nu raporteaza
   erori de retea.
4. `docs/company.json` are CIF-ul `17043227`.
5. `scraper/config/company.json` are `scraperFile` catre
   `actions/workflows/job-seeker-ro-spider.yml`.
6. Dupa `--upload`, verifica:
   `https://api.peviitor.ro/v1/scraper/jobs/?cif=17043227&rows=500`.
