# ALD AUTOMOTIVE SRL - scraper peviitor.ro

Scraper Python pentru joburile publicate de **ALD AUTOMOTIVE SRL** (CIF `17043227`), brand
**Ayvens**, pe pagina de cariere
[ayvens.com/ro-ro/.../careers-overview](https://www.ayvens.com/ro-ro/despre-noi/cariere/careers-overview).
Anunturile sunt gazduite in ATS-ul Workday al Ayvens, iar linkurile lor apar
in pagina de cariere. Joburile sunt publicate in API-ul
[peviitor.ro](https://api.peviitor.ro).

## Ce face

1. Citeste pagina de cariere Ayvens pentru Romania, randata pe server, de unde
   preia titlul, locatia, data publicarii si linkul Workday al fiecarui anunt.
2. Daca pagina isi schimba structura, foloseste ca rezerva endpointul public
   CXS al Workday. Pastreaza numai joburile din Romania si le exclude pe cele
   mai vechi de 180 de zile.
3. Valideaza fiecare job inainte de publicare: URL-ul trebuie sa fie sub
   prefixul sursei, titlul sa nu fie gol, iar data publicarii sa fie in
   ultimele 180 de zile. Joburile respinse nu se urca.
4. Publica joburile in `POST /v1/scraper/jobs/upload/`.
5. Sterge din peviitor doar joburile proprii (prefixul
   `https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/`) care nu mai apar
   in sursa.
6. Daca sursa nu poate fi citita, nu sterge joburile existente.
7. Regenereaza `docs/jobs.md`, `docs/company.json`, `docs/index.html`.

## Rulare

```bash
python -m unittest discover -s tests -v
python -m scraper.index               # dry-run
python -m scraper.index --upload      # publicare + cleanup
```

Fara dependinte externe; necesita Python 3.9+.

## Structura

- `scraper/index.py` - orchestrare.
- `scraper/workday.py` - citirea paginii de cariere Ayvens, cu rezerva pe Workday CXS.
- `scraper/api.py` - API-ul peviitor (upload, delete, company core).
- `scraper/job_validator.py`, `scraper/validate_jobs.py` - verificare joburi.
- `scraper/recover.py` - refacerea documentului de companie.
- `scraper/markdown_generator.py` - generarea paginii `docs/`.
- `scraper/config/` - `company.json`, `scraper.json`.
- `tests/`, `docs/`, `ai/`.

## Workflow-uri

| Workflow | Rol |
| --- | --- |
| `job-seeker-ro-spider.yml` | ruleaza zilnic scraperul si publica joburile |
| `automation-testing.yml` | teste la push/PR + verificare company core |
| `job-deep-validate.yml` | verificare saptamanala a URL-urilor de job |
| `automation-template-sync-check.yml` | verifica fisierele obligatorii de template |
| `job-recovery-from-disaster.yml` | reface compania in company core la nevoie |
