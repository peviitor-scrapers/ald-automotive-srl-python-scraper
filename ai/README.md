# Note pentru mentenanta (AI)

## Identitate

- Firma: **ALD AUTOMOTIVE SRL**, CIF `17043227`, brand **Ayvens**.
- Sursa: ATS Workday Ayvens, endpointul public CXS
  `https://ayvens.wd3.myworkdayjobs.com/wday/cxs/ayvens/AyvensCareers`.

## Reguli

- Nu sterge joburi din afara prefixului
  `https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/`.
- `find_jobs()` intoarce `None` daca lista Workday nu poate fi citita; atunci
  scraperul iese cu eroare si nu atinge joburile existente.
- Workday returneaza 200 si pentru un job inchis (SPA), deci curatarea se face
  dupa lista sursa (`fresh_urls`), nu doar dupa codul HTTP al paginii.
- Data publicarii: `startDate` din detaliu; daca detaliul nu raspunde, se
  foloseste textul relativ `postedOn`.
- Titlurile se decodeaza HTML (`&amp;` -> `&`).
- Nu include nume de persoane, telefoane personale sau date din CV-uri.
