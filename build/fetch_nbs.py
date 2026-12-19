# -*- coding: utf-8 -*-
"""Fetch National Bank of Serbia middle exchange rates (RSD per unit) for every day since the explosion.

Rates come from kurs.resenje.org, which republishes the official NBS exchange rate lists.
Writes data/fx/nbs.json: {"source": ..., "rates": {"YYYY-MM-DD": {"EUR": 117.1, "USD": ...}}}.
Only days not yet stored (and the last 3 days, in case of corrections) are fetched.
"""
import datetime, json, os, sys, time, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "data", "fx", "nbs.json")
START = datetime.date(2026, 12, 12)
API = "https://kurs.resenje.org/api/v1/rates/{}"


def fetch(day):
    req = urllib.request.Request(API.format(day.isoformat()), headers={"User-Agent": "kojedaobaricu-site fx job"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    out = {}
    for rate in data.get("rates", []):
        code, mid, parity = rate.get("code"), rate.get("exchange_middle"), rate.get("parity") or 1
        if code and mid:
            out[code.upper()] = round(float(mid) / float(parity), 6)
    return out


def main():
    store = {"source": "National Bank of Serbia middle rate (via kurs.resenje.org)", "rates": {}}
    if os.path.exists(OUT):
        store = json.load(open(OUT, encoding="utf-8"))
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).date()
    day, changed = START, False
    while day <= today:
        key = day.isoformat()
        if key not in store["rates"] or (today - day).days < 3:
            try:
                r = fetch(day)
                if r and store["rates"].get(key) != r:
                    store["rates"][key] = r
                    changed = True
                print(key, "EUR", r.get("EUR"), "USD", r.get("USD"))
            except Exception as e:  # keep going: a missing day falls back to the last known rate
                print(key, "failed:", e, file=sys.stderr)
            time.sleep(0.5)
        day += datetime.timedelta(days=1)
    store["rates"] = dict(sorted(store["rates"].items()))
    store["updatedAt"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=1)
    print("changed" if changed else "no change")


if __name__ == "__main__":
    main()
