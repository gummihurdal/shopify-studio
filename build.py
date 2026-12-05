#!/usr/bin/env python3
"""Build the site: site.json + content/*.json + src/ -> docs/ (the folder GitHub Pages serves).

    python3 build.py

Standard library only. Texts live in content/<lang>.json, everything that is one fact for both
languages (name, prices, contact, legal details, launch switch) lives in site.json.

The site has a home page, one page for each of the six parts of the offer, an imprint and a
privacy page, in English and in German. Every service line is written once (content: "rows",
price: site.json "prices") and can be shown on several pages.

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
LANGS = ("en", "de")
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
TEXT = {code: json.loads((ROOT / "content" / f"{code}.json").read_text(encoding="utf-8")) for code in LANGS}
FIT_FILE = ROOT / "content" / "fit.json"
FIT = json.loads(FIT_FILE.read_text(encoding="utf-8")) if FIT_FILE.exists() else {}
BASE = SITE["base_url"].rstrip("/") + "/"
BASE_PATH = urlparse(BASE).path or "/"
HOME = {"en": "", "de": "de/"}
MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(),
}
# Headline widths for a page that tools/check.mjs fit has not measured yet.
FIT_DEFAULT = {"wide": {"w1": 110, "w2": 100, "k": 9.0}, "narrow": {"w1": 92, "w2": 80, "k": 11.5}}
# The monthly sums the budget slider on the marketing page stops at.
BUDGET_STOPS = [0, 100, 200, 300, 400, 500, 700, 900, 1200, 1500, 2000, 2500, 3000, 4000, 5000, 7500, 10000, 15000, 20000, 30000]
BUDGET_START = 8
SETS = [[1, 0], [2, 5], [4, 10]]                      # the set builder of the sketch: pieces, per cent off
RUN_TIMES = ["09:41:07", "09:41:08", "09:41:08", "09:41:09", "09:41:09", "09:41:10"]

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
TAG = '<svg class="mark__tag" viewBox="0 0 28 28" aria-hidden="true"><circle class="mark__body" cx="14" cy="14" r="14"/><path class="mark__v" d="M8.6 8.5h2.7l2.7 8.4 2.7-8.4h2.7L15.5 19.5h-3z"/></svg>'
LOCK = '<svg viewBox="0 0 12 14" width="10" height="12" aria-hidden="true"><path fill="currentColor" d="M3 6V4a3 3 0 0 1 6 0v2h1a1 1 0 0 1 1 1v6a1 1 0 0 1-1 1H2a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1zm1.5 0h3V4a1.5 1.5 0 0 0-3 0z"/></svg>'


# ---- small helpers

def e(s) -> str:
    return html.escape(str(s), quote=True)


def money(n: int, lang: str) -> str:
    s = f"{n:,}"
    return "CHF " + (s if lang == "en" else s.replace(",", "’"))


def nice_date(iso: str, lang: str) -> str:
    d = date.fromisoformat(iso)
    month = MONTHS[lang][d.month - 1]
    return f"{d.day} {month} {d.year}" if lang == "en" else f"{d.day}. {month} {d.year}"


def amount(key: str) -> int:
    """A number of site.json by its key: the price of a service line, or one of the plain numbers."""
    return SITE["prices"][key][0] if key in SITE["prices"] else SITE["numbers"][key]


def fill(text: str, lang: str) -> str:
    """Put the facts of site.json into a text: {chf:key}, {n:key}, {host}, {updated}."""
    text = re.sub(r"\{chf:(\w+)\}", lambda m: money(amount(m.group(1)), lang), text)
    text = re.sub(r"\{n:(\w+)\}", lambda m: str(amount(m.group(1))), text)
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


def part_path(lang: str, part: dict) -> str:
    return HOME[lang] + part["slug"]


def part_alternates(i: int) -> dict[str, str]:
    return {code: part_path(code, TEXT[code]["parts"][i]) for code in LANGS}


def price(rid: str, lang: str) -> str:
    """The price of a service line as it is printed."""
    chf, kind = SITE["prices"][rid]
    fmt = TEXT[lang]["price_fmt"][kind]
    return fmt if chf is None else fmt.replace("{m}", money(chf, lang))


# ---- the frame of every page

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
{og}<meta name="theme-color" content="#fbf9f5">
<link rel="icon" href="{r}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{r}assets/fonts/geist-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{r}assets/fonts/instrument-serif-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r}assets/site.css?v={ver('site.css')}">
<script>document.documentElement.className = "js";</script>
</head>
"""


def top(lang: str, path: str, alternates: dict[str, str], current: str = "", brief: bool = True) -> str:
    c, r = TEXT[lang], up(path)
    other = "de" if lang == "en" else "en"
    home = r + HOME[lang] or "./"
    here = "" if path == HOME[lang] else home
    other_url = r + alternates[other] or "./"
    parts = ""
    for p in c["parts"]:
        mark = ' aria-current="page"' if p["id"] == current else ""
        parts += f'<a href="{r + part_path(lang, p)}"{mark}>{e(p["nav"])}</a>'
    more = "".join(f'<a href="{here}#{sid}">{e(label)}</a>' for sid, label in c["menu_more"])
    lang_link = f'<a href="{other_url}" lang="{other}" hreflang="{other}">{e(c["other_label"])}</a>'
    cta = "#brief" if brief else home + "#brief"
    return f"""<a class="skip" href="#main">{e(c['skip'])}</a>
<header class="top-bar"><div class="top wrap">
<a class="mark" href="{home}">{TAG}<span>{e(SITE['brand'])}</span></a>
<nav class="top__nav" aria-label="{e(c['nav_label'])}">{parts}</nav>
<details class="menu"><summary>{e(c['menu'])}</summary><nav class="menu__panel" aria-label="{e(c['menu'])}"><div class="menu__parts">{parts}</div><div class="menu__more">{more}{lang_link}</div></nav></details>
<a class="top__lang" href="{other_url}" lang="{other}" hreflang="{other}">{e(c['other_label'])}</a>
<a class="btn btn--small" id="top-cta" href="{cta}">{e(c['cta'])}</a>
</div></header>
"""


def foot(lang: str, path: str, alternates: dict[str, str]) -> str:
    c, r = TEXT[lang], up(path)
    f, other = c["footer"], ("de" if lang == "en" else "en")
    home = r + HOME[lang] or "./"
    here = "" if path == HOME[lang] else home
    parts = "".join(f'<a href="{r + part_path(lang, p)}" data-part="{p["id"]}">{e(p["name"])}</a>' for p in c["parts"])
    studio = "".join(f'<a href="{here}#{sid}">{e(label)}</a>' for sid, label in c["menu_more"])
    studio += f'<a href="{r + HOME[lang] + c["legal"]["imprint"]["slug"]}">{e(f["imprint"])}</a>'
    studio += f'<a href="{r + HOME[lang] + c["legal"]["privacy"]["slug"]}">{e(f["privacy"])}</a>'
    studio += f'<a href="{r + alternates[other] or "./"}" lang="{other}" hreflang="{other}">{e(c["other_label"])}</a>'
    return f"""<footer class="band band--foot"><div class="foot wrap">
<p class="foot__line">{TAG}<span>{e(f['line'])}</span></p>
<nav class="foot__col" aria-label="{e(f['parts_h'])}"><p class="foot__h">{e(f['parts_h'])}</p>{parts}</nav>
<nav class="foot__col" aria-label="{e(f['studio_h'])}"><p class="foot__h">{e(f['studio_h'])}</p>{studio}</nav>
<p class="foot__fine">{e(f['claim'])} {e(f['tm'])}</p>
</div></footer>
"""


def poster(lang: str, key: str, l1: str) -> str:
    """The two-line headline. Both lines end at the same width; the measured widths come from content/fit.json."""
    fit = {**FIT_DEFAULT, **FIT.get(lang, {}).get(key, {})}
    w, n = fit["wide"], fit["narrow"]
    style = f"--w1:{w['w1']}%;--w2:{w['w2']}%;--k:{w['k']};--w1n:{n['w1']}%;--w2n:{n['w2']}%;--kn:{n['k']}"
    return f'<div class="poster-box"><h1 class="poster" style="{style}"><span class="l1">{e(l1)}</span> <span class="l2">{e(TEXT[lang]["l2"])}</span></h1></div>'


def hero(lang: str, key: str, l1: str, sub: str) -> str:
    return f'<section class="hero wrap">\n{poster(lang, key, l1)}\n<p class="hero__sub">{e(sub)}</p>\n</section>\n'


def section(sid: str, h: str, lead: str, body: str, wide: bool = False, body_class: str = "") -> str:
    lead_html = f'<p class="lead">{e(lead)}</p>' if lead else ""
    cls = "sec sec--wide wrap" if wide else "sec wrap"
    return (f'<section class="{cls}" id="{sid}">\n<div class="sec__head"><h2>{e(h)}</h2>{lead_html}</div>\n'
            f'<div class="sec__body{" " + body_class if body_class else ""}">{body}</div>\n</section>\n')


# ---- the price lists

def row(rid: str, lang: str) -> str:
    c = TEXT[lang]
    x = c["rows"][rid]
    label = price(rid, lang)
    cell = f'<span class="tag">{e(label)}</span>' if SITE["prices"][rid][1] == "free" else e(label)
    pick = e(c["services"]["pick"].replace("{name}", x["name"]))
    return (f'<li class="row"><input class="pick" type="checkbox" id="pick-{rid}" value="{rid}" aria-label="{pick}">'
            f'<h4><label for="pick-{rid}">{e(x["name"])}</label></h4><p>{e(fill(x["text"], lang))}</p><span class="price">{cell}</span></li>')


def rows(ids: list, lang: str) -> str:
    return '<ul class="rows">' + "".join(row(rid, lang) for rid in ids) + "</ul>"


def part_count(part: dict) -> int:
    return sum(len(g["rows"]) for g in part["groups"])


# ---- the sketch: one brand, shown in up to five views

def sprite() -> str:
    symbols = "".join(f'<symbol id="p-{name}" viewBox="0 0 120 120">{body}</symbol>' for name, body in SHAPES.items())
    return f'<svg class="sprite" width="0" height="0" aria-hidden="true" focusable="false">{symbols}</svg>\n'


def chips(name: str, options: list, checked, swatch: bool = False, kind: str = "radio") -> str:
    picked = checked if isinstance(checked, (list, tuple)) else [checked]
    out = []
    for value, label in options:
        sw = f'<i class="sw sw--{value}"></i>' if swatch else ""
        out.append(f'<label><input type="{kind}" name="{name}" value="{value}" data-sk="{name}"{" checked" if value in picked else ""}><span>{sw}{e(label)}</span></label>')
    return "".join(out)


def sketch_vars(lang: str) -> dict:
    """What the sketch shows before anybody has typed: the values every {placeholder} of a view stands for."""
    s = TEXT[lang]["sketch"]
    cat = next(x for x in s["cats"] if x["id"] == SITE["sketch"]["cat"])
    d = date.fromisoformat(SITE["updated"])
    out = {"name": s["noname"], "slug": s["slug"], "cat": cat["label"], "h": cat["h"], "month": MONTHS[lang][(d.month - 2) % 12]}
    for i, (name, chf, shape) in enumerate(cat["items"], 1):
        out[f"p{i}"], out[f"c{i}"], out[f"s{i}"] = name, str(chf), shape
    return out


def t(lang: str, template: str, tag: str = "span", cls: str = "", extra: str = "") -> str:
    """An element whose text follows the sketch: the script fills the same template again when something changes."""
    text = template
    for key, value in sketch_vars(lang).items():
        text = text.replace("{" + key + "}", value)
    attr = f' class="{cls}"' if cls else ""
    return f'<{tag}{attr}{extra} data-t="{e(template)}">{e(text)}</{tag}>'


def pic(lang: str, n: int = 1) -> str:
    return f'<svg viewBox="0 0 120 120" aria-hidden="true"><use href="#p-{sketch_vars(lang)[f"s{n}"]}" data-shape="{n}"/></svg>'


def view_shop(lang: str) -> str:
    s, sk, v = TEXT[lang]["sketch"], SITE["sketch"], sketch_vars(lang)
    look_label = dict(map(tuple, s["looks"]))[sk["look"]]
    cards = "".join(
        f'<div class="mock__card"><div class="mock__pic">{pic(lang, i)}</div>'
        f'<div class="mock__meta">{t(lang, "{p%d}" % i, cls="mock__pname")}{t(lang, "CHF {c%d}" % i, cls="mock__price")}</div></div>'
        for i in (1, 2, 3))
    aria = s["aria"].replace("{name}", s["noname"]).replace("{cat}", v["cat"]).replace("{look}", look_label)
    return f"""<div class="mock" id="mock" data-look="{sk['look']}" role="img" aria-label="{e(aria)}"><div class="mock__in">
<div class="mock__head">{t(lang, "{name}", cls="mock__brand", extra=' id="mock-brand"')}<span class="mock__nav">{''.join(f'<span>{e(x)}</span>' for x in s['nav'])}</span></div>
<div class="mock__hero"><p class="mock__h" id="mock-h">{sentences(v['h'])}</p><span class="mock__btn">{e(s['btn'])}</span></div>
<div class="mock__grid">{cards}</div>
</div></div>"""


def view_found(lang: str) -> str:
    f, look = TEXT[lang]["sketch"]["views"]["found"], SITE["sketch"]["look"]
    minis = "".join(f'<div class="mini"><div class="mini__pic">{pic(lang, i)}</div>{t(lang, "{p%d}" % i, cls="mini__name")}{t(lang, "CHF {c%d}" % i, cls="mini__price")}</div>' for i in (1, 2, 3))
    mails = "".join(f'<li>{t(lang, "{name}", cls="inbox__from")}<span class="inbox__when">{e(when)}</span>{t(lang, subject, cls="inbox__subject")}</li>' for when, subject in f["mails"])
    return f"""<div class="found">
<div class="found__col"><p class="found__label">{e(f['search_label'])}</p>
<div class="result"><p class="result__url">{t(lang, "{slug}.ch")}</p>{t(lang, f['search_title'], tag="p", cls="result__title")}{t(lang, f['search_text'], tag="p", cls="result__text")}
<div class="result__shop" data-look="{look}">{minis}</div></div></div>
<div class="found__col"><p class="found__label">{e(f['feed_label'])}</p>
<div class="ad" data-look="{look}"><p class="ad__top">{t(lang, "{name}", cls="ad__brand")}<span class="ad__tag">{e(f['sponsored'])}</span></p>
<div class="ad__pic">{pic(lang, 1)}</div>
<p class="ad__line">{t(lang, "{p1}")}{t(lang, "CHF {c1}")}</p><span class="ad__btn">{e(f['ad_btn'])}</span></div></div>
<div class="found__col"><p class="found__label">{e(f['inbox_label'])}</p><ul class="inbox">{mails}</ul></div>
</div>"""


def view_orders(lang: str) -> str:
    o, look = TEXT[lang]["sketch"]["views"]["orders"], SITE["sketch"]["look"]
    steps = "".join(f'<li><span class="run__tick" aria-hidden="true"></span><span class="run__what">{e(what)}</span><time>{when}</time></li>' for what, when in zip(o["steps"], RUN_TIMES))
    return f"""<div class="orders">
<div class="order" data-look="{look}"><p class="order__no">{e(o['order'])}</p><div class="order__pic">{pic(lang, 1)}</div>
{t(lang, o['line'], tag="p", cls="order__line")}<p class="order__sum">{t(lang, "CHF {c1}.00")}<span>{e(o['paid'])}</span></p></div>
<div class="run"><ol class="run__steps" id="run">{steps}</ol>
<p class="run__done">{e(o['done'])}</p><button type="button" class="run__again" id="run-again">{e(o['again'])}</button></div>
</div>"""


def view_extras(lang: str) -> str:
    x, look, v = TEXT[lang]["sketch"]["views"]["extras"], SITE["sketch"]["look"], sketch_vars(lang)
    sets = "".join(f'<label><input type="radio" name="set" value="{n}" data-sk="set"{" checked" if n == 1 else ""}><span>{n}</span></label>' for n, _ in SETS)
    return f"""<div class="extras" data-look="{look}">
<div class="extras__pic">{pic(lang, 1)}<span class="extras__engraved" id="ex-engraved" hidden></span></div>
<div class="extras__side">{t(lang, "{name}", tag="p", cls="extras__brand")}{t(lang, "{p1}", tag="p", cls="extras__name")}
<fieldset class="opt"><legend>{e(x['set_label'])}</legend><div class="opt__row">{sets}</div></fieldset>
<label class="opt"><span>{e(fill(x['engrave_label'], lang))}</span><input name="engrave" data-sk="engrave" type="text" maxlength="12" placeholder="{e(x['engrave_ph'])}" spellcheck="false" autocomplete="off"></label>
<p class="extras__calc" id="ex-calc">{e(x['each'].replace('{n}', '1').replace('{c}', v['c1']))}</p>
<p class="extras__total"><span>{e(x['total'])}</span><strong id="ex-total">CHF {v['c1']}.00</strong></p>
<span class="mock__btn">{e(x['add'])}</span></div>
</div>"""


def view_month(lang: str) -> str:
    m = TEXT[lang]["sketch"]["views"]["month"]
    days = "<i></i>" * 30
    lis = lambda items: "".join(f"<li>{e(x)}</li>" for x in items)
    return f"""<div class="month"><div class="sheet">
{t(lang, m['title'], tag="p", cls="sheet__title")}
<div class="sheet__cols">
<div><p class="sheet__h">{e(m['watch_h'])}</p><p class="sheet__big">{e(m['watch'])}</p><div class="sheet__days" aria-hidden="true">{days}</div></div>
<div><p class="sheet__h">{e(m['done_h'])}</p><ul>{lis(m['done'])}</ul></div>
<div><p class="sheet__h">{e(m['next_h'])}</p><ul>{lis(m['next'])}</ul></div>
</div>
<p class="sheet__sample">{e(m['sample'])}</p>
</div></div>"""


VIEWS = {"shop": view_shop, "found": view_found, "orders": view_orders, "extras": view_extras, "month": view_month}
VIEW_PART = {"shop": "shop", "found": "marketing", "orders": "automation", "extras": "custom", "month": "care"}


def name_field(lang: str) -> str:
    s = TEXT[lang]["sketch"]
    return (f'<label class="field f-name"><span>{e(s["name_label"])}</span><input id="sk-name" name="name" data-sk="name" type="text" maxlength="28" '
            f'placeholder="{e(s["name_ph"])}" autocapitalize="words" spellcheck="false" enterkeyhint="done"></label>')


def sketch(lang: str, path: str, views: list, controls: list, h: str) -> str:
    """The panel with the sketch. Several views become tabs of the small browser window."""
    c, r = TEXT[lang], up(path)
    s, sk = c["sketch"], SITE["sketch"]
    fields = name_field(lang) if "name" in controls else ""
    if "cat" in controls:
        fields += f'<fieldset class="chips f-cats"><legend>{e(s["cat_label"])}</legend><div class="chips__row">{chips("cat", [(x["id"], x["label"]) for x in s["cats"]], sk["cat"])}</div></fieldset>'
    if "look" in controls:
        fields += f'<fieldset class="chips f-looks"><legend>{e(s["look_label"])}</legend><div class="chips__row">{chips("look", s["looks"], sk["look"], swatch=True)}</div></fieldset>'
    brand = t(lang, "{name}", extra=' id="sk-tab"')
    if len(views) > 1:
        tabs = ""
        for i, v in enumerate(views):
            label = brand if v == "shop" else e(s["views"][v]["tab"])
            state = 'aria-selected="true"' if i == 0 else 'aria-selected="false" tabindex="-1"'
            tabs += f'<button type="button" class="frame__tab" role="tab" id="tab-{v}" aria-controls="view-{v}" data-view="{v}" {state}>{label}</button>'
        bar = f'<div class="frame__tabs" role="tablist" aria-label="{e(s["tabs_label"])}">{tabs}</div>'
        panes = "".join(f'<div class="view" id="view-{v}" role="tabpanel" aria-labelledby="tab-{v}"{"" if i == 0 else " hidden"}>{VIEWS[v](lang)}</div>' for i, v in enumerate(views))
    else:
        bar = f'<span class="frame__tab frame__tab--only">{brand}</span>'
        panes = f'<div class="view" id="view-{views[0]}">{VIEWS[views[0]](lang)}</div>'
    first = s["views"][views[0]]
    more = ""
    if len(views) > 1:
        more = f'<a class="link" id="sk-more" href="{r + part_path(lang, next(p for p in c["parts"] if p["id"] == VIEW_PART[views[0]]))}">{e(first["more"])}</a>'
    return f"""<section class="stage wrap" id="sketch" aria-labelledby="sketch-h">
<h2 class="vh" id="sketch-h">{e(h)}</h2>
<form class="panel" id="sketch-form" autocomplete="off" onsubmit="return false">
{fields}
<div class="frame f-frame">
<div class="frame__bar"><span class="frame__dots"><i></i><i></i><i></i></span>{bar}<span class="frame__addr">{LOCK}<span>{e(s['addr'])}</span></span></div>
<div class="views" id="views">{panes}</div>
</div>
<div class="panel__foot f-foot"><p><span id="sk-caption">{e(first['caption'])}</span> {more}</p><a class="btn" href="#brief" id="sk-cta">{e(s['cta'])}</a></div>
</form>
</section>
"""


# ---- the budget slider of the marketing page

def budget_plan(b: int) -> dict:
    """How a monthly sum is split. The same rule runs in src/site.js; tools/check.mjs compares the two."""
    P, N = SITE["prices"], SITE["numbers"]
    s, m, big, piece = P["mkt_s"][0], P["mkt_m"][0], P["mkt_l"][0], P["mkt_measure"][0]
    cap, pct, pct_from, ads_min = N["ads_cap_m"], N["ads_pct"], N["ads_pct_from"], N["ads_min"]
    if b <= 0:
        return {"key": "free", "fee": 0, "ads": 0, "rest": 0}
    if b < s:
        return {"key": "save", "fee": 0, "ads": 0, "rest": b, "n": math.ceil(piece / b)}
    if b < s + ads_min:
        return {"key": "s_noads", "fee": s, "ads": 0, "rest": b - s}
    if b < m + ads_min:
        return {"key": "s_ads", "fee": s, "ads": b - s, "rest": 0}
    if b <= m + cap:
        return {"key": "m", "fee": m, "ads": b - m, "rest": 0}
    if b < big + cap:
        return {"key": "m_rest", "fee": m, "ads": cap, "rest": b - m - cap}
    if b <= big + pct_from:
        return {"key": "l", "fee": big, "ads": b - big, "rest": 0}
    ads = int(b / (1 + pct / 100) / 10 + 0.5) * 10
    return {"key": "l_pct", "fee": b - ads, "ads": ads, "rest": 0}


def budget(lang: str, demo: dict) -> str:
    b = BUDGET_STOPS[BUDGET_START]
    plan = budget_plan(b)
    num = lambda n: money(n, lang).replace("CHF ", "")
    text = demo["plans"][plan["key"]]
    steps = "".join("<li>" + e(x.replace("{a}", num(plan["ads"])).replace("{r}", num(plan["rest"])).replace("{n}", str(plan.get("n", ""))).replace("{p}", str(SITE["numbers"]["ads_pct"]))) + "</li>" for x in text["steps"])
    rest_label = demo["rest"] if plan["key"] == "m_rest" else demo["saved"]
    split = "".join(
        f'<div id="bd-{key}"{"" if value else " hidden"}><dt><i class="key key--{key}"></i><span>{e(label)}</span></dt><dd>{money(value, lang)}</dd></div>'
        for key, label, value in (("fee", demo["fee"], plan["fee"]), ("ads", demo["ads"], plan["ads"]), ("rest", rest_label, plan["rest"])))
    bars = "".join(f'<i class="bar bar--{key}" style="flex-grow:{value}"></i>' for key, value in (("fee", plan["fee"]), ("ads", plan["ads"]), ("rest", plan["rest"])))
    return f"""<section class="stage wrap" id="sketch" aria-labelledby="sketch-h">
<h2 class="vh" id="sketch-h">{e(demo['h'])}</h2>
<form class="panel panel--budget" id="budget-form" autocomplete="off" onsubmit="return false">
<div class="budget__ask"><label class="budget__label" for="bd-range">{e(demo['label'])}</label>
<p class="budget__sum"><output id="bd-sum" for="bd-range">{money(b, lang)}</output> <span>{e(demo['per'])}</span></p>
<input type="range" id="bd-range" min="0" max="{len(BUDGET_STOPS) - 1}" step="1" value="{BUDGET_START}">
<p class="budget__ends" aria-hidden="true"><span>{money(BUDGET_STOPS[0], lang)}</span><span>{money(BUDGET_STOPS[-1], lang)}</span></p></div>
<div class="budget__plan" aria-live="polite">
<p class="budget__name"><span id="bd-name">{e(text['name'])}</span><span class="tag" id="bd-zero" hidden>{e(TEXT[lang]['price_fmt']['free'])}</span></p>
<div class="budget__bar" id="bd-bar" aria-hidden="true">{bars}</div>
<dl class="budget__split">{split}</dl>
<p class="budget__h">{e(demo['steps_h'])}</p>
<ol class="budget__steps" id="bd-steps">{steps}</ol>
<p class="fine">{e(demo['note'])}</p>
</div>
<div class="panel__foot f-foot"><p>{e(demo['caption'])}</p><a class="btn" href="#brief" id="bd-cta">{e(demo['cta'])}</a></div>
</form>
</section>
"""


# ---- the routine drawing of the workshop page

def flow(lang: str, demo: dict) -> str:
    start = demo["start"]
    when = {key: (label, phrase) for key, label, phrase in demo["when"]}
    then = {key: (label, phrase) for key, label, phrase in demo["then"]}
    boxes = f'<li class="flow__when">{e(when[start["when"]][0])}</li>' + "".join(f"<li>{e(then[k][0])}</li>" for k in start["then"]) + f'<li class="flow__end">{e(demo["end"])}</li>'
    say = when[start["when"]][1] + ": " + ", ".join(then[k][1] for k in start["then"]) + "."
    return f"""<section class="stage wrap" id="sketch" aria-labelledby="sketch-h">
<h2 class="vh" id="sketch-h">{e(demo['h'])}</h2>
<form class="panel panel--flow" id="flow-form" autocomplete="off" onsubmit="return false">
{name_field(lang)}
<fieldset class="chips f-when"><legend>{e(demo['when_label'])}</legend><div class="chips__row">{chips('when', [(k, label) for k, label, _ in demo['when']], start['when'])}</div></fieldset>
<fieldset class="chips f-then"><legend>{e(demo['then_label'])}</legend><div class="chips__row">{chips('then', [(k, label) for k, label, _ in demo['then']], start['then'], kind='checkbox')}</div></fieldset>
<div class="flowbox f-frame">
<p class="flowbox__title">{t(lang, demo['title'])}<span class="tag">{e(demo['tag'])}</span></p>
<ol class="flow" id="flow">{boxes}</ol>
<p class="flowbox__say" id="flow-say">{e(say)}</p>
</div>
<div class="panel__foot f-foot"><p>{e(demo['caption'])}</p><a class="btn" href="#brief" id="flow-cta">{e(demo['cta'])}</a></div>
</form>
</section>
"""


def stage(lang: str, path: str, demo: dict) -> str:
    if demo["kind"] == "budget":
        return budget(lang, demo)
    if demo["kind"] == "flow":
        return flow(lang, demo)
    return sketch(lang, path, demo["views"], demo["controls"], demo["h"])


# ---- sections shared by the home page and the part pages

def track(steps: list, free_until: str) -> str:
    """A line of steps that is thick and yellow for as long as it costs nothing."""
    last_free = max(i for i, x in enumerate(steps) if x["free"])
    out = ""
    for i, x in enumerate(steps):
        cls = ("is-free" if x["free"] else "") + (" is-edge" if i == last_free else "")
        tag = f'<span class="tag track__tag">{e(free_until)}</span>' if i == last_free else ""
        out += f'<li class="{cls.strip()}">{tag}<span class="track__n" aria-hidden="true">{i + 1}</span><h3>{e(x["h"])}</h3><p>{e(x["text"])}</p></li>'
    return f'<ol class="track" style="--n:{len(steps)}">{out}</ol>'


def faq(sid: str, h: str, items: list) -> str:
    body = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in items)
    return section(sid, h, "", body, body_class="faq")


def brief(lang: str, path: str, free_id: str) -> str:
    c, mail = TEXT[lang], SITE["contact_email"]
    b, rc = c["brief"], c["brief"]["receipt"]
    action = f' action="mailto:{e(mail)}" method="post" enctype="text/plain"' if mail else ""
    privacy_url = up(path) + HOME[lang] + c["legal"]["privacy"]["slug"]
    return f"""<section class="band" id="brief"><div class="brief wrap">
<div class="brief__intro"><h2>{e(b['h'])}</h2><p class="lead">{e(b['lead'])}</p><ul class="brief__points">{''.join(f'<li>{e(x)}</li>' for x in b['points'])}</ul>
<div class="receipt" id="receipt"><p class="receipt__h">{e(rc['h'])}</p>
<ul class="receipt__lines" id="rc-lines"></ul>
<p class="receipt__empty" id="rc-empty">{e(rc['empty'])}</p>
<button type="button" class="receipt__add" id="rc-add" value="{free_id}">{e(rc['add'])}</button>
<dl class="receipt__sums" id="rc-sums" hidden><div id="rc-once"><dt></dt><dd></dd></div><div id="rc-month"><dt>{e(rc['month'])}</dt><dd></dd></div></dl>
<p class="receipt__due"><span>{e(rc['due'])}</span><span class="tag">{e(c['price_fmt']['free'])}</span></p>
<p class="receipt__note">{e(rc['note'])}</p>
<button type="button" class="receipt__clear" id="rc-clear" hidden>{e(rc['clear'])}</button>
</div></div>
<form class="brief__form" id="brief-form"{action} novalidate>
<label class="field"><span>{e(b['brand'])}</span><input name="brand" id="bf-brand" type="text" maxlength="60" autocomplete="organization"></label>
<label class="field"><span>{e(b['sells'])}</span><input name="sells" id="bf-sells" type="text" maxlength="120" required></label>
<label class="field"><span>{e(b['site'])}</span><input name="site" type="text" inputmode="url" maxlength="200" autocomplete="url"></label>
<label class="field"><span>{e(b['email'])}</span><input name="email" type="email" maxlength="120" required autocomplete="email"></label>
<label class="field wide"><span>{e(b['notes'])}</span><textarea name="notes" id="bf-notes" rows="5" maxlength="1500"></textarea></label>
<div class="brief__send wide"><button class="btn" type="submit">{e(b['submit'])}</button><button class="btn btn--ghost" type="button" id="brief-copy" hidden>{e(b['copy'])}</button></div>
<p class="brief__note wide" id="brief-note" role="status"></p>
<p class="fine wide">{e(b['privacy'])} <a class="link" href="{privacy_url}">{e(c['footer']['privacy'])}</a></p>
</form>
</div></section>
"""


def site_data(lang: str, path: str, demo: dict | None, views: list) -> str:
    """What the script needs to know, as one block of JSON at the end of the page."""
    c, r = TEXT[lang], up(path)
    b, s = c["brief"], c["sketch"]
    data = {
        "lang": lang,
        "mail": SITE["contact_email"],
        "sep": "," if lang == "en" else "’",
        "cta": c["cta"], "ctaCount": c["cta_count"],
        "fmt": c["price_fmt"],
        "rows": {rid: [x["name"], SITE["prices"][rid][0], SITE["prices"][rid][1]] for rid, x in c["rows"].items()},
        "brief": {"subject": b["subject"], "labels": b["mail"], "sent": b["sent"], "nomail": b["nomail"], "copy": b["copy"], "copied": b["copied"],
                  "once": b["receipt"]["once"], "onceFrom": b["receipt"]["once_from"], "month": b["receipt"]["month"], "remove": b["receipt"]["remove"]},
        "sketch": {"cat": SITE["sketch"]["cat"], "look": SITE["sketch"]["look"], "noname": s["noname"], "slug": s["slug"], "aria": s["aria"], "line": s["brief_line"],
                   "cats": s["cats"], "looks": dict(map(tuple, s["looks"])), "sets": SETS, "engraving": SITE["numbers"]["engraving"],
                   "each": s["views"]["extras"]["each"], "off": s["views"]["extras"]["off"], "engraved": s["views"]["extras"]["engraved"],
                   "views": {v: {"caption": s["views"][v]["caption"], "more": s["views"][v]["more"],
                                 "href": r + part_path(lang, next(p for p in c["parts"] if p["id"] == VIEW_PART[v]))} for v in views}},
    }
    if demo and demo["kind"] == "budget":
        P, N = SITE["prices"], SITE["numbers"]
        data["budget"] = {"stops": BUDGET_STOPS, "plans": demo["plans"], "rest": demo["rest"], "saved": demo["saved"], "line": demo["brief_line"],
                          "pick": {"free": "mkt_plan", "save": "mkt_plan", "s_noads": "mkt_s", "s_ads": "mkt_s", "m": "mkt_m", "m_rest": "mkt_m", "l": "mkt_l", "l_pct": "mkt_l"},
                          "k": {"s": P["mkt_s"][0], "m": P["mkt_m"][0], "l": P["mkt_l"][0], "piece": P["mkt_measure"][0],
                                "cap": N["ads_cap_m"], "pct": N["ads_pct"], "pctFrom": N["ads_pct_from"], "adsMin": N["ads_min"]}}
    if demo and demo["kind"] == "flow":
        data["flow"] = {"when": {k: [label, phrase] for k, label, phrase in demo["when"]}, "then": {k: [label, phrase] for k, label, phrase in demo["then"]},
                        "end": demo["end"], "line": demo["brief_line"], "pick": "ws_drawing"}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script id="site-data" type="application/json">{blob}</script>\n<script src="{r}assets/site.js?v={ver("site.js")}" defer></script>\n'


def page(lang: str, path: str, key: str, title: str, desc: str, alternates: dict, body: str, current: str, demo: dict | None, views: list) -> str:
    return (head(lang, path, title, desc, alternates) + f'<body data-page="{key}">\n' + sprite() + top(lang, path, alternates, current)
            + '<main id="main">\n' + body + "</main>\n" + foot(lang, path, alternates) + site_data(lang, path, demo, views) + "</body>\n</html>\n")


# ---- the home page

def home(lang: str) -> str:
    c, path = TEXT[lang], HOME[lang]
    r = up(path)
    views = ["shop", "found", "orders", "extras", "month"]

    sv = c["services"]
    index = "".join(f'<li><a href="#part-{p["id"]}">{e(p["name"])}</a></li>' for p in c["parts"])
    blocks = ""
    for i, p in enumerate(c["parts"], 1):
        url = r + part_path(lang, p)
        more = sv["all"].replace("{n}", str(part_count(p))).replace("{part}", p["name"])
        blocks += (f'<div class="part" id="part-{p["id"]}"><span class="part__no">{i:02d}</span><h3 class="part__h"><a href="{url}">{e(p["name"])}</a></h3><p class="part__lead">{e(p["lead"])}</p>'
                   f'{rows(p["home"], lang)}<p class="part__more"><a class="link" href="{url}">{e(more)}</a></p></div>')
    services = (f'<section class="sec sec--wide sec--cards wrap" id="services">\n<div class="sec__head"><h2>{e(sv["h"])}</h2><p class="lead">{e(sv["lead"])}</p>'
                f'<nav class="index" aria-label="{e(sv["index_label"])}"><ul>{index}</ul></nav></div>\n'
                f'<div class="sec__body">{blocks}<p class="fine">{e(sv["note"])}</p></div>\n</section>\n')

    hw = c["how"]
    how = section("how", hw["h"], hw["lead"], track(hw["steps"], hw["free_until"]), wide=True)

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
    who = section("who", c["who"]["h"], "", "".join(f"<p>{e(x)}</p>" for x in c["who"]["text"]), body_class="say")
    body = (hero(lang, "home", c["hero"]["l1"], c["hero"]["sub"]) + sketch(lang, path, views, ["name", "cat", "look"], c["sketch"]["h"])
            + services + how + work + who + faq("questions", c["faq"]["h"], c["faq"]["items"]) + brief(lang, path, c["parts"][0]["home"][0]))
    return page(lang, path, "home", c["title"], c["description"], HOME, body, "", None, views)


# ---- the page of one part

def block(lang: str, b: dict, n: int) -> str:
    if b["kind"] == "steps":
        return section(f"steps-{n}", b["h"], b.get("lead", ""), track(b["items"], b["free_until"]), wide=True)
    if b["kind"] == "points":
        return section(f"points-{n}", b["h"], b.get("lead", ""), '<dl class="points">' + "".join(f"<div><dt>{e(h)}</dt><dd>{e(text)}</dd></div>" for h, text in b["items"]) + "</dl>")
    if b["kind"] == "systems":
        cols = ""
        for x in b["items"]:
            lines = "".join(f"<div><dt>{e(label)}</dt><dd>{e(text)}</dd></div>" for label, text in zip(b["labels"], x["rows"]))
            lines += f'<div class="system__price"><dt>{e(b["labels"][-1])}</dt><dd>{money(amount(x["price"]), lang)}</dd></div>'
            cols += f'<div class="system"><h3>{e(x["name"])}</h3><dl>{lines}</dl></div>'
        return section(f"systems-{n}", b["h"], b.get("lead", ""), f'<div class="systems">{cols}</div><p class="fine">{e(b["note"])}</p>', wide=True)
    raise ValueError("unknown block: " + b["kind"])


def part_page(lang: str, i: int) -> tuple[str, str]:
    c = TEXT[lang]
    part, pp = c["parts"][i], c["part_page"]
    path = part_path(lang, part)
    r = up(path)
    demo = part["demo"]
    views = demo.get("views", [])

    groups = "".join(f'<h3 class="group">{e(g["h"])}</h3>{rows(g["rows"], lang)}' for g in part["groups"])
    prices = (f'<section class="sec wrap" id="prices">\n<div class="sec__head"><h2>{e(pp["prices_h"])}</h2><p class="lead">{e(pp["prices_lead"])}</p></div>\n'
              f'<div class="sec__body">{groups}<p class="fine">{e(c["services"]["note"])}</p></div>\n</section>\n')
    blocks = "".join(block(lang, b, n) for n, b in enumerate(part.get("blocks", []), 1))
    others = "".join(
        f'<li class="row row--link"><h3><a href="{r + part_path(lang, p)}">{e(p["name"])}</a></h3><p>{e(p["lead"])}</p><span class="price">{e(pp["lines"].replace("{n}", str(part_count(p))))}</span></li>'
        for p in c["parts"] if p["id"] != part["id"])
    others = section("others", pp["others_h"], pp["others_lead"], f'<ul class="rows rows--links">{others}</ul>')
    body = (hero(lang, part["id"], part["l1"], part["sub"]) + stage(lang, path, demo) + prices + blocks
            + faq("questions", pp["faq_h"], part["faq"]) + others + brief(lang, path, part["home"][0]))
    return path, page(lang, path, part["id"], part["title"], part["description"], part_alternates(i), body, part["id"], demo, views)


# ---- imprint, privacy, not found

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
    doc = c["legal"][kind]
    path = HOME[lang] + doc["slug"]
    alternates = {code: HOME[code] + TEXT[code]["legal"][kind]["slug"] for code in LANGS}
    body = f'<h2>{e(doc["responsible"])}</h2>{company(lang)}'
    if kind == "imprint":
        body += f'<h2>{e(doc["contact"])}</h2>{contact(lang)}'
    body += "".join(f"<h2>{e(h)}</h2><p>{linked(fill(text, lang))}</p>" for h, text in doc["sections"])
    r = up(path)
    out = (head(lang, path, f'{doc["title"]}: {SITE["brand"]}', doc["title"], alternates) + f'<body data-page="{kind}">\n' + top(lang, path, alternates, brief=False)
           + f'<main id="main" class="wrap prose">\n<p><a class="link" href="{r + HOME[lang] or "./"}">{e(c["legal"]["back"])}</a></p>\n<h1>{e(doc["title"])}</h1>\n{body}\n</main>\n'
           + foot(lang, path, alternates) + "</body>\n</html>\n")
    return path, out


def not_found() -> str:
    """One page for every missing address; it sits at any depth, so its links start at the site's root."""
    en, de = TEXT["en"]["notfound"], TEXT["de"]["notfound"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(en['title'])}: {e(SITE['brand'])}</title>
<meta name="robots" content="noindex">
<link rel="icon" href="{BASE_PATH}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{BASE_PATH}assets/site.css?v={ver('site.css')}">
</head>
<body>
<header class="top-bar"><div class="top wrap"><a class="mark" href="{BASE_PATH}">{TAG}<span>{e(SITE['brand'])}</span></a></div></header>
<main id="main" class="wrap prose">
<h1>{e(en['text'])}</h1>
<p><a class="link" href="{BASE_PATH}">{e(en['link'])}</a></p>
<p lang="de">{e(de['text'])} <a class="link" href="{BASE_PATH}de/">{e(de['link'])}</a></p>
</main>
</body>
</html>
"""


# ---- writing it all out

def weight_kb(doc: str) -> int:
    """What the first view of a page transfers, pictures aside: page, stylesheet, script (compressed) and the typeface."""
    parts = [gzip.compress(doc.encode("utf-8")), gzip.compress((SRC / "site.css").read_bytes()), gzip.compress((SRC / "site.js").read_bytes())]
    return math.ceil((sum(len(p) for p in parts) + sum(f.stat().st_size for f in (SRC / "fonts").glob("*.woff2"))) / 1024)


def write(path: str, text: str) -> None:
    target = OUT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def check_content() -> list[str]:
    """Both languages must offer the same lines in the same places, and every line needs a price."""
    faults = []
    en = TEXT["en"]
    for lang in LANGS:
        c = TEXT[lang]
        faults += [f"{lang}: line {rid} has no price in site.json" for rid in c["rows"] if rid not in SITE["prices"]]
        faults += [f"{lang}: price {rid} has no line" for rid in SITE["prices"] if rid not in c["rows"]]
        if [p["id"] for p in c["parts"]] != [p["id"] for p in en["parts"]]:
            faults.append(f"{lang}: the parts differ from the English ones")
            continue
        for p, q in zip(c["parts"], en["parts"]):
            if [g["rows"] for g in p["groups"]] != [g["rows"] for g in q["groups"]] or p["home"] != q["home"]:
                faults.append(f"{lang}: part {p['id']} lists other lines than the English page")
            faults += [f"{lang}: part {p['id']} names the unknown line {rid}" for g in p["groups"] for rid in g["rows"] if rid not in c["rows"]]
            if SITE["prices"][p["home"][0]][1] != "free":
                faults.append(f"{lang}: part {p['id']} does not start with its free first piece")
    return faults


def main() -> int:
    if SITE["launch"]:
        missing = [k for k in ("name", "street", "postcode_city") if not SITE["legal"][k]] + ([] if SITE["contact_email"] else ["contact_email"])
        if missing:
            print("cannot launch: site.json still lacks " + ", ".join(missing), file=sys.stderr)
            return 1
    faults = check_content()
    if faults:
        print("\n".join(faults), file=sys.stderr)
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
    for lang in LANGS:
        doc = home(lang)
        kb = weight_kb(doc)
        write(HOME[lang] + "index.html", doc.replace("{kb}", str(kb)))
        pages.append(HOME[lang])
        print(f"{lang}: home page, {kb} KB on the first view without pictures")
        for i in range(len(TEXT[lang]["parts"])):
            path, doc = part_page(lang, i)
            write(path + "index.html", doc)
            pages.append(path)
        for kind in ("imprint", "privacy"):
            path, doc = legal_page(lang, kind)
            write(path + "index.html", doc)
            pages.append(path)
    write("404.html", not_found())
    if SITE["launch"]:
        urls = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{SITE['updated']}</lastmod></url>" for p in pages)
        write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')

    left = [str(p.relative_to(OUT)) for p in OUT.rglob("*.html") if re.search(r"\{(chf:|n:|kb|host|updated)", p.read_text(encoding="utf-8"))]
    if left:
        print("unfilled placeholder in: " + ", ".join(left), file=sys.stderr)
        return 1
    print(f"built {len(pages) + 1} pages into {OUT.relative_to(ROOT)}/ ({'LAUNCHED' if SITE['launch'] else 'preview: search engines are told not to list it'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
