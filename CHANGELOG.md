# Changelog

## [2.0.0] - 2026-12-03

### Changed

- Restructurare conform template-ului: `scraper/` (`index.py`, `workday.py`,
  `api.py`, `job_validator.py`, `validate_jobs.py`, `recover.py`,
  `markdown_generator.py`, `config/`), teste, `docs/`, `ai/`.
- Sursa citita prin endpointul public CXS al Workday (Ayvens), cu paginare;
  joburile din Romania si cele mai vechi de 180 de zile sunt filtrate.
- Joburile care nu mai apar in sursa sunt sterse din peviitor dupa citirea
  cu succes a listei; o eroare de retea nu sterge joburile valide.
- Titlurile sunt decodate HTML (fara `&amp;`).

## [1.0.0] - 2026-11-30

### Added

- Scraper Python pentru ALD AUTOMOTIVE SRL (CIF `17043227`), sursa Workday Ayvens.
