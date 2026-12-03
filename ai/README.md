# Note pentru mentenanta (AI)

## Identitate

- Firma: **ALD AUTOMOTIVE SRL**, CIF `17043227`, brand **Ayvens**.
- Sursa principala: pagina de cariere Ayvens pentru Romania
  `https://www.ayvens.com/ro-ro/despre-noi/cariere/careers-overview`
  (randata pe server; contine titlu, locatie, data publicarii si linkul Workday).
- Rezerva: endpointul public CXS
  `https://ayvens.wd3.myworkdayjobs.com/wday/cxs/ayvens/AyvensCareers`.

## Reguli

- Nu sterge joburi din afara prefixului
  `https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/`.
- `find_jobs()` intoarce `None` daca nici pagina de cariere, nici Workday CXS nu
  pot fi citite; atunci scraperul iese cu eroare si nu atinge joburile existente.
- Inainte de upload, `job_validator.validate_job()` respinge joburile cu URL in
  afara sursei, titlu gol sau data mai veche de 180 de zile. Daca toate
  joburile sunt respinse, scraperul nu urca si nu sterge nimic.
- Workday limiteaza cererile din retele cloud (HTTP 429), de aceea pagina de
  cariere este sursa principala; CXS se foloseste doar ca rezerva.
- Workday returneaza 200 si pentru un job inchis (SPA), deci curatarea se face
  dupa lista sursa (`fresh_urls`), nu doar dupa codul HTTP al paginii.
- Data publicarii: `Date posted` din pagina de cariere; pe rezerva CXS,
  `startDate` din detaliu, cu fallback pe textul relativ `postedOn`.
- Titlurile se decodeaza HTML (`&amp;` -> `&`).
- Nu include nume de persoane, telefoane personale sau date din CV-uri.
