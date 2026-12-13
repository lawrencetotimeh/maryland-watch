#!/usr/bin/env python3
"""Build the Maryland Watch site (PG County Watch) into docs/ for GitHub Pages.

  python3 tools/build.py                      # public build from content/  -> docs/
  python3 tools/build.py --preview DRAFTS     # local preview incl. drafts  -> ../maryland-watch-preview/ (outside the repo)

No network, no database. Vendored: markdown, segno (tools/vendor).
"""
import argparse, datetime, html, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "vendor"))
import markdown  # noqa: E402
import segno  # noqa: E402

E = html.escape
LABELS = {"verified": ("Verified", "chip-verified"), "news": ("News", "chip-news"),
          "our-math": ("Our math", "chip-our-math"), "words": ("In their words", "chip-words"),
          "our-finding": ("Our finding", "chip-finding")}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]


def md(text):
    return markdown.markdown(text or "", extensions=["tables", "sane_lists"])


def chip(label):
    name, cls = LABELS.get(label, (label or "Unlabeled", "chip-news"))
    return f'<span class="chip {cls}">{E(name)}</span>'


def nice_date(d):
    d = str(d)
    if re.fullmatch(r"FY\d{4}", d):
        y = int(d[2:])
        return f"{d} (July {y-1} to June {y})"
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", d)
    if m:
        return f"{MONTHS[int(m[2])-1]} {int(m[3])}, {m[1]}"
    m = re.fullmatch(r"(\d{4})-(\d{2})", d)
    if m:
        return f"{MONTHS[int(m[2])-1]} {m[1]}"
    return d


def money(v):
    v = float(v)
    return f"${v:,.2f}" if round(v % 1, 2) else f"${v:,.0f}"


def days_since(d, today):
    try:
        return (today - datetime.date.fromisoformat(str(d))).days
    except ValueError:
        return None


def qr_svg(url):
    q = segno.make(url, error="m")
    s = q.svg_inline(scale=3, border=2, dark="#0B0C0C")
    return s


class Site:
    def __init__(self, sources, out, preview):
        self.out, self.preview = out, preview
        self.site = json.loads((sources[0] / "site.json").read_text())
        self.today = datetime.date.today()
        self.missions = []
        seen = set()
        for s in sources:
            for f in sorted((s / "missions").glob("*.json")) if (s / "missions").exists() else []:
                m = json.loads(f.read_text())
                if m["id"] in seen:
                    continue
                seen.add(m["id"])
                m["_draft"] = not m.get("public")
                if m["_draft"] and not preview:
                    raise SystemExit(f"Refusing to build: {f} is not public.")
                self.missions.append(m)
        self.missions.sort(key=lambda m: str(m.get("open_since")))  # oldest first = longest open
        self.pages = {}
        for s in reversed(sources):
            for p in (s / "pages").glob("*.md"):
                self.pages[p.stem] = p.read_text()
        self.corrections = json.loads((sources[0] / "corrections.json").read_text())
        self.docdirs = [s / "documents" for s in sources]
        self.base = "https://" + self.site["domain"]

    # ---------- layout ----------
    def layout(self, path, title, body, last_checked=None, desc=""):
        nav = [("/pg-county/", "Missions"), ("/pg-county/documents/", "Documents"),
               ("/pg-county/join/", "How to help"), ("/pg-county/about/", "About and rules"),
               ("/pg-county/corrections/", "Corrections")]
        cur = ' aria-current="page"'
        navh = "".join(f'<li><a href="{h}"{cur if h == path else ""}>{E(t)}</a></li>' for h, t in nav)
        url = self.base + path
        lc = f'<span><strong>Last checked:</strong> {E(nice_date(last_checked))}</span>' if last_checked else ""
        banner = '<div class="draft-banner">PRIVATE PREVIEW. Includes drafts Lawrence has not approved. Do not share.</div>' if self.preview else ""
        robots = '<meta name="robots" content="noindex">' if self.preview else ""
        return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)} | PG County Watch | Maryland Watch</title>
<meta name="description" content="{E(desc or 'Where Prince George&#39;s County money went, and where the paperwork is missing. Independent. Not a government site.')}">
{robots}<link rel="canonical" href="{E(url)}"><link rel="stylesheet" href="/assets/site.css">
<meta property="og:title" content="{E(title)}"><meta property="og:url" content="{E(url)}"><meta property="og:type" content="article">
</head><body>
{banner}<a class="skip" href="#main">Skip to main content</a>
<header class="mw-header"><div class="wrap">
<a class="brand" href="/pg-county/"><span class="b1">MARYLAND WATCH</span><span class="b2">PG County Watch</span></a>
<p class="indep">Independent. Not a government site.</p></div></header>
<div class="flagstrip" aria-hidden="true"></div>
<nav class="mw-nav" aria-label="Main"><div class="wrap"><ul>{navh}</ul></div></nav>
<div class="metabar"><div class="wrap"><span><strong>As of:</strong> {E(nice_date(self.site['as_of']))}</span>{lc}</div></div>
<main id="main"><div class="wrap">
{body}
</div></main>
<footer class="mw-footer"><div class="wrap">
<p><strong>Maryland Watch.</strong> Independent. Not a government site. Questions, not accusations. We don't endorse candidates.</p>
<p>Contact: <a href="mailto:{E(self.site['contact'])}">{E(self.site['contact'])}</a>. Found a mistake? <a href="/pg-county/corrections/">Corrections</a>.</p>
<p>As of {E(nice_date(self.site['as_of']))}. {E(self.site.get('sign_off',''))}</p>
<div class="btn-row no-print"><button class="btn" type="button" data-print hidden>Print or save as PDF</button>
<a class="btn btn-primary" href="{E(self.site['join_url'])}">Become a Gap Closer</a></div>
<div class="qr">{qr_svg(url)}<p>Scan for the live page:<br><strong>{E(url)}</strong><br>Printed copy as of {E(nice_date(self.site['as_of']))}.</p></div>
</div></footer>
<script src="/assets/site.js" defer></script>
</body></html>"""

    def write(self, path, html_text):
        p = self.out / path.lstrip("/")
        if path.endswith("/"):
            p = p / "index.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(html_text, encoding="utf-8")

    def join_band(self, heading="Help close these gaps"):
        return f"""<section class="join-band no-print"><h2>{E(heading)}</h2>
<p>We give you the records requests, contacts and steps. You send them in your own name and share what comes back.</p>
<a class="btn btn-primary" href="{E(self.site['join_url'])}">Become a Gap Closer</a></section>"""

    def page_md(self, name):
        text = self.pages[name]
        fm = re.match(r"^---\n.*?\n---\n", text, re.S)
        return text[fm.end():] if fm else text

    # ---------- pages ----------
    def card(self, m):
        d = days_since(m["open_since"], self.today)
        draft = ' <span class="chip chip-news">Draft</span>' if m.get("_draft") else ""
        return f"""<li class="card"><p class="eyebrow">{E(m['short_name'])}</p>
<span class="chip chip-open">Open gap</span>{draft}
<h3><a href="{m['path']}">{E(m['title'])}</a></h3>
<p class="money num">{money(m['dollars'])}</p>{chip(m['dollars_label'])}
<p class="facts"><span><strong class="num" data-open-since="{E(str(m['open_since']))}">{d:,}</strong> days open</span>
<span>Last checked <strong>{E(nice_date(m['last_checked']))}</strong></span></p></li>"""

    def home(self):
        body = md(self.page_md("home"))
        if self.missions:
            cards = '<h2>Open missions</h2><ul class="cards">' + "".join(self.card(m) for m in self.missions) + "</ul>"
        else:
            cards = ('<h2>First missions: coming soon</h2>'
                     '<p class="lead">We are checking the first 5 missions line by line before they go up. '
                     'Each one is a grant where the public paperwork is missing.</p>'
                     '<p>Sign up now. When your mission opens, we email you your letter (A to E) and a step-by-step PDF within 2 days.</p>'
                     f'<p class="btn-row"><a class="btn btn-primary" href="{E(self.site["join_url"])}">Become a Gap Closer</a></p>')
        body = re.sub(r"<!-- MISSION CARDS.*?-->", cards, body, flags=re.S)
        body = re.sub(r"<!-- JOIN BUTTON.*?-->", self.join_band(), body, flags=re.S)
        self.write("/pg-county/", self.layout("/pg-county/", "Where did the money go?", body))

    def sources_index(self, m):
        return {s.get("id"): s for s in m.get("sources", [])}

    def source_links(self, s):
        parts = []
        if s.get("url") and not s.get("link_needed"):
            parts.append(f'<a href="{E(s["url"])}" rel="noopener">Official link</a>')
        elif s.get("url"):
            parts.append(f'<a href="{E(s["url"])}" rel="noopener">Search page</a> <span class="pending">(exact link coming)</span>')
        else:
            parts.append('<span class="pending">' + ("Article link coming" if s.get("label") == "news" else "Official link coming") + '</span>')
        if s.get("saved_copy"):
            kb = s.get("bytes", 0) / 1e6
            parts.append(f'<a href="{E(s["saved_copy"])}">Our saved copy (PDF, {kb:.1f} MB)</a>')
        return '<span class="links">' + "".join(f"<span>{p}</span>" for p in parts) + "</span>"

    def letters(self, m, req, n):
        vers = req.get("versions", {})
        intro = md(req.get("intro", ""))
        email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", req.get("intro", ""))
        tabs, panels = [], []
        for i, (k, v) in enumerate(sorted(vers.items())):
            text = re.sub(r"^```\w*\n?|\n?```\s*$", "", v.strip())
            subj = re.match(r"Subject:\s*(.*)\n+", text)
            subject, letter_body = (subj[1], text[subj.end():]) if subj else ("Public Information Act request", text)
            pid = f"{m['slug']}-r{n}-{k}"
            bcc = self.site.get("contact", "MarylandWatch@proton.me")
            mailto = "mailto:" + (email[0] if email else "") + "?bcc=" + _q(bcc) + "&subject=" + _q(subject) + "&body=" + _q(letter_body)
            tabs.append(f'<button role="tab" id="{pid}-tab" aria-controls="{pid}" aria-selected="{str(i==0).lower()}">{k}</button>')
            panels.append(f"""<div role="tabpanel" id="{pid}" aria-labelledby="{pid}-tab">
<h4 class="eyebrow">Letter {k}</h4><pre class="letter" id="{pid}-text">Subject: {E(subject)}

{E(letter_body)}</pre>
<div class="btn-row no-print"><button class="btn" type="button" data-copy="{pid}-text">Copy letter</button><span class="copied" aria-live="polite"></span>
<a class="btn" href="{E(mailto)}">Open in email (BCCs Maryland Watch)</a></div></div>""")
        return f"""<section class="request" data-letters><h3>{E(req['title'])}</h3>
<div class="sendto">{intro}</div>
<p>Send the version that matches the letter in your welcome email. <strong>BCC {E(self.site.get("contact","MarylandWatch@proton.me"))} every time.</strong> The "Open in email" button adds it for you. If you copy the letter, add the BCC yourself.</p>
<div class="tabs" role="tablist" aria-label="Letter versions" hidden>{''.join(tabs)}</div>
{''.join(panels)}</section>"""

    def mission(self, m):
        d = days_since(m["open_since"], self.today)
        src = self.sources_index(m)
        cents = "1" if round(float(m["dollars"]) % 1, 2) else "0"
        how = ""
        if m["dollars_label"] == "our-math":
            note = next((s.get("note") for s in m.get("sources", []) if s.get("label") == "our-math"), "")
            if note:
                how = f'<p class="what"><strong>How we got this number:</strong> {E(note)}</p>'
        who = "".join(f"<li>{E(w['name'])}</li>" for w in m.get("who_can_close", []))
        if m.get("their_side_status") == "not-asked":
            side = "<p>We haven't asked yet. When we do, we'll post the date here, and their answer in full when it comes.</p>"
        else:
            ts = m.get("their_side", "")
            lab = "news" if re.search(r"WUSA9|WJLA|Banner|Patch|WTOP|Post|NBC|Fox|ABC|CBS", ts) else "words"
            note = "<p>As reported in the news. We have not received a statement from them directly.</p>" if lab == "news" else ""
            side = f"<p>{E(ts)}</p><p>{chip(lab)}</p>{note}"
        rel = ""
        for r in m.get("related", []):
            rd = days_since(r["open_since"], self.today)
            amt = f'<p><strong class="num">{money(r["dollars"])}</strong> {chip(r.get("dollars_label"))}</p>' if r.get("dollars") else ""
            rwho = "".join(f"<li>{E(w)}</li>" for w in r.get("who_can_close", []))
            rts = E(r.get("their_side", ""))
            rel += (f'<section class="related-gap"><h3>{E(r["title"])}</h3>'
                    f'<p class="meta"><strong class="num">{rd:,}</strong> days open (since {E(r.get("open_since_label") or nice_date(r["open_since"]))})</p>'
                    f'{amt}<p>{E(r.get("what_is_missing",""))}</p>'
                    f'<p><strong>Who can close it:</strong></p><ul class="who">{rwho}</ul>'
                    f'<p><strong>What would fix it:</strong> {E(r.get("fix",""))}</p>'
                    f'<p><strong>Their side:</strong> {rts}</p></section>')
        if rel:
            rel = f'<h2>More gaps in this mission</h2>{rel}'
        charged = '<p class="charged">We are asking for the records, not accusing anyone.</p>' if m.get("nobody_charged") else ""
        tl = ""
        for e in sorted(m.get("timeline", []), key=lambda e: _sortkey(e["date"]), reverse=True):
            s = src.get(e.get("source"), {})
            link = s.get("saved_copy") or (s.get("url") if not s.get("link_needed") else None)
            sl = f' <a href="{E(link)}">{E(s.get("title","Source"))}</a>' if link else (f' <span class="pending">{E(s.get("title",""))}</span>' if s else "")
            tl += f'<li><span class="when">{E(nice_date(e["date"]))}</span>{E(e["text"])} {chip(e.get("label"))}<span class="src"><br>Source:{sl}</span></li>'
        rec = ""
        for s in m.get("sources", []):
            meta = " · ".join(x for x in [s.get("publisher"), nice_date(s["date"]) if s.get("date") else None] if x)
            note = f'<span class="meta">{E(s["note"])}</span>' if s.get("note") else ""
            rec += f'<li>{chip(s.get("label"))}<span class="title">{E(s["title"])}</span><span class="meta">{E(meta)}</span>{note}{self.source_links(s)}</li>'
        lst = lambda xs: "<ul>" + "".join(f"<li>{E(x)}</li>" for x in xs) + "</ul>" if xs else "<p>None listed.</p>"
        watch = f"<h3>On our watch list</h3>{lst(m.get('watch_items') or ([m['watch']] if m.get('watch') else []))}" if (m.get("watch_items") or m.get("watch")) else ""
        bl = m.get("benefit_ledger") or {}
        bl_rows = "".join(f"<tr><th scope=row>{E(k)}</th><td>{E(_clean(bl[key]))}</td></tr>" for key, k in
                          [("people_get", "What people get"), ("county_gets", "What the county gets"),
                           ("org_gets", "What the group gets"), ("who_pays", "Who pays")] if bl.get(key))
        ledger = f'<h2>Who gets what</h2><div class="table-wrap"><table>{bl_rows}</table></div>' if bl_rows else ""
        reqs = "".join(self.letters(m, r, i + 1) for i, r in enumerate(m.get("requests", [])))
        follow = re.sub(r"^```\w*\n?|\n?```\s*$", "", (m.get("follow_up") or "").strip())
        draft = ' <span class="chip chip-news">Draft</span>' if m.get("_draft") else ""
        body = f"""<p class="eyebrow">{E(m['short_name'])}</p>
<div class="status-row"><span class="chip chip-open">Open gap</span>{draft}
<span><strong class="num" data-open-since="{E(str(m['open_since']))}">{d:,}</strong> days open (since {E(m.get('open_since_label') or nice_date(m['open_since']))})</span></div>
<h1>{E(m['title'])}</h1>
<div class="bignum"><div class="amount num"><span class="screen-only" aria-hidden="true" data-countup="{m['dollars']}" data-cents="{cents}">{money(m['dollars'])}</span><span class="print-only">{money(m['dollars'])}</span><span class="sr-only">{money(m['dollars'])}</span></div>
<p>{chip(m['dollars_label'])}</p>{how}</div>
<h2>What's missing</h2><p class="lead">{E(m['what_is_missing'])}</p>
{self.affects(m)}
<h3>Who can close it</h3><ul class="who">{who}</ul>
<h3>What would fix it</h3><p>{E(m.get('fix',''))}</p>
<h3>The rule</h3><p>{E(m.get('legal_power',''))}</p>
<section class="their-side"><h2>Their side</h2>{side}</section>
{charged}
{rel}
<h2>Timeline</h2><ol class="timeline">{tl}</ol>
<h2>What we already checked</h2>{lst(m.get('checked'))}
<h2>What is still missing</h2>{lst(m.get('missing'))}
<h2>What would close this gap</h2>{lst(m.get('would_close'))}
<p>A gap closes only when the paperwork is in hand. A promise doesn't close it.</p>{watch}
{self.at_stake(m)}
{ledger}
<h2>Receipts</h2><ul class="receipts">{rec}</ul>
<h2 id="help">How to help on this mission</h2>
<div class="box">{md(m.get('steps',''))}</div>
{reqs}
<section class="request"><h3>Day 31: follow-up letter if you get no answer</h3><p>Reply to your original email so the agency sees the first request, and BCC {E(self.site.get("contact","MarylandWatch@proton.me"))}.</p><pre class="letter">{E(follow)}</pre></section>
{self.join_band('Take this mission')}"""
        self.write(m["path"], self.layout(m["path"], m["short_name"], body, m.get("last_checked"), m["title"]))

    def affects(self, m):
        im = m.get("impact") or {}
        if not im.get("affects"):
            return ""
        return "<h2>Who it affects</h2><ul>" + "".join(f"<li>{E(x)}</li>" for x in im["affects"]) + "</ul>"

    def at_stake(self, m):
        im = m.get("impact") or {}
        if not (im.get("at_stake") or im.get("recover")):
            return ""
        rows = "".join(f'<li><span class="stake-amt num">{money(a["amount"])}</span> {chip(a.get("label"))}<br>{E(a["what"])}</li>' for a in im.get("at_stake", []))
        rec = "".join(f'<li><strong>{E(r["who"])}.</strong> {E(r["how"])}</li>' for r in im.get("recover", []))
        first = f'<p><strong>First step:</strong> {E(im["before_recovery"])}</p>' if im.get("before_recovery") else ""
        return f"""<section class="stake"><h2>If this gap can't be closed</h2>
<p>{E(im.get("note_all",""))}</p>
<h3>What's at stake</h3><ul class="stake-list">{rows}</ul>
<h3>Who could ask for money back, and how</h3><ul>{rec}</ul>{first}</section>"""

    def documents(self):
        rows, seen = [], {}
        for m in self.missions:
            for s in m.get("sources", []):
                key = s.get("id") or s["title"]
                seen.setdefault(key, (s, []))[1].append(m)
        for key, (s, ms) in sorted(seen.items(), key=lambda kv: kv[1][0]["title"]):
            used = ", ".join(f'<a href="{x["path"]}">{E(x["short_name"])}</a>' for x in ms)
            rows.append(f'<li>{chip(s.get("label"))}<span class="title">{E(s["title"])}</span>'
                        f'<span class="meta">{E(s.get("publisher",""))}{" · " + E(nice_date(s["date"])) if s.get("date") else ""}</span>'
                        f'{self.source_links(s)}<span class="meta">Cited in: {used}</span></li>')
        body = ("<h1>Documents</h1><p class=\"lead\">Every record our mission pages cite. We link the official copy and keep our own saved copy so records can't quietly disappear.</p>"
                + ("<ul class=\"receipts\">" + "".join(rows) + "</ul>" if rows else "<p>Documents appear here when the first missions go up.</p>"))
        self.write("/pg-county/documents/", self.layout("/pg-county/documents/", "Documents", body))

    def simple(self, name, path, title):
        body = md(self.page_md(name))
        body = re.sub(r"<!-- JOIN BUTTON.*?-->", f'<p class="btn-row"><a class="btn btn-primary" href="{E(self.site["join_url"])}">Sign up</a></p>', body, flags=re.S)
        if name == "corrections":
            if self.corrections:
                rows = "".join(f'<tr><td class="num">{E(nice_date(c["date"]))}</td><td>{E(c["page"])}</td><td>{E(c["what_we_said"])}</td><td>{E(c["whats_right"])}</td><td><a href="{E(c["record_url"])}">Record</a></td></tr>' for c in self.corrections)
                log = f'<div class="table-wrap"><table><tr><th>Date</th><th>Page</th><th>What we said</th><th>What is right</th><th>Record</th></tr>{rows}</table></div>'
            else:
                log = "<p><strong>No corrections yet.</strong></p>"
            body = re.sub(r"<!-- CORRECTIONS LOG.*?-->", log, body, flags=re.S)
        body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
        self.write(path, self.layout(path, title, body))

    def build(self):
        if self.out.exists():
            try:
                shutil.rmtree(self.out)
            except PermissionError:
                print("Note: could not clear the old build; overwriting in place.")
        self.out.mkdir(parents=True, exist_ok=True)
        shutil.copytree(ROOT / "assets", self.out / "assets", dirs_exist_ok=True)
        docs_out = self.out / "pg-county" / "documents"
        docs_out.mkdir(parents=True, exist_ok=True)
        for dd in self.docdirs:
            for p in dd.glob("*.pdf") if dd.exists() else []:
                shutil.copy2(p, docs_out / p.name)
        self.home()
        for m in self.missions:
            self.mission(m)
        self.documents()
        self.simple("join", "/pg-county/join/", "Become a Gap Closer")
        self.simple("about", "/pg-county/about/", "About and rules")
        self.simple("corrections", "/pg-county/corrections/", "Corrections")
        (self.out / "index.html").write_text('<!doctype html><meta charset="utf-8"><title>Maryland Watch</title><meta http-equiv="refresh" content="0; url=/pg-county/"><link rel="canonical" href="/pg-county/"><a href="/pg-county/">PG County Watch</a>')
        self.write("/404.html", self.layout("/404.html", "Page not found", '<h1>Page not found</h1><p>That page doesn\'t exist or has moved.</p><p><a href="/pg-county/">Go to PG County Watch</a></p>'))
        if not self.preview:
            (self.out / "CNAME").write_text(self.site["domain"] + "\n")
            (self.out / ".nojekyll").write_text("")
            (self.out / "robots.txt").write_text("User-agent: *\nAllow: /\n")
        print(f"Built {len(self.missions)} mission(s) into {self.out}")


def _q(s):
    from urllib.parse import quote
    return quote(s, safe="")


def _clean(s):
    s = str(s).replace("unknown; mission task", "unknown, and finding out is part of the mission")
    s = s.replace("; mission task", ". Finding out is part of the mission.")
    return s[:1].upper() + s[1:]


def _sortkey(d):
    d = str(d)
    if re.fullmatch(r"FY\d{4}", d):
        return f"{d[2:]}-06-30"  # payments known only by fiscal year sort at its end
    return d + ("-15" if re.fullmatch(r"\d{4}-\d{2}", d) else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", metavar="DRAFTS_DIR", help="also include drafts (local only)")
    a = ap.parse_args()
    content = ROOT / "content"
    if a.preview:
        Site([Path(a.preview), content], ROOT.parent / "maryland-watch-preview", True).build()  # outside the repo on purpose
    else:
        Site([content], ROOT / "docs", False).build()


if __name__ == "__main__":
    main()
