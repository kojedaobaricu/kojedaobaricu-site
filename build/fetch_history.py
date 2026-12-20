"""Fetch published balance histories of collection accounts into data/history/.

Each file: {"recordNo", "currency", "label", "source", "points": [[ISO datetime, value], ...]}.
Points already stored are kept; new ones are merged in, so history survives if the
publisher drops old points.
"""
import json, os, sys, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEEDS = [
    {
        "file": "redcross.json",
        "recordNo": "KDB-0062",
        "url": "https://baric.redcross.org.rs/data/sajt.json",
        "page": "https://baric.redcross.org.rs/#/donacije",
        "label": "Red Cross of Serbia dedicated account balance",
        "key": "novac",
    },
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "kojedaobaricu-history/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    ok = True
    for f in FEEDS:
        path = os.path.join(REPO, "data", "history", f["file"])
        old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        try:
            data = fetch(f["url"])
            ind = next(p for p in data.get("pokazatelji", []) if p.get("kljuc") == f["key"])
        except Exception as e:  # keep the stored history if the feed is down
            print(f"{f['file']}: fetch failed: {e}", file=sys.stderr)
            ok = False
            continue
        pts = {p[0]: p[1] for p in old.get("points", [])}
        for when, v in ind.get("ist") or []:
            if isinstance(v, (int, float)):
                pts[when] = v
        if ind.get("at") and isinstance(ind.get("v"), (int, float)):
            pts[ind["at"]] = ind["v"]
        out = {"recordNo": f["recordNo"], "currency": ind.get("jedinica") or "RSD", "label": f["label"],
               "source": f["page"], "points": sorted([[k, v] for k, v in pts.items()])}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        print(f"{f['file']}: {len(out['points'])} points, latest {out['points'][-1]}", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
