#!/usr/bin/env python3
"""Weekly Auditor for the Ko je dao Bariču / Who gave to Barič tracker.

Reads the private working data (backup format) and the published site, and writes a report for Nathan:
  1. Site vs data: the full post-publish check (checks/check_site.py)
  2. Possible double counting
  3. Stale pledges (Pledged records with no update for a while)
  4. Source registry and article reading
  5. Data quality and the review queue

It never changes records or the site. Each finding is a suggestion for the review desk.

    python3 checks/audit.py --data <backup>/data [--site <site repo>] [--report audit.md] [--today 2026-12-27]
"""
import argparse
import datetime
import json
import os
import re
import sys
from collections import Counter, defaultdict
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_site  # noqa: E402

EVENT = datetime.date(2026, 12, 12)
STALE_WATCH_DAYS = 7    # Pledged and unchanged for a week: list it
STALE_DAYS = 21         # Pledged and unchanged for three weeks: look for evidence it was given (or withdrawn)
REVIEW_WAIT_HOURS = 48  # Pending longer than this: remind
GENERIC = {"donors", "donor", "to", "the", "of", "and", "for", "a", "in", "mixed", "citizens", "companies", "campaign",
           "baric", "barič", "donatori", "za", "i", "u", "na", "mass", "individual", "giving", "account", "racun",
           "srbije", "serbia", "srbija", "red", "cross", "crveni", "krst", "fund", "foundation", "fondacija",
           "humanitarian", "aid", "help", "pomoc", "pomoć", "families", "family", "people", "residents", "affected",
           "victims", "stanovnici", "municipality", "city", "opstina", "grad", "provisional", "authority", "government",
           "ministry", "montenegro", "bosnia", "republika", "srpska", "republic", "singer", "company", "group", "doo",
           "students", "school", "guests", "via", "with", "from", "his", "her", "their", "former", "local", "community",
           "association", "club", "church", "parish", "workers", "employees", "staff", "members", "pupils", "town"}


def eur(x):
    return f"€{x:,.0f}" if x is not None else "no value"


def words(s):
    return {w for w in re.findall(r"\w+", check_site.fold(s)) if len(w) > 2 and w not in GENERIC}


def host(u):
    try:
        h = urlparse(u).netloc.lower()
        return h[4:] if h.startswith("www.") else h
    except Exception:
        return ""


def norm_url(u):
    u = (u or "").strip().lower().split("#")[0].rstrip("/")
    return re.sub(r"^https?://(www\.)?", "", u)


def parse_ts(v):
    if isinstance(v, (int, float)):
        return datetime.datetime.fromtimestamp(v / 1000, datetime.timezone.utc)
    try:
        return datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--site", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--report")
    ap.add_argument("--today")
    ap.add_argument("--live-url")
    args = ap.parse_args()
    now = datetime.datetime.now(datetime.timezone.utc)
    today = datetime.date.fromisoformat(args.today) if args.today else now.date()

    D = lambda f: check_site.docs(os.path.join(args.data, f)) if os.path.exists(os.path.join(args.data, f)) else {}
    gifts, sources, reads, dups = D("gifts.json"), D("sources.json"), D("articleReads.json"), D("dupChecks.json")
    codebook = D("codebook.json")
    pub = check_site.load(os.path.join(args.site, "docs", "data", "gifts.json"))
    pub_by_no = {p["no"]: p for p in pub}
    by_no = {(g.get("recordNo") or gid): dict(g, _id=gid) for gid, g in gifts.items()}
    id_to_no = {g["_id"]: no for no, g in by_no.items()}
    st = lambda g: (g.get("review") or {}).get("status")
    approved = {no: g for no, g in by_no.items() if st(g) == "Approved"}
    val = lambda no: (pub_by_no.get(no) or {}).get("valueEUR")

    out = [f"# Weekly audit, {today.isoformat()}", "",
           f"Working data: {len(gifts)} records ({len(approved)} approved), {len(sources)} sources, {len(reads)} article reads. "
           f"Site: {len(pub)} records published.", "",
           "Every item below is a suggestion for the review desk. The Auditor changes nothing.", ""]
    summary = {}

    # ------------------------------------------------------------------ 1. site vs data
    site = check_site.run(args.data, args.site, args.live_url)
    summary["site problems"] = site.count("PROBLEM")
    out += ["## 1. Site vs data", "",
            f"{site.count('PROBLEM')} problems, {site.count('WARNING')} warnings (full post-publish check).", ""]
    for sev in ("PROBLEM", "WARNING"):
        for _, sec, t in [x for x in site.items if x[0] == sev]:
            out.append(f"- **{sev.title()}** ({sec}): {t}")
    out.append("")

    # ------------------------------------------------------------------ 2. double counting
    out += ["## 2. Possible double counting", ""]
    agg_nos = {no for no, g in approved.items() if check_site_is_agg(g)}
    members = defaultdict(list)
    for no, g in approved.items():
        po = id_to_no.get(g.get("partOf"), g.get("partOf"))
        if po:
            members[po].append(no)
    n2 = 0
    # 2a. same amount, currency and a shared donor word or shared article, not linked
    seen = set()
    nos = sorted(approved)
    linked = lambda a, b: (id_to_no.get(approved[a].get("partOf"), approved[a].get("partOf")) == b or
                           id_to_no.get(approved[b].get("partOf"), approved[b].get("partOf")) == a or
                           any(isinstance(r, dict) and r.get("recordNo") in (a, b) for r in (approved[a].get("relatedRecords") or []) + (approved[b].get("relatedRecords") or [])))
    urls = {no: {norm_url(s.get("url")) for s in (g.get("sources") or []) if s.get("url")} for no, g in approved.items()}
    dw = {no: words(g.get("donorName")) for no, g in approved.items()}
    rw = {no: words(g.get("recipientName")) for no, g in approved.items()}
    lines = []
    by_amt = defaultdict(list)
    for no, g in approved.items():
        if g.get("amount") not in (None, "", 0):
            by_amt[(float(g["amount"]), (g.get("currency") or "").upper())].append(no)
    for (amt, cur), group in by_amt.items():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                if linked(a, b) or (a, b) in seen or not dw[a] or not dw[b]:
                    continue
                overlap = len(dw[a] & dw[b]) / min(len(dw[a]), len(dw[b]))
                if overlap >= 0.5:
                    seen.add((a, b))
                    why = "and the same article" if urls[a] & urls[b] else "different articles"
                    lines.append(f"- {a} and {b}: both {amt:,.0f} {cur}, similar donor names, {why}. {approved[a].get('donorName')} → {approved[a].get('recipientName')} / {approved[b].get('donorName')} → {approved[b].get('recipientName')}")
    # 2b. same donor and same recipient, different records, not linked (could be two gifts, or one gift twice)
    pairs = []
    for i, a in enumerate(nos):
        for b in nos[i + 1:]:
            if (a, b) in seen or linked(a, b) or not dw[a] or not rw[a]:
                continue
            if dw[a] == dw[b] and rw[a] == rw[b] and approved[a].get("donationType") == approved[b].get("donationType"):
                pairs.append(f"- {a} and {b}: same donor and recipient ({approved[a].get('donorName')} → {approved[a].get('recipientName')}), {approved[a].get('giftStage')} {eur(val(a))} / {approved[b].get('giftStage')} {eur(val(b))}. Two gifts, or one reported twice?")
                seen.add((a, b))
    # 2c. gifts to a running total's account that are not marked as part of it
    agg_recips = {}
    for a in agg_nos:
        k = check_site.fold(approved[a].get("recipientName"))
        if k and words(k):  # skip generic recipients such as "Barič residents"
            agg_recips[k] = a
    inside = []
    for no, g in approved.items():
        a = agg_recips.get(check_site.fold(g.get("recipientName")))
        if a and a != no and not g.get("partOf") and no not in agg_nos:
            inside.append(f"- {no} ({g.get('donorName')}, {g.get('giftStage')} {eur(val(no))}) went to {g.get('recipientName')}, whose running total is {a}, but is not marked as part of it: counted twice if the total includes it.")
    # 2d. aggregates whose recorded parts exceed the total, and pledged parts that are not netted
    aggs = []
    for a, mem in sorted(members.items()):
        if a not in approved:
            continue
        av = val(a)
        given = sum(val(m) or 0 for m in mem if approved[m].get("giftStage") == "Given")
        # pledged parts are netted only out of a pledged total (as the build does), so only a Given total can double count them
        pledged = [m for m in mem if approved[m].get("giftStage") != "Given" and val(m)
                   and approved[a].get("giftStage") == "Given"]
        if av is not None and given > av:
            aggs.append(f"- {a}: recorded gifts inside it ({eur(given)}) exceed the running total ({eur(av)}). The total is probably out of date.")
        if pledged:
            aggs.append(f"- {a}: {len(pledged)} pledged gift(s) marked as part of it ({', '.join(sorted(pledged)[:8])}) are counted in full, not netted. If they were already paid into this account they are counted twice.")
        if av is None and mem:
            aggs.append(f"- {a} has no value, so its {len(mem)} part(s) count on their own: fine until it gets a running total.")
    for title, rows in (("Same amount, likely the same gift", lines), ("Same donor and recipient", pairs),
                        ("Gifts to an account that has a running total", inside), ("Running totals", aggs)):
        if rows:
            out += [f"### {title} ({len(rows)})", ""] + rows[:40] + ([f"- … and {len(rows) - 40} more"] if len(rows) > 40 else []) + [""]
            n2 += len(rows)
    if not n2:
        out += ["Nothing found.", ""]
    open_dups = [d for d in dups.values() if d.get("status") == "Open"]
    if open_dups:
        out += [f"{len(open_dups)} duplicate checks Nathan opened are still Open.", ""]
    summary["double counting"] = n2

    # ------------------------------------------------------------------ 3. stale pledges
    out += ["## 3. Pledges with no news", "",
            f"Approved records still Pledged, by days since their last change (watch at {STALE_WATCH_DAYS}, stale at {STALE_DAYS}).", ""]
    rows = []
    for no, g in approved.items():
        if (g.get("giftStage") or "Pledged") != "Pledged":
            continue
        last = parse_ts(g["_updatedAt"]) or now
        ref = datetime.date.fromisoformat(g.get("referenceDate") or EVENT.isoformat())
        days = (today - last.date()).days
        if days >= STALE_WATCH_DAYS or (today - ref).days >= STALE_DAYS:
            rows.append((days, val(no) or 0, no, g, (today - ref).days))
    rows.sort(key=lambda x: (-(x[0] >= STALE_DAYS or x[4] >= STALE_DAYS), -x[1]))
    total_stale = sum(x[1] for x in rows)
    all_pledged = [no for no, g in approved.items() if (g.get("giftStage") or "Pledged") == "Pledged"]
    out.append(f"{len(all_pledged)} approved records are Pledged; {len(rows)} of them ({eur(total_stale)}) have had no change for {STALE_WATCH_DAYS}+ days or were pledged {STALE_DAYS}+ days ago.")
    out.append("")
    for days, v, no, g, age in rows[:40]:
        tag = "STALE" if days >= STALE_DAYS or age >= STALE_DAYS else "watch"
        out.append(f"- [{tag}] {no} {g.get('donorName')} → {g.get('recipientName')}: {eur(v or None)}, pledged {g.get('referenceDate')}, unchanged for {days} days. Look for a payment report from the recipient.")
    if len(rows) > 40:
        out.append(f"- … and {len(rows) - 40} more")
    out.append("")
    summary["stale pledges"] = len(rows)

    # ------------------------------------------------------------------ 4. source registry and reading
    out += ["## 4. Source registry and article reading", ""]
    stc = Counter(s.get("status") for s in sources.values())
    out.append("Registry: " + ", ".join(f"{v} {k}" for k, v in stc.most_common()) + ".")
    cites = Counter()
    outlet_cites = Counter()
    for g in approved.values():
        for s in g.get("sources") or []:
            cites[norm_url(s.get("url"))] += 1
            outlet_cites[s.get("outlet") or host(s.get("url"))] += 1
    rows0, rowsN = [], []
    for sid, s in sources.items():
        if s.get("status") != "Approved":
            continue
        base = norm_url(s.get("url"))
        n = sum(c for u, c in cites.items() if base and (u == base or u.startswith(base + "/") or (host("https://" + base) and host("https://" + u) == host("https://" + base) and "/" not in base)))
        (rows0 if n == 0 else rowsN).append((n, s))
    out += ["", f"Approved sources cited by approved records: {len(rowsN)}; with no citations yet: {len(rows0)}."]
    by_type = Counter(s.get("type") for n, s in rows0)
    if rows0:
        out.append("No-citation sources by type: " + ", ".join(f"{v} {k}" for k, v in by_type.most_common()) + ". Each should either get its own record (campaign pages with running totals), a closer-to-source citation, or be checked less often.")
        for n, s in sorted(rows0, key=lambda x: x[1].get("type") or "")[:25]:
            out.append(f"- {s.get('name')} ({s.get('type')}, checked {s.get('checkEvery')}): {s.get('url')}")
        if len(rows0) > 25:
            out.append(f"- … and {len(rows0) - 25} more")
    out += ["", "Most-cited outlets on approved records: " + ", ".join(f"{k} {v}" for k, v in outlet_cites.most_common(12)) + "."]
    rstat = Counter(r_.get("status") for r_ in reads.values())
    failed_open = [r_ for r_ in reads.values() if r_.get("status") == "FetchFailed" and not r_.get("mergedAt")]
    week_ago = (today - datetime.timedelta(days=7)).isoformat()
    last7 = sum(1 for r_ in reads.values() if (r_.get("readAt") or "")[:10] >= week_ago)
    out += ["", f"Article reads: {len(reads)} in all (" + ", ".join(f"{v} {k}" for k, v in rstat.most_common()) + f"); {last7} read in the last 7 days.",
            f"{len(failed_open)} articles could not be fetched and are not resolved. Nathan's rule is that every article is read: these need another route (archive copy, aggregator copy, or a browser read)."]
    fo = Counter(r_.get("outlet") for r_ in failed_open)
    if fo:
        out.append("Unfetched by outlet: " + ", ".join(f"{k} {v}" for k, v in fo.most_common(10)) + ".")
    unread_cites = 0
    read_urls = {norm_url(r_.get("url")) for r_ in reads.values() if r_.get("status") in ("Merged", "Rejected")}
    for g in approved.values():
        for s in g.get("sources") or []:
            if s.get("url") and norm_url(s["url"]) not in read_urls:
                unread_cites += 1
    out += [f"Citations on approved records with no matching article read on file: {unread_cites} (many are older backfill citations or non-news pages).", ""]
    summary["sources with no citations"] = len(rows0)
    summary["unfetched articles"] = len(failed_open)

    # ------------------------------------------------------------------ 5. data quality and review queue
    out += ["## 5. Data quality and the review queue", ""]
    q = []
    codes = {}
    for cid, c in codebook.items():
        items = c.get("items") or []
        codes[cid] = {i.get("en") for i in items if isinstance(i, dict)}
    field_list = {"donorType": "donorType", "donationType": "donationType", "giftStage": "giftStage", "purpose": "purpose",
                  "stage": "stage", "useOfDonation": "useOfDonation", "verification": "verification",
                  "instanceCategory": "instanceCategory", "finalBeneficiaries": "finalBeneficiaries"}
    bad = defaultdict(list)
    for no, g in approved.items():
        for f, lst in field_list.items():
            v = g.get(f)
            if v and codes.get(lst) and v not in codes[lst]:
                bad[(f, v)].append(no)
    for (f, v), recs in sorted(bad.items(), key=lambda x: -len(x[1])):
        q.append(f"- {f} '{v}' is not in the code list ({len(recs)} records, e.g. {', '.join(recs[:5])}). Add it to the codebook or recode.")
    for no, g in approved.items():
        if g.get("valueEstimated") and not g.get("valuationBasis"):
            q.append(f"- {no}: value is an estimate but has no valuation basis.")
        if g.get("amount") not in (None, "") and not g.get("currency"):
            q.append(f"- {no}: amount without currency.")
        if not g.get("sources"):
            q.append(f"- {no}: no sources.")
        p = pub_by_no.get(no) or {}
        ae, pe = g.get("amountEUR"), p.get("valueEUR")
        if ae and pe and abs(pe - ae) > max(100, 0.08 * ae):
            q.append(f"- {no}: the working data's rough EUR figure {eur(ae)} differs from the site's NBS-rate value {eur(pe)} by {abs(pe - ae) / ae:.0%}. The site figure is the one that counts; the rough figure could be refreshed.")
    pend = []
    for no, g in by_no.items():
        if st(g) in ("Pending", "Needs edit"):
            created = parse_ts((g.get("review") or {}).get("createdAt")) or parse_ts(g["_updatedAt"])
            hrs = (now - created).total_seconds() / 3600 if created else 0
            pend.append((hrs, no, st(g)))
    old = [x for x in pend if x[0] >= REVIEW_WAIT_HOURS]
    out.append(f"Review queue: {len(pend)} records waiting ({len(old)} for more than {REVIEW_WAIT_HOURS} hours" +
               (": " + ", ".join(f"{no} ({st_})" for _, no, st_ in sorted(old, reverse=True)[:15]) if old else "") + ").")
    out.append("")
    out += q[:60] + ([f"- … and {len(q) - 60} more"] if len(q) > 60 else []) or ["No data-quality issues found."]
    out.append("")
    summary["data quality"] = len(q)

    md = "\n".join(out) + "\n"
    head = "Summary: " + "; ".join(f"{k} {v}" for k, v in summary.items()) + "\n\n"
    md = md.replace("\n\n", "\n\n" + head, 1)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(md)
    print(md)


def check_site_is_agg(g):
    return any(str(f).strip().upper().startswith("AGGREGATE") for f in g.get("flags") or [])


if __name__ == "__main__":
    main()
