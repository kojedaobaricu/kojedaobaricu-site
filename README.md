# Ko je dao Bariču / Who gave to Barič

Public website tracking donations and aid for Barič after the 12 December 2026 explosions at the Prva Iskra factory.
Serbian (Latin) at `/`, English at `/en/`. Served by GitHub Pages from `docs/`.

## How it is built

- `build/build.py` reads the private working data (backup format: `gifts.json`, `accounts.json`) and writes the static site to `docs/`.
  Only gifts approved in the review desk are published, and only public fields. Private fields (family identities,
  private accounts, internal notes) never reach `docs/`. A privacy check holds back or redacts anything that names a private family.
- `build/fetch_nbs.py` (run daily by `.github/workflows/nbs-rates.yml`) stores National Bank of Serbia middle rates in `data/fx/nbs.json`.
  Every gift is converted to RSD, EUR and USD at the rate on its reference date.
- `build/overlaps.json` lists running totals (records flagged AGGREGATE) and the separately recorded gifts inside them, so nothing is counted twice.
- `data/changelog.json` is the public change log; each build appends what was added or changed that day.
- `docs/data/gifts.json` and `docs/data/gifts.csv` are the open data downloads.

```
python3 build/build.py --data <folder with gifts.json and accounts.json>
```

Contact: kojedaobaricu@gmail.com
