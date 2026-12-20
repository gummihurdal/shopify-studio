#!/usr/bin/env python3
"""Builds the Kontor Studio site into docs/ (served by GitHub Pages at kontorstudio.eu).

Design (2026-12-17 redo): "the merchant's office": deep Kontor green and brass on a cool paper ground,
Instrument Serif for display, Geist for text and figures. Nine services of equal weight, one page each;
the white-label app (Alongo) and security & backups have their own richer pages.

German is the default at the root, English under /en/. Texts: T("English", "Deutsch") here,
<key>_de in site.json. Plain CSS (src/styles.css), a small script (src/site.js), no outside requests.
"""
from __future__ import annotations

import html
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
SRC, OUT = ROOT / "src", ROOT / "docs"
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
SERVICES, WORK = SITE["services"], SITE["work"]
SVC = {s["slug"]: s for s in SERVICES}
BRAND = SITE["brand"]
BASE = SITE["base_url"]
B = urlparse(BASE).path
HOST = BASE[: -len(B)] if B != "/" else BASE[:-1]
EMAIL = SITE["contact_email"]
DEMO = SITE["demo_url"]
LEGAL = SITE.get("legal", {})
V = SITE["updated"]
GUIDES = SITE.get("guides", [])
GDE = {g["slug"]: g for g in GUIDES}
LIVE = bool(SITE["launch"])

LANG = "de"
CUR = ("home", None)

ROUTES = {"home": ("", ""), "services": ("leistungen/", "services/"), "work": ("arbeiten/", "work/"),
          "process": ("prozess/", "process/"), "contact": ("kontakt/", "contact/"), "guides": ("ratgeber/", "guides/"),
          "imprint": ("impressum/", "imprint/"), "privacy": ("datenschutz/", "privacy/")}
NAMES = {"services": ("Services", "Leistungen"), "work": ("Work", "Arbeiten"), "process": ("Process", "Prozess"),
         "contact": ("Contact", "Kontakt"), "imprint": ("Imprint", "Impressum"),
         "privacy": ("Privacy", "Datenschutz"), "home": ("Home", "Startseite"), "guides": ("Guides", "Ratgeber")}


def e(s) -> str:
    return html.escape(str(s), quote=True)


def T(en, de):
    return de if LANG == "de" else en


def F(o: dict, k: str) -> str:
    return o.get(k + "_de", o[k]) if LANG == "de" else o[k]


def path_of(key: str, lang: str, slug: str | None = None) -> str:
    de, en = ROUTES[key]
    p = de if lang == "de" else "en/" + en
    if slug:
        s = SVC[slug] if key == "services" else GDE[slug]
        p += (s["slug_de"] if lang == "de" else s["slug"]) + "/"
    return p


def u(key: str, slug: str | None = None, lang: str | None = None) -> str:
    return B + path_of(key, lang or LANG, slug)


def a(path: str) -> str:
    return B + path


def L(lang: str | None = None) -> str:
    return lang or LANG


# ---- icons (Lucide shapes, drawn inline)

ICONS = {
    "up-right": '<path d="M7 7h10v10"/><path d="M7 17 17 7"/>',
    "menu": '<path d="M4 7h16"/><path d="M4 12h16"/><path d="M4 17h16"/>',
    "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "mail": '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "copy": '<rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
    "lock": '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "play": '<path d="M6 4l14 8-14 8z"/>',
}


def icon(name: str, size: int = 16) -> str:
    return (f'<svg class="i" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


# ---- the nine drawn motifs (48 x 48; class "ac" is the brass stroke that draws itself on hover)

MOTIFS = {
    "web": '<rect x="5" y="9" width="38" height="30" rx="3"/><path d="M5 16h38"/><path d="M10 12.5h.01M14 12.5h.01"/>'
           '<rect class="ac" pathLength="1" x="10" y="21" width="12" height="13" rx="1"/><path class="ac" pathLength="1" d="M27 22h11M27 27.5h11M27 33h7"/>',
    "shop": '<path d="M9 17h30l-2.5 23h-25z"/><path class="ac" pathLength="1" d="M18 21v-6a6 6 0 0 1 12 0v6"/><path d="M17 31h14"/>',
    "app": '<rect x="14" y="5" width="20" height="38" rx="4"/><path d="M21 9.5h6"/>'
           '<rect class="ac" pathLength="1" x="18.5" y="15" width="11" height="9" rx="1.5"/><path class="ac" pathLength="1" d="M18.5 29h11M18.5 33.5h7"/>',
    "whitelabel": '<rect x="4" y="13" width="15" height="27" rx="3"/><rect x="16.5" y="9" width="15" height="29" rx="3" class="fill"/>'
                  '<rect class="ac fill" pathLength="1" x="29" y="5" width="15" height="31" rx="3"/><path d="M33.5 9h6"/>',
    "flow": '<rect x="5" y="7" width="14" height="14" rx="3"/><rect x="29" y="27" width="14" height="14" rx="3"/>'
            '<path class="ac" pathLength="1" d="M19 14h7a4 4 0 0 1 4 4v6m-3-3 3 3 3-3"/><path d="M29 34h-7a4 4 0 0 1-4-4v-6m3 3-3-3-3 3"/>',
    "code": '<path d="M16 8h-2a3 3 0 0 0-3 3v7a3 3 0 0 1-3 3 3 3 0 0 1 3 3v7a3 3 0 0 0 3 3h2"/>'
            '<path d="M32 8h2a3 3 0 0 1 3 3v7a3 3 0 0 0 3 3 3 3 0 0 0-3 3v7a3 3 0 0 1-3 3h-2"/><path class="ac" pathLength="1" d="m21 18-4 4 4 4m6-8 4 4-4 4"/>',
    "shield": '<path d="M24 5 39 10v11c0 10-6.5 16.5-15 21-8.5-4.5-15-11-15-21V10z"/><path class="ac" pathLength="1" d="m17 23.5 5 5 9.5-10"/>',
    "growth": '<path d="M6 41h36"/><rect x="10" y="29" width="6" height="12"/><rect x="21" y="23" width="6" height="18"/><rect x="32" y="15" width="6" height="26"/>'
              '<path class="ac" pathLength="1" d="m8 22 9-7 8 4 13-11m-5 0h5v5"/>',
    "pulse": '<circle cx="24" cy="24" r="18"/><path class="ac" pathLength="1" d="M9 25h7l3.5-8 5.5 15 3.5-8H39"/>',
}


def motif(name: str, cls: str = "motif") -> str:
    return (f'<svg class="{cls}" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{MOTIFS[name]}</svg>')


MARK = ('<svg class="mark" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="7" fill="#1d5a4d"/>'
        '<path d="M11 8v16M11 17l9-9M14.5 14.5 21 24" stroke="#d6b35f" stroke-width="2.6" stroke-linecap="square" fill="none"/></svg>')


# ---- frames: browser and phone, drawn in CSS around real screens

def img(src: str, alt: str, w: int, h: int, lazy: bool = True, cls: str = "", srcset: str = "", sizes: str = "", prio: bool = False) -> str:
    attrs = f' class="{cls}"' if cls else ""
    if srcset:
        attrs += f' srcset="{srcset}" sizes="{sizes}"'
    attrs += ' loading="lazy"' if lazy else ""
    attrs += ' fetchpriority="high"' if prio else ""
    return f'<img src="{a(src)}"{attrs} alt="{e(alt)}" width="{w}" height="{h}" decoding="async">'


def phone_img(path: str, alt: str, lazy=True, cls="") -> str:
    """A phone screen (560 x 1212) with a 280 px twin for screens that do not need more."""
    small = path.replace(".webp", "-280.webp")
    return img(path, alt, 560, 1212, lazy, cls, f"{a(small)} 280w, {a(path)} 560w", "(min-width: 1000px) 220px, 30vw")


def desktop_img(slug: str, alt: str, lazy=True, prio=False, cls="") -> str:
    p = f"assets/work/{slug}-desktop"
    return img(f"{p}-1200.webp", alt, 1200, 800, lazy, cls,
               f"{a(p + '-800.webp')} 800w, {a(p + '-1200.webp')} 1200w, {a(p + '.webp')} 1600w",
               "(min-width: 1100px) 680px, 92vw", prio)


def browser(inner: str, addr: str, cls: str = "") -> str:
    return (f'<div class="browser {cls}"><div class="b-bar" aria-hidden="true"><i></i><i></i><i></i>'
            f'<span class="b-addr">{addr}</span></div><div class="b-screen">{inner}</div></div>')


def phone(inner: str, cls: str = "") -> str:
    return f'<div class="phone {cls}"><div class="p-screen">{inner}</div></div>'


def addr(w: dict) -> str:
    if w.get("host"):
        return e(w["host"])
    return f'{icon("lock", 11)} {T("private", "privat")}'


def alongo_img(screen: str, alt: str, lazy=True) -> str:
    return phone_img(f"assets/work/alongo-{screen}-{LANG}.webp", alt, lazy)


ALONGO_SCREENS = [
    ("today", "Today: the next step of the programme", "Heute: der nächste Schritt im Programm"),
    ("program", "Programme: week by week", "Programm: Woche für Woche"),
    ("chat", "Group chat with chat rules", "Gruppenchat mit Chat-Regeln"),
    ("results", "My results: first and latest answers", "Meine Ergebnisse: erste und letzte Antworten"),
    ("certificate", "Certificate, ready as a PDF", "Zertifikat, fertig als PDF"),
    ("team", "Team console: what needs attention", "Team-Konsole: was Aufmerksamkeit braucht"),
]


def alongo_alt(screen: str) -> str:
    s = next(x for x in ALONGO_SCREENS if x[0] == screen)
    return T("Alongo app screen. ", "Bildschirm der App Alongo. ") + T(s[1], s[2])


# ---- frame

INLINE_JS = 'document.documentElement.classList.add("js")'


def head(title: str, desc: str, ld: list | None = None, noindex: bool = False, kind: str = "website") -> str:
    key, slug = CUR
    robots = '<meta name="robots" content="noindex, nofollow">\n' if not LIVE else ('<meta name="robots" content="noindex">\n' if noindex else "")
    data = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>\n"
                   for x in (ld or []))
    return f"""<!doctype html>
<html lang="{T('en', 'de-AT')}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}<link rel="canonical" href="{HOST}{u(key, slug)}">
<link rel="alternate" hreflang="de" href="{HOST}{u(key, slug, 'de')}">
<link rel="alternate" hreflang="en" href="{HOST}{u(key, slug, 'en')}">
<link rel="alternate" hreflang="x-default" href="{HOST}{u(key, slug, 'de')}">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="{kind}">
<meta property="og:url" content="{HOST}{u(key, slug)}">
<meta property="og:locale" content="{T('en_GB', 'de_AT')}">
<meta property="og:image" content="{BASE}assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(T('Kontor Studio: websites, shops, apps and the systems behind them', 'Kontor Studio: Websites, Shops, Apps und die Systeme dahinter'))}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0f3d34">
<link rel="icon" href="{a('assets/favicon.svg')}" type="image/svg+xml">
<link rel="preload" href="{a('assets/fonts/geist.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{a('assets/fonts/instrument-serif.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{a('assets/site.css')}?v={V}">
<script>{INLINE_JS}</script>
<script src="{a('assets/site.js')}?v={V}" defer></script>
{data}</head>
<body>
<a href="#main" class="skip">{T('Skip to content', 'Zum Inhalt')}</a>
"""


def brand_link() -> str:
    return f'<a href="{u("home")}" class="brand" aria-label="{BRAND}, {T("home page", "Startseite")}">{MARK}<span>Kontor <b>Studio</b></span></a>'


def lang_switch(cls: str = "lang") -> str:
    key, slug = CUR
    out = []
    for lg in ("de", "en"):
        if lg == LANG:
            out.append(f'<span class="on" aria-current="true" lang="{lg}"><span class="sr">{T("Language: ", "Sprache: ")}</span>{lg.upper()}</span>')
        else:
            out.append(f'<a href="{u(key, slug, lg)}" hreflang="{lg}" lang="{lg}"><span class="sr">{"Auf Deutsch lesen: " if lg == "de" else "Read in English: "}</span>{lg.upper()}</a>')
    return f'<div class="{cls}">{"".join(out)}</div>'


def header() -> str:
    key, slug = CUR
    cur = lambda k, s=None: ' aria-current="page"' if (key == k and slug == s) else ""  # noqa: E731
    panel = "".join(
        f'<li><a href="{u("services", s["slug"])}"{cur("services", s["slug"])}>{motif(s["motif"], "motif sm")}'
        f'<span><b>{e(F(s, "name"))}</b><small>{e(F(s, "card"))}</small></span></a></li>' for s in SERVICES)
    msvc = "".join(f'<li><a href="{u("services", s["slug"])}">{motif(s["motif"], "motif sm")}{e(F(s, "name"))}</a></li>' for s in SERVICES)
    wl = "white-label-apps"
    return f"""<header class="hdr">
<div class="wrap hdr-in">
{brand_link()}
<nav class="nav" aria-label="{T('Main navigation', 'Hauptnavigation')}">
<ul class="nav-l">
<li class="has-panel"><a href="{u('services')}"{cur('services')}>{T(*NAMES['services'])}<svg class="i chev" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></a>
<div class="panel"><ul class="panel-grid">{panel}</ul></div></li>
<li><a href="{u('services', wl)}"{cur('services', wl)}>{T('White-label apps', 'White-Label-Apps')}</a></li>
<li><a href="{u('work')}"{cur('work')}>{T(*NAMES['work'])}</a></li>
<li><a href="{u('process')}"{cur('process')}>{T(*NAMES['process'])}</a></li>
</ul>
</nav>
<div class="hdr-act">
{lang_switch()}
<a class="btn btn-brass hdr-cta" href="{u('contact')}">{T('Send an inquiry', 'Anfrage senden')}</a>
<button class="menu-btn" id="menu-btn" type="button" aria-expanded="false" aria-controls="menu"><span class="sr">{T('Menu', 'Menü')}</span>{icon('menu', 22)}</button>
</div>
</div>
<div class="mnav" id="menu" hidden>
<div class="wrap">
<p class="mnav-h">{T(*NAMES['services'])}</p>
<ul class="mnav-svc">{msvc}</ul>
<ul class="mnav-pages">
<li><a href="{u('services')}">{T('All services', 'Alle Leistungen')}</a></li>
<li><a href="{u('work')}">{T(*NAMES['work'])}</a></li>
<li><a href="{u('process')}">{T(*NAMES['process'])}</a></li>
<li><a href="{u('guides')}">{T(*NAMES['guides'])}</a></li>
<li><a href="{u('contact')}">{T(*NAMES['contact'])}</a></li>
</ul>
<a class="btn btn-brass mnav-cta" href="{u('contact')}">{T('Send an inquiry', 'Anfrage senden')}</a>
</div>
</div>
</header>
<main id="main">
"""


def vat_note() -> str:
    if not LEGAL.get("vat_note"):
        return ""
    return T("Final prices. As a small business, we do not charge VAT (§ 6 (1) 27 Austrian VAT Act).",
             "Endpreise. Als Kleinunternehmen berechnen wir keine Umsatzsteuer (§ 6 Abs. 1 Z 27 UStG).")


def footer() -> str:
    svc = "".join(f'<li><a href="{u("services", s["slug"])}">{e(F(s, "name"))}</a></li>' for s in SERVICES)
    return f"""</main>
<footer class="ftr">
<div class="wrap">
<div class="ftr-top">
<div class="ftr-brand">{brand_link()}
<p>{T('Websites, shops, apps and the systems behind them. Designed and built in Vienna, for clients across Europe.', 'Websites, Shops, Apps und die Systeme dahinter. Gestaltet und gebaut in Wien, für Kunden in ganz Europa.')}</p>
<a class="ftr-mail" href="mailto:{e(EMAIL)}">{e(EMAIL)}</a></div>
<nav class="ftr-cols" aria-label="{T('Footer', 'Fußzeile')}">
<div><p class="ftr-h">{T(*NAMES['services'])}</p><ul>{svc}</ul></div>
<div><p class="ftr-h">Studio</p><ul>
<li><a href="{u('services')}">{T('All services', 'Alle Leistungen')}</a></li>
<li><a href="{u('work')}">{T(*NAMES['work'])}</a></li>
<li><a href="{u('process')}">{T(*NAMES['process'])}</a></li>
<li><a href="{u('guides')}">{T(*NAMES['guides'])}</a></li>
<li><a href="{u('contact')}">{T(*NAMES['contact'])}</a></li>
<li><a href="{DEMO}" rel="noopener">{T('Alongo live demo', 'Alongo Live-Demo')}</a></li></ul></div>
<div><p class="ftr-h">{T('Legal', 'Rechtliches')}</p><ul>
<li><a href="{u('imprint')}">{T(*NAMES['imprint'])}</a></li>
<li><a href="{u('privacy')}">{T(*NAMES['privacy'])}</a></li></ul>
<p class="ftr-h ftr-h2">{T('Language', 'Sprache')}</p>{lang_switch('lang lang-ftr')}</div>
</nav>
</div>
<div class="ftr-bot"><span>© 2026 {BRAND}, {T('Vienna', 'Wien')}</span><span>{vat_note()}</span></div>
</div>
</footer>
</body>
</html>
"""


PAGES: list = []   # (key, slug) of every listed page, for the sitemap


def page(key: str, title: str, desc: str, body: str, slug: str | None = None, ld: list | None = None, kind: str = "website") -> None:
    global CUR
    CUR = (key, slug)
    if (key, slug) not in PAGES:
        PAGES.append((key, slug))
    target = OUT / path_of(key, LANG, slug) / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(head(title, desc, ld, kind=kind) + header() + body + footer(), encoding="utf-8")


# ---- sections

def hero() -> str:
    order = ["alongo", "grace", "bearly", "trading"]  # white-label first: no single service leads
    projects = [next(w for w in WORK if w["slug"] == k) for k in order]
    radios = "".join(f'<input class="sr sc-r" type="radio" name="showcase" id="sc-{w["slug"]}" value="{w["slug"]}"{" checked" if i == 0 else ""}>'
                     for i, w in enumerate(projects))
    slides = []
    for i, w in enumerate(projects):
        lazy = i > 0
        if w["visual"] == "phones":
            ph = "".join(phone(phone_img(f"assets/work/alongo-{k}-{LANG}.webp", alongo_alt(k), lazy=lazy), f"hp hp-{j}")
                         for j, k in enumerate(("program", "today", "chat")))
            slides.append(f'<div class="slide slide-{w["slug"]} slide-phones">{ph}</div>')
        else:
            pic = desktop_img(w["slug"], f'{F(w, "name")}: {T("the website on a computer", "die Website auf einem Computer")}', lazy=lazy)
            ph = phone_img(f'assets/work/{w["slug"]}-phone.webp', f'{F(w, "name")}: {T("on a phone", "auf dem Handy")}', lazy=lazy)
            slides.append(f'<div class="slide slide-{w["slug"]}">{browser(pic, addr(w), "hero-browser")}{phone(ph, "hero-phone")}</div>')
    tabs = "".join(f'<label for="sc-{w["slug"]}"><b>{e(F(w, "name"))}</b><span>{e(F(w, "kind"))}</span></label>' for w in projects)
    return f"""<section class="hero dark">
<div class="wrap hero-grid">
<div class="hero-copy">
<p class="hero-pre">Kontor Studio, {T('Vienna', 'Wien')}</p>
<h1>{T('Websites, shops and apps. Built exactly, looked after reliably.', 'Websites, Shops und Apps. Exakt gebaut, verlässlich betreut.')}</h1>
<p class="lead">{T('We design and build websites, Shopify shops, apps and white-label apps, automate routine work, program what does not exist yet, and secure and back up what is running.',
                   'Wir gestalten und bauen Websites, Shopify-Shops, Apps und White-Label-Apps, automatisieren Routinearbeit, programmieren, was es noch nicht gibt, und sichern, was läuft.')}</p>
<div class="actions">
<a class="btn btn-brass btn-lg" href="{u('contact')}">{T('Send an inquiry', 'Anfrage senden')}</a>
<a class="btn btn-line btn-lg" href="{u('work')}">{T('See the work', 'Arbeiten ansehen')}</a>
</div>
</div>
<fieldset class="showcase">
<legend class="sr">{T('Show a project', 'Projekt zeigen')}</legend>
{radios}
<div class="stage">{"".join(slides)}</div>
<div class="sc-tabs">{tabs}</div>
</fieldset>
</div>
</section>
"""


def section_head(h2: str, lead: str = "", cls: str = "") -> str:
    return f'<div class="sh {cls}"><h2>{h2}</h2>' + (f'<p>{lead}</p>' if lead else "") + "</div>"


def services_grid(h: str = "h3") -> str:
    cells = "".join(
        f'<li><a class="svc" href="{u("services", s["slug"])}">{motif(s["motif"])}'
        f'<{h}>{e(F(s, "name"))}</{h}><p>{e(F(s, "card"))}</p><span class="svc-price">{e(F(s, "from"))}</span></a></li>'
        for s in SERVICES)
    return f'<ul class="svc-grid">{cells}</ul>'


def services_section() -> str:
    return f"""<section class="sec light" id="services">
<div class="wrap">
{section_head(T('Nine services. One studio.', 'Neun Leistungen. Ein Studio.'),
              T('From the first sketch to the nightly backup. Commission one, or several together, with one contact for all of it.',
                'Vom ersten Entwurf bis zur nächtlichen Sicherung. Beauftragen Sie eine Leistung oder mehrere zusammen, mit einem Ansprechpartner für alles.'))}
{services_grid()}
<p class="note">{vat_note()}</p>
</div>
</section>
"""


def work_visual(w: dict, n: int, big: bool = False) -> str:
    name = F(w, "name")
    if w["visual"] == "phones":
        shots = "".join(phone(alongo_img(s, alongo_alt(s))) for s in ("program", "today", "chat"))
        return f'<div class="wv wv-phones tint-{w["tint"]}">{shots}</div>'
    pic = desktop_img(w["slug"], f'{name}: {T("on a computer", "auf einem Computer")}')
    ph = phone_img(f'assets/work/{w["slug"]}-phone.webp', f'{name}: {T("on a phone", "auf dem Handy")}')
    return f'<div class="wv tint-{w["tint"]}">{browser(pic, addr(w))}{phone(ph, "wv-phone")}</div>'


def work_item(w: dict, n: int) -> str:
    name = F(w, "name")
    if w.get("url"):
        label = F(w, "link") if w.get("link") else w["host"]
        link = f'<a class="tlink" href="{e(w["url"])}" rel="noopener">{e(label)}{icon("up-right", 15)}<span class="sr"> ({T("opens the site", "öffnet die Seite")})</span></a>'
    else:
        link = f'<span class="tlink is-private">{icon("lock", 14)}{T("Private: shown as pictures, no public address", "Privat: gezeigt als Bilder, ohne öffentliche Adresse")}</span>'
    svc = SVC[w["service"]]
    return (f'<article class="work reveal">{work_visual(w, n)}<div class="work-txt">'
            f'<p class="work-kind"><a href="{u("services", svc["slug"])}">{e(F(svc, "name"))}</a><span>{e(F(w, "kind"))}</span></p>'
            f'<h3>{e(name)}</h3><p>{e(F(w, "text"))}</p>{link}</div></article>')


def work_section(items: list | None = None, title: str | None = None, cls: str = "white") -> str:
    items = items if items is not None else WORK
    head_ = section_head(title or T('Real work, running today.', 'Echte Arbeit, heute in Betrieb.'),
                         T('A shop, a website with an iPhone app, our own white-label app and a private platform. Three of them you can open yourself.',
                           'Ein Shop, eine Website mit iPhone-App, unsere eigene White-Label-App und eine private Plattform. Drei davon können Sie selbst öffnen.')
                         if items is WORK else "")
    return f"""<section class="sec {cls}">
<div class="wrap">
{head_}
<div class="work-grid{' one' if len(items) == 1 else ''}">{"".join(work_item(w, WORK.index(w) + 1) for w in items)}</div>
</div>
</section>
"""


def wl_teaser() -> str:
    phones = "".join(phone(alongo_img(s, alongo_alt(s)), f"wlp wlp-{i}") for i, s in enumerate(("program", "today", "results")))
    facts = [T("One codebase for iPhone, Android and the web", "Eine Codebasis für iPhone, Android und das Web"),
             T("Your look, your words, your languages, your modules", "Ihr Auftritt, Ihre Worte, Ihre Sprachen, Ihre Module"),
             T("Programmes, questionnaires, group chat, certificates, team console", "Programme, Fragebögen, Gruppenchat, Zertifikate, Team-Konsole"),
             T("Database in Switzerland, in Zurich", "Datenbank in der Schweiz, in Zürich")]
    lis = "".join(f'<li>{icon("check", 16)}{f}</li>' for f in facts)
    return f"""<section class="sec dark wl-teaser">
<div class="wrap wl-grid">
<div class="wl-copy">
<p class="pre">{T('White-label apps', 'White-Label-Apps')}</p>
<h2>{T('A finished app. In your name.', 'Eine fertige App. In Ihrem Namen.')}</h2>
<p class="lead">{T('Alongo is our own app foundation, tested and running. We give it your look and your words, build what is missing, and look after it. For seminars, courses, coaching, prevention programmes, onboarding or a members’ community.',
                   'Alongo ist unser eigenes App-Fundament, getestet und in Betrieb. Wir geben ihm Ihren Auftritt und Ihre Worte, bauen, was fehlt, und betreuen es. Für Seminare, Kurse, Coaching, Präventionsprogramme, Onboarding oder eine Mitglieder-Gemeinschaft.')}</p>
<ul class="ticks">{lis}</ul>
<div class="actions">
<a class="btn btn-brass btn-lg" href="{DEMO}" rel="noopener">{icon('play', 14)}{T('Open the live demo', 'Live-Demo öffnen')}</a>
<a class="btn btn-line btn-lg" href="{u('services', 'white-label-apps')}">{T('How it works', 'So funktioniert es')}</a>
</div>
<p class="small">{T('In the demo you enter with one tap. The people and data in it are invented.', 'In die Demo gelangen Sie mit einem Tippen. Personen und Daten darin sind erfunden.')}</p>
</div>
<div class="wl-stage">{phones}</div>
</div>
</section>
"""


FINDINGS = [("h", "Admin sign-in without a second step", "Admin-Anmeldung ohne zweiten Schritt"),
            ("h", "Outdated library with a known weakness", "Veraltete Bibliothek mit bekannter Schwachstelle"),
            ("m", "Login form without a limit on attempts", "Login-Formular ohne Begrenzung der Versuche"),
            ("m", "Security headers missing (CSP, HSTS)", "Sicherheits-Header fehlen (CSP, HSTS)"),
            ("l", "Server names its software version", "Server nennt seine Softwareversion")]
SEV = {"h": ("High", "Hoch"), "m": ("Medium", "Mittel"), "l": ("Low", "Niedrig")}


def report_card() -> str:
    rows = "".join(f'<li><span class="sev sev-{k}">{T(*SEV[k])}</span><span class="rp-t">{T(en, de)}</span>'
                   f'<span class="rp-s">{icon("check", 13)}{T("Fixed, re-tested", "Behoben, erneut geprüft")}</span></li>' for k, en, de in FINDINGS)
    counts = "".join(f'<div class="rp-c rp-c-{k}"><b>{n}</b><span>{T(*SEV[k])}</span></div>' for k, n in (("h", 2), ("m", 2), ("l", 1)))
    return f"""<figure class="report">
<div class="rp-head"><div><p class="rp-k">{T('Security check, report', 'Sicherheitsprüfung, Bericht')}</p><p class="rp-host">{T('your-shop.example', 'ihr-shop.example')}</p></div><span class="rp-tag">{T('Example', 'Beispiel')}</span></div>
<div class="rp-sum">{counts}<div class="rp-c rp-done"><b>5/5</b><span>{T('closed', 'geschlossen')}</span></div></div>
<ol class="rp-list">{rows}</ol>
<figcaption>{T('An example with typical findings, not a client’s report.', 'Ein Beispiel mit typischen Befunden, kein Bericht eines Kunden.')}</figcaption>
</figure>"""


def security_teaser() -> str:
    pts = [T("Only your own systems, only with your written permission", "Nur Ihre eigenen Systeme, nur mit Ihrer schriftlichen Erlaubnis"),
           T("Every finding by severity, with how to fix it, and a re-test", "Jeder Befund nach Schweregrad, mit Lösungsweg, und eine erneute Prüfung"),
           T("Daily backups to separate storage, with a restore that has been tested", "Tägliche Sicherungen auf getrenntem Speicher, mit geprüfter Wiederherstellung")]
    lis = "".join(f'<li>{icon("check", 16)}{p}</li>' for p in pts)
    return f"""<section class="sec light">
<div class="wrap sec-split">
<div>
<p class="pre">{T('Security & backups', 'Sicherheit & Backups')}</p>
<h2>{T('Checked, hardened, backed up.', 'Geprüft, gehärtet, gesichert.')}</h2>
<p class="lead">{T('We look for the weak points of your website, shop or app before someone else does, close them, and keep a copy of your data somewhere else. We run a daily Shopify backup with a tested restore for a shop today.',
                   'Wir suchen die Schwachstellen Ihrer Website, Ihres Shops oder Ihrer App, bevor es jemand anderer tut, schließen sie und bewahren eine Kopie Ihrer Daten an einem anderen Ort auf. Eine tägliche Shopify-Sicherung mit geprüfter Wiederherstellung betreiben wir heute für einen Shop.')}</p>
<ul class="ticks">{lis}</ul>
<a class="btn btn-green btn-lg" href="{u('services', 'security-and-backups')}">{T('Security & backups', 'Sicherheit & Backups')}</a>
</div>
{report_card()}
</div>
</section>
"""


def steps() -> list:
    return T([("Inquiry", "You write what you have in mind. A few sentences are enough."),
              ("First conversation", "We answer within one working day and talk through what you need, and what you do not."),
              ("A fixed offer", "What we build, by when, and one price: fixed, or by the hour with an agreed ceiling. You decide in your own time."),
              ("Building in steps", "You see a working piece early and have your say at every step."),
              ("Handover & care", "Handed over so that you can run it yourself, or looked after by us if you prefer.")],
             [("Anfrage", "Sie schreiben, was Sie vorhaben. Ein paar Sätze genügen."),
              ("Erstes Gespräch", "Wir antworten innerhalb eines Werktags und klären im Gespräch, was Sie brauchen und was nicht."),
              ("Ein festes Angebot", "Was wir bauen, bis wann, und ein Preis: fest oder nach Stunden mit vereinbarter Obergrenze. Sie entscheiden in Ruhe."),
              ("Bauen in Schritten", "Sie sehen früh ein funktionierendes Stück und reden bei jedem Schritt mit."),
              ("Übergabe & Betreuung", "Übergeben, damit Sie es selbst führen können, oder von uns betreut, wenn Sie das möchten.")])


def steps_list(items: list, cls: str = "") -> str:
    lis = "".join(f'<li><span class="st-n" aria-hidden="true">{i}</span><h3>{t}</h3><p>{d}</p></li>' for i, (t, d) in enumerate(items, 1))
    return f'<ol class="steps {cls}">{lis}</ol>'


def process_section(cls: str = "white") -> str:
    return f"""<section class="sec {cls}">
<div class="wrap">
{section_head(T('How a project runs.', 'So läuft ein Projekt.'), T('Five steps, the same for a landing page and for an app. No surprises in between.', 'Fünf Schritte, gleich für eine Landingpage wie für eine App. Ohne Überraschungen dazwischen.'))}
{steps_list(steps())}
</div>
</section>
"""


def contact_section(preselect: str | None = None, compact: bool = False) -> str:
    chips = "".join(
        f'<label class="chip"><input type="radio" name="project" value="{e(F(s, "name"))}"{" checked" if s["slug"] == preselect else ""}>'
        f'{motif(s["motif"], "motif xs")}<span>{e(F(s, "name"))}</span></label>' for s in SERVICES)
    other = T("Something else", "Etwas anderes")
    chips += f'<label class="chip"><input type="radio" name="project" value="{other}"{" checked" if preselect is None else ""}><span>{other}</span></label>'
    nxt = T(["We read your inquiry and answer within one working day.", "A first conversation, by phone or video, about what you need.", "A written offer: scope, date and price."],
            ["Wir lesen Ihre Anfrage und antworten innerhalb eines Werktags.", "Ein erstes Gespräch, am Telefon oder per Video, über das, was Sie brauchen.", "Ein schriftliches Angebot: Umfang, Termin und Preis."])
    nx = "".join(f"<li>{x}</li>" for x in nxt)
    head_ = "" if compact else (f"<h2>{T('Tell us what you have in mind.', 'Erzählen Sie uns, was Sie vorhaben.')}</h2>\n"
                                f"<p class=\"lead\">{T('A few sentences are enough. No commitment, no payment details.', 'Ein paar Sätze genügen. Unverbindlich, ohne Zahlungsdaten.')}</p>\n")
    return f"""<section class="sec dark contact" id="inquiry">
<div class="wrap contact-grid">
<div class="contact-copy">
{head_}<p class="nx-h">{T('What happens next', 'Wie es weitergeht')}</p>
<ol class="nx">{nx}</ol>
<p class="contact-mail">{T('Or write directly:', 'Oder direkt schreiben:')} <a href="mailto:{e(EMAIL)}">{e(EMAIL)}</a></p>
</div>
<form class="form" id="brief" data-email="{e(EMAIL)}" novalidate>
<fieldset class="chips"><legend>{T('What is it about?', 'Worum geht es?')}</legend>{chips}</fieldset>
<div class="row2">
<label class="fl">{T('Your name', 'Ihr Name')}<input class="field" name="name" autocomplete="name" required maxlength="100"></label>
<label class="fl">{T('Email address', 'E-Mail-Adresse')}<input class="field" name="email" type="email" autocomplete="email" required maxlength="255"></label>
</div>
<label class="fl">{T('Company (optional)', 'Unternehmen (optional)')}<input class="field" name="company" autocomplete="organization" maxlength="120"></label>
<label class="fl">{T('Your project', 'Ihr Vorhaben')}<textarea class="field" name="message" required maxlength="3000" rows="5" placeholder="{T('What would you like to build or change? What matters to you?', 'Was möchten Sie bauen oder ändern? Was ist Ihnen wichtig?')}"></textarea></label>
<div class="form-bot"><p>{T('Nothing is sent from this page: your inquiry is prepared as an email for your own mail app.', 'Diese Seite sendet nichts: Ihre Anfrage wird als E-Mail für Ihr eigenes E-Mail-Programm vorbereitet.')}</p>
<button type="submit" class="btn btn-green btn-lg">{T('Prepare inquiry', 'Anfrage vorbereiten')}</button></div>
<p role="alert" class="form-err" id="brief-error" hidden data-msg="{T('Please enter your name, a valid email address and a few words about your project.', 'Bitte geben Sie Ihren Namen, eine gültige E-Mail-Adresse und ein paar Worte zu Ihrem Vorhaben ein.')}"></p>
<div class="draft" id="brief-note" role="status" hidden>
<p>{icon('check', 18)}{T('Your inquiry is ready. Send it with your email app, or copy it.', 'Ihre Anfrage ist bereit. Senden Sie sie mit Ihrem E-Mail-Programm oder kopieren Sie sie.')}</p>
<div class="draft-act">
<a class="btn btn-green" id="brief-mail" href="mailto:{e(EMAIL)}">{icon('mail')}{T('Open email', 'E-Mail öffnen')}</a>
<button type="button" class="btn btn-ghost" id="brief-copy" data-done="{T('Copied', 'Kopiert')}" data-fail="{T('Could not copy. Please open your email app.', 'Kopieren nicht möglich. Bitte öffnen Sie Ihr E-Mail-Programm.')}">{icon('copy')}<span>{T('Copy inquiry', 'Anfrage kopieren')}</span></button>
</div></div>
</form>
</div>
</section>
"""


def intro(h1: str, lead: str = "", crumb: str = "", extra: str = "", cls: str = "") -> str:
    c = f'<nav class="crumb" aria-label="{T("You are here", "Sie sind hier")}">{crumb}</nav>' if crumb else ""
    ld = f'<p class="lead">{lead}</p>' if lead else ""
    return f'<section class="intro dark {cls}"><div class="wrap intro-grid"><div class="intro-copy">{c}<h1>{h1}</h1>{ld}</div>{extra}</div></section>\n'


# ---- guides: texts in src/guides/<slug>.<lang>.md (a few header lines, "---", then a small markdown subset)

def guide_text(g: dict, lang: str | None = None) -> tuple:
    raw = (SRC / "guides" / f'{g["slug"]}.{lang or LANG}.md').read_text(encoding="utf-8")
    top, body = raw.split("\n---\n", 1)
    return dict(line.split(": ", 1) for line in top.strip().splitlines()), body


def inline(t: str) -> str:
    def link(m):
        text, target = m.group(1), m.group(2)
        kind, _, rest = target.partition(":")
        if kind == "svc":
            return f'<a href="{u("services", rest)}">{text}</a>'
        if kind == "guide":
            return f'<a href="{u("guides", rest)}">{text}</a>'
        if kind == "page":
            return f'<a href="{u(rest)}">{text}</a>'
        if kind == "demo":
            return f'<a href="{DEMO}" rel="noopener">{text}</a>'
        return f'<a href="{target}" rel="noopener">{text}</a>'
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", e(t))
    return re.sub(r"\[(.+?)\]\((.+?)\)", link, t)


def ledger(s: dict, picks: list | None = None) -> str:
    offers = [s["offers"][i] for i in picks] if picks else s["offers"]
    return '<ul class="ledger">' + "".join(
        f'<li><span>{e(F(o, "title"))}</span><i aria-hidden="true"></i><b>{e(F(o, "price"))}</b></li>' for o in offers) + "</ul>"


def md(body: str) -> str:
    out, para, items = [], [], []

    def flush():
        if para:
            out.append(f'<p>{inline(" ".join(para))}</p>')
            para.clear()
        if items:
            out.append('<ul class="dots">' + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
            items.clear()
    for line in body.splitlines() + [""]:
        if line.startswith("## "):
            flush()
            out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("- "):
            if para:
                flush()
            items.append(line[2:])
        elif line.startswith("{{prices "):
            flush()
            slug, *picks = line.strip("{} \n").split()[1:]
            out.append(ledger(SVC[slug], [int(x) for x in picks]) + (f'<p class="art-note">{vat_note()}</p>' if vat_note() else ""))
        elif not line.strip():
            flush()
        else:
            if items:
                flush()
            para.append(line.strip())
    return "\n".join(out)


def guide_card(g: dict, h: str = "h3") -> str:
    m, _ = guide_text(g)
    return (f'<article class="idx gd"><a class="idx-h" href="{u("guides", g["slug"])}"><{h}>{e(m["h1"])}</{h}></a>'
            f'<p>{e(m["desc"])}</p><a class="tlink" href="{u("guides", g["slug"])}">{T("Read the guide", "Ratgeber lesen")}'
            f'<span class="sr">: {e(m["short"])}</span></a></article>')


def guides_section() -> str:
    if not GUIDES:
        return ""
    return f"""<section class="sec light">
<div class="wrap">
{section_head(T('Before you commission anything.', 'Bevor Sie etwas beauftragen.'), T('Short guides with real figures: what a shop, a website or an app costs, what drives the price and what to ask.', 'Kurze Ratgeber mit echten Zahlen: was ein Shop, eine Website oder eine App kostet, was den Preis bestimmt und was Sie fragen sollten.'))}
<div class="idx-grid gd-grid">{"".join(guide_card(g) for g in GUIDES)}</div>
</div>
</section>
"""


def guides_page() -> str:
    return (intro(T("Guides: clear answers before you commission.", "Ratgeber: klare Antworten vor dem Auftrag."),
                  T("What a Shopify shop, a website or a white-label app costs, what drives the price, and what you should ask any studio, ours included.",
                    "Was ein Shopify-Shop, eine Website oder eine White-Label-App kostet, was den Preis bestimmt und was Sie jedes Studio fragen sollten, auch unseres."))
            + f'<section class="sec light"><div class="wrap"><div class="idx-grid gd-grid">{"".join(guide_card(g, "h2") for g in GUIDES)}</div></div></section>\n'
            + contact_section())


def svc_card(s: dict, h: str = "h2") -> str:
    offers = ledger(s) if s["offers"] else ('<ul class="ledger">' + f'<li><span>{T("Foundation, adaptation and support", "Fundament, Anpassung und Betreuung")}</span><i aria-hidden="true"></i><b>{e(F(s, "from"))}</b></li></ul>')
    return (f'<article class="idx reveal"><a class="idx-h" href="{u("services", s["slug"])}">{motif(s["motif"])}<{h}>{e(F(s, "name"))}</{h}></a>'
            f'<p>{e(F(s, "card"))}</p>{offers}'
            f'<a class="tlink" href="{u("services", s["slug"])}">{T("More about ", "Mehr zu ")}{e(F(s, "short"))}</a></article>')


def guide_page(g: dict) -> str:
    m, body = guide_text(g)
    s = SVC[g["service"]]
    crumb_ = (f'<a href="{u("guides")}">{T(*NAMES["guides"])}</a><span aria-hidden="true">/</span>'
              f'<span aria-current="page">{e(m["short"])}</span>')
    others = "".join(f'<li><a href="{u("guides", o["slug"])}"><span>{e(guide_text(o)[0]["short"])}</span></a></li>' for o in GUIDES if o is not g)
    stand = T("As of December 2026. Prices are those of our own price list.", "Stand: Dezember 2026. Die Preise sind die unserer eigenen Preisliste.")
    return (intro(e(m["h1"]), e(m["lead"]), crumb_, cls="intro-s art-intro")
            + f'<section class="sec white art"><div class="wrap prose article">{md(body)}<p class="art-note">{stand}</p></div></section>\n'
            + f'<section class="sec light"><div class="wrap sec-split narrow-l"><div>{section_head(T("The service behind this guide", "Die Leistung zu diesem Ratgeber"))}</div>{svc_card(s, "h3")}</div></section>\n'
            + f'<section class="sec white others"><div class="wrap"><p class="others-h">{T("More guides", "Weitere Ratgeber")}</p><ul class="others-grid">{others}</ul></div></section>\n'
            + contact_section(g["service"]))


# ---- what search engines read: titles, descriptions, structured data

SEO = {  # key or service slug: (title EN, title DE, description EN, description DE); {0}, {1} … are that service's offer prices
    "home": ("Kontor Studio, Vienna: websites, Shopify shops and apps", "Kontor Studio Wien: Websites, Shopify-Shops und Apps",
             "A studio in Vienna for web design, Shopify shops, apps and white-label apps. Published prices, a written offer, one contact for everything. For clients across Europe.",
             "Studio in Wien für Webdesign, Shopify-Shops, Apps und White-Label-Apps. Veröffentlichte Preise, schriftliches Angebot, ein Ansprechpartner. Für Kunden in ganz Europa."),
    "services": ("Services and prices", "Leistungen und Preise",
                 "Nine services with a price list: web design, Shopify, app development, white-label apps, automation, custom programming, security and backups, marketing, care and support.",
                 "Neun Leistungen mit Preisliste: Webdesign, Shopify, Apps, White-Label-Apps, Automatisierung, Programmierung, Sicherheit und Backups, Marketing, Betreuung und Support."),
    "work": ("Our work: a shop, a website with an app, a white-label app", "Unsere Arbeiten: Shop, Website mit App, White-Label-App",
             "Four projects that run today: the Shopify shop Bearly Straight, Grace for Every Day as a website and iPhone app, the white-label app Alongo and a private platform.",
             "Vier Projekte, die heute laufen: der Shopify-Shop Bearly Straight, Grace for Every Day als Website und iPhone-App, die White-Label-App Alongo und eine private Plattform."),
    "process": ("How we work: five steps from idea to finished project", "So arbeiten wir: fünf Schritte vom Vorhaben zum Projekt",
                "Inquiry, first conversation, a fixed offer, building in steps, handover and care. A fixed price, or work by the hour with a ceiling agreed before we start.",
                "Anfrage, erstes Gespräch, festes Angebot, Bauen in Schritten, Übergabe und Betreuung. Fixpreis oder Arbeit nach Stunden mit einer Obergrenze, vereinbart vor dem Start."),
    "contact": ("Contact and project inquiry", "Kontakt und Projektanfrage",
                "Write a few sentences about your project. Kontor Studio in Vienna answers within one working day and sends a written offer after a first conversation.",
                "Schreiben Sie ein paar Sätze zu Ihrem Vorhaben. Kontor Studio in Wien antwortet innerhalb eines Werktags und sendet nach einem ersten Gespräch ein schriftliches Angebot."),
    "guides": ("Guides: costs and questions before you commission", "Ratgeber: Kosten und Fragen vor dem Auftrag",
               "Short guides with real figures: what a Shopify shop, a website or a white-label app costs, what drives the price, and how to back up a Shopify shop.",
               "Kurze Ratgeber mit echten Zahlen: was ein Shopify-Shop, eine Website oder eine White-Label-App kostet, was den Preis bestimmt und wie man einen Shopify-Shop sichert."),
    "imprint": ("Imprint", "Impressum", "Imprint of Kontor Studio, Vienna: owner, address and contact.", "Impressum von Kontor Studio, Wien: Inhaberin, Anschrift und Kontakt."),
    "privacy": ("Privacy", "Datenschutz", "How Kontor Studio handles data on this website: no tracking scripts, no advertising, and what the hosting providers process.",
                "Wie Kontor Studio auf dieser Website mit Daten umgeht: keine Tracking-Skripte, keine Werbung, und was die Hosting-Anbieter verarbeiten."),
    "web-design": ("Web design in Vienna: websites and landing pages", "Webdesign Wien: Websites und Landingpages",
                   "Web design from Vienna: company websites and landing pages, designed and built in Webflow or as a fast static site. Landing page {0}, with a written offer.",
                   "Webdesign aus Wien: Firmen-Websites und Landingpages, gestaltet und gebaut in Webflow oder als schnelle statische Seite. Landingpage {0}, mit schriftlichem Angebot."),
    "shopify": ("Shopify shops built in Vienna: new shops, themes, redesigns", "Shopify-Shop erstellen lassen: Studio in Wien",
                "Have your Shopify shop built by a studio in Vienna: a new shop {0}, your Figma design in Liquid, theme changes, redesign, conversion work and care.",
                "Shopify-Shop erstellen lassen, vom Studio in Wien: neuer Shop {0}, Ihr Figma-Design in Liquid, Theme-Änderungen, Redesign, Conversion-Arbeit und Pflege."),
    "app-development": ("App development in Vienna: web, iPhone and Android", "App-Entwicklung Wien: Web, iPhone und Android",
                        "App development from Vienna: web applications, iPhone and Android apps, dashboards. The first working piece {0}, mobile apps {1}.",
                        "App-Entwicklung aus Wien: Webanwendungen, iPhone- und Android-Apps, Dashboards. Das erste funktionierende Stück {0}, Handy-Apps {1}."),
    "white-label-apps": ("White-label app: your own app, already built", "White-Label-App: Ihre eigene App, schon gebaut",
                         "Alongo is a finished white-label app for iPhone, Android and the web: programmes, courses, coaching, communities. In your name, with a live demo and full support.",
                         "Alongo ist eine fertige White-Label-App für iPhone, Android und Web: Programme, Kurse, Coaching, Community. In Ihrem Namen, mit Live-Demo und voller Betreuung."),
    "automation": ("Automation and integrations for shops and offices", "Automatisierung und Integrationen für Shop und Büro",
                   "Shop, accounting, shipping, email and calendar connected, so programs do the routine work. One automated routine {0}, orders without retyping {1}.",
                   "Shop, Buchhaltung, Versand, E-Mail und Kalender verbunden: Routinearbeit erledigen Programme. Eine automatisierte Aufgabe {0}, Bestellungen ohne Abtippen {1}."),
    "programming": ("Custom programming: configurators, private apps, AI", "Individuelle Programmierung: Konfigurator, private App, KI",
                    "What no ready-made app does: a product configurator {0}, your own small Shopify app {1}, an AI assistant with written rules, or other work at {3}.",
                    "Was keine fertige App kann: Produkt-Konfigurator {0}, eigene kleine Shopify-App {1}, KI-Assistent nach schriftlichen Regeln oder andere Arbeit zu {3}."),
    "security-and-backups": ("Security checks and backups for websites, shops, apps", "Sicherheitsprüfung und Backups für Website, Shop und App",
                             "Security checks only with your written permission, hardening, a daily Shopify backup with a tested restore, monitoring and a plan for the bad day.",
                             "Sicherheitsprüfung nur mit Ihrer schriftlichen Erlaubnis, Härtung, tägliches Shopify-Backup mit geprüfter Wiederherstellung, Überwachung und ein Plan für den schlechten Tag."),
    "marketing": ("Marketing and conversion for shops", "Marketing und Conversion für Shops",
                  "Being found, chosen and bought from again: a starter package for {0}, the foundation for {1}, ongoing marketing from {2} with a one-page monthly report.",
                  "Gefunden, gewählt, wieder gekauft: Starter-Paket für {0}, die Basis für {1}, laufendes Marketing ab {2} mit einem Monatsbericht auf einer Seite."),
    "care": ("Shopify care and support: hourly checks, updates, repairs", "Shopify-Betreuung und Support: Wache, Updates, Reparatur",
             "An hourly check of your shop for {0}, a care plan with updates, backups and a monthly report for {1}, repairs at a fixed price {2}.",
             "Stündliche Prüfung Ihres Shops für {0}, Betreuungsplan mit Updates, Sicherungen und Monatsbericht für {1}, Reparaturen zum Festpreis {2}."),
}


def seo(key: str) -> tuple:
    en, de, den, dde = SEO[key]
    prices = [F(o, "price") for o in SVC[key]["offers"]] if key in SVC else []
    return titled(T(en, de)), T(den, dde).format(*prices)


def titled(title: str) -> str:
    """The studio's name closes a title only where the whole still fits a search result line."""
    full = f"{title} — {BRAND}"
    return title if BRAND in title or len(full) > 65 else full


def org_ld() -> dict:
    street, town, _ = [x.strip() for x in LEGAL["address"].split(",")]
    code, city = town.split(" ", 1)
    return {"@type": "ProfessionalService", "@id": HOST + B + "#studio", "name": BRAND, "url": BASE, "email": EMAIL,
            "image": BASE + "assets/og.png", "logo": BASE + "assets/favicon.svg",
            "description": seo("home")[1],
            "address": {"@type": "PostalAddress", "streetAddress": street, "postalCode": code, "addressLocality": city, "addressCountry": "AT"},
            "areaServed": {"@type": "Place", "name": "Europe"}, "knowsLanguage": ["de", "en"],
            "hasOfferCatalog": {"@type": "OfferCatalog", "name": T(*NAMES["services"]),
                                "itemListElement": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": F(s, "name"), "url": HOST + u("services", s["slug"])}} for s in SERVICES]}}


def crumbs_ld(items: list) -> dict:
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": HOST + href} for i, (n, href) in enumerate(items, 1)]}


def price_ld(text: str) -> dict | None:
    """'from €1,000', '€8,000–15,000', '€49 / month', '€490' as a schema.org price; None for 'By scope'."""
    nums = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", text)]
    if not nums:
        return None
    spec = {"@type": "UnitPriceSpecification", "priceCurrency": "EUR"}
    if len(nums) == 2:
        spec.update(minPrice=nums[0], maxPrice=nums[1])
    elif text.startswith("from"):
        spec["minPrice"] = nums[0]
    else:
        spec["price"] = nums[0]
    if "/" in text:
        spec["unitText"] = text.split("/")[1].strip()
    return spec


def home_ld() -> list:
    return [{"@context": "https://schema.org", **org_ld()},
            {"@context": "https://schema.org", "@type": "WebSite", "name": BRAND, "url": BASE, "inLanguage": ["de-AT", "en"], "publisher": {"@id": HOST + B + "#studio"}}]


def service_ld(s: dict) -> list:
    offers = []
    for o in s["offers"]:
        x = {"@type": "Offer", "name": F(o, "title"), "description": F(o, "text")}
        spec = price_ld(o["price"])
        if spec:
            x["priceSpecification"] = spec
        offers.append(x)
    svc = {"@context": "https://schema.org", "@type": "Service", "name": F(s, "name"), "serviceType": F(s, "name"), "description": F(s, "intro"),
           "url": HOST + u("services", s["slug"]), "provider": org_ld(), "areaServed": {"@type": "Place", "name": "Europe"}}
    if offers:
        svc["offers"] = offers
    out = [svc, crumbs_ld([(T(*NAMES["services"]), u("services")), (F(s, "name"), u("services", s["slug"]))])]
    if s.get("faq"):
        out.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": T(en, de), "acceptedAnswer": {"@type": "Answer", "text": T(en_a, de_a)}} for en, en_a, de, de_a in s["faq"]]})
    return out


def guide_ld(g: dict) -> list:
    m, _ = guide_text(g)
    here = HOST + u("guides", g["slug"])
    return [{"@context": "https://schema.org", "@type": "Article", "headline": m["h1"], "description": m["desc"], "inLanguage": T("en", "de-AT"),
             "datePublished": g["published"], "dateModified": g.get("modified", g["published"]), "mainEntityOfPage": here, "image": BASE + "assets/og.png",
             "author": {"@type": "Organization", "name": BRAND, "url": BASE}, "publisher": {"@type": "Organization", "name": BRAND, "url": BASE}},
            crumbs_ld([(T(*NAMES["guides"]), u("guides")), (m["short"], u("guides", g["slug"]))])]


def sitemap() -> str:
    rows = []
    for key, slug in PAGES:
        de, en = HOST + B + path_of(key, "de", slug), HOST + B + path_of(key, "en", slug)
        alts = (f'<xhtml:link rel="alternate" hreflang="de" href="{de}"/><xhtml:link rel="alternate" hreflang="en" href="{en}"/>'
                f'<xhtml:link rel="alternate" hreflang="x-default" href="{de}"/>')
        mod = GDE[slug].get("modified", GDE[slug]["published"]) if key == "guides" and slug else V
        rows += [f"<url><loc>{loc}</loc><lastmod>{mod}</lastmod>{alts}</url>" for loc in (de, en)]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def llms() -> str:
    global LANG
    LANG = "en"
    out = [f"# {BRAND}", "",
           "> A small studio in Vienna, Austria, that designs and builds websites, Shopify shops, apps and white-label apps, automates routine work, "
           "writes custom software, and checks, hardens and backs up what is running. Clients across Europe; pages in German (default) and English. "
           "Prices with a figure are fixed and published; the rest gets a written offer after a first conversation.", "",
           f"Contact: {EMAIL}. The inquiry form on every page prepares an email; it sends nothing by itself.", "", "## Services"]
    for s in SERVICES:
        out.append(f'- [{s["name"]}]({HOST}{u("services", s["slug"])}): {s["card"]} Price: {s["from"]}.')
    out += ["", "## Guides"]
    for g in GUIDES:
        m, _ = guide_text(g)
        out.append(f'- [{m["h1"]}]({HOST}{u("guides", g["slug"])}): {m["desc"]}')
    out += ["", "## Studio", f'- [Work]({HOST}{u("work")}): four projects that run today, three of them public.',
            f'- [Process]({HOST}{u("process")}): five steps from inquiry to handover.',
            f'- [Alongo live demo]({DEMO}): the white-label app, with invented people and data.',
            f'- [Deutsch]({HOST}{u("home", lang="de")}): the same pages in German.', ""]
    LANG = "de"
    return "\n".join(out)


# ---- pages

def home() -> str:
    return hero() + services_section() + work_section() + wl_teaser() + security_teaser() + process_section() + guides_section() + contact_section()


def services_page() -> str:
    rows = [svc_card(s) for s in SERVICES]
    return (intro(T("Nine services, equal in weight. One studio for all of them.", "Neun Leistungen, gleich gewichtet. Ein Studio für alle."),
                  T("Each service has its own page with what it includes and what it costs. New services without a published price get a written offer after a first conversation.",
                    "Jede Leistung hat eine eigene Seite mit Umfang und Preis. Für Leistungen ohne veröffentlichten Preis erhalten Sie nach einem ersten Gespräch ein schriftliches Angebot."))
            + f'<section class="sec light"><div class="wrap">{services_grid("h2")}</div></section>'
            + f'<section class="sec white"><div class="wrap">{section_head(T("The price list", "Die Preisliste"), vat_note())}<div class="idx-grid">{"".join(rows)}</div></div></section>'
            + process_section("light") + contact_section())


def offers_block(s: dict) -> str:
    rows = "".join(f'<li class="offer"><div><h3>{e(F(o, "title"))}</h3><p>{e(F(o, "text"))}</p></div><i aria-hidden="true"></i>'
                   f'<b class="{"price" if any(ch.isdigit() for ch in o["price"]) else "price scope"}">{e(F(o, "price"))}</b></li>' for o in s["offers"] if not o.get("plan"))
    return f"""<section class="sec white">
<div class="wrap">
{section_head(T('Offers and prices', 'Angebote und Preise'), T('Prices with a figure are fixed. “By scope” means a written offer after a first conversation.', 'Preise mit Zahl sind fest. „Nach Umfang“ heißt: ein schriftliches Angebot nach einem ersten Gespräch.'))}
<ul class="offers">{rows}</ul>
{plans_block(s)}<p class="note">{vat_note()}</p>
</div>
</section>
"""


def plans_block(s: dict) -> str:
    """Monthly packages, side by side; the one marked "highlight" stands out. Empty for a service without them."""
    plans = [o for o in s["offers"] if o.get("plan")]
    if not plans:
        return ""
    cells = ""
    for o in plans:
        amount, _, per = F(o, "price").partition(" / ")
        pts = "".join(f'<li>{icon("check", 15)}<span>{e(x)}</span></li>' for x in F(o, "points"))
        tag = f'<span class="plan-tag">{e(F(o, "tag"))}</span>' if o.get("tag") else ""
        cells += (f'<li class="plan{" plan-hi" if o.get("highlight") else ""}"><div class="plan-top"><h4>{e(F(o, "title"))}</h4>{tag}</div>'
                  f'<p class="plan-price"><b>{e(amount)}</b><span>{T("per month", "pro Monat") if per else ""}</span></p>'
                  f'<ul class="plan-pts">{pts}</ul><p class="plan-term">{e(F(o, "term"))}</p></li>')
    note = f'<p class="plans-note">{e(F(s, "plans_note"))}</p>' if s.get("plans_note") else ""
    return f'<h3 class="plans-h">{T("Ongoing, by the month", "Laufend, pro Monat")}</h3>\n<ul class="plans">{cells}</ul>\n{note}\n'


def does_block(s: dict) -> str:
    cells = "".join(f'<li><h3>{e(T(en, de))}</h3><p>{e(T(en_t, de_t))}</p></li>' for en, en_t, de, de_t in s["does"])
    return f"""<section class="sec white">
<div class="wrap">
{section_head(T('What we do', 'Was wir tun'))}
<ul class="mods does">{cells}</ul>
</div>
</section>
"""


def weeks_block(s: dict) -> str:
    items = [(e(T(en, de)), e(T(en_t, de_t))) for en, en_t, de, de_t in s["weeks"]]
    return f"""<section class="sec light">
<div class="wrap">
{section_head(T('The first four weeks', 'Die ersten vier Wochen'))}
{steps_list(items, 'steps-4')}
</div>
</section>
"""


def faq_block(s: dict) -> str:
    rows = "".join(f'<div class="faq-row"><dt>{e(T(en, de))}</dt><dd>{e(T(en_a, de_a))}</dd></div>' for en, en_a, de, de_a in s["faq"])
    return f"""<section class="sec white">
<div class="wrap sec-split narrow-l">
<div>{section_head(T('Questions we are asked', 'Fragen, die wir oft hören'))}</div>
<dl class="faq">{rows}</dl>
</div>
</section>
"""


def includes_block(s: dict) -> str:
    lis = "".join(f'<li>{icon("check", 16)}<span>{T(en, de)}</span></li>' for en, de in s.get("includes", []))
    return f"""<section class="sec light">
<div class="wrap sec-split narrow-l">
<div>{section_head(T('What it covers', 'Was dazugehört'))}</div>
<ul class="incl">{lis}</ul>
</div>
</section>
"""


def other_services(s: dict) -> str:
    others = [o for o in SERVICES if o is not s]
    cells = "".join(f'<li><a href="{u("services", o["slug"])}">{motif(o["motif"], "motif sm")}<span>{e(F(o, "name"))}</span></a></li>' for o in others)
    mine = "".join(f'<li><a href="{u("guides", g["slug"])}"><span>{e(guide_text(g)[0]["h1"])}</span></a></li>' for g in GUIDES if g["service"] == s["slug"])
    read = f'<p class="others-h">{T("Guides on this", "Ratgeber dazu")}</p><ul class="others-grid gd-links">{mine}</ul>' if mine else ""
    return f'<section class="sec light others"><div class="wrap">{read}<p class="others-h">{T("The other eight services", "Die anderen acht Leistungen")}</p><ul class="others-grid">{cells}</ul></div></section>\n'


def crumb(s: dict) -> str:
    return f'<a href="{u("services")}">{T(*NAMES["services"])}</a><span aria-hidden="true">/</span><span aria-current="page">{e(F(s, "name"))}</span>'


def service_intro(s: dict, extra: str = "") -> str:
    side = extra or f'<div class="intro-motif">{motif(s["motif"], "motif xl")}<p class="intro-price"><span>{T("Price", "Preis")}</span><b>{e(F(s, "from"))}</b></p></div>'
    acts = (f'<div class="actions"><a class="btn btn-brass btn-lg" href="#inquiry">{T("Send an inquiry", "Anfrage senden")}</a>'
            f'<a class="btn btn-line btn-lg" href="{u("work")}">{T("See the work", "Arbeiten ansehen")}</a></div>')
    return (f'<section class="intro dark svc-intro"><div class="wrap intro-grid"><div class="intro-copy">'
            f'<nav class="crumb" aria-label="{T("You are here", "Sie sind hier")}">{crumb(s)}</nav>'
            f'<h1>{e(F(s, "tagline"))}</h1><p class="lead">{e(F(s, "intro"))}</p>{acts}</div>{side}</div></section>\n')


def service_page(s: dict) -> str:
    if s["slug"] == "white-label-apps":
        return wl_page(s)
    work = [w for w in WORK if w["service"] == s["slug"]]
    mid = security_extra() if s["slug"] == "security-and-backups" else ""
    return (service_intro(s) + (does_block(s) if s.get("does") else includes_block(s)) + mid + offers_block(s)
            + (weeks_block(s) if s.get("weeks") else "") + (faq_block(s) if s.get("faq") else "")
            + (work_section(work, T("From our work", "Aus unserer Arbeit"), "light") if work else "")
            + other_services(s) + contact_section(s["slug"]))


def security_extra() -> str:
    days = T(["Mon", "Tue", "Wed", "Thu", "Fri"], ["Mo", "Di", "Mi", "Do", "Fr"])
    rows = "".join(f'<li><span class="bk-d">{d}</span><span class="bk-t">03:00</span><span class="bk-w">{T("Daily backup", "Tägliches Backup")}</span>'
                   f'<span class="bk-ok">{icon("check", 13)}{T("complete", "vollständig")}</span></li>' for d in days)
    rows += f'<li class="bk-restore"><span class="bk-d">{icon("check", 14)}</span><span class="bk-w">{T("Restore tested", "Wiederherstellung geprüft")}</span></li>'
    perm = T("We test only systems that belong to you, or that you are entitled to have tested, and only after you have given us written permission that names what we may test and when. We never test systems of third parties.",
             "Wir prüfen nur Systeme, die Ihnen gehören oder die Sie prüfen lassen dürfen, und erst nach Ihrer schriftlichen Erlaubnis, die festhält, was wir prüfen dürfen und wann. Systeme Dritter prüfen wir nie.")
    sec_steps = T([("Scope & written permission", "What we test, from where, in which time window. Signed by you before we start."),
                   ("The check", "We test from outside like an attacker would, carefully, without harming your data or your customers."),
                   ("The report", "Every finding by severity: what it is, why it matters and how to fix it, in plain words."),
                   ("Fixes", "Your team fixes it, or we do. Hardening where it is needed."),
                   ("Re-test", "We test again and confirm in writing what is closed.")],
                  [("Umfang & schriftliche Erlaubnis", "Was wir prüfen, von wo, in welchem Zeitfenster. Von Ihnen unterschrieben, bevor wir beginnen."),
                   ("Die Prüfung", "Wir prüfen von außen, wie es ein Angreifer täte, sorgfältig und ohne Ihren Daten oder Kunden zu schaden."),
                   ("Der Bericht", "Jeder Befund nach Schweregrad: was er ist, warum er zählt und wie er sich beheben lässt, in klaren Worten."),
                   ("Korrekturen", "Ihr Team behebt, oder wir tun es. Härtung, wo sie nötig ist."),
                   ("Erneute Prüfung", "Wir prüfen noch einmal und bestätigen schriftlich, was geschlossen ist.")])
    return f"""<section class="sec white">
<div class="wrap">
<div class="permit"><svg class="permit-i" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M13 5h17l8 8v30H13z"/><path d="M30 5v8h8"/><path d="M19 23h13M19 29h13M19 35h7"/><path d="m33 38 3 3 6-7" stroke-width="2"/></svg>
<div><h2>{T('Only your own systems. Only with written permission.', 'Nur Ihre eigenen Systeme. Nur mit schriftlicher Erlaubnis.')}</h2><p>{perm}</p></div></div>
</div>
</section>
<section class="sec light">
<div class="wrap sec-split">
<div>{section_head(T('A security check, step by step', 'Eine Sicherheitsprüfung, Schritt für Schritt'))}{steps_list(sec_steps, 'steps-v')}</div>
{report_card()}
</div>
</section>
<section class="sec white">
<div class="wrap sec-split rev">
<div>
<h2 class="h2">{T('A backup only counts once it has been restored.', 'Eine Sicherung zählt erst, wenn sie zurückgespielt wurde.')}</h2>
<p class="lead">{T('A Shopify shop keeps products, customers, orders and pages on Shopify’s servers, and a mistake or a bad app can still delete them. We set up a daily copy of your shop’s data to separate storage and test the restore; we run exactly this for a Shopify shop today. For apps we set up database and file backups the same way.',
                   'Ein Shopify-Shop hält Produkte, Kunden, Bestellungen und Seiten auf den Servern von Shopify, und ein Fehler oder eine schlechte App kann sie trotzdem löschen. Wir richten eine tägliche Kopie der Daten Ihres Shops auf getrenntem Speicher ein und prüfen die Wiederherstellung; genau das betreiben wir heute für einen Shopify-Shop. Für Apps richten wir Datenbank- und Dateisicherungen auf dieselbe Weise ein.')}</p>
<p class="small">{T('We hold no security certification and do not claim one.', 'Wir haben keine Sicherheitszertifizierung und behaupten keine.')}</p>
</div>
<figure class="backup"><div class="rp-head"><div><p class="rp-k">{T('Backup log', 'Sicherungsprotokoll')}</p><p class="rp-host">{T('your-shop.example', 'ihr-shop.example')}</p></div><span class="rp-tag">{T('Example', 'Beispiel')}</span></div>
<ul class="bk">{rows}</ul><figcaption>{T('An example, not a client’s log.', 'Ein Beispiel, kein Protokoll eines Kunden.')}</figcaption></figure>
</div>
</section>
"""


def wl_modules() -> list:
    return [
        ("One codebase", "Eine Codebasis", "iPhone, Android and the web from the same code, so every improvement reaches all three.", "iPhone, Android und das Web aus demselben Code, so erreicht jede Verbesserung alle drei."),
        ("Your look and words", "Ihr Auftritt und Ihre Worte", "Each organisation gets its own colours, type, name, vocabulary, languages and modules.", "Jede Organisation bekommt eigene Farben, Schrift, Namen, Begriffe, Sprachen und Module."),
        ("Programmes, week by week", "Programme, Woche für Woche", "What is next and what is done, assignments from the team, own goals and habits.", "Was als Nächstes kommt und was erledigt ist, Aufgaben vom Team, eigene Ziele und Gewohnheiten."),
        ("Questionnaires and results", "Fragebögen und Ergebnisse", "Scored questionnaires at the start and the end. Each person sees their first and latest answers side by side.", "Ausgewertete Fragebögen zu Beginn und am Ende. Jede Person sieht ihre ersten und letzten Antworten nebeneinander."),
        ("Group chat with moderation", "Gruppenchat mit Moderation", "Chat rules before the first message; members report a message, the team sees the report and decides.", "Chat-Regeln vor der ersten Nachricht; Mitglieder melden eine Nachricht, das Team sieht die Meldung und entscheidet."),
        ("Daily messages", "Tägliche Impulse", "A message a day on the Today screen, written by the team for a programme or for one group.", "Eine Nachricht pro Tag auf dem Heute-Bildschirm, vom Team geschrieben für ein Programm oder eine Gruppe."),
        ("Certificates as PDF", "Zertifikate als PDF", "Issued when a person completes: name, programme, dates and what they achieved, on one A4 page.", "Ausgestellt, wenn eine Person abschließt: Name, Programm, Daten und was sie erreicht hat, auf einer A4-Seite."),
        ("Bookings and catalogue", "Buchungen und Katalog", "The organisation lists what it offers; people join, or ask to join, with one button.", "Die Organisation zeigt, was sie anbietet; Menschen treten bei oder fragen um Aufnahme, mit einem Knopf."),
        ("Team console with reports", "Team-Konsole mit Berichten", "What needs attention today, groups, messages, and a report per group and per person.", "Was heute Aufmerksamkeit braucht, Gruppen, Nachrichten und ein Bericht pro Gruppe und pro Person."),
        ("Sign-in by emailed code", "Anmeldung per E-Mail-Code", "No password to forget: a code by email, sent in the organisation’s name.", "Kein Passwort zum Vergessen: ein Code per E-Mail, im Namen der Organisation."),
        ("Works offline", "Funktioniert offline", "What is saved on the phone stays readable without a connection.", "Was auf dem Handy gespeichert ist, bleibt ohne Verbindung lesbar."),
        ("Data export and deletion", "Datenexport und Löschung", "Each person downloads their data and deletes their account in the app, without writing to anyone.", "Jede Person lädt ihre Daten herunter und löscht ihr Konto in der App, ohne jemandem schreiben zu müssen."),
        ("Database in Switzerland", "Datenbank in der Schweiz", "The data is stored in Zurich.", "Die Daten liegen in Zürich."),
        ("Languages", "Sprachen", "English and German ship today. Further languages are added per customer.", "Englisch und Deutsch sind enthalten. Weitere Sprachen kommen pro Kunde dazu."),
    ]


VOCAB = [  # (key, EN label, DE label, EN next, DE next, EN lead, DE lead, EN people, DE people)
    ("seminar", "Seminar", "Seminar", "Evening 3 of 8 is next", "Abend 3 von 8 ist der nächste", "Your seminar leader", "Ihre Seminarleitung", "12 participants", "12 Teilnehmende"),
    ("course", "Course", "Kurs", "Lesson 3 of 8 is next", "Lektion 3 von 8 ist die nächste", "Your teacher", "Ihre Kursleitung", "12 learners", "12 Lernende"),
    ("coaching", "Coaching", "Coaching", "Session 3 of 8 is next", "Sitzung 3 von 8 ist die nächste", "Your coach", "Ihr Coach", "12 clients", "12 Klientinnen und Klienten"),
    ("community", "Community", "Community", "Meeting 3 of 8 is next", "Treffen 3 von 8 ist das nächste", "Your host", "Ihre Gruppenleitung", "12 members", "12 Mitglieder"),
]


def vocab_demo() -> str:
    radios = "".join(f'<input class="sr vc-r" type="radio" name="vocab" id="vc-{k}"{" checked" if i == 0 else ""}>' for i, (k, *_r) in enumerate(VOCAB))
    labels = "".join(f'<label for="vc-{k}">{T(en, de)}</label>' for k, en, de, *_r in VOCAB)
    cards = "".join(f'<div class="vc vc-{k}"><p class="vc-k">{T(en, de)}</p><p class="vc-next">{T(n_en, n_de)}</p>'
                    f'<p class="vc-row"><span>{T(l_en, l_de)}</span><span>{T(p_en, p_de)}</span></p></div>'
                    for k, en, de, n_en, n_de, l_en, l_de, p_en, p_de in VOCAB)
    return f"""<fieldset class="vocab">
<legend>{T('Same app, other words. Choose a kind:', 'Dieselbe App, andere Worte. Wählen Sie eine Art:')}</legend>
{radios}<div class="vc-tabs">{labels}</div>
<div class="vc-card" aria-live="polite">{cards}</div>
<p class="small">{T('These are the app’s real vocabulary sets, shown here as text.', 'Das sind die echten Begriffssätze der App, hier als Text gezeigt.')}</p>
</fieldset>"""


def wl_page(s: dict) -> str:
    trio = "".join(phone(alongo_img(x, alongo_alt(x), lazy=False), f"wlp wlp-{i}") for i, x in enumerate(("program", "today", "chat")))
    acts = (f'<div class="actions"><a class="btn btn-brass btn-lg" href="{DEMO}" rel="noopener">{icon("play", 14)}{T("Open the live demo", "Live-Demo öffnen")}</a>'
            f'<a class="btn btn-line btn-lg" href="#inquiry">{T("Send an inquiry", "Anfrage senden")}</a></div>'
            f'<p class="small">{T("In the demo you enter with one tap, as a participant, as the team or as the admin. The people and data in it are invented.", "In die Demo gelangen Sie mit einem Tippen, als teilnehmende Person, als Team oder als Admin. Personen und Daten darin sind erfunden.")}</p>')
    intro_ = (f'<section class="intro dark svc-intro wl-intro"><div class="wrap intro-grid"><div class="intro-copy">'
              f'<nav class="crumb" aria-label="{T("You are here", "Sie sind hier")}">{crumb(s)}</nav>'
              f'<h1>{e(F(s, "tagline"))}</h1><p class="lead">{e(F(s, "intro"))}</p>{acts}</div><div class="wl-stage">{trio}</div></div></section>\n')
    mods = "".join(f'<li><h3>{T(a_, b_)}</h3><p>{T(c_, d_)}</p></li>' for a_, b_, c_, d_ in wl_modules())
    gallery = "".join(f'<figure>{phone(alongo_img(k, alongo_alt(k)))}<figcaption>{T(en, de)}</figcaption></figure>' for k, en, de in ALONGO_SCREENS)
    inds = T([("Seminar companion", "Between the evenings: what comes next, materials, the group chat, the questionnaire at the start and at the end."),
              ("Course app", "Lessons week by week, assignments, progress, and a certificate when the course is done."),
              ("Coaching programme", "Sessions, goals and habits of the week, and a direct line to the coach."),
              ("Patient or prevention programme", "A guided programme with daily messages, questionnaires and results over time."),
              ("Onboarding & training", "New colleagues get their first weeks as a programme, the team sees who is where."),
              ("Association or community", "A members’ app with groups, chat, a catalogue of what is on and daily news.")],
             [("Seminar-Begleiter", "Zwischen den Abenden: was als Nächstes kommt, Materialien, der Gruppenchat, der Fragebogen zu Beginn und am Ende."),
              ("Kurs-App", "Lektionen Woche für Woche, Aufgaben, Fortschritt und ein Zertifikat, wenn der Kurs abgeschlossen ist."),
              ("Coaching-Programm", "Sitzungen, Ziele und Gewohnheiten der Woche und ein direkter Draht zum Coach."),
              ("Patienten- oder Präventionsprogramm", "Ein begleitetes Programm mit täglichen Impulsen, Fragebögen und Ergebnissen über die Zeit."),
              ("Onboarding & Schulung", "Neue Kolleginnen und Kollegen erhalten ihre ersten Wochen als Programm, das Team sieht, wer wo steht."),
              ("Verein oder Gemeinschaft", "Eine Mitglieder-App mit Gruppen, Chat, einem Katalog der Angebote und täglichen Nachrichten.")])
    ind = "".join(f'<li><h3>{t}</h3><p>{d}</p></li>' for t, d in inds)
    work_steps = T([("First conversation and the demo with your case", "You tell us about your organisation; we go through the live demo together with your own programme in mind."),
                    ("Your look, your words, your languages", "We set the foundation up in your colours, type and name, with your vocabulary and languages, and choose the modules you need."),
                    ("What is missing, designed and built", "New modules, features and connections to your systems: we design and build them, one working piece at a time."),
                    ("Launch", "Your own app in the stores under your name, or your own space inside Alongo that your people open with a company code."),
                    ("Full support", "Hosting, updates, new features and a named contact who knows your app.")],
                   [("Erstes Gespräch und die Demo mit Ihrem Fall", "Sie erzählen von Ihrer Organisation; wir gehen die Live-Demo gemeinsam durch, mit Ihrem eigenen Programm vor Augen."),
                    ("Ihr Auftritt, Ihre Worte, Ihre Sprachen", "Wir richten das Fundament in Ihren Farben, Ihrer Schrift und Ihrem Namen ein, mit Ihren Begriffen und Sprachen, und wählen die Module, die Sie brauchen."),
                    ("Was fehlt, gestaltet und gebaut", "Neue Module, Funktionen und Verbindungen zu Ihren Systemen: Wir gestalten und bauen sie, ein funktionierendes Stück nach dem anderen."),
                    ("Start", "Ihre eigene App in den Stores unter Ihrem Namen, oder Ihr eigener Bereich in Alongo, den Ihre Leute mit einem Firmencode öffnen."),
                    ("Volle Betreuung", "Hosting, Updates, neue Funktionen und ein fester Ansprechpartner, der Ihre App kennt.")])
    own = T([("Yours", ["Your brand: name, logo, colours, type", "Your content: programmes, texts, questionnaires, materials", "Your data, and your people’s data, which they can export or delete themselves"]),
             ("Licensed", ["The Alongo foundation: its code and its modules", "Updates and improvements to the foundation, as part of the licence"]),
             ("Built for you", ["Your vocabulary, languages and module choice", "New modules, features and connections, scoped in the offer"])],
            [("Gehört Ihnen", ["Ihre Marke: Name, Logo, Farben, Schrift", "Ihre Inhalte: Programme, Texte, Fragebögen, Materialien", "Ihre Daten und die Ihrer Leute, die diese selbst exportieren oder löschen können"]),
             ("Lizenziert", ["Das Alongo-Fundament: sein Code und seine Module", "Updates und Verbesserungen am Fundament, als Teil der Lizenz"]),
             ("Für Sie gebaut", ["Ihre Begriffe, Sprachen und Modulauswahl", "Neue Module, Funktionen und Verbindungen, im Angebot festgehalten"])])
    owncols = "".join(f'<div class="own-c own-{i}"><h3>{h}</h3><ul>{"".join(f"<li>{x}</li>" for x in xs)}</ul></div>' for i, (h, xs) in enumerate(own))
    depends = T(["which modules you need", "your own app in the stores, or your space inside Alongo", "how many languages", "what we design and build new", "hosting and the support you want"],
                ["welche Module Sie brauchen", "eigene App in den Stores oder Ihr Bereich in Alongo", "wie viele Sprachen", "was wir neu gestalten und bauen", "Hosting und die gewünschte Betreuung"])
    dep = "".join(f"<li>{x}</li>" for x in depends)
    return (intro_ + f"""<section class="sec light">
<div class="wrap">
{section_head(T('The skeleton: what is already in it', 'Das Fundament: was schon drin ist'), T('A finished, tested app foundation. You do not pay for building what already exists, only for what makes it yours.', 'Ein fertiges, getestetes App-Fundament. Sie bezahlen nicht dafür, Vorhandenes neu zu bauen, sondern für das, was es zu Ihrem macht.'))}
<ul class="mods">{mods}</ul>
</div>
</section>
<section class="sec white">
<div class="wrap">
{section_head(T('Real screens from the demo', 'Echte Bildschirme aus der Demo'), T('Shown here in the demo organisation’s look. Yours will carry your name and colours.', 'Hier im Auftritt der Demo-Organisation. Ihre App trägt Ihren Namen und Ihre Farben.'))}
<div class="gallery" tabindex="0" role="region" aria-label="{T('Screens of the app, scroll sideways', 'Bildschirme der App, seitlich scrollen')}">{gallery}</div>
<p class="center"><a class="btn btn-green btn-lg" href="{DEMO}" rel="noopener">{icon('play', 14)}{T('Open the live demo', 'Live-Demo öffnen')}</a></p>
</div>
</section>
<section class="sec light">
<div class="wrap sec-split">
<div>
{section_head(T('For any industry', 'Für jede Branche'), T('The same foundation becomes very different apps. Examples of what it can become; not client references.', 'Dasselbe Fundament wird zu sehr verschiedenen Apps. Beispiele dafür, was daraus werden kann; keine Kundenreferenzen.'))}
{vocab_demo()}
</div>
<ul class="inds">{ind}</ul>
</div>
</section>
<section class="sec dark">
<div class="wrap">
{section_head(T('How we work with you', 'So arbeiten wir mit Ihnen'), T('From the first look at the demo to an app in your name, and beyond.', 'Vom ersten Blick in die Demo bis zur App in Ihrem Namen, und darüber hinaus.'))}
{steps_list(work_steps, 'steps-dark')}
</div>
</section>
<section class="sec white">
<div class="wrap">
{section_head(T('What is yours, what is licensed', 'Was Ihnen gehört, was lizenziert ist'))}
<div class="own">{owncols}</div>
</div>
</section>
<section class="sec light">
<div class="wrap price-box">
<div><h2 class="h2">{T('Price', 'Preis')}</h2><p class="price-big">{e(F(s, 'from'))}</p>
<p class="lead">{T('Every organisation needs something different, so we do not publish a figure. After the first conversation you receive a written offer.', 'Jede Organisation braucht etwas anderes, deshalb veröffentlichen wir keine Zahl. Nach dem ersten Gespräch erhalten Sie ein schriftliches Angebot.')}</p></div>
<div><p class="dep-h">{T('The offer depends on', 'Das Angebot hängt ab von')}</p><ul class="dep">{dep}</ul>
<a class="btn btn-green btn-lg" href="#inquiry">{T('Ask for an offer', 'Angebot anfragen')}</a></div>
</div>
</section>
"""
            + other_services(s) + contact_section(s["slug"]))


def process_page() -> str:
    promises = T([("A written offer", "Scope, date and price on paper before any work starts."),
                   ("Fixed price or a ceiling", "Prices with a figure are fixed. Work by the hour always has a ceiling agreed before we start."),
                   ("Working pieces early", "You see and use real parts long before the end."),
                   ("Handover you can use", "A handover document, and editors your team can use."),
                   ("Support afterwards", "Care plans and full support for everything we build.")],
                  [("Ein schriftliches Angebot", "Umfang, Termin und Preis auf Papier, bevor die Arbeit beginnt."),
                   ("Fixpreis oder Obergrenze", "Preise mit Zahl sind fest. Arbeit nach Stunden hat immer eine Obergrenze, vereinbart vor dem Start."),
                   ("Früh funktionierende Stücke", "Sie sehen und nutzen echte Teile lange vor dem Ende."),
                   ("Eine Übergabe, die hilft", "Eine Übergabe-Anleitung und Oberflächen, die Ihr Team selbst bedienen kann."),
                   ("Betreuung danach", "Betreuungspläne und volle Betreuung für alles, was wir bauen.")])
    pr = "".join(f'<li>{icon("check", 18)}<div><h3>{t}</h3><p>{d}</p></div></li>' for t, d in promises)
    return (intro(T("From your idea to a finished project, in five clear steps.", "Von Ihrer Idee zum fertigen Projekt, in fünf klaren Schritten."),
                  T("The same way for a landing page, a shop, an app or a security check.", "Gleich für eine Landingpage, einen Shop, eine App oder eine Sicherheitsprüfung."))
            + process_section("light")
            + f'<section class="sec white"><div class="wrap sec-split narrow-l"><div>{section_head(T("What you can rely on", "Worauf Sie sich verlassen können"))}</div><ul class="promises">{pr}</ul></div></section>'
            + contact_section())


def work_page() -> str:
    return (intro(T("Built, handed over, running.", "Gebaut, übergeben, in Betrieb."),
                  T("Four projects: a Shopify shop, a website with an iPhone app, our own white-label app and a private platform shown as pictures only.",
                    "Vier Projekte: ein Shopify-Shop, eine Website mit iPhone-App, unsere eigene White-Label-App und eine private Plattform, nur als Bilder gezeigt."))
            + work_section(WORK, T("Our work", "Unsere Arbeiten"), "white") + contact_section())


def contact_page() -> str:
    return (intro(T("Let’s talk about your project.", "Sprechen wir über Ihr Vorhaben."),
                  T(f"Choose a service, write a few sentences, and we answer within one working day. Or write to {EMAIL}.",
                    f"Wählen Sie eine Leistung, schreiben Sie ein paar Sätze, und wir antworten innerhalb eines Werktags. Oder schreiben Sie an {EMAIL}."))
            + contact_section(compact=True))


def legal(key: str) -> str:
    Lg = LEGAL
    mail = f'<a href="mailto:{e(Lg["email"])}">{e(Lg["email"])}</a>'
    who = f'{e(Lg["name"])}, {e(Lg["address"])}.<br>{mail}'
    if key == "imprint":
        rows = "".join(f"<br>{e(k)}: {e(v)}" for k, v in [(T("VAT ID", "UID-Nummer"), Lg.get("vat_id")), (T("Phone", "Telefon"), Lg.get("phone")),
                                                          (T("Business", "Gewerbe"), Lg.get("trade")), (T("Trade authority", "Gewerbebehörde"), Lg.get("authority"))] if v)
        body = f"""<p>{T('Information under § 5 E-Commerce-Gesetz and § 25 Mediengesetz (Austria).', 'Informationen nach § 5 E-Commerce-Gesetz und Offenlegung nach § 25 Mediengesetz.')}</p>
<h2>{BRAND}</h2>
<p>{T('Owner', 'Inhaberin')}: {e(Lg['name'])}<br>{e(Lg['address'])}<br>{mail}{rows}</p>
<h2>{T('VAT', 'Umsatzsteuer')}</h2>
<p>{T('Final prices: as a small business, no VAT is charged (§ 6 (1) 27 Austrian VAT Act).', 'Endpreise: Kleinunternehmerin, gemäß § 6 Abs. 1 Z 27 UStG wird keine Umsatzsteuer berechnet.')}</p>
<h2>{T('Purpose of this site', 'Blattlinie')}</h2>
<p>{T(f'Information about the services of {BRAND}.', f'Information über die Leistungen von {BRAND}.')}</p>"""
        return intro(T("Imprint", "Impressum"), cls="intro-s") + f'<section class="sec white"><div class="wrap prose">{body}</div></section>\n'
    if LANG == "de":
        body = f"""<p>Diese Website setzt keine Cookies und verwendet keine Tracking-Skripte und keine Werbedienste. Schriften und Skripte werden nicht von fremden Anbietern geladen.</p>
<h2>Verantwortlich</h2><p>{who}</p>
<h2>Hosting und Schutz</h2><p>Die Seiten liegen bei GitHub Pages (GitHub, Inc., USA) und werden über das Netz von Cloudflare, Inc. (USA) ausgeliefert, das die Website auch vor Angriffen schützt. Beim Aufruf einer Seite verarbeiten Cloudflare und GitHub Ihre IP-Adresse und die üblichen technischen Angaben der Anfrage, um die Seite auszuliefern und den Dienst zu schützen. Beide Unternehmen sind nach dem EU-US Data Privacy Framework zertifiziert. Stuft Cloudflare einen Aufruf als verdächtig ein, kann es eine Sicherheitsprüfung zeigen und dafür ein technisch notwendiges Cookie setzen. Rechtsgrundlage: unser berechtigtes Interesse an einer sicheren Website (Art. 6 Abs. 1 lit. f DSGVO).</p>
<h2>Besucherzahlen</h2><p>Wir zählen Besuche ohne Skript und ohne Cookie: Cloudflare nennt uns zusammengefasste Zahlen aus seinen Auslieferungsdaten, etwa wie oft eine Seite abgerufen wurde und aus welchen Ländern. Wir sehen dabei keine einzelnen Personen und bilden keine Profile.</p>
<h2>Ihre Anfrage</h2><p>Das Anfrageformular sendet selbst nichts. Es bereitet eine E-Mail vor, die Sie in Ihrem eigenen E-Mail-Programm öffnen oder kopieren können. Wir erhalten sie nur, wenn Sie sie absenden. Wir verwenden Ihre Angaben, um Ihnen zu antworten und ein Angebot zu erstellen (Art. 6 Abs. 1 lit. b DSGVO), und bewahren sie so lange auf, wie es dafür und für gesetzliche Fristen nötig ist.</p>
<h2>Ihre Rechte</h2><p>Sie haben das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung, Datenübertragbarkeit und Widerspruch. Schreiben Sie an die oben genannte Adresse. Sie können sich auch bei der Österreichischen Datenschutzbehörde beschweren: <a href="https://dsb.gv.at" rel="noopener">dsb.gv.at</a>.</p>"""
    else:
        body = f"""<p>This website sets no cookies and uses no tracking scripts and no advertising services. Fonts and scripts are not loaded from outside providers.</p>
<h2>Who is responsible</h2><p>{who}</p>
<h2>Hosting and protection</h2><p>The pages are stored at GitHub Pages (GitHub, Inc., USA) and delivered through the network of Cloudflare, Inc. (USA), which also protects the website against attacks. When you open a page, Cloudflare and GitHub process your IP address and the usual technical details of the request to deliver it and to protect the service. Both companies are certified under the EU-US Data Privacy Framework. If Cloudflare considers a request suspicious, it may show a security check and set a technically necessary cookie for it. Legal basis: our legitimate interest in running a secure website (Art. 6(1)(f) GDPR).</p>
<h2>Visitor figures</h2><p>We count visits without a script and without a cookie: Cloudflare gives us summed-up figures from its delivery data, such as how often a page was opened and from which countries. We see no individual people in them and build no profiles.</p>
<h2>Your inquiry</h2><p>The inquiry form sends nothing by itself. It prepares an email that you can open in your own email app or copy. We only receive it when you send it. We use your details to reply and prepare a quote (Art. 6(1)(b) GDPR), and keep them for as long as necessary for that purpose and legal retention periods.</p>
<h2>Your rights</h2><p>You have the right to access, correction, deletion, restriction, data portability and objection. Write to the address above. You may also complain to the Austrian data protection authority: <a href="https://dsb.gv.at" rel="noopener">dsb.gv.at</a>.</p>"""
    return intro(T("Privacy", "Datenschutz"), cls="intro-s") + f'<section class="sec white"><div class="wrap prose">{body}</div></section>\n'


def not_found() -> str:
    lis = "".join(f'<li><a href="{u("services", s["slug"], "de")}">{e(s["name_de"])}</a></li>' for s in SERVICES)
    return (intro("Seite nicht gefunden", '<span lang="en">Page not found.</span> Diese Adresse gibt es nicht (mehr).', cls="intro-s")
            + f'<section class="sec white"><div class="wrap prose"><p class="actions"><a class="btn btn-green" href="{u("home", lang="de")}">Zur Startseite</a>'
            f'<a class="btn btn-ghost" href="{u("home", lang="en")}" lang="en">Home page in English</a></p>'
            f'<h2>Leistungen</h2><ul class="plain">{lis}</ul></div></section>\n')


REDIRECT_CSS = "body{font:17px/1.6 system-ui,sans-serif;background:#f2f4f0;color:#12201b;display:grid;place-items:center;min-height:100vh;margin:0;padding:24px}a{color:#0f5c4c}"


def redirect_page(target: str, lang: str) -> str:
    de = lang == "de"
    title = "Diese Seite ist umgezogen" if de else "This page has moved"
    return f"""<!doctype html>
<html lang="{'de-AT' if de else 'en'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {BRAND}</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{HOST}{target}">
<meta http-equiv="refresh" content="0; url={target}">
<style>{REDIRECT_CSS}</style>
</head>
<body>
<main><h1>{title}</h1><p>{'Die neue Adresse' if de else 'The new address'}: <a href="{target}">{HOST}{target}</a></p></main>
</body>
</html>
"""


TITLES = {"home": ("Websites, shops, apps and the systems behind them", "Websites, Shops, Apps und die Systeme dahinter"),
          "services": ("Services and prices", "Leistungen und Preise"), "work": ("Our work", "Unsere Arbeiten"),
          "process": ("How we work", "So arbeiten wir"), "contact": ("Contact and project inquiry", "Kontakt und Projektanfrage"),
          "imprint": ("Imprint", "Impressum"), "privacy": ("Privacy", "Datenschutz")}


def main() -> None:
    global LANG, CUR
    if not all(LEGAL.get(k) for k in ("name", "address", "email")) or not EMAIL:
        sys.exit("site.json needs legal.name, legal.address, legal.email and contact_email")
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for LANG in ("de", "en"):
        page("home", *seo("home"), home(), ld=home_ld())
        page("services", *seo("services"), services_page(), ld=[crumbs_ld([(T(*NAMES["services"]), u("services"))])])
        for s in SERVICES:
            page("services", *seo(s["slug"]), service_page(s), s["slug"], ld=service_ld(s))
        page("work", *seo("work"), work_page())
        page("process", *seo("process"), process_page())
        page("contact", *seo("contact"), contact_page())
        if GUIDES:
            page("guides", *seo("guides"), guides_page(), ld=[crumbs_ld([(T(*NAMES["guides"]), u("guides"))])])
        for g in GUIDES:
            m, _ = guide_text(g)
            page("guides", titled(m["title"]), m["desc"], guide_page(g), g["slug"], ld=guide_ld(g), kind="article")
        page("imprint", *seo("imprint"), legal("imprint"))
        page("privacy", *seo("privacy"), legal("privacy"))
        for r in SITE.get("redirects", []):
            old = OUT / (f"leistungen/{r['de']}" if LANG == "de" else f"en/services/{r['en']}") / "index.html"
            old.parent.mkdir(parents=True, exist_ok=True)
            old.write_text(redirect_page(u("services", r["to"]), LANG), encoding="utf-8")
    LANG, CUR = "de", ("home", None)
    (OUT / "404.html").write_text(head(f"Seite nicht gefunden — {BRAND}", "Diese Seite gibt es nicht.", noindex=True).replace(
        f'<link rel="canonical" href="{HOST}{B}">', "") + header() + not_found() + footer(), encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n" + (f"\nSitemap: {BASE}sitemap.xml\n" if LIVE else ""))
    if LIVE:
        (OUT / "sitemap.xml").write_text(sitemap(), encoding="utf-8")
        (OUT / "llms.txt").write_text(llms(), encoding="utf-8")
        if SITE.get("indexnow_key"):
            (OUT / f'{SITE["indexnow_key"]}.txt').write_text(SITE["indexnow_key"])
    (OUT / ".well-known").mkdir()
    (OUT / ".well-known" / "security.txt").write_text(
        f"Contact: mailto:{EMAIL}\nExpires: {SITE['security_txt_expires']}T00:00:00.000Z\nPreferred-Languages: de, en\nCanonical: {BASE}.well-known/security.txt\n")
    (OUT / ".nojekyll").write_text("")
    host = urlparse(BASE).hostname or ""
    if not host.endswith("github.io"):
        (OUT / "CNAME").write_text(host + "\n")
    (OUT / "assets" / "work").mkdir()
    for f in (SRC / "work").glob("*.webp"):
        shutil.copy(f, OUT / "assets" / "work" / f.name)
    (OUT / "assets" / "fonts").mkdir()
    shutil.copy(SRC / "fonts" / "geist-sub.woff2", OUT / "assets" / "fonts" / "geist.woff2")
    shutil.copy(SRC / "fonts" / "instrument-serif-sub.woff2", OUT / "assets" / "fonts" / "instrument-serif.woff2")
    for f in ["favicon.svg", "og.png", "site.js"]:
        shutil.copy(SRC / f, OUT / "assets" / f)
    shutil.copy(SRC / "styles.css", OUT / "assets" / "site.css")
    import base64
    digest = lambda t: "'sha256-" + base64.b64encode(hashlib.sha256(t.encode()).digest()).decode() + "'"  # noqa: E731
    (ROOT / "tools" / "csp.txt").write_text(
        "default-src 'none'; script-src 'self' " + digest(INLINE_JS) + "; style-src 'self' " + digest(REDIRECT_CSS)
        + "; img-src 'self' data:; font-src 'self'; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'; upgrade-insecure-requests\n")
    n = len([p for p in OUT.rglob("*.html")])
    print(f"built {n} pages into docs/" + ("" if SITE["launch"] else " (preview: search engines are told not to list it)"))


if __name__ == "__main__":
    main()
