#!/usr/bin/env python3
"""Post-publish check for the Ko je dao Bariču / Who gave to Barič site.

Compares what the site publishes (docs/) with the private working data (backup format) and
looks for anything private that reached the public pages. It never changes records or the site:
it only reports.

    python3 checks/check_site.py --data <backup>/data [--site <site repo>] [--report out.md] [--json out.json]
                                 [--live-url https://kojedaobaricu.com]

Exit code: 0 = no problems, 1 = problems found (see report), 2 = could not run.

Severity: PROBLEM (wrong or private data is public: fix before or soon after the next publish),
WARNING (worth a look), INFO (expected situations, listed so the numbers add up).
"""
import argparse
import datetime
import glob
import html
import json
import os
import re
import subprocess
import sys
import urllib.request
from collections import defaultdict

CUR = ("RSD", "EUR", "USD")
CONTACT = "kojedaobaricu@gmail.com"
# Fields the site may publish in docs/data/gifts.json (mirrors build.public_record)
PUBLIC_KEYS = {"no", "donor", "donorSr", "donorType", "donorCountry", "sector", "recipient", "recipientType",
               "finalBeneficiaries", "amount", "currency", "valueEstimated", "donationType", "inKind", "giftStage",
               "purpose", "stage", "instance", "use", "verification", "confidence", "descEn", "descSr", "date",
               "units", "valuation", "aggregate", "components", "insideAggregate", "sources",
               "valueRSD", "valueEUR", "valueUSD", "countedRSD", "countedEUR", "countedUSD"}
# Words that appear in private notes but are not names (same idea as the build's privacy filter)
PRIVACY_STOP = {"barič", "baric", "family", "families", "organizer", "named", "never", "publish", "page", "parents",
                "friends", "campaign", "germany", "england", "check", "match", "with", "record", "possibly", "police",
                "officer", "names", "given", "whydonate", "gofundme", "beneficiary", "father", "sons", "from", "the",
                "not", "identified", "sources", "context", "gift", "obrenovac", "serbia", "srbija", "beograd",
                "belgrade", "stepojevac", "mother", "daughter", "son", "house", "home", "roof", "children", "widow",
                "victim", "victims", "worker", "workers", "killed", "injured", "local", "village", "family's",
                "private", "public", "only", "facebook", "instagram", "post", "group", "same", "this", "that"}
ACCOUNT_RE = re.compile(r"\b\d{3}-\d{5,13}-\d{2}\b")
IBAN_RE = re.compile(r"\bRS\d{2}\s?(?:\d[\s]?){18}\b")
PHONE_RE = re.compile(r"(?:\+381|\b06\d)[\s/-]?\d{2,3}[\s/-]?\d{3,4}[\s/-]?\d{0,4}\b")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def docs(path):
    """Backup format: list of {id, version, updatedAt, data} -> {id: data + _updatedAt}."""
    out = {}
    for o in load(path):
        d = dict(o.get("data") or {})
        d["_updatedAt"] = o.get("updatedAt") or ""
        out[o["id"]] = d
    return out


def git(repo, *args):
    try:
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception:
        return ""


class Report:
    def __init__(self):
        self.items = []  # (severity, section, text)
        self.facts = {}

    def add(self, sev, section, text):
        self.items.append((sev, section, text))

    def count(self, sev):
        return sum(1 for s, _, _ in self.items if s == sev)

    def markdown(self, title):
        lines = [f"# {title}", ""]
        for k, v in self.facts.items():
            lines.append(f"- {k}: {v}")
        lines.append("")
        lines.append(f"**{self.count('PROBLEM')} problems, {self.count('WARNING')} warnings, {self.count('INFO')} notes**")
        for sev in ("PROBLEM", "WARNING", "INFO"):
            rows = [(sec, t) for s, sec, t in self.items if s == sev]
            if not rows:
                continue
            lines += ["", f"## {sev.title()}s", ""]
            cur = None
            for sec, t in rows:
                if sec != cur:
                    lines.append(f"### {sec}")
                    cur = sec
                lines.append(f"- {t}")
        return "\n".join(lines) + "\n"

    def as_json(self):
        return {"facts": self.facts, "problems": self.count("PROBLEM"), "warnings": self.count("WARNING"),
                "items": [{"severity": s, "section": sec, "text": t} for s, sec, t in self.items]}


def eur(x):
    return f"€{x:,.0f}"


def fold(s):
    """lower case without Serbian diacritics, so Savić == Savic."""
    s = (s or "").lower()
    for a, b in (("č", "c"), ("ć", "c"), ("š", "s"), ("ž", "z"), ("đ", "dj")):
        s = s.replace(a, b)
    return s


CAP = r"[A-ZČĆŠŽĐ][a-zčćšžđ]+"


def private_names(texts):
    """Person names in private notes: runs of two or more capitalised words ("Sandra Zmejkoska").
    Quoted account names ("BARIČ HILFE") are left out. Returns (full names, surnames)."""
    full, last = set(), set()
    for p in texts:
        if not p:
            continue
        if not isinstance(p, str):
            p = json.dumps(p, ensure_ascii=False)
        p = re.sub(r'"[^"]*"|\u201c[^\u201d]*\u201d', " ", p)
        for m in re.finditer(rf"\b{CAP}(?:\s+{CAP})+\b", p):
            words = [w for w in m.group(0).split() if fold(w) not in PRIVACY_STOP]
            if len(words) >= 2:
                full.add(" ".join(words))
                if len(words[-1]) >= 4:
                    last.add(words[-1])
    return full, last


def page_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        raw = f.read()
    if path.endswith(".html"):
        raw = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S)
        # keep attribute values (href, title) since they are public too
        attrs = " ".join(re.findall(r'(?:href|title|alt|content)="([^"]*)"', raw))
        raw = html.unescape(re.sub(r"<[^>]+>", " ", raw)) + " " + html.unescape(attrs)
    return raw


def home_numbers(path):
    """The nine money figures on the home page: per box (private, government, combined) total, given, pledged."""
    with open(path, encoding="utf-8") as f:
        h = f.read()
    vals = [float(m) for m in re.findall(r'<span class="m b"[^>]*data-eur="([0-9.]+)"', h)]
    counts = [int(m) for m in re.findall(r'<span class="cnt" data-to="(\d+)"', h)]
    return vals, counts


def run(data, site, live_url=None):
    r = Report()
    out = os.path.join(site, "docs")
    gifts = docs(os.path.join(data, "gifts.json"))
    accounts = docs(os.path.join(data, "accounts.json")) if os.path.exists(os.path.join(data, "accounts.json")) else {}
    recips = docs(os.path.join(data, "recipients.json")) if os.path.exists(os.path.join(data, "recipients.json")) else {}
    pub = load(os.path.join(out, "data", "gifts.json"))
    snap_path = os.path.join(site, "data", "approved_snapshot.json")
    snapshot = load(snap_path) if os.path.exists(snap_path) else {}
    snap_nos = {v.get("no") for v in snapshot.values()}

    by_no = {}
    for gid, g in gifts.items():
        by_no[g.get("recordNo") or gid] = dict(g, _id=gid)
    pub_by_no = {p["no"]: p for p in pub}
    status = {no: (g.get("review") or {}).get("status") for no, g in by_no.items()}

    site_commit = git(site, "log", "-1", "--format=%cI", "--", "docs/data/gifts.json")
    site_sha = git(site, "log", "-1", "--format=%h", "--", "docs/data/gifts.json")
    r.facts["Site branch"] = git(site, "rev-parse", "--abbrev-ref", "HEAD") or "?"
    r.facts["Site data last published"] = f"{site_commit or '?'} ({site_sha or '?'})"
    newest = max((g["_updatedAt"] for g in gifts.values()), default="")
    r.facts["Newest change in working data"] = newest or "?"
    r.facts["Records published"] = len(pub)
    r.facts["Approved in working data"] = sum(1 for s in status.values() if s == "Approved")

    def newer_than_site(g):
        return bool(site_commit) and g["_updatedAt"] > site_commit.replace("+00:00", "Z")

    # ---------------------------------------------------------- 1. which records are public
    sec = "Published records vs approved records"
    for no, p in pub_by_no.items():
        g = by_no.get(no)
        st = status.get(no)
        if not g:
            r.add("PROBLEM", sec, f"{no} is on the site but not in the working data.")
        elif st == "Rejected":
            if newer_than_site(g):
                r.add("INFO", sec, f"{no} was rejected after the last publish; it leaves the site at the next publish.")
            else:
                r.add("PROBLEM", sec, f"{no} is rejected but still on the site.")
        elif st in ("Pending", "Needs edit"):
            if no in snap_nos:
                r.add("INFO", sec, f"{no} is reopened ({st}); the site shows its last approved version, as designed.")
            else:
                r.add("PROBLEM", sec, f"{no} is {st} and was never approved, but is on the site.")
        elif st != "Approved":
            r.add("PROBLEM", sec, f"{no} has review status '{st}' but is on the site.")
    for no, st in sorted(status.items()):
        if st == "Approved" and no not in pub_by_no:
            g = by_no[no]
            if newer_than_site(g):
                r.add("INFO", sec, f"{no} was approved after the last publish; it goes out at the next publish.")
            elif g.get("recipientPrivate"):
                r.add("INFO", sec, f"{no} is approved but held back by the privacy filter (its text names a private family). Reword its description to publish it.")
            else:
                r.add("PROBLEM", sec, f"{no} is approved but missing from the site.")

    # ---------------------------------------------------------- 2. fields match
    sec = "Published values vs working data"
    mism = 0
    for no, p in pub_by_no.items():
        g = by_no.get(no)
        if not g or status.get(no) != "Approved":
            continue
        diffs = []
        pairs = [("amount", g.get("amount"), p.get("amount")),
                 ("currency", (g.get("currency") or "").upper() or None, p.get("currency")),
                 ("giftStage", g.get("giftStage") or "Pledged", p.get("giftStage")),
                 ("sector", g.get("sector") or "Private philanthropy", p.get("sector")),
                 ("donor", g.get("donorName") or "", p.get("donor")),
                 ("date", g.get("referenceDate") or "2026-12-12", p.get("date")),
                 ("valueEstimated", bool(g.get("valueEstimated")), bool(p.get("valueEstimated")))]
        for f, a, b in pairs:
            if a in ("", None) and b in ("", None):
                continue
            try:
                if a is not None and b is not None and float(a) == float(b):
                    continue
            except (TypeError, ValueError):
                pass
            if a != b:
                diffs.append(f"{f} {b!r} on site, {a!r} in data")
        ns_g, ns_p = len(g.get("sources") or []), len(p.get("sources") or [])
        if ns_g != ns_p:
            diffs.append(f"{ns_p} sources on site, {ns_g} in data")
        if diffs:
            mism += 1
            sev = "INFO" if newer_than_site(g) else "WARNING"
            tail = " (changed after the last publish; goes out next publish)" if sev == "INFO" else ""
            r.add(sev, sec, f"{no}: " + "; ".join(diffs) + tail)
        if p.get("amount") not in (None, "") and p.get("currency") and p.get("valueEUR") is None:
            r.add("WARNING", sec, f"{no}: has an amount but no converted value on the site (missing exchange rate?).")
    r.facts["Records whose public fields differ from the data"] = mism

    # ---------------------------------------------------------- 3. totals and double counting
    sec = "Totals and double counting"
    members = defaultdict(list)
    for p in pub:
        if p.get("insideAggregate"):
            members[p["insideAggregate"]].append(p)
    id_to_no = {g["_id"]: no for no, g in by_no.items()}
    for no, g in by_no.items():
        po = g.get("partOf")
        po = id_to_no.get(po, po)  # partOf may hold a record number or a record id
        if po and status.get(no) == "Approved" and no in pub_by_no:
            if po not in pub_by_no:
                if status.get(po) is None:
                    r.add("WARNING", sec, f"{no} is marked as part of {po}, which does not exist.")
                elif status.get(po) == "Rejected":
                    r.add("WARNING", sec, f"{no} is marked as part of {po}, which is rejected; {no} now counts on its own.")
            elif pub_by_no[po].get("valueEUR") is None:
                r.add("INFO", sec, f"{no} is part of {po}, which has no value yet, so {no} counts on its own.")
            elif pub_by_no[no].get("insideAggregate") != po:
                r.add("PROBLEM", sec, f"{no} is part of {po} in the data but the site does not net it out of {po}.")
    for p in pub:
        v, c = p.get("valueEUR"), p.get("countedEUR")
        if v is None:
            continue
        # Same rule as build.apply_overlaps: a Given part always comes off the total; a pledged part
        # comes off only a pledged total (Nathan, 21 Dec). A pledged part of a Given total stays separate.
        mem = [m for m in members.get(p["no"], []) if m.get("valueEUR")
               and (m.get("giftStage") == "Given" or p.get("giftStage") != "Given")]
        if mem:
            expect = max(0.0, v - sum(m["valueEUR"] for m in mem))
            if c is None or abs(c - expect) > 1:
                r.add("PROBLEM", sec, f"{p['no']}: counted {eur(c or 0)} but should be {eur(expect)} after netting out {len(mem)} recorded gifts inside it.")
            if sum(m["valueEUR"] for m in mem) > v + 1:
                r.add("WARNING", sec, f"{p['no']}: the gifts recorded inside this running total ({eur(sum(m['valueEUR'] for m in mem))}) exceed the total itself ({eur(v)}); the running total may be out of date.")
        elif c is not None and abs(c - v) > 1:
            r.add("PROBLEM", sec, f"{p['no']}: counted {eur(c)} differs from its value {eur(v)} although nothing is netted out of it.")

    def tot(rows):
        s = {"given": 0.0, "pledged": 0.0}
        for p in rows:
            if p.get("countedEUR") is not None:
                s["given" if p.get("giftStage") == "Given" else "pledged"] += p["countedEUR"]
        s["total"] = s["given"] + s["pledged"]
        return s
    boxes = [("private sources", [p for p in pub if p.get("sector") != "Government assistance"]),
             ("governments", [p for p in pub if p.get("sector") == "Government assistance"]),
             ("all", pub)]
    expect = []
    for _, rows in boxes:
        s = tot(rows)
        expect += [s["total"], s["given"], s["pledged"]]
    r.facts["Totals from published records (EUR)"] = (
        f"all {eur(expect[6])} (given {eur(expect[7])}, pledged {eur(expect[8])}); "
        f"private {eur(expect[0])}; governments {eur(expect[3])}")
    for lang, path in (("Serbian", os.path.join(out, "index.html")), ("English", os.path.join(out, "en", "index.html"))):
        if not os.path.exists(path):
            r.add("PROBLEM", sec, f"{lang} home page is missing.")
            continue
        shown, counts = home_numbers(path)
        if len(shown) < 9:
            r.add("PROBLEM", sec, f"{lang} home page: expected 9 money figures in the totals boxes, found {len(shown)} (layout changed? update this check).")
            continue
        labels = [f"{b} {k}" for b, _ in boxes for k in ("total", "given", "pledged")]
        for lab, a, b in zip(labels, shown[:9], expect):
            if abs(a - b) > max(2, 0.0005 * b):
                r.add("PROBLEM", sec, f"{lang} home page shows {eur(a)} for {lab}; the published records add up to {eur(b)}.")
        if counts and counts[0] != len(pub):
            r.add("PROBLEM", sec, f"{lang} home page says {counts[0]} records; {len(pub)} are published.")

    # ---------------------------------------------------------- 4. pages exist
    sec = "Record pages"
    for folder, lang in (("zapis", "Serbian"), (os.path.join("en", "record"), "English")):
        have = {os.path.basename(os.path.dirname(x)) for x in glob.glob(os.path.join(out, folder, "*", "index.html"))}
        missing = sorted(set(pub_by_no) - have)
        extra = sorted(have - set(pub_by_no))
        if missing:
            r.add("PROBLEM", sec, f"{len(missing)} published records have no {lang} page: {', '.join(missing[:15])}")
        if extra:
            r.add("PROBLEM", sec, f"{len(extra)} {lang} record pages are for records no longer published: {', '.join(extra[:15])}")

    # ---------------------------------------------------------- 5. privacy
    sec = "Privacy"
    extra_keys = sorted({k for p in pub for k in p} - PUBLIC_KEYS)
    if extra_keys:
        r.add("PROBLEM", sec, f"open-data file has fields that are not on the public list: {', '.join(extra_keys)}")
    files = [f for f in glob.glob(os.path.join(out, "**", "*"), recursive=True)
             if os.path.isfile(f) and f.endswith((".html", ".json", ".csv", ".txt", ".xml"))]
    texts = {os.path.relpath(f, out): page_text(f) for f in files}
    # names of private families and organisers: from recipientPrivate on any record and the private recipients list
    priv_src = [g.get("recipientPrivate") for g in gifts.values()]
    priv_src += [r_.get("privateIdentity") for r_ in recips.values()] + [r_.get("notes") for r_ in recips.values()]
    full, last = private_names(priv_src)
    # a surname that is also in a public donor's name (Nenad Savić, a donor) cannot be told apart: skip it
    public_words = set()
    for p in pub:
        for t in (p.get("donor"), p.get("donorSr")):
            public_words.update(fold(w) for w in re.findall(r"\w+", t or ""))
    cleared_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cleared_names.json")
    cleared = {fold(n) for n in (load(cleared_path).get("names", []) if os.path.exists(cleared_path) else [])}
    last = {t for t in last if fold(t) not in public_words and fold(t) not in cleared}
    folded = {rel: fold(txt) for rel, txt in texts.items()}
    for name in sorted(full):
        rels = sorted(rel for rel, low in folded.items() if fold(name) in low)
        if rels:
            r.add("PROBLEM", sec, f"the full name of a private person from the private notes appears on {len(rels)} public file(s): {', '.join(rels[:5])}.")
    for t in sorted(last):
        hits = []
        for rel, low in folded.items():
            m = re.search(r"\b" + re.escape(fold(t)) + r"\w{0,3}\b", low)
            if m:
                hits.append((rel, low[max(0, m.start() - 60):m.end() + 40].replace("\n", " ")))
        if hits:
            rel = sorted({h[0] for h in hits})
            r.add("WARNING", sec, f"surname '{t}' from a private family's or organiser's details appears on {len(rel)} public file(s), e.g. {rel[0]}: \"…{hits[0][1].strip()}…\". Check whether it names that family.")
    r.facts["Private names checked"] = f"{len(full)} full names, {len(last)} surnames"
    # bank accounts
    priv_accts, org_accts = set(), set()
    for a in accounts.values():
        nums = ACCOUNT_RE.findall(a.get("account") or "") + [re.sub(r"\s", "", x) for x in IBAN_RE.findall(a.get("account") or "")]
        (priv_accts if a.get("privateIndividual") else org_accts).update(nums)
    for rel, txt in texts.items():
        flat = re.sub(r"\s", "", txt)
        for n in priv_accts:
            if n in txt or n in flat:
                r.add("PROBLEM", sec, f"a private individual's account number ({n[:6]}…) appears in {rel}.")
        for n in ACCOUNT_RE.findall(txt) + IBAN_RE.findall(txt):
            r.add("WARNING", sec, f"account number {n.strip()} appears in {rel} (site rule: no account numbers).")
        for e in set(EMAIL_RE.findall(txt)):
            if e.lower() != CONTACT and not e.lower().endswith((".png", ".svg", ".jpg", ".woff2")):
                r.add("WARNING", sec, f"e-mail address {e} appears in {rel}.")
        for ph in set(PHONE_RE.findall(txt)):
            if len(re.sub(r"\D", "", ph)) >= 9:
                r.add("WARNING", sec, f"possible phone number '{ph.strip()}' appears in {rel}.")
    # family records must show only the family code
    for p in pub:
        rec = p.get("recipient") or {}
        if isinstance(rec, dict) and p.get("recipientType") == "Individual":
            for lang in ("en", "sr"):
                if rec.get(lang) and not re.match(r"^(Family|Porodica)\b", rec[lang]) and p["no"] in {n for n, g in by_no.items() if g.get("familyCode") or g.get("recipientPrivate")}:
                    r.add("PROBLEM", sec, f"{p['no']}: recipient of a private family shows '{rec[lang]}' instead of a family code.")

    # ---------------------------------------------------------- 6. freshness
    sec = "Freshness"
    now = datetime.datetime.now(datetime.timezone.utc)
    if site_commit:
        age = now - datetime.datetime.fromisoformat(site_commit)
        r.facts["Hours since last publish"] = round(age.total_seconds() / 3600, 1)
        if age > datetime.timedelta(hours=26):
            r.add("WARNING", sec, f"the site data was last published {age.days} day(s) {age.seconds // 3600} h ago; did the nightly publisher run?")
    stale = [no for no, g in by_no.items() if status.get(no) == "Approved" and newer_than_site(g)]
    if stale:
        r.add("INFO", sec, f"{len(stale)} approved records changed after the last publish; they go out at the next one.")
    log_path = os.path.join(site, "data", "changelog.json")
    if os.path.exists(log_path):
        log = load(log_path)
        last = max((e.get("date", "") for e in log), default="")
        r.facts["Latest change-log day"] = last or "none"

    # ---------------------------------------------------------- 7. live site
    if live_url:
        sec = "Live site"
        url = live_url.rstrip("/") + "/data/gifts.json"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "site-check"}), timeout=30) as resp:
                live = json.loads(resp.read().decode("utf-8"))
            live_nos = {x["no"] for x in live}
            if live_nos != set(pub_by_no):
                r.add("PROBLEM", sec, f"{url} has {len(live_nos)} records; the repository has {len(pub_by_no)} (deploy behind or failed). Differences: {', '.join(sorted(live_nos ^ set(pub_by_no))[:10])}")
            else:
                r.add("INFO", sec, f"{url} matches the repository ({len(live_nos)} records).")
        except Exception as e:
            r.add("INFO", sec, f"could not fetch {url} from here ({type(e).__name__}); compared the repository copy only.")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="backup data folder (gifts.json, accounts.json, recipients.json)")
    ap.add_argument("--site", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--report")
    ap.add_argument("--json")
    ap.add_argument("--live-url")
    args = ap.parse_args()
    try:
        rep = run(args.data, args.site, args.live_url)
    except Exception as e:
        print(f"check could not run: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
    md = rep.markdown("Post-publish site check " + datetime.date.today().isoformat())
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(md)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(rep.as_json(), f, ensure_ascii=False, indent=1)
    print(md)
    sys.exit(1 if rep.count("PROBLEM") else 0)


if __name__ == "__main__":
    main()
