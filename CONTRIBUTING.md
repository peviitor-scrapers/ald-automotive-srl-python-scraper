# Contributing

```bash
python -m unittest discover -s tests -v
python -m scraper.index               # dry-run
python -m scraper.index --upload      # publicare in peviitor
```

- `scraper/workday.py` citeste endpointul public CXS al Workday (Ayvens)
  si filtreaza joburile din Romania.
- Daca sursa nu poate fi citita, `find_jobs()` intoarce `None` si scraperul
  nu sterge joburile existente.
- Stergerea vizeaza numai URL-urile de sub
  `https://ayvens.wd3.myworkdayjobs.com/AyvensCareers/job/`.
