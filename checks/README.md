# Checks

Two read-only scripts that compare the published site with the private working data. Neither changes records or the site.

- `check_site.py`: the nightly post-publish check. Runs after the nightly publisher. Confirms that only approved records
  are public and that their values match the data, that the home-page totals add up from the published records, that
  running totals net out the gifts recorded inside them, that every record has its Serbian and English page, and that no
  private family or organiser name, private account number, e-mail address or phone number reached `docs/`.
  Exit code 1 when it finds a problem.
- `audit.py`: the weekly Auditor. Runs the site check, then looks for possible double counting, pledges with no news,
  how the source registry and article reading are doing, and data-quality gaps.

```
python3 checks/check_site.py --data <backup>/data --report check.md
python3 checks/audit.py --data <backup>/data --report audit.md
```
