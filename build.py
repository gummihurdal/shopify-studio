#!/usr/bin/env python3
"""Build the site: site.json + content/*.json + src/ -> docs/ (the folder GitHub Pages serves).

    python3 build.py

Standard library only. Texts live in content/<lang>.json, everything that is one fact for both
languages (name, prices, contact, legal details, launch switch) lives in site.json.

Until "launch" is true every page tells search engines not to list it. The build refuses to
launch while the contact address or the company details for the imprint are missing.
"""
from __future__ import annotations

import gzip
import hashlib
import html
import json
import math
import re
import shutil
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT = ROOT / "docs"
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
TEXT = {code: json.loads((ROOT / "content" / f"{code}.json").read_text(encoding="utf-8")) for code in ("en", "de")}
FIT_FILE = ROOT / "content" / "fit.json"
FIT = json.loads(FIT_FILE.read_text(encoding="utf-8")) if FIT_FILE.exists() else {}
BASE = SITE["base_url"].rstrip("/") + "/"
BASE_PATH = urlparse(BASE).path or "/"
HOME = {"en": "", "de": "de/"}
MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(),
}
# Headline widths when content/fit.json is missing (tools/check.mjs fit writes the measured ones).
FIT_DEFAULT = {"wide": {"w1": 125, "w2": 100, "k": 9.0}, "narrow": {"w1": 92, "w2": 75, "k": 11.5}}

# Product silhouettes of the shop sketch. p-a = body, p-b = accent, p-c = ink, p-d = label; p-sa / p-sc are strokes.
# The classes stand alone on purpose: a drawing is shown through <use>, where a selector with an ancestor never matches.
SHAPES = {
    "jar": '<rect class="p-b" x="34" y="30" width="52" height="14" rx="3"/><rect class="p-a" x="30" y="44" width="60" height="50" rx="9"/><rect class="p-d" x="42" y="60" width="36" height="18" rx="2"/>',
    "bottle": '<rect class="p-b" x="53" y="12" width="14" height="18" rx="6"/><rect class="p-c" x="49" y="30" width="22" height="9" rx="2"/><rect class="p-a" x="39" y="39" width="42" height="62" rx="9"/><rect class="p-d" x="48" y="58" width="24" height="24" rx="2"/>',
    "tube": '<rect class="p-c" x="37" y="16" width="46" height="9" rx="2"/><path class="p-a" d="M39 25h42l-7 66H46z"/><rect class="p-b" x="47" y="91" width="26" height="12" rx="2"/>',
    "bag": '<rect class="p-c" x="35" y="18" width="50" height="13" rx="2"/><path class="p-a" d="M35 31h50v67a5 5 0 0 1-5 5H40a5 5 0 0 1-5-5z"/><circle class="p-b" cx="60" cy="66" r="15"/>',
    "bag2": '<rect class="p-c" x="39" y="26" width="42" height="11" rx="2"/><path class="p-a" d="M39 37h42v61a5 5 0 0 1-5 5H44a5 5 0 0 1-5-5z"/><rect class="p-b" x="48" y="56" width="24" height="24" rx="2"/>',
    "tin": '<rect class="p-b" x="34" y="22" width="52" height="14" rx="3"/><rect class="p-a" x="37" y="36" width="46" height="66" rx="4"/><rect class="p-d" x="37" y="58" width="46" height="16"/>',
    "mug": '<path class="p-sa" d="M78 52h6a13 13 0 0 1 0 26h-6"/><path class="p-a" d="M32 38h48v46a14 14 0 0 1-14 14H46a14 14 0 0 1-14-14z"/><rect class="p-b" x="32" y="38" width="48" height="7"/>',
    "vase": '<path class="p-a" d="M51 22h18v13c0 9 17 17 17 39 0 19-11 29-26 29S34 93 34 74c0-22 17-30 17-39z"/><rect class="p-b" x="49" y="16" width="22" height="8" rx="2"/>',
    "bowl": '<path class="p-a" d="M20 52h80c0 27-17 42-40 42S20 79 20 52z"/><rect class="p-b" x="18" y="46" width="84" height="8" rx="4"/><rect class="p-c" x="47" y="94" width="26" height="7" rx="2"/>',
    "tee": '<path class="p-a" d="M44 24 20 37l9 18 11-6v53h40V49l11 6 9-18-24-13c-2 8-8 12-16 12s-14-4-16-12z"/><rect class="p-b" x="65" y="54" width="9" height="9"/>',
    "tote": '<path class="p-sc" d="M45 52V38a15 15 0 0 1 30 0v14"/><rect class="p-a" x="30" y="50" width="60" height="52" rx="3"/><rect class="p-b" x="49" y="66" width="22" height="22"/>',
    "beanie": '<circle class="p-c" cx="60" cy="24" r="8"/><path class="p-a" d="M29 78c0-31 13-48 31-48s31 17 31 48z"/><rect class="p-b" x="24" y="74" width="72" height="20" rx="5"/>',
}
TAG = '<svg class="mark__tag" viewBox="0 0 26 18" aria-hidden="true"><path class="mark__body" d="M0 9 8 0h18v18H8z"/><circle class="mark__hole" cx="9" cy="9" r="2.3"/></svg>'
LOCK = '<svg viewBox="0 0 12 14" width="10" height="12" aria-hidden="true"><path fill="currentColor" d="M3 6V4a3 3 0 0 1 6 0v2h1a1 1 0 0 1 1 1v6a1 1 0 0 1-1 1H2a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1zm1.5 0h3V4a1.5 1.5 0 0 0-3 0z"/></svg>'


def e(s) -> str:
    return html.escape(str(s), quote=True)


def money(n: int, lang: str) -> str:
    s = f"{n:,}"
    return "CHF " + (s if lang == "en" else s.replace(",", "’"))


def nice_date(iso: str, lang: str) -> str:
    d = date.fromisoformat(iso)
    month = MONTHS[lang][d.month - 1]
    return f"{d.day} {month} {d.year}" if lang == "en" else f"{d.day}. {month} {d.year}"


def fill(text: str, lang: str) -> str:
    """Put the facts of site.json into a text: {chf:key}, {host}, {updated}."""
    text = re.sub(r"\{chf:(\w+)\}", lambda m: money(SITE["prices"][m.group(1)], lang), text)
    return text.replace("{host}", SITE["work"]["host"]).replace("{updated}", nice_date(SITE["updated"], lang))


def linked(text: str) -> str:
    """Escaped text in which a plain web address becomes a link."""
    return re.sub(r"(https://[^\s<]+)", lambda m: f'<a class="link" href="{m.group(1)}" rel="noopener">{m.group(1)}</a>', e(text))


def sentences(text: str) -> str:
    """A headline of the sketch, one sentence a line."""
    return "".join(f"<span>{e(x.strip())}</span> " for x in re.findall(r"[^.!?]+[.!?]?", text) if x.strip()).strip()


def up(path: str) -> str:
    """The way from a page back to the site's root."""
    return "../" * path.count("/")


def ver(name: str) -> str:
    return hashlib.sha1((SRC / name).read_bytes()).hexdigest()[:8]


def head(lang: str, path: str, title: str, desc: str, alternates: dict[str, str]) -> str:
    r = up(path)
    alts = "".join(f'<link rel="alternate" hreflang="{code}" href="{BASE}{p}">\n' for code, p in alternates.items())
    alts += f'<link rel="alternate" hreflang="x-default" href="{BASE}{alternates["en"]}">\n'
    robots = "" if SITE["launch"] else '<meta name="robots" content="noindex, nofollow">\n'
    og = (f'<meta property="og:image" content="{BASE}assets/og.png">\n<meta name="twitter:card" content="summary_large_image">\n'
          if (SRC / "og.png").exists() else "")
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}<link rel="canonical" href="{BASE}{path}">
{alts}<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(SITE['brand'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{BASE}{path}">
{og}<meta name="theme-color" content="#f1f5f3">
<link rel="icon" href="{r}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{r}assets/fonts/archivo-var.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r}assets/site.css?v={ver('site.css')}">
</head>
"""


def top(lang: str, path: str) -> str:
    c, r = TEXT[lang], up(path)
    other = "de" if lang == "en" else "en"
    home = r + HOME[lang] if (r + HOME[lang]) else "./"
    here = "" if path == HOME[lang] else home
    links = "".join(f'<a href="{here}#{sid}">{e(label)}</a>' for sid, label in c["nav"])
    return f"""<a class="skip" href="#main">{e(c['skip'])}</a>
<header class="top wrap">
<a class="mark" href="{home}">{TAG}<span>{e(SITE['brand'])}</span></a>
<nav class="top__nav" aria-label="{e(c['nav_label'])}">{links}</nav>
<a class="top__lang" href="{r + HOME[other] or './'}" lang="{other}" hreflang="{other}" aria-label="{e(c['other_label'])}"><span class="lang-full">{e(c['other_label'])}</span><span class="lang-short" aria-hidden="true">{other.upper()}</span></a>
<a class="btn btn--small" href="{here}#brief">{e(c['cta'])}</a>
</header>
"""


def foot(lang: str, path: str) -> str:
    c, r = TEXT[lang], up(path)
    f, other = c["footer"], ("de" if lang == "en" else "en")
    imprint = r + HOME[lang] + c["legal"]["imprint"]["slug"]
    privacy = r + HOME[lang] + c["legal"]["privacy"]["slug"]
    return f"""<footer class="band band--foot"><div class="foot wrap">
<p class="foot__line">{TAG}<span>{e(f['line'])}</span></p>
<nav class="foot__nav" aria-label="{e(f['imprint'])}, {e(f['privacy'])}"><a href="{imprint}">{e(f['imprint'])}</a><a href="{privacy}">{e(f['privacy'])}</a><a href="{r + HOME[other] or './'}" lang="{other}" hreflang="{other}">{e(c['other_label'])}</a></nav>
<p class="foot__fine">{e(f['claim'])} {e(f['tm'])}</p>
</div></footer>
"""


def sprite() -> str:
    symbols = "".join(f'<symbol id="p-{name}" viewBox="0 0 120 120">{body}</symbol>' for name, body in SHAPES.items())
    return f'<svg class="sprite" width="0" height="0" aria-hidden="true" focusable="false">{symbols}</svg>\n'


def chips(name: str, options: list, checked: str, swatch: bool = False) -> str:
    out = []
    for value, label in options:
        sw = f'<i class="sw sw--{value}"></i>' if swatch else ""
        out.append(f'<label><input type="radio" name="{name}" value="{value}"{" checked" if value == checked else ""}><span>{sw}{e(label)}</span></label>')
    return "".join(out)


def home(lang: str) -> str:
    c, path = TEXT[lang], HOME[lang]
    r = up(path)
    s, sk = c["sketch"], SITE["sketch"]
    cat = next(x for x in s["cats"] if x["id"] == sk["cat"])
    look_label = dict(map(tuple, s["looks"]))[sk["look"]]
    fit = {**FIT_DEFAULT, **FIT.get(lang, {})}
    w, n = fit["wide"], fit["narrow"]
    fit_style = f"--w1:{w['w1']}%;--w2:{w['w2']}%;--k:{w['k']};--w1n:{n['w1']}%;--w2n:{n['w2']}%;--kn:{n['k']}"

    cards = "".join(
        f'<div class="mock__card"><div class="mock__pic"><svg viewBox="0 0 120 120" aria-hidden="true"><use href="#p-{shape}"/></svg></div>'
        f'<div class="mock__meta"><span class="mock__pname">{e(name)}</span><span class="mock__price">CHF {price}</span></div></div>'
        for name, price, shape in cat["items"])
    aria = s["aria"].replace("{name}", s["noname"]).replace("{cat}", cat["label"]).replace("{look}", look_label)
    stage = f"""<section class="stage wrap" id="sketch" aria-labelledby="sketch-h">
<h2 class="vh" id="sketch-h">{e(s['h'])}</h2>
<form class="panel" id="sketch-form" autocomplete="off" onsubmit="return false">
<label class="field f-name"><span>{e(s['name_label'])}</span><input id="sk-name" name="name" type="text" maxlength="28" placeholder="{e(s['name_ph'])}" autocapitalize="words" spellcheck="false" enterkeyhint="done"></label>
<fieldset class="chips f-cats"><legend>{e(s['cat_label'])}</legend><div class="chips__row">{chips('cat', [(x['id'], x['label']) for x in s['cats']], sk['cat'])}</div></fieldset>
<fieldset class="chips f-looks"><legend>{e(s['look_label'])}</legend><div class="chips__row">{chips('look', s['looks'], sk['look'], swatch=True)}</div></fieldset>
<div class="frame f-frame">
<div class="frame__bar"><span class="frame__dots"><i></i><i></i><i></i></span><span class="frame__tab" id="sk-tab">{e(s['noname'])}</span><span class="frame__addr">{LOCK}<span>{e(s['addr'])}</span></span></div>
<div class="mock" id="mock" data-look="{sk['look']}" role="img" aria-label="{e(aria)}"><div class="mock__in">
<div class="mock__head"><span class="mock__brand" id="mock-brand">{e(s['noname'])}</span><span class="mock__nav">{''.join(f'<span>{e(x)}</span>' for x in s['nav'])}</span></div>
<div class="mock__hero"><p class="mock__h" id="mock-h">{sentences(cat['h'])}</p><span class="mock__btn">{e(s['btn'])}</span></div>
<div class="mock__grid">{cards}</div>
</div></div>
</div>
<div class="panel__foot f-foot"><p>{e(s['caption'])}</p><a class="btn" href="#brief" id="sk-cta">{e(s['cta'])}</a></div>
</form>
</section>
"""

    sv = c["services"]
    groups = ""
    for g in sv["groups"]:
        rows = "".join(
            f'<li class="row"><h4>{e(x["name"])}</h4><p>{e(x["text"])}</p>'
            f'<span class="price">{"<span class=tag>" + e(x["price"]) + "</span>" if x.get("free") else e(fill(x["price"], lang))}</span></li>'
            for x in g["rows"])
        groups += f'<h3 class="group">{e(g["h"])}</h3><ul class="rows">{rows}</ul>'
    services = f"""<section class="sec wrap" id="services">
<div class="sec__head"><h2>{e(sv['h'])}</h2><p class="lead">{e(sv['lead'])}</p></div>
<div class="sec__body">{groups}<p class="fine">{e(sv['note'])}</p></div>
</section>
"""

    hw = c["how"]
    last_free = max(i for i, x in enumerate(hw["steps"]) if x["free"])
    steps = ""
    for i, x in enumerate(hw["steps"]):
        cls = ("is-free" if x["free"] else "") + (" is-edge" if i == last_free else "")
        tag = f'<span class="tag track__tag">{e(hw["free_until"])}</span>' if i == last_free else ""
        steps += f'<li class="{cls.strip()}">{tag}<span class="track__n" aria-hidden="true">{i + 1}</span><h3>{e(x["h"])}</h3><p>{e(x["text"])}</p></li>'
    how = f"""<section class="sec sec--wide wrap" id="how">
<div class="sec__head"><h2>{e(hw['h'])}</h2><p class="lead">{e(hw['lead'])}</p></div>
<ol class="track sec__body">{steps}</ol>
</section>
"""

    wk, job = c["work"], SITE["work"]
    notes = ""
    for x in wk["notes"]:
        link = f' <a class="link" href="{x["href"]}">{e(x["link"])}</a>' if x.get("link") else ""
        notes += f'<div class="note"><h3>{e(x["h"])}</h3><p>{e(x["text"])}{link}</p></div>'
    work = f"""<section class="sec sec--wide wrap" id="work">
<div class="sec__head"><h2>{e(wk['h'])}</h2></div>
<div class="sec__body work">
<div class="shots">
<div class="frame"><div class="frame__bar"><span class="frame__dots"><i></i><i></i><i></i></span><span class="frame__addr">{LOCK}<span>{e(job['host'])}</span></span></div><img src="{r}assets/work/bearly-desktop.webp" width="1600" height="1067" alt="{e(wk['alt_desktop'])}" loading="lazy" decoding="async"></div>
<div class="phone"><img src="{r}assets/work/bearly-phone.webp" width="560" height="1212" alt="{e(wk['alt_phone'])}" loading="lazy" decoding="async"></div>
</div>
<div class="work__text"><h3>{e(job['name'])}</h3><p>{e(wk['main_text'])}</p><p><a class="link" href="{e(job['url'])}" rel="noopener">{e(fill(wk['main_link'], lang))}</a></p></div>
<div class="notes">{notes}<p class="note note--say">{e(wk['new'])}</p></div>
</div>
</section>
"""

    who = f"""<section class="sec wrap" id="who">
<div class="sec__head"><h2>{e(c['who']['h'])}</h2></div>
<div class="sec__body say">{''.join(f'<p>{e(x)}</p>' for x in c['who']['text'])}</div>
</section>
"""

    faq = f"""<section class="sec wrap" id="questions">
<div class="sec__head"><h2>{e(c['faq']['h'])}</h2></div>
<div class="sec__body faq">{''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in c['faq']['items'])}</div>
</section>
"""

    b, mail = c["brief"], SITE["contact_email"]
    action = f' action="mailto:{e(mail)}" method="post" enctype="text/plain"' if mail else ""
    privacy_url = c["legal"]["privacy"]["slug"]          # a folder beside this page
    brief = f"""<section class="band" id="brief"><div class="brief wrap">
<div class="brief__intro"><h2>{e(b['h'])}</h2><p class="lead">{e(b['lead'])}</p><ul class="brief__points">{''.join(f'<li>{e(x)}</li>' for x in b['points'])}</ul></div>
<form class="brief__form" id="brief-form"{action} novalidate>
<label class="field"><span>{e(b['brand'])}</span><input name="brand" id="bf-brand" type="text" maxlength="60" autocomplete="organization"></label>
<label class="field"><span>{e(b['sells'])}</span><input name="sells" id="bf-sells" type="text" maxlength="120" required></label>
<label class="field"><span>{e(b['site'])}</span><input name="site" type="text" inputmode="url" maxlength="200" autocomplete="url"></label>
<label class="field"><span>{e(b['email'])}</span><input name="email" type="email" maxlength="120" required autocomplete="email"></label>
<fieldset class="chips wide"><legend>{e(b['want'])}</legend><div class="chips__row">{chips('want', b['want_options'], 'first')}</div></fieldset>
<label class="field wide"><span>{e(b['notes'])}</span><textarea name="notes" rows="4" maxlength="1200"></textarea></label>
<div class="brief__send wide"><button class="btn" type="submit">{e(b['submit'])}</button><button class="btn btn--ghost" type="button" id="brief-copy" hidden>{e(b['copy'])}</button></div>
<p class="brief__note wide" id="brief-note" role="status"></p>
<p class="fine wide">{e(b['privacy'])} <a class="link" href="{privacy_url}">{e(c['footer']['privacy'])}</a></p>
</form>
</div></section>
"""

    data = {
        "mail": mail,
        "sketch": {"cat": sk["cat"], "look": sk["look"], "noname": s["noname"], "aria": s["aria"], "cats": s["cats"], "looks": dict(map(tuple, s["looks"]))},
        "brief": {"subject": b["subject"], "labels": b["mail"], "sent": b["sent"], "nomail": b["nomail"], "copy": b["copy"], "copied": b["copied"],
                  "want": dict(map(tuple, b["want_options"]))},
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    hero = f"""<section class="hero wrap">
<div class="poster-box"><h1 class="poster" style="{fit_style}"><span class="l1">{e(c['hero']['l1'])}</span> <span class="l2">{e(c['hero']['l2'])}</span></h1></div>
<p class="hero__sub">{e(c['hero']['sub'])}</p>
</section>
"""
    return (head(lang, path, c["title"], c["description"], HOME) + "<body>\n" + sprite() + top(lang, path)
            + '<main id="main">\n' + hero + stage + services + how + work + who + faq + brief + "</main>\n" + foot(lang, path)
            + f'<script id="site-data" type="application/json">{blob}</script>\n<script src="{r}assets/site.js?v={ver("site.js")}" defer></script>\n</body>\n</html>\n')


def company(lang: str) -> str:
    c, legal = TEXT[lang], SITE["legal"]
    if not (legal["name"] and legal["street"] and legal["postcode_city"]):
        return f'<p class="pending">{e(c["legal"]["pending"])}</p>'
    lines = [legal["name"], legal["street"], legal["postcode_city"], legal[f"country_{lang}"]] + ([legal["register"]] if legal["register"] else [])
    return "<address>" + "<br>".join(e(x) for x in lines) + "</address>"


def contact(lang: str) -> str:
    mail = SITE["contact_email"]
    return f'<p><a class="link" href="mailto:{e(mail)}">{e(mail)}</a></p>' if mail else f'<p class="pending">{e(TEXT[lang]["legal"]["pending"])}</p>'


def legal_page(lang: str, kind: str) -> tuple[str, str]:
    c = TEXT[lang]
    page = c["legal"][kind]
    path = HOME[lang] + page["slug"]
    other = "de" if lang == "en" else "en"
    alternates = {lang: path, other: HOME[other] + TEXT[other]["legal"][kind]["slug"]}
    body = f'<h2>{e(page["responsible"])}</h2>{company(lang)}'
    if kind == "imprint":
        body += f'<h2>{e(page["contact"])}</h2>{contact(lang)}'
    body += "".join(f"<h2>{e(h)}</h2><p>{linked(fill(text, lang))}</p>" for h, text in page["sections"])
    r = up(path)
    doc = (head(lang, path, f'{page["title"]}: {SITE["brand"]}', page["title"], {"en": alternates["en"], "de": alternates["de"]}) + "<body>\n" + top(lang, path)
           + f'<main id="main" class="wrap prose">\n<p><a class="link" href="{r + HOME[lang] or "./"}">{e(c["legal"]["back"])}</a></p>\n<h1>{e(page["title"])}</h1>\n{body}\n</main>\n'
           + foot(lang, path) + "</body>\n</html>\n")
    return path, doc


def not_found() -> str:
    """One page for every missing address; it sits at any depth, so its links start at the site's root."""
    en, de = TEXT["en"]["notfound"], TEXT["de"]["notfound"]
    robots = '<meta name="robots" content="noindex">'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(en['title'])}: {e(SITE['brand'])}</title>
{robots}
<link rel="icon" href="{BASE_PATH}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{BASE_PATH}assets/site.css?v={ver('site.css')}">
</head>
<body>
<header class="top wrap"><a class="mark" href="{BASE_PATH}">{TAG}<span>{e(SITE['brand'])}</span></a></header>
<main id="main" class="wrap prose">
<h1>{e(en['text'])}</h1>
<p><a class="link" href="{BASE_PATH}">{e(en['link'])}</a></p>
<p lang="de">{e(de['text'])} <a class="link" href="{BASE_PATH}de/">{e(de['link'])}</a></p>
</main>
</body>
</html>
"""


def weight_kb(page: str) -> int:
    """What the first view of a page transfers, pictures aside: page, stylesheet, script (compressed) and the typeface."""
    parts = [gzip.compress(page.encode("utf-8")), gzip.compress((SRC / "site.css").read_bytes()), gzip.compress((SRC / "site.js").read_bytes())]
    return math.ceil((sum(len(p) for p in parts) + (SRC / "fonts" / "archivo-var.woff2").stat().st_size) / 1024)


def write(path: str, text: str) -> None:
    target = OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def main() -> int:
    if SITE["launch"]:
        missing = [k for k in ("name", "street", "postcode_city") if not SITE["legal"][k]] + ([] if SITE["contact_email"] else ["contact_email"])
        if missing:
            print("cannot launch: site.json still lacks " + ", ".join(missing), file=sys.stderr)
            return 1
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for name in ("site.css", "site.js", "favicon.svg", "og.png"):
        if (SRC / name).exists():
            shutil.copy2(SRC / name, OUT / "assets" / name)
    shutil.copytree(SRC / "fonts", OUT / "assets" / "fonts")
    shutil.copytree(SRC / "work", OUT / "assets" / "work")
    (OUT / ".nojekyll").write_text("")

    pages = []
    for lang in ("en", "de"):
        page = home(lang)
        kb = weight_kb(page)
        write(HOME[lang] + "index.html", page.replace("{kb}", str(kb)))
        pages.append(HOME[lang])
        print(f"{lang}: home page, {kb} KB on the first view without pictures")
        for kind in ("imprint", "privacy"):
            path, doc = legal_page(lang, kind)
            write(path + "index.html", doc)
            pages.append(path)
    write("404.html", not_found())
    if SITE["launch"]:
        urls = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{SITE['updated']}</lastmod></url>" for p in pages)
        write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')

    left = [str(p.relative_to(OUT)) for p in OUT.rglob("*.html") if re.search(r"\{(chf:|kb|host|updated)", p.read_text(encoding="utf-8"))]
    if left:
        print("unfilled placeholder in: " + ", ".join(left), file=sys.stderr)
        return 1
    print(f"built {len(pages) + 1} pages into {OUT.relative_to(ROOT)}/ ({'LAUNCHED' if SITE['launch'] else 'preview: search engines are told not to list it'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
