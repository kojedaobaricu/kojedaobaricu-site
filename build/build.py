# -*- coding: utf-8 -*-
"""Build the public Ko je dao Bariču / Who gave to Barič site.

Usage:
    python3 build/build.py --data <dir with gifts.json, accounts.json> [--out docs] [--today YYYY-MM-DD]

Input files use the private backup format: a list of {id, version, updatedAt, data}.
Only gifts whose review.status is "Approved" are published, and only the public
fields listed in public_gift(). Private fields (recipientPrivate, review notes,
internal flags, account numbers) never reach the output.
"""
import argparse
from urllib.parse import quote
import csv, datetime, html, io, json, os, re, shutil, sys, unicodedata
from collections import defaultdict, Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n import PAGES, T, t, code, RECIPIENT_SR, DONOR_PATTERNS_SR, NORMALIZE

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CONTACT = "kojedaobaricu@gmail.com"
EVENT_DATE = "2026-12-12"
FALLBACK_RSD = {"RSD": 1.0, "EUR": 117.2, "USD": 100.2, "BAM": 117.2 / 1.95583, "CHF": 125.5,
                "GBP": 134.0, "MKD": 1.90, "NOK": 9.9, "SEK": 10.7}
CUR = ("RSD", "EUR", "USD")
esc = html.escape


# ---------------------------------------------------------------- helpers
def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def docs(path):
    """Backup files: list of {id, data}. Returns {id: data}."""
    if not os.path.exists(path):
        return {}
    return {o["id"]: o["data"] for o in load(path)}


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


class FX:
    def __init__(self, path):
        self.rates = {}
        self.source = ""
        if os.path.exists(path):
            d = load(path)
            self.rates = d.get("rates", {})
            self.source = d.get("source", "")
        self.dates = sorted(self.rates)
        self.used_fallback = False

    def rsd_per(self, cur, date):
        """RSD for one unit of cur on date (NBS middle rate; last published rate on or before date)."""
        if cur == "RSD":
            return 1.0, False
        prior = [d for d in self.dates if d <= (date or "9999")]
        for d in reversed(prior or self.dates[:1]):
            r = self.rates[d].get(cur)
            if r:
                return r, False
        if cur in FALLBACK_RSD:
            self.used_fallback = True
            return FALLBACK_RSD[cur], True
        return None, True


def fmt_num(x, lang, dec=0):
    if x is None:
        return ""
    s = f"{x:,.{dec}f}"
    if lang == "sr":
        s = s.replace(",", "\u2009").replace(".", ",").replace("\u2009", ".")
    return s


def fmt_money(x, cur, lang, compact=False, bare=False):
    if x is None:
        return ""
    if bare:
        return fmt_num(round(x), lang)
    if compact and abs(x) >= 1e6:
        if abs(x) >= 1e9:
            v, u = x / 1e9, ("mlrd." if lang == "sr" else "bn")
        else:
            v, u = x / 1e6, ("mil." if lang == "sr" else "m")
        n = fmt_num(v, lang, 2 if v < 10 else 1)
        return f"{n} {u} {cur}" if lang == "sr" else f"{cur} {n}{u}"
    n = fmt_num(round(x), lang)
    return f"{n} {cur}" if lang == "sr" else f"{cur} {n}"


def curlbl(lang):
    return f' <span class="curlbl">({"RSD" if lang == "sr" else "EUR"})</span>'


def money(v, lang, compact=False, bare=False):
    """v = {'RSD':..,'EUR':..,'USD':..}; rendered in the default currency, switchable in JS."""
    if not v or v.get("RSD") is None:
        return ""
    default = "RSD" if lang == "sr" else "EUR"
    attrs = " ".join(f'data-{c.lower()}="{round(v[c], 2)}"' for c in CUR)
    cls = ("m c" if compact else "m") + (" b" if bare else "")
    return f'<span class="{cls}" {attrs}>{esc(fmt_money(v[default], default, lang, compact, bare))}</span>'


def fmt_date(d, lang):
    if not d:
        return ""
    try:
        dt = datetime.date.fromisoformat(d[:10])
    except ValueError:
        return esc(d)
    if lang == "sr":
        return f"{dt.day}. {dt.month}. {dt.year}."
    return dt.strftime("%-d %b %Y")


# ---------------------------------------------------------------- data model
def is_aggregate(g):
    return any(f.strip().upper().startswith("AGGREGATE") for f in g.get("flags", []) or [])


def donor_sr(name):
    out = name
    for a, b in DONOR_PATTERNS_SR:
        out = out.replace(a, b)
    return out


PRIVACY_STOP = {"barič", "baric", "family", "families", "organizer", "named", "never", "publish", "page", "parents",
                "friends", "campaign", "germany", "england", "check", "match", "with", "record", "possibly", "police",
                "officer", "names", "given", "whydonate", "gofundme", "beneficiary", "father", "sons", "from", "the"}


def private_tokens(g):
    p = g.get("recipientPrivate") or ""
    if not isinstance(p, str):
        p = json.dumps(p, ensure_ascii=False)
    toks = set()
    for w in re.findall(r"[A-ZČĆŠŽĐ][\wčćšžđ]{3,}", p):
        if w.lower() not in PRIVACY_STOP:
            toks.add(w.lower())
    return toks


def contains_private(text, toks):
    if not text or not toks:
        return False
    low = text.lower()
    flat = slug(text).replace("-", " ")
    return any(tok in low or slug(tok) in flat.split() for tok in toks)


def public_gift(gid, g, fx, warnings):
    no = g.get("recordNo") or gid
    toks = private_tokens(g)
    rtype = NORMALIZE.get(g.get("recipientType"), g.get("recipientType"))
    rname = g.get("recipientName") or ""
    fam = g.get("familyCode")
    is_family = bool(fam) or "family code" in rname.lower()
    if fam:
        num = str(fam).split()[-1]
        recipient = {"sr": f"{T['family']['sr']} {num}", "en": f"{T['family']['en']} {num}"}
    elif is_family:
        recipient = {"sr": T["family_pending"]["sr"], "en": T["family_pending"]["en"]}
    else:
        recipient = {"en": rname, "sr": g.get("recipientNameSr") or RECIPIENT_SR.get(rname, rname)}

    desc_en, desc_sr = g.get("descriptionEn") or "", g.get("descriptionSr") or ""
    if contains_private(desc_en + " " + desc_sr + " " + (g.get("donorName") or "") + " " + rname, toks) and not fam:
        if contains_private(desc_en + " " + desc_sr + " " + rname, toks):
            warnings.append(f"{no}: description or recipient names a private family; record held back")
            return None

    sources = []
    for s in g.get("sources", []) or []:
        url, head = s.get("url") or "", s.get("headline") or ""
        redacted = contains_private(url + " " + head, toks)
        if redacted:
            warnings.append(f"{no}: source on {s.get('outlet')} names a private family; headline and link withheld")
        sources.append({
            "outlet": s.get("outlet") or "",
            "headline": "" if redacted else head,
            "date": s.get("date") or "",
            "url": "" if redacted else url,
            "archiveUrl": "" if redacted else (s.get("archiveUrl") or ""),
            "withheld": redacted,
        })
    sources.sort(key=lambda s: s["date"] or "9999")

    amount, cur, date = g.get("amount"), (g.get("currency") or "").upper() or None, g.get("referenceDate") or EVENT_DATE
    val = None
    rate, approx = None, False
    if amount not in (None, "") and cur:
        rate, approx = fx.rsd_per(cur, date)
        if rate:
            rsd = float(amount) * rate
            e, _ = fx.rsd_per("EUR", date)
            u, _ = fx.rsd_per("USD", date)
            val = {"RSD": rsd, "EUR": rsd / e, "USD": rsd / u}
        else:
            warnings.append(f"{no}: no exchange rate for {cur}")

    pub = {
        "no": no, "id": gid,
        "donor": g.get("donorName") or "",
        "donorSr": g.get("donorNameSr") or donor_sr(g.get("donorName") or ""),
        "donorType": NORMALIZE.get(g.get("donorType"), g.get("donorType")),
        "donorCountry": g.get("donorCountry"),
        "donorIndustry": g.get("donorIndustry") or g.get("industry"),
        "donorCount": g.get("donorCount"), "donationCount": g.get("donationCount"),
        "sector": g.get("sector") or "Private philanthropy",
        "recipient": recipient, "recipientType": rtype, "isFamily": is_family,
        "finalBeneficiaries": g.get("finalBeneficiaries"),
        "amount": amount, "currency": cur, "value": val, "rate": rate, "rateApprox": approx,
        "valueEstimated": bool(g.get("valueEstimated")),
        "donationType": NORMALIZE.get(g.get("donationType"), g.get("donationType")),
        "inKind": g.get("inKindDescription") or "",
        "giftStage": g.get("giftStage") or "Pledged",
        "purpose": NORMALIZE.get(g.get("purpose"), g.get("purpose")),
        "stage": g.get("stage"),
        "instance": g.get("instanceCategory"), "use": g.get("useOfDonation"),
        "verification": g.get("verification"), "confidence": g.get("confidence"),
        "descEn": desc_en, "descSr": desc_sr or desc_en,
        "date": date, "sources": sources,
        "units": g.get("units") or [],
        "channel": g.get("channel"),
        "valuation": g.get("valuationBasis") or None,
        "related": [r for r in (g.get("relatedRecords") or []) if isinstance(r, dict)],
        "partOf": g.get("partOf"),
        "aggregate": is_aggregate(g),
        "approvedAt": (g.get("review") or {}).get("decidedAt", ""),
    }
    return pub


def apply_overlaps(gifts, overlaps):
    """Net running totals: an aggregate counts only what is not already recorded separately."""
    by_no = {g["no"]: g for g in gifts}
    comps = defaultdict(list)
    for agg, members in overlaps.items():
        for m in members:
            comps[agg].append(m)
    id_to_no = {g["id"]: g["no"] for g in gifts}
    for g in gifts:
        if g.get("partOf"):
            # partOf holds a record number (KDB-0062) or, on newer records, the record id
            comps[id_to_no.get(g["partOf"], g["partOf"])].append(g["no"])
    for g in gifts:
        g["counted"] = g["value"]
        g["components"] = []
    for agg, members in comps.items():
        a = by_no.get(agg)
        if not a or not a["value"]:
            continue
        sub = {c: 0.0 for c in CUR}
        for m in sorted(set(members)):
            c = by_no.get(m)
            if not c:
                continue
            a["components"].append(m)
            c["insideAggregate"] = agg
            # Given parts always come off the total; a pledged part comes off only a pledged
            # total. A pledged part of a given total stays separate until it is paid.
            if c["value"] and (c["giftStage"] == "Given" or a["giftStage"] != "Given"):
                for k in CUR:
                    sub[k] += c["value"][k]
        a["counted"] = {k: max(0.0, a["value"][k] - sub[k]) for k in CUR}


def banner_conf():
    p = os.path.join(HERE, "banner.json")
    conf = load(p) if os.path.exists(p) else {}
    if os.environ.get("KDB_BANNER") is not None:
        conf["image"] = os.environ["KDB_BANNER"]
    return conf


def zero():
    return {c: 0.0 for c in CUR}


def add(acc, v):
    if v:
        for c in CUR:
            acc[c] += v[c]


def summarize(gifts):
    s = {"given": zero(), "pledged": zero(), "total": zero(), "n": len(gifts),
         "nGiven": 0, "nPledged": 0, "unvalued": 0,
         "donors": len({g["donor"] for g in gifts}),
         "sources": sum(len(g["sources"]) for g in gifts)}
    for g in gifts:
        st = "given" if g["giftStage"] == "Given" else "pledged"
        s["n" + st.capitalize()] += 1
        if g["counted"]:
            add(s[st], g["counted"])
            add(s["total"], g["counted"])
        else:
            s["unvalued"] += 1
    return s


# ---------------------------------------------------------------- page shell
NAV = ["home", "records", "fundraisers", "donors", "reports", "methodology", "changes", "contact"]


def href(rel, key, lang, extra=""):
    return rel + PAGES[key][lang] + extra


DATA_UPDATED = ""
SOCIAL = [("Instagram", "https://www.instagram.com/kojedaobaricu/"), ("Facebook", "https://www.facebook.com/kojedaobaricu"),
          ("X", "https://x.com/kojedaobaricu"), ("TikTok", "https://www.tiktok.com/@kojedaobaricu")]


def shell(lang, path, other_path, title, body, updated, fx_note=True, desc=None):
    depth = path.count("/")
    rel = "../" * depth
    other = rel + other_path
    nav = "".join(
        f'<a href="{href(rel, k, lang)}"{" aria-current=page" if PAGES[k][lang] == path else ""}>{esc(t("nav_" + k, lang))}</a>'
        for k in NAV)
    cur_opts = "".join(f'<option value="{c}">{c}</option>' for c in CUR)
    site = t("site_name", lang)
    full_title = site if title == site else f"{title} · {site}"
    description = desc or t("tagline", lang)
    alt_sr = path if lang == "sr" else other_path
    alt_en = path if lang == "en" else other_path
    return f"""<!DOCTYPE html>
<html lang="{'sr-Latn' if lang == 'sr' else 'en'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<link rel="alternate" hreflang="sr-Latn" href="https://kojedaobaricu.com/{alt_sr}">
<link rel="alternate" hreflang="en" href="https://kojedaobaricu.com/{alt_en}">
<link rel="icon" href="{rel}assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{rel}assets/apple-touch-icon.png">
<link rel="stylesheet" href="{rel}assets/style.css">
</head>
<body data-lang="{lang}">
<a class="skip" href="#main">{'Preskoči na sadržaj' if lang == 'sr' else 'Skip to content'}</a>
<header class="top">
  <div class="wrap bar">
    <a class="brand" href="{href(rel, 'home', lang)}"><img src="{rel}assets/logo/logo-{lang}-white.svg" alt="{esc(site)}" width="{201 if lang == 'sr' else 218}" height="40"></a>
  </div>
  <p class="wrap sitedesc"><span>{esc(t('site_desc', lang))}</span></p>
  <div class="wrap navrow">
    <nav class="nav" aria-label="{'Glavni meni' if lang == 'sr' else 'Main'}">{nav}</nav>
    <div class="tools">
      <label class="cur">{esc(t('currency', lang))} <select id="cur" aria-label="{esc(t('currency', lang))}">{cur_opts}</select></label>
      <a class="lang" href="{esc(other)}" hreflang="{'en' if lang == 'sr' else 'sr-Latn'}" lang="{'en' if lang == 'sr' else 'sr-Latn'}">{esc(t('lang_switch', lang))}</a>
    </div>
  </div>
</header>
<main id="main" class="wrap">
{body}
</main>
<footer class="foot">
  <div class="wrap">
    <p>{esc(t('footer', lang))} <a href="mailto:{CONTACT}">{CONTACT}</a></p>
    {f'<p class="muted">{esc(t("fx_note", lang))}</p>' if fx_note else ''}
    {f'<p class="dupd">{esc(t("data_updated", lang))}: <strong>{fmt_dt_serbia(DATA_UPDATED, lang)}</strong></p>' if DATA_UPDATED else ''}
  </div>
</footer>
<script src="{rel}assets/app.js"></script>
</body>
</html>
"""


KOSOVO_RE = re.compile(r">([^<]*)<")
KOSOVO_WORD = re.compile(r"\b(Kosov(?:o|a|u|om))\b(?!\*)(?!\s+(?:i|and)\s+Metohij)")
KOSOVO_NOTE = {
    "sr": "* Ovaj naziv ne prejudicira stavove o statusu i u skladu je sa Rezolucijom Saveta bezbednosti UN 1244/1999 i mišljenjem Međunarodnog suda pravde o proglašenju nezavisnosti Kosova.",
    "en": "* This designation is without prejudice to positions on status, and is in line with UNSCR 1244/1999 and the ICJ Opinion on the Kosovo declaration of independence.",
}


def mark_kosovo(content):
    head, sep, rest = content.partition("<body")
    if not sep:
        return content
    hit = [False]
    def fix(m):
        txt = m.group(1)
        new = KOSOVO_WORD.sub(lambda w: w.group(1) + "*", txt)
        if new != txt:
            hit[0] = True
        return ">" + new + "<"
    rest = KOSOVO_RE.sub(fix, rest)
    if hit[0]:
        lang = "en" if '<html lang="en"' in head else "sr"
        note = KOSOVO_NOTE[lang].replace("Kosova.", "Kosova.").replace("the Kosovo declaration", "the Kosovo declaration")
        rest = rest.replace("</footer>", f'<div class="wrap"><p class="muted small kosnote">{html.escape(note)}</p></div></footer>', 1)
    return head + sep + rest


def write(out, path, content):
    content = mark_kosovo(content)
    full = os.path.join(out, path, "index.html")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


# ---------------------------------------------------------------- fragments
def stage_badge(g, lang):
    cls = "given" if g["giftStage"] == "Given" else "pledged"
    return f'<span class="badge {cls}">{esc(code(g["giftStage"], lang))}</span>'


def donor_name(g, lang):
    return g["donorSr"] if lang == "sr" else g["donor"]


def value_cell(g, lang, bare=False):
    if not g["value"]:
        return f'<span class="muted na" title="{esc(t("no_value_long", lang))}">{esc(t("no_value", lang))}</span>'
    s = f'<span class="vmain">{money(g["value"], lang, bare=bare)}</span>'
    tags = []
    if g["valueEstimated"]:
        tags.append(t("estimated", lang))
    if g["aggregate"]:
        tags.append(t("aggregate_badge", lang))
    if tags:
        s += f'<div class="sub">{esc(" · ".join(tags))}</div>'
    return s


def bar(given, pledged, lang, scale):
    """Two-segment bar: given (series 1) then pledged (series 2)."""
    if scale <= 0:
        return ""
    gw = 100 * given / scale
    pw = 100 * pledged / scale
    return (f'<div class="bar2" role="img" aria-label="{esc(t("given", lang))} / {esc(t("pledged", lang))}">'
            f'<span class="g" style="width:{gw:.2f}%"></span><span class="p" style="width:{pw:.2f}%"></span></div>')


def legend(lang):
    return (f'<p class="legend"><span class="sw g"></span>{esc(t("given_long", lang))}'
            f'<span class="sw p"></span>{esc(t("pledged_long", lang))}</p>')


def citation(s, lang):
    parts = [f'<span class="outlet">{esc(s["outlet"])}</span>']
    if s["headline"]:
        if s["url"]:
            parts.append(f'<a href="{esc(s["url"])}" rel="nofollow noopener" target="_blank">„{esc(s["headline"])}“</a>' if lang == "sr"
                         else f'<a href="{esc(s["url"])}" rel="nofollow noopener" target="_blank">“{esc(s["headline"])}”</a>')
        else:
            parts.append(f'„{esc(s["headline"])}“' if lang == "sr" else f'“{esc(s["headline"])}”')
    elif s["url"]:
        parts.append(f'<a href="{esc(s["url"])}" rel="nofollow noopener" target="_blank">link</a>')
    if s["withheld"]:
        parts.append(f'<span class="muted">({"naslov i link nisu objavljeni jer imenuju porodicu" if lang == "sr" else "headline and link withheld because they name a family"})</span>')
    if s["date"]:
        parts.append(fmt_date(s["date"], lang).rstrip("."))
    links = ""
    if s["archiveUrl"]:
        links = f' <a class="arch" href="{esc(s["archiveUrl"])}" rel="nofollow noopener" target="_blank">[{esc(t("archive", lang))}]</a>'
    elif s["url"]:
        links = f' <a class="arch" href="https://web.archive.org/web/2026*/{esc(s["url"])}" rel="nofollow noopener" target="_blank">[{esc(t("archive_search", lang))}]</a>'
    return "<li>" + ", ".join(parts) + "." + links + "</li>"


def gift_row(g, lang, rel):
    link = href(rel, "record", lang, g["no"] + "/")
    rec = g["recipient"][lang]
    search = " ".join([g["no"], g["donor"], g["donorSr"], rec, g["descEn"], g["descSr"],
                       " ".join(s["outlet"] for s in g["sources"])]).lower()
    v = g["value"]["EUR"] if g["value"] else -1
    return (f'<tr data-q="{esc(search)}" data-sector="{esc(g["sector"])}" data-stage="{esc(g["giftStage"])}" '
            f'data-dtype="{esc(g["donorType"] or "")}" data-purpose="{esc(g["purpose"] or "")}" data-dcountry="{esc(g["donorCountry"] or "")}" data-dontype="{esc(g["donationType"] or "")}" data-date="{esc(g["date"])}" data-v="{v:.2f}">'
            f'<td class="no"><a href="{link}">{esc(g["no"])}</a></td>'
            f'<td data-sort="{esc(donor_name(g, lang))}"><a href="{link}">{esc(donor_name(g, lang))}</a><div class="sub">{esc(code(g["donorType"], lang))}</div></td>'
            f'<td>{esc(rec)}</td>'
            f'<td class="num" data-sort="{f"{v:.2f}" if v >= 0 else ""}">{value_cell(g, lang, bare=True)}</td>'
            f'<td>{stage_badge(g, lang)}</td>'
            f'<td class="nowrap" data-sort="{esc(g["date"])}">{fmt_date(g["date"], lang)}</td></tr>')


def gift_table(gifts, lang, rel, table_id=""):
    head = "".join(f"<th{c}>{esc(t(k, lang))}{curlbl(lang) if k == 'value' else ''}</th>" for k, c in [
        ("record_no", ""), ("donor", ""), ("recipient", ""), ("value", ' class="num"'), ("status", ""), ("date", "")])
    rows = "\n".join(gift_row(g, lang, rel) for g in gifts)
    tid = f' id="{table_id}"' if table_id else ""
    return f'<div class="tablewrap"><table class="gifts"{tid}><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


# ---------------------------------------------------------------- pages
def fmt_dt_serbia(iso, lang):
    if not iso:
        return ""
    try:
        d = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return esc(iso)
    d = d.astimezone(datetime.timezone(datetime.timedelta(hours=1)))
    if lang == "sr":
        return f"{d.day}. {d.month}. {d.year}. u {d:%H:%M} CET"
    return f"{d.day} {d:%b %Y}, {d:%H:%M} CET"


def sr_plural(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def don_word(n, lang):
    if lang == "sr":
        return sr_plural(n, t("donations_one", lang), t("donations_few", lang), t("donations_many", lang))
    return t("donations_one", lang) if n == 1 else t("donations_many", lang)


ICONS = {
    "records": '<path d="M7 3h7l5 5v13H7z" /><path d="M14 3v5h5M10 12h6M10 16h6"/>',
    "share": '<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5V12l6 6"/>',
    "globe": '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.6 2.4 3.8 5.2 3.8 8.5S14.6 18.1 12 20.5M12 3.5C9.4 5.9 8.2 8.7 8.2 12s1.2 6.1 3.8 8.5"/>',
    "sms": '<rect x="7" y="2.5" width="10" height="19" rx="2"/><path d="M10 18.5h4"/><path d="M9.5 7.5h5M9.5 10.5h5M9.5 13.5h3"/>',
    "event": '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/><path d="M12 13.2l1 2 2.2.3-1.6 1.5.4 2.2-2-1-2 1 .4-2.2-1.6-1.5 2.2-.3z"/>',
    "online": '<rect x="3.5" y="4.5" width="17" height="11.5" rx="1.5"/><path d="M2 19.5h20"/><path d="M12 12.6s-3-1.8-3-3.6a1.6 1.6 0 0 1 3-.8 1.6 1.6 0 0 1 3 .8c0 1.8-3 3.6-3 3.6z"/>',
}


def grown(g, d):
    """Share of a record's counted value reached by day d. Records with a published balance
    history (data/history/) follow it; others count in full from their date."""
    h = g.get("history")
    if not h:
        return 1.0 if g["date"] <= d else 0.0
    last = h[-1][1] or 1
    v = 0.0
    for day, val in h:
        if day <= d:
            v = val
    return min(v / last, 1.0)


def load_histories(by_no):
    folder = os.path.join(REPO, "data", "history")
    if not os.path.isdir(folder):
        return
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".json"):
            continue
        hist = load(os.path.join(folder, name))
        g = by_no.get(hist.get("recordNo"))
        if not g or not hist.get("points"):
            continue
        days = {}
        for when, v in sorted(hist["points"]):
            days[when[:10]] = v  # last reading of each day
        g["history"] = sorted(days.items())
        g["historySource"] = hist.get("source")
        g["historyCurrency"] = hist.get("currency") or "RSD"


def growth_svg(gifts, scale, days):
    """Cumulative given (bottom) and pledged (top) per day, as stacked areas; same scale for all boxes."""
    w, h = 300, 90
    pts_g, pts_t = [], []
    n = len(days)
    for i, d in enumerate(days):
        gv = sum(g["counted"]["EUR"] * grown(g, d) for g in gifts if g["counted"] and g["giftStage"] == "Given")
        pv = sum(g["counted"]["EUR"] * grown(g, d) for g in gifts if g["counted"] and g["giftStage"] != "Given")
        x = w * i / (n - 1) if n > 1 else w
        pts_g.append((x, h - h * gv / scale))
        pts_t.append((x, h - h * (gv + pv) / scale))
    f = lambda pts: " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    base = [(w, h), (0, h)]
    top = f(pts_t + pts_g[::-1])
    bot = f(pts_g + base)
    line = f(pts_t)
    return (f'<svg class="growth" viewBox="0 0 {w} {h + 1}" preserveAspectRatio="none" aria-hidden="true">'
            f'<defs><clipPath id="CLIP"><rect class="reveal" x="0" y="-2" width="{w}" height="{h + 4}"/></clipPath></defs>'
            f'<g clip-path="url(#CLIP)"><polygon class="ap" points="{top}"/><polygon class="ag" points="{bot}"/>'
            f'<polyline class="lt" points="{line}"/></g><line class="ax" x1="0" y1="{h}" x2="{w}" y2="{h}"/></svg>')


def page_home(lang, gifts, updated, out, data_updated=""):
    path = PAGES["home"][lang]
    rel = "../" if lang == "en" else ""
    groups = [("private", [g for g in gifts if g["sector"] != "Government assistance"]),
              ("government", [g for g in gifts if g["sector"] == "Government assistance"]),
              ("combined", gifts)]
    sums = {k: summarize(v) for k, v in groups}
    scale = max(s["total"]["EUR"] for s in sums.values()) or 1
    start = datetime.date.fromisoformat(EVENT_DATE)
    end = datetime.date.fromisoformat(max([updated] + [g["date"] for g in gifts]))
    days = [(start + datetime.timedelta(i)).isoformat() for i in range((end - start).days + 1)]
    d0, d1 = fmt_date(days[0], lang).rstrip("."), fmt_date(days[-1], lang).rstrip(".")
    default = "RSD" if lang == "sr" else "EUR"
    cards = []
    for k, gl in groups:
        s = sums[k]
        svg = growth_svg(gl, scale, days).replace("CLIP", "clip-" + k)
        cards.append(f"""<section class="card tbox anim{' combined' if k == 'combined' else ''}">
<button type="button" class="replay" title="{esc(t('replay', lang))}" aria-label="{esc(t('replay', lang))}">&#x21bb;</button>
<h3>{esc(t('box_' + k, lang))}</h3>
<p class="big cnum">{money(s['total'], lang, bare=True)}</p>
<div class="gwrap">{svg}<div class="gaxis"><span>{d0}</span><span>{d1}</span></div></div>
<p class="gl"><span class="sw g"></span>{esc(t('given', lang))} <strong>{money(s['given'], lang, bare=True)}</strong> – {s['nGiven']} {esc(don_word(s['nGiven'], lang))}</p>
<p class="gl"><span class="sw p"></span>{esc(t('pledged', lang))} <strong>{money(s['pledged'], lang, bare=True)}</strong> – {s['nPledged']} {esc(don_word(s['nPledged'], lang))}</p>
<p class="small muted nov">{s['unvalued']} {esc(t('no_value_count', lang))}</p>
<span class="curtag">{default}</span>
</section>""")
    # key numbers
    c, v = sums["combined"], sums["government"]
    share = 100 * c["given"]["EUR"] / c["total"]["EUR"] if c["total"]["EUR"] else 0
    countries = {g["donorCountry"] for g in gifts if g.get("donorCountry") and g["donorCountry"] not in ("Unknown", "Mixed")}
    # SMS and online counts come only from structured fields (units, channel) kept by the agent run
    sms = sms_est = 0
    for g in gifts:
        for x in g.get("units") or []:
            if "sms" in (x.get("kind") or "").lower() and x.get("count"):
                sms += int(x["count"])
                if x.get("estimated"):
                    sms_est += int(x["count"])
    events = sum(1 for g in gifts if (g["instance"] or "").startswith("Event"))
    online = sum(1 for g in gifts if g.get("channel") == "Online")
    def pct(x):
        return ("<1" if 0 < x < 1 else f"{x:.0f}")
    def kn(icon, tone, val, label, to=None, suffix="", sub=""):
        data = f' data-to="{to}" data-suffix="{esc(suffix)}"' if to is not None else ""
        return (f'<section class="card kbox anim tone-{tone}"><button type="button" class="replay" title="{esc(t("replay", lang))}" aria-label="{esc(t("replay", lang))}">&#x21bb;</button>'
                f'<span class="kicon"><svg viewBox="0 0 24 24" aria-hidden="true">{ICONS[icon]}</svg></span>'
                f'<p class="kval"><span class="cnt"{data}>{esc(val)}</span></p><p class="klbl">{esc(label)}{sub}</p></section>')
    nfmt = lambda n: fmt_num(n, lang)
    keys = [
        kn("records", "navy", nfmt(c["n"]), t("kn_records2", lang), c["n"]),
        kn("share", "blue", pct(share) + "%", t("kn_share_given", lang), None if share < 1 else round(share), "%"),
        kn("globe", "teal", nfmt(len(countries)), t("kn_countries", lang), len(countries)),
        kn("sms", "orange", nfmt(sms) + "+", t("kn_sms", lang), sms, "+", (f'<span class="kest">{esc(t("kn_sms_est", lang).format(n=nfmt(sms_est)))}</span>' if sms_est else "")),
        kn("event", "plum", nfmt(events), t("kn_events", lang), events),
        kn("online", "green", nfmt(online), t("kn_online", lang), online),
    ]
    # news feed: newest sources cited on approved gifts
    seen, items = set(), []
    for g in gifts:
        for src in g["sources"]:
            if src["withheld"] or not src["url"] or not src["headline"] or src["url"] in seen:
                continue
            seen.add(src["url"])
            items.append((src["date"] or "", g["approvedAt"] or "", src, g))
    items.sort(key=lambda x: (x[0], x[1]), reverse=True)
    per_gift, picked = {}, []
    for it in items:
        per_gift.setdefault(it[3]["no"], []).append(it)
    for it in items:
        if it[3]["no"] in {x[3]["no"] for x in picked}:
            continue
        picked.append(it)
        if len(picked) == 12:
            break
    news = []
    for date, _, src, g in picked:
        more = len(per_gift[g["no"]]) - 1
        more_txt = (f' · +{more} {sr_plural(more, "članak", "članka", "članaka") if lang == "sr" else ("more article" if more == 1 else "more articles")}' if more > 0 else "")
        news.append(f'<li><span class="nmeta">{esc(src["outlet"])} · {fmt_date(date, lang).rstrip(".")}</span>'
                    f'<a class="nhead" href="{esc(src["url"])}" rel="nofollow noopener" target="_blank">{esc(src["headline"])}</a>'
                    f'<span class="ngift">{esc(t("news_gift", lang))} <a href="{href(rel, "record", lang, g["no"] + "/")}">{esc(g["no"])}</a>: {esc(donor_name(g, lang))}{more_txt}</span></li>')
    hero = f"""<section class="hero">
<h1 class="sr-only">{esc(t('site_name', lang))}?</h1>
<p class="dupd">{esc(t('data_updated', lang))}: <strong>{fmt_dt_serbia(data_updated, lang)}</strong></p>
<p class="note">{esc(t('min_note_a', lang))}<a href="{href(rel, 'contact', lang)}">{esc(t('min_note_link', lang))}</a>.</p>
</section>"""
    body = f"""{hero}
<h2 class="sechead center">{esc(t('total_head', lang))}</h2>
<div class="cards tboxes">{''.join(cards)}</div>
<p class="muted small">{esc(t('agg_note', lang))}</p>
<h2 class="sechead center">{esc(t('key_numbers', lang))}</h2>
<div class="cards kboxes">{''.join(keys)}</div>
<h2 class="sechead">{esc(t('news_head', lang))}</h2>
<ul class="news">{''.join(news)}</ul>
<p><a class="button" href="{href(rel, 'records', lang)}">{esc(t('all_records', lang))} ({len(gifts)}) →</a></p>"""
    other = PAGES["home"]["en" if lang == "sr" else "sr"]
    write(out, path, shell(lang, path, other, t("site_name", lang), body, updated))
    return sums


def options(values, lang, attr, label):
    opts = "".join(f'<option value="{esc(v)}">{esc(code(v, lang))}</option>' for v in values)
    return f'<label>{esc(label)}<select data-filter="{attr}"><option value="">{esc(t("all", lang))}</option>{opts}</select></label>'


def page_records(lang, gifts, updated, out):
    path = PAGES["records"][lang]
    rel = "../" * path.count("/")
    gifts = sorted(gifts, key=lambda g: (g["date"], g["no"]), reverse=True)
    uniq = lambda k: sorted({g[k] for g in gifts if g[k]}, key=lambda v: code(v, lang))
    sort_lbl = ("Sortiraj po", "Najnovije", "Najveći iznos") if lang == "sr" else ("Sort", "Newest", "Largest")
    body = f"""<h1>{esc(t('nav_records', lang))}</h1>
<p class="lead">{esc(t('records_intro', lang))}</p>
<p class="lead"><em>{esc(t('records_ask', lang))}</em></p>
<form class="filters" role="search" onsubmit="return false">
<label class="grow">{esc(t('search', lang))}<input type="search" id="q" placeholder="{esc(t('search_ph', lang))}"></label>
{options(['Given', 'Pledged'], lang, 'stage', t('status', lang))}
{options(uniq('sector'), lang, 'sector', t('sector', lang))}
{options(uniq('donorType'), lang, 'dtype', t('donor_type', lang))}
{options(uniq('purpose'), lang, 'purpose', t('purpose', lang))}
{options(uniq('donorCountry'), lang, 'dcountry', t('donor_country', lang))}
{options(uniq('donationType'), lang, 'dontype', t('donation_type', lang))}
<label>{sort_lbl[0]}<select id="sort"><option value="date">{sort_lbl[1]}</option><option value="v">{sort_lbl[2]}</option></select></label>
</form>
<p class="muted" id="count" data-of="{esc(t('of', lang))}" data-shown="{esc(t('shown', lang))}">{esc(t('shown', lang))} {len(gifts)} {esc(t('of', lang))} {len(gifts)}</p>
{gift_table(gifts, lang, rel, 'records')}
<p class="small">{esc(t('download', lang))}: <a href="{rel}data/gifts.csv">CSV</a> · <a href="{rel}data/gifts.json">JSON</a></p>"""
    other = PAGES["records"]["en" if lang == "sr" else "sr"]
    write(out, path, shell(lang, path, other, t("nav_records", lang), body, updated))


def dl(rows):
    return "<dl class='facts'>" + "".join(f"<dt>{esc(k)}</dt><dd>{v}</dd>" for k, v in rows if v) + "</dl>"


def page_record(lang, g, by_no, by_id, updated, out):
    path = PAGES["record"][lang] + g["no"] + "/"
    rel = "../" * path.count("/")
    other = PAGES["record"]["en" if lang == "sr" else "sr"] + g["no"] + "/"
    orig = ""
    if g["amount"] not in (None, "") and g["currency"]:
        orig = esc(fmt_money(float(g["amount"]), g["currency"], lang))
        if g["currency"] != "RSD" and g["rate"]:
            orig += f' <span class="muted">({esc(t("rate_used", lang))} {fmt_num(g["rate"], lang, 4)} RSD{"*" if g["rateApprox"] else ""})</span>'
    rec = esc(g["recipient"][lang])
    if g["isFamily"]:
        rec += f'<div class="sub">{esc(t("family_note", lang))}</div>'
    rows = [
        (t("donor", lang), esc(donor_name(g, lang))),
        (t("donor_type", lang), esc(code(g["donorType"], lang))),
        (t("donor_country", lang), esc(code(g["donorCountry"], lang))),
        (t("sector", lang), esc(code(g["sector"], lang))),
        (t("recipient", lang), rec),
        (t("recipient_type", lang), esc(code(g["recipientType"], lang))),
        (t("final_benef", lang), esc(code(g["finalBeneficiaries"], lang))),
        (t("value", lang), value_cell(g, lang)),
        (t("amount_orig", lang), orig),
        (t("status", lang), stage_badge(g, lang)),
        (t("donation_type", lang), esc(code(g["donationType"], lang))),
        (t("in_kind", lang), esc(g["inKind"])),
        (t("purpose", lang), esc(code(g["purpose"], lang))),
        (t("support_stage", lang), esc(code(g["stage"], lang))),
        (t("instance", lang), esc(code(g["instance"], lang))),
        (t("use", lang), esc(code(g["use"], lang))),
        (t("verification", lang), esc(code(g["verification"], lang))),
        (t("confidence", lang), esc(code(g["confidence"], lang))),
        (t("date", lang), fmt_date(g["date"], lang)),
    ]
    if g["units"]:
        rows.append((t("units", lang), "<br>".join(
            esc(f'{u.get("count") if u.get("count") is not None else "?"} × {u.get("kind", "")}') for u in g["units"])))
    extra = ""
    if g["aggregate"]:
        comps = ", ".join(f'<a href="{href(rel, "record", lang, c + "/")}">{esc(c)}</a>' for c in g["components"]) or "—"
        extra += (f'<div class="callout"><p>{esc(t("aggregate_rec", lang))} <strong>{money(g["counted"], lang)}</strong>.</p>'
                  f'<p class="small">{esc(t("related", lang))}: {comps}</p></div>')
    if g.get("history"):
        hrows = "".join(f'<tr><td class="nowrap" data-sort="{d}">{fmt_date(d, lang)}</td>'
                        f'<td class="num" data-sort="{v}">{esc(fmt_money(float(v), g["historyCurrency"], lang))}</td></tr>'
                        for d, v in g["history"])
        src = esc(g.get("historySource") or "")
        extra += (f'<h2>{esc(t("hist_head", lang))}</h2><p class="small">{esc(t("hist_intro", lang))} '
                  f'<a href="{src}" rel="noopener" target="_blank">{src.split("//")[-1].split("/")[0]}</a></p>'
                  f'<table class="rep hist"><thead><tr><th>{esc(t("date", lang))}</th><th class="num">{esc(t("hist_balance", lang))}</th></tr></thead>'
                  f'<tbody>{hrows}</tbody></table>')
    if g.get("insideAggregate"):
        a = g["insideAggregate"]
        extra += (f'<div class="callout"><p>' + (
            f'Ova donacija je deo zbirnog iznosa <a href="{href(rel, "record", lang, a + "/")}">{esc(a)}</a> i oduzeta je od njega, da se ne bi računala dvaput.'
            if lang == "sr" else
            f'This donation is part of the running total <a href="{href(rel, "record", lang, a + "/")}">{esc(a)}</a> and is subtracted from it, so it is not counted twice.')
            + "</p></div>")
    if g["valuation"]:
        v = g["valuation"]
        if isinstance(v, str):
            v = {"method": v}
        elif not isinstance(v, dict):
            v = {}
        vb = []
        for k, lbl in [("method", "Method"), ("perUnitRSD", "RSD / unit"), ("rangeRSD", "Range (RSD)"),
                       ("kmEstimate", "km"), ("kmNote", ""), ("ratePerKmRSD", "RSD / km"),
                       ("fuelPriceRSD", "Fuel (RSD / l)"), ("fuelNote", "")]:
            if v.get(k) not in (None, ""):
                val = v[k] if not isinstance(v[k], list) else " – ".join(map(str, v[k]))
                vb.append(f"<li>{esc(lbl + ': ' if lbl else '')}{esc(str(val))}</li>")
        for s in v.get("sources", []) or []:
            vb.append(f'<li><a href="{esc(s)}" rel="nofollow noopener" target="_blank">{esc(s[:80])}</a></li>')
        extra += f'<h2>{esc(t("valuation", lang))}</h2><ul class="small">{"".join(vb)}</ul>'
    if g["related"]:
        rel_items = []
        for r in g["related"]:
            rno = r.get("recordNo") or (by_id.get(r.get("id")) or {}).get("no")
            if rno and rno in by_no:
                rel_items.append(f'<li><a href="{href(rel, "record", lang, rno + "/")}">{esc(rno)}</a> {esc(r.get("relation", ""))}</li>')
        if rel_items:
            extra += f'<h2>{esc(t("related", lang))}</h2><ul>{"".join(rel_items)}</ul>'
    srcs = "".join(citation(s, lang) for s in g["sources"])
    outlets = len({s["outlet"] for s in g["sources"]})
    subj = f'{t("subj_removal", lang)} {g["no"]}'
    body = f"""<p class="crumbs"><a href="{href(rel, 'records', lang)}">← {esc(t('back_records', lang))}</a></p>
<h1><span class="muted">{esc(g['no'])}</span> {esc(donor_name(g, lang))}</h1>
<p class="suggest"><a class="button" href="mailto:{CONTACT}?subject={esc(quote(t('subj_suggest', lang) + ' ' + g['no']))}">✎ {esc(t('suggest_change', lang))}</a></p>
<p class="lead">{esc(g['descSr'] if lang == 'sr' else g['descEn'])}</p>
{extra}
{dl(rows)}
<h2>{esc(t('sources', lang))} <span class="muted small">({len(g['sources'])} · {outlets})</span></h2>
<ol class="cites">{srcs}</ol>
<p class="small"><a href="mailto:{CONTACT}?subject={esc(subj)}">{esc(t('report_this', lang))}</a></p>"""
    write(out, path, shell(lang, path, other, f"{g['no']} {donor_name(g, lang)}", body, updated,
                           desc=g["descSr"] if lang == "sr" else g["descEn"]))


def fundraiser_list(accounts, gifts_by_id):
    out = []
    for aid, a in accounts.items():
        if a.get("privateIndividual"):
            continue  # never publish private individuals' accounts
        if (a.get("status") or "Active") not in ("Active", "Closed"):
            continue
        gs = [gifts_by_id[i] for i in a.get("giftIds", []) or [] if i in gifts_by_id]
        out.append({"id": aid, "slug": slug(aid), "a": a, "gifts": gs, "sum": summarize(gs)})
    out.sort(key=lambda f: (-f["sum"]["total"]["EUR"], -len(f["gifts"]), f["a"].get("owner", "")))
    return out


PLATFORM_RE = re.compile(r"gofundme|whydonate|donacije\.rs|gogetfunding|justgiving|betterplace|globalgiving|donorbox|crowdfund|humanost\.com", re.I)
DONOR_N_RE = re.compile(r"([0-9][0-9,.]*)\+?\s*(?:unique\s+)?(?:donors|payers|contributors|backers)\b", re.I)


CAMPAIGNS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "campaigns.json"), encoding="utf-8"))
CH_LABEL = {
    "bank": ("Bankovni račun", "Bank account"), "fx": ("Devizni račun", "Foreign-currency account"),
    "online": ("Onlajn", "Online"), "card": ("Plaćanje karticom", "Card payment"), "paypal": ("PayPal", "PayPal"),
    "sms": ("SMS", "SMS"), "phone": ("Telefonska linija", "Phone line"), "tv": ("TV apel", "TV appeal"),
    "crowd": ("Platforma za grupno finansiranje", "Crowdfunding platform"), "inperson": ("Prikupljanje uživo", "In-person collection"),
    "church": ("Prilozi u crkvi", "Church collection"), "vipps": ("Vipps/MobilePay", "Vipps/MobilePay"),
    "app": ("Mobilna aplikacija", "Mobile app"), "match": ("Dodatak kompanije", "Company match"),
}


def campaign_name(g, lang):
    c = CAMPAIGNS.get(g["no"])
    return c[lang] if c and c.get(lang) else donor_name(g, lang)


def campaign_channels(g, lang):
    c = CAMPAIGNS.get(g["no"])
    if c is not None:
        chs = c.get("channels") or []
        return ", ".join(CH_LABEL[x][0 if lang == "sr" else 1] for x in chs if x in CH_LABEL)
    return t("ct_" + campaign_type(g), lang)


def is_campaign(g):
    inst = g["instance"] or ""
    return not inst.startswith("Event") and (inst.startswith("Call for donations") or bool(g.get("channel")))


def campaign_type(g):
    text = " ".join((x.get("url") or "") + " " + (x.get("outlet") or "") for x in g["sources"]) + " " + g["descEn"] + " " + g["donor"]
    ch = g.get("channel")
    if PLATFORM_RE.search(text) and ch in (None, "Online", "Mixed"):
        return "crowdfunding"
    return {"Online": "online", "Bank account": "bank", "SMS": "sms", "In person": "inperson", "Mixed": "mixed"}.get(ch, "appeal")


def unique_donors(g):
    if g.get("donorCount") not in (None, ""):
        try:
            return int(g["donorCount"])
        except (TypeError, ValueError):
            pass
    if g.get("donationCount") not in (None, ""):
        return None  # a count of payments is not a count of donors
    m = DONOR_N_RE.search(g["donor"] + " " + g["descEn"])
    if not m:
        return None
    try:
        return int(re.sub(r"[,.]", "", m.group(1)))
    except ValueError:
        return None


def expand_table(table_html, n, lang, limit=25):
    if n <= limit:
        return table_html
    cls = "collapsed" if limit == 25 else f"collapsed collapsed{limit}"
    return (table_html.replace('<table class="', f'<table class="{cls} ', 1).replace("<table>", f'<table class="{cls}">', 1)
            + f'<p class="more"><button type="button" class="button ghost seemore" data-more="{esc(t("see_more", lang))} ({n})" data-less="{esc(t("see_less", lang))}">{esc(t("see_more", lang))} ({n})</button></p>')


def stage_pair(g, lang):
    a = g["value"] and g["giftStage"] == "Given"
    p = g["value"] and g["giftStage"] != "Given"
    return (f'<td class="num" data-sort="{g["value"]["EUR"]:.2f}">{money(g["value"], lang, bare=True)}</td>' if a else '<td class="num" data-sort="">—</td>',
            f'<td class="num" data-sort="{g["value"]["EUR"]:.2f}">{money(g["value"], lang, bare=True)}</td>' if p else '<td class="num" data-sort="">—</td>')


def page_fundraisers(lang, funds, updated, out, gifts=None):
    path = PAGES["fundraisers"][lang]
    rel = "../" * path.count("/")
    gifts = gifts or []
    na = f'<span class="muted na" title="{esc(t("no_value_long", lang))}">{esc(t("no_value", lang))}</span>'
    parts_of = defaultdict(int)
    for g in gifts:
        if g.get("insideAggregate"):
            parts_of[g["insideAggregate"]] += 1
    camps = sorted([g for g in gifts if is_campaign(g)], key=lambda g: (-(g["value"] or {}).get("EUR", -1), g["no"]))
    rows = []
    for g in camps:
        link = href(rel, "record", lang, g["no"] + "/")
        gv, pv = stage_pair(g, lang)
        ud = unique_donors(g)
        chs = campaign_channels(g, lang)
        rows.append(f'<tr><td data-sort="{esc(campaign_name(g, lang))}"><a href="{link}">{esc(campaign_name(g, lang))}</a><div class="sub">{esc(g["no"])}</div></td>'
                    f'<td>{esc(g["recipient"][lang])}</td><td>{esc(chs) if chs else na}</td>'
                    f'<td class="num">{1 + parts_of[g["no"]]}</td>'
                    f'<td class="num" data-sort="{ud if ud is not None else ""}">{fmt_num(ud, lang) if ud is not None else na}</td>{gv}{pv}</tr>')
    head = (f'<tr><th>{esc(t("col_campaign", lang))}</th><th>{esc(t("recipient", lang))}</th><th>{esc(t("col_channels", lang))}</th>'
            f'<th class="num narrow">{esc(t("records_count", lang))}</th><th class="num">{esc(t("col_udonors", lang))}</th>'
            f'<th class="num">{esc(t("given", lang))}{curlbl(lang)}</th><th class="num">{esc(t("pledged", lang))}{curlbl(lang)}</th></tr>')
    camp_tbl = expand_table(f'<div class="tablewrap"><table class="rep camp"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table></div>', len(rows), lang)
    clabel = lambda k: esc(code(k, lang) or ("Nepoznato" if lang == "sr" else "Unknown"))
    rtype_tbl = group_table(gifts, lambda g: [g["recipientType"] or "Unknown"], lang, clabel)
    evs = sorted([g for g in gifts if (g["instance"] or "").startswith("Event")], key=lambda g: (-(g["value"] or {}).get("EUR", -1), g["no"]))
    erows = []
    for g in evs:
        link = href(rel, "record", lang, g["no"] + "/")
        gv, pv = stage_pair(g, lang)
        erows.append(f'<tr><td data-sort="{esc(donor_name(g, lang))}"><a href="{link}">{esc(donor_name(g, lang))}</a><div class="sub">{esc(g["no"])}</div></td>'
                     f'<td>{esc(code(g["instance"], lang))}</td><td>{esc(g["recipient"][lang])}</td>'
                     f'<td class="nowrap" data-sort="{esc(g["date"])}">{fmt_date(g["date"], lang)}</td>{gv}{pv}</tr>')
    ehead = (f'<tr><th>{esc(t("col_event", lang))}</th><th>{esc(t("col_etype", lang))}</th><th>{esc(t("recipient", lang))}</th><th>{esc(t("date", lang))}</th>'
             f'<th class="num">{esc(t("given", lang))}{curlbl(lang)}</th><th class="num">{esc(t("pledged", lang))}{curlbl(lang)}</th></tr>')
    ev_tbl = expand_table(f'<div class="tablewrap"><table class="rep"><thead>{ehead}</thead><tbody>{"".join(erows)}</tbody></table></div>', len(erows), lang)
    accts = "".join(f'<li><a href="{href(rel, "fundraiser", lang, f["slug"] + "/")}">{esc(f["a"].get("owner", ""))}</a> <span class="muted">· {esc(f["a"].get("channel", ""))}</span></li>' for f in funds)
    body = f"""<h1>{esc(t('nav_fundraisers', lang))}</h1>
<p class="lead">{esc(t('recip_intro', lang))}</p>
<section><h2>{esc(t('campaigns_head', lang))}</h2>
<p>{esc(t('fund_intro', lang))} <em>{esc(t('family_anon', lang))}</em></p>
{camp_tbl}</section>
<section><h2>{esc(t('by_recipient_type', lang))}</h2>{rtype_tbl}</section>
<section><h2>{esc(t('events_head', lang))}</h2><p>{esc(t('events_intro', lang))}</p>{ev_tbl}</section>
<section><h2>{esc(t('accounts_head', lang))}</h2><ul class="cols">{accts}</ul></section>"""
    other = PAGES["fundraisers"]["en" if lang == "sr" else "sr"]
    write(out, path, shell(lang, path, other, t("nav_fundraisers", lang), body, updated))


def page_fundraiser(lang, f, updated, out):
    path = PAGES["fundraiser"][lang] + f["slug"] + "/"
    rel = "../" * path.count("/")
    other = PAGES["fundraiser"]["en" if lang == "sr" else "sr"] + f["slug"] + "/"
    a, s = f["a"], f["sum"]
    seen = "".join(f'<li>{esc(x.get("outlet", ""))}: <a href="{esc(x.get("url", ""))}" rel="nofollow noopener" target="_blank">{esc(x.get("url", "")[:90])}</a></li>'
                   for x in a.get("seenIn", []) or [] if x.get("url"))
    facts = dl([(t("fund_owner_type", lang), esc(code(a.get("ownerType"), lang))),
                (t("channel", lang), esc(a.get("channel", ""))),
                (t("country", lang), esc(code(a.get("ownerCountry"), lang))),
                (t("where_seen", lang), f"<ul>{seen}</ul>" if seen else "")])
    if f["gifts"]:
        scale = s["total"]["EUR"] or 1
        g_html = f"""<div class="cards two">
<section class="card"><h2>{esc(t('given', lang))}</h2><p class="big">{money(s['given'], lang, True)}</p><p class="muted">{s['nGiven']} {esc(t('n_gifts', lang))}</p></section>
<section class="card"><h2>{esc(t('pledged', lang))}</h2><p class="big">{money(s['pledged'], lang, True)}</p><p class="muted">{s['nPledged']} {esc(t('n_gifts', lang))}</p></section>
</div>{bar(s['given']['EUR'], s['pledged']['EUR'], lang, scale)}{legend(lang)}
<h2>{esc(t('gifts_through', lang))}</h2>{gift_table(sorted(f['gifts'], key=lambda g: g['date'], reverse=True), lang, rel)}"""
    else:
        g_html = f'<p class="callout">{esc(t("no_gifts_yet", lang))}</p>'
    body = f"""<p class="crumbs"><a href="{href(rel, 'fundraisers', lang)}">← {esc(t('nav_fundraisers', lang))}</a></p>
<h1>{esc(a.get('owner', ''))}</h1>
{facts}
{g_html}"""
    write(out, path, shell(lang, path, other, a.get("owner", ""), body, updated))


def group_table(gifts, key_fn, lang, label_fn, limit=None, sort="value", attrs_fn=None, collapse=None):
    acc = defaultdict(lambda: {"given": zero(), "pledged": zero(), "total": zero(), "n": 0, "first": None})
    for g in gifts:
        for k in key_fn(g):
            a = acc[k]
            a["n"] += 1
            a["first"] = a["first"] or g
            if g["counted"]:
                add(a["given" if g["giftStage"] == "Given" else "pledged"], g["counted"])
                add(a["total"], g["counted"])
    grand = sum(v["total"]["EUR"] for v in acc.values()) or 0
    items = list(acc.items())
    if sort == "count":
        items.sort(key=lambda kv: (-kv[1]["n"], -kv[1]["total"]["EUR"]))
    else:
        items.sort(key=lambda kv: (-kv[1]["total"]["EUR"], -kv[1]["n"]))
    if limit:
        items = items[:limit]
    if not items:
        return ""
    rows = []
    for k, v in items:
        share = 100 * v["total"]["EUR"] / grand if grand else 0
        ra = attrs_fn(v["first"]) if attrs_fn else ""
        rows.append(f'<tr{ra}><td>{label_fn(k)}</td><td class="num">{v["n"]}</td><td class="num">{money(v["given"], lang, bare=True)}</td>'
                    f'<td class="num">{money(v["pledged"], lang, bare=True)}</td><td class="num"><strong>{money(v["total"], lang, bare=True)}</strong></td>'
                    f'<td class="num" data-sort="{share:.4f}">{fmt_num(share, lang, 1)}%</td></tr>')
    head = (f'<tr><th>{esc(t("col_name", lang))}</th><th class="num">{esc(t("records_count", lang))}</th><th class="num">{esc(t("given", lang))}{curlbl(lang)}</th>'
            f'<th class="num">{esc(t("pledged", lang))}{curlbl(lang)}</th><th class="num">{esc(t("announced", lang))}{curlbl(lang)}</th>'
            f'<th class="num">{esc(t("col_pct", lang))}</th></tr>')
    html_t = f'<div class="tablewrap"><table class="rep"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table></div>'
    if collapse:
        html_t = expand_table(html_t, len(rows), lang, collapse)
    return html_t


def report_page(lang, gifts, updated, out, page_key, intro_key, sections, show_legend=True):
    path = PAGES[page_key][lang]
    dlabel = lambda k: esc(donor_sr(k) if lang == "sr" else k)
    clabel = lambda k: esc(code(k, lang) or ("Nepoznato" if lang == "sr" else "Unknown"))
    scopes = [("combined", gifts), ("private", [g for g in gifts if g["sector"] != "Government assistance"]),
              ("government", [g for g in gifts if g["sector"] == "Government assistance"])]
    tabs = "".join(f'<button type="button" role="tab" data-tab="{k}" aria-selected="{"true" if i == 0 else "false"}">{esc(t(k, lang))}</button>'
                   for i, (k, _) in enumerate(scopes))
    panels = []
    for i, (k, gs) in enumerate(scopes):
        secs = []
        for key, field, limit in sections:
            if field == "sector" and k != "combined":
                continue
            if field == "donor":
                da = lambda g: (f' data-dtype="{esc(g["donorType"] or "")}" data-dcountry="{esc(g["donorCountry"] or "")}"'
                                f' data-dind="{esc(g.get("donorIndustry") or "")}"')
                uq = lambda f: sorted({g.get(f) for g in gs if g.get(f)}, key=lambda v: code(v, lang))
                inds = uq("donorIndustry")
                filt = (f'<form class="filters tfilter" onsubmit="return false">{options(uq("donorType"), lang, "dtype", t("donor_type", lang))}'
                        + (options(inds, lang, "dind", t("industry", lang)) if inds else
                           f'<label>{esc(t("industry", lang))}<select disabled><option>{esc(t("no_value", lang))}</option></select></label>')
                        + f'{options(uq("donorCountry"), lang, "dcountry", t("donor_country", lang))}</form>')
                secs.append((key, filt + group_table(gs, lambda g: [g["donor"]], lang, dlabel, None, attrs_fn=da, collapse=limit)))
            elif field == "stage":
                slabel = lambda k: clabel(k) + (f'<div class="sub">{esc(t("stdef_" + k, lang))}</div>' if ("stdef_" + str(k)) in T else "")
                secs.append((key, group_table(gs, lambda g: [g["stage"] or "Unknown"], lang, slabel, limit)))
            else:
                secs.append((key, group_table(gs, lambda g, f=field: [g[f] or "Unknown"], lang, clabel, limit)))
        html_secs = "".join(f"<section><h2>{esc(t(key, lang))}</h2>{tbl}</section>" for key, tbl in secs if tbl)
        panels.append(f'<div role="tabpanel" data-panel="{k}"{"" if i == 0 else " hidden"}>{html_secs}</div>')
    body = f"""<h1>{esc(t('nav_' + page_key, lang))}</h1>
<p class="lead">{esc(t(intro_key, lang))}</p>
<p class="muted small">{esc(t('agg_note', lang))}</p>
<div class="tabs" role="tablist" aria-label="{esc(t('rep_scope', lang))}">{tabs}</div>
{legend(lang) if show_legend else ''}
{''.join(panels)}"""
    other = PAGES[page_key]["en" if lang == "sr" else "sr"]
    write(out, path, shell(lang, path, other, t("nav_" + page_key, lang), body, updated))


def page_donors(lang, gifts, updated, out):
    # unique donors only: collective giving (many donors in one record) is left out
    gifts = [g for g in gifts if g["donorType"] not in ("Mass Individual", "Mixed", "Corporate group")]
    report_page(lang, gifts, updated, out, "donors", "donors_intro", [
        ("top_amount", "donor", 50), ("by_sector", "sector", None),
        ("by_donor_type", "donorType", None), ("by_country", "donorCountry", None)], show_legend=False)


def page_reports(lang, gifts, updated, out):
    report_page(lang, gifts, updated, out, "reports", "rep_intro", [
        ("by_stage", "stage", None), ("by_purpose", "purpose", None), ("by_donation_type", "donationType", None),
        ("by_final", "finalBeneficiaries", None)], show_legend=False)


def page_static(lang, key, updated, out, title_key):
    path = PAGES[key][lang]
    with open(os.path.join(HERE, "content", f"{key}.{lang}.html"), encoding="utf-8") as f:
        body = f.read().replace("{{CONTACT}}", CONTACT)
    other = PAGES[key]["en" if lang == "sr" else "sr"]
    write(out, path, shell(lang, path, other, t(title_key, lang), body, updated))


def page_contact(lang, updated, out):
    path = PAGES["contact"][lang]
    s1, s2 = t("subj_submit", lang), t("subj_removal", lang)
    body = f"""<h1>{esc(t('contact_title', lang))}</h1>
<p class="lead">{esc(t('contact_intro', lang))}</p>
<div class="cards two">
<section class="card"><h2>{esc(t('submit_title', lang))}</h2><p>{esc(t('submit_text', lang))}</p>
<p><a class="button" href="mailto:{CONTACT}?subject={esc(s1)}">{esc(t('write_us', lang))}</a></p></section>
<section class="card"><h2>{esc(t('removal_title', lang))}</h2><p>{esc(t('removal_text', lang))}</p>
<p><a class="button" href="mailto:{CONTACT}?subject={esc(s2)}">{esc(t('write_us', lang))}</a></p></section>
</div>
<p>E-mail: <a href="mailto:{CONTACT}">{CONTACT}</a></p>
<p class="social">{" · ".join(f'<a href="{u}" rel="noopener" target="_blank">{n}</a>' for n, u in SOCIAL)}</p>"""
    other = PAGES["contact"]["en" if lang == "sr" else "sr"]
    write(out, path, shell(lang, path, other, t("contact_title", lang), body, updated))


def page_changes(lang, log, updated, out):
    path = PAGES["changes"][lang]
    rel = "../" * path.count("/")
    link = lambda no: f'<a href="{href(rel, "record", lang, no + "/")}">{esc(no)}</a>'
    items = []
    for e in sorted(log, key=lambda e: e["date"], reverse=True):
        parts = []
        if e.get("launch"):
            parts.append(f"<p>{esc(t('ch_launch', lang))}: {e.get('count', 0)} {esc(t('n_gifts', lang))}.</p>")
        if e.get("added") and not e.get("launch"):
            parts.append(f"<p><strong>{esc(t('ch_added', lang))} ({len(e['added'])}):</strong> {', '.join(link(n) for n in sorted(e['added']))}</p>")
        if e.get("updated"):
            ups = ", ".join(f'{link(u["no"])} <span class="muted">({", ".join(esc(FIELD_LABEL.get(f, {}).get(lang, f)) for f in u["fields"])})</span>' for u in sorted(e["updated"], key=lambda u: u["no"]))
            parts.append(f"<p><strong>{esc(t('ch_updated', lang))} ({len(e['updated'])}):</strong> {ups}</p>")
        if e.get("removed"):
            parts.append(f"<p><strong>{esc(t('ch_removed', lang))} ({len(e['removed'])}):</strong> {', '.join(esc(n) for n in sorted(e['removed']))}</p>")
        items.append(f'<li><h2>{fmt_date(e["date"], lang)}</h2>{"".join(parts)}</li>')
    body = f"""<h1>{esc(t('nav_changes', lang))}</h1>
<p class="lead">{esc(t('ch_intro', lang))}</p>
<ol class="log">{''.join(items)}</ol>"""
    other = PAGES["changes"]["en" if lang == "sr" else "sr"]
    write(out, path, shell(lang, path, other, t("nav_changes", lang), body, updated))


FIELD_LABEL = {
    "giftStage": {"sr": "status", "en": "status"}, "amount": {"sr": "iznos", "en": "amount"},
    "currency": {"sr": "valuta", "en": "currency"}, "donor": {"sr": "donator", "en": "donor"},
    "recipient": {"sr": "primalac", "en": "recipient"}, "sources": {"sr": "izvori", "en": "sources"},
    "descEn": {"sr": "opis", "en": "description"}, "purpose": {"sr": "namena", "en": "purpose"},
}


def diff_log(prev, cur, today, log):
    if prev is None:
        if not any(e.get("launch") for e in log):
            log.append({"date": today, "launch": True, "count": len(cur), "added": sorted(cur)})
        return log
    added = [n for n in cur if n not in prev]
    removed = [n for n in prev if n not in cur]
    updated = []
    for n, g in cur.items():
        p = prev.get(n)
        if not p:
            continue
        fields = [f for f in FIELD_LABEL if json.dumps(p.get(f), sort_keys=True, ensure_ascii=False) != json.dumps(g.get(f), sort_keys=True, ensure_ascii=False)]
        if fields:
            updated.append({"no": n, "fields": fields})
    if not (added or removed or updated):
        return log
    entry = next((e for e in log if e["date"] == today), None)
    if entry is None:
        entry = {"date": today, "added": [], "updated": [], "removed": []}
        log.append(entry)
    entry["added"] = sorted(set(entry.get("added", [])) | set(added))
    entry["removed"] = sorted(set(entry.get("removed", [])) | set(removed))
    ups = {u["no"]: set(u["fields"]) for u in entry.get("updated", [])}
    for u in updated:
        ups.setdefault(u["no"], set()).update(u["fields"])
    entry["updated"] = [{"no": k, "fields": sorted(v)} for k, v in sorted(ups.items())]
    return log


# ---------------------------------------------------------------- public data files
def public_record(g):
    keep = ["no", "donor", "donorSr", "donorType", "donorCountry", "sector", "recipient", "recipientType",
            "finalBeneficiaries", "amount", "currency", "valueEstimated", "donationType", "inKind", "giftStage",
            "purpose", "stage", "instance", "use", "verification", "confidence", "descEn", "descSr", "date",
            "units", "valuation", "aggregate", "components", "insideAggregate"]
    d = {k: g.get(k) for k in keep}
    d["sources"] = [{k: s[k] for k in ("outlet", "headline", "date", "url", "archiveUrl")} for s in g["sources"]]
    for c in CUR:
        d["value" + c] = round(g["value"][c], 2) if g["value"] else None
        d["counted" + c] = round(g["counted"][c], 2) if g["counted"] else None
    return d


def write_data(out, gifts):
    os.makedirs(os.path.join(out, "data"), exist_ok=True)
    recs = [public_record(g) for g in sorted(gifts, key=lambda g: g["no"])]
    with open(os.path.join(out, "data", "gifts.json"), "w", encoding="utf-8") as f:
        json.dump(recs, f, ensure_ascii=False, indent=1)
    cols = ["no", "donor", "donorType", "donorCountry", "sector", "recipient", "recipientType", "finalBeneficiaries",
            "amount", "currency", "valueRSD", "valueEUR", "valueUSD", "countedRSD", "countedEUR", "countedUSD",
            "valueEstimated", "aggregate", "donationType", "inKind", "giftStage", "purpose", "stage", "verification",
            "confidence", "date", "descEn", "descSr", "nSources", "sourceUrls"]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(cols)
    for r in recs:
        row = dict(r, recipient=r["recipient"]["en"], nSources=len(r["sources"]),
                   sourceUrls=" | ".join(s["url"] for s in r["sources"] if s["url"]))
        w.writerow([row.get(c) if row.get(c) is not None else "" for c in cols])
    with open(os.path.join(out, "data", "gifts.csv"), "w", encoding="utf-8-sig", newline="") as f:
        f.write(buf.getvalue())
    return recs


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="folder with gifts.json and accounts.json (backup format)")
    ap.add_argument("--out", default=os.path.join(REPO, "docs"))
    ap.add_argument("--no-fetch", action="store_true", help="skip refreshing data/history/ balance feeds")
    ap.add_argument("--today", default=None)
    args = ap.parse_args()
    today = args.today or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).date().isoformat()

    if not args.no_fetch:
        # best effort: refresh published account balances (kept as stored if the feed is down)
        try:
            import fetch_history
            fetch_history.main()
        except Exception as e:  # never block a publish on this
            print(f"history fetch skipped: {e}", file=sys.stderr)
    raw = docs(os.path.join(args.data, "gifts.json"))
    accounts = docs(os.path.join(args.data, "accounts.json"))
    fx = FX(os.path.join(REPO, "data", "fx", "nbs.json"))
    overlaps = load(os.path.join(HERE, "overlaps.json")) if os.path.exists(os.path.join(HERE, "overlaps.json")) else {}
    overlaps = {k: v for k, v in overlaps.items() if not k.startswith("_")}

    warnings = []
    gifts = []
    # Last approved public version of each record, so that a record reopened for review
    # (Pending / Needs edit) keeps showing its approved version until the update is approved.
    snap_path = os.path.join(REPO, "data", "approved_snapshot.json")
    snapshot = load(snap_path) if os.path.exists(snap_path) else {}
    if not snapshot and os.path.exists(os.path.join(args.out, "data", "gifts.json")):
        snapshot = {}
    new_snap = {}
    held = []
    for gid, g in raw.items():
        status = (g.get("review") or {}).get("status")
        if status == "Approved":
            p = public_gift(gid, g, fx, warnings)
            if p:
                gifts.append(p)
                new_snap[gid] = p
        elif status in ("Pending", "Needs edit") and gid in snapshot:
            p = dict(snapshot[gid])
            p["updatePending"] = True
            gifts.append(p)
            new_snap[gid] = snapshot[gid]
            held.append(p["no"])
    if held:
        warnings.append(f"kept last approved version while an update awaits review: {', '.join(sorted(held))}")
    apply_overlaps(gifts, overlaps)
    global DATA_UPDATED
    data_updated = max((o.get("updatedAt") or "" for o in load(os.path.join(args.data, "gifts.json"))
                        if (o.get("data", {}).get("review") or {}).get("status") == "Approved"), default="")
    DATA_UPDATED = data_updated
    by_no = {g["no"]: g for g in gifts}
    by_id = {g["id"]: g for g in gifts}
    load_histories(by_no)

    # previous published state, for the change log
    out = args.out
    prev_path = os.path.join(out, "data", "gifts.json")
    prev = {r["no"]: r for r in load(prev_path)} if os.path.exists(prev_path) else None
    log_path = os.path.join(REPO, "data", "changelog.json")
    log = load(log_path) if os.path.exists(log_path) else []

    # clean and rebuild output
    if os.path.isdir(out):
        for name in os.listdir(out):
            p = os.path.join(out, name)
            if name in ("CNAME",):
                continue
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(out, exist_ok=True)
    shutil.copytree(os.path.join(HERE, "static"), os.path.join(out, "assets"))
    open(os.path.join(out, ".nojekyll"), "w").close()

    with open(snap_path, "w", encoding="utf-8") as f:
        json.dump({k: {a: b for a, b in v.items() if a not in ("history", "historySource", "historyCurrency")} for k, v in new_snap.items()},
                  f, ensure_ascii=False, indent=0, sort_keys=True)
    recs = write_data(out, gifts)
    log = diff_log(prev, {r["no"]: r for r in recs}, today, log)
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=1)

    funds = fundraiser_list(accounts, by_id)
    for lang in ("sr", "en"):
        page_home(lang, gifts, today, out, data_updated)
        page_records(lang, gifts, today, out)
        for g in gifts:
            page_record(lang, g, by_no, by_id, today, out)
        page_fundraisers(lang, funds, today, out, gifts)
        for f in funds:
            page_fundraiser(lang, f, today, out)
        page_donors(lang, gifts, today, out)
        page_reports(lang, gifts, today, out)
        page_static(lang, "methodology", today, out, "nav_methodology")
        page_changes(lang, log, today, out)
        page_contact(lang, today, out)
    with open(os.path.join(out, "404.html"), "w", encoding="utf-8") as f:
        f.write(shell("sr", "", "en/", "404", "<h1>404</h1><p>Stranica nije pronađena. / Page not found.</p>", today)
                .replace('href="assets/', 'href="/assets/').replace('src="assets/', 'src="/assets/'))
    with open(os.path.join(out, "robots.txt"), "w") as f:
        f.write("User-agent: *\nAllow: /\n")

    summary = summarize(gifts)
    print(json.dumps({"published": len(gifts), "fundraisers": len(funds), "given_EUR": round(summary["given"]["EUR"]),
                      "pledged_EUR": round(summary["pledged"]["EUR"]), "fx_fallback_used": fx.used_fallback,
                      "warnings": warnings}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
