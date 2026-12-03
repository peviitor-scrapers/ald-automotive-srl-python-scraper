# Changelog

## [2.0.2] - 2026-12-03

### Added

- Validare determinista inainte de upload (`job_validator.validate_job`): URL
  sub prefixul sursei, titlu nevid si data in ultimele 180 de zile. Joburile
  respinse nu sunt publicate; daca toate sunt respinse, nu se sterge nimic.

## [2.0.1] - 2026-12-03

### Fixed

- Sursa principala este pagina de cariere Ayvens randata pe server, care nu
  este limitata pentru retelele cloud; endpointul CXS al Workday raspundea
  `429 Too Many Requests` din GitHub Actions.
- Endpointul CXS rămâne ca rezerva daca pagina de cariere isi schimba structura.
- Titlurile sunt decodate HTML (fara `&amp;`).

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
