#!/usr/bin/env python3
"""Builds the Kontor Studio site into docs/ (served by GitHub Pages at kontorstudio.eu).

The design is the owner's Lovable design "kontor-studio-bilingual-showcase" (project f742b0c4, 2026-12-05):
deep green on warm white, Georgia headings, Helvetica text, the same sections, class names and CSS
(src/styles.css). Our own additions in the same look: one detail page per service with its offers and
prices, the private trading project, the imprint and privacy texts.

German is the default at the root, English under /en/. Texts: T("English", "Deutsch") here,
<key>_de in site.json. Plain CSS, no build step for styles.
"""
from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
SRC, OUT = ROOT / "src", ROOT / "docs"
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
SERVICES, WORK = SITE["services"], SITE["work"]
BRAND = SITE["brand"]
BASE = SITE["base_url"]
B = urlparse(BASE).path
HOST = BASE[: -len(B)] if B != "/" else BASE[:-1]
EMAIL = SITE["contact_email"]
LEGAL = SITE.get("legal", {})

LANG = "de"     # set per pass in main()
CUR = ("home", None)  # page key and service slug being written, for the language switch

# page key -> (German path, English path), English under /en/
ROUTES = {"home": ("", ""), "services": ("leistungen/", "services/"), "work": ("arbeiten/", "work/"),
          "process": ("prozess/", "process/"), "contact": ("kontakt/", "contact/"),
          "imprint": ("impressum/", "imprint/"), "privacy": ("datenschutz/", "privacy/")}
NAMES = {"services": ("Services", "Leistungen"), "work": ("Work", "Arbeiten"), "process": ("Process", "Prozess"),
         "contact": ("Send an inquiry", "Anfrage senden"), "imprint": ("Imprint", "Impressum"),
         "privacy": ("Privacy", "Datenschutz"), "home": ("Home", "Startseite")}


def e(s: str) -> str:
    return html.escape(str(s), quote=True)


def T(en, de):
    return de if LANG == "de" else en


def F(o: dict, k: str) -> str:
    return o.get(k + "_de", o[k]) if LANG == "de" else o[k]


def path_of(key: str, lang: str, slug: str | None = None) -> str:
    """Site path (no leading slash) of a page in a language."""
    de, en = ROUTES[key]
    p = de if lang == "de" else "en/" + en
    if slug:
        s = next(x for x in SERVICES if x["slug"] == slug)
        p += (s["slug_de"] if lang == "de" else s["slug"]) + "/"
    return p


def u(key: str, slug: str | None = None, lang: str | None = None) -> str:
    return B + path_of(key, lang or LANG, slug)


def a(path: str) -> str:
    return B + path


# ---- icons (Lucide shapes, drawn inline: no outside requests)

ICONS = {
    "up-right": '<path d="M7 7h10v10"/><path d="M7 17 17 7"/>',
    "right": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>',
    "menu": '<path d="M4 6h16"/><path d="M4 12h16"/><path d="M4 18h16"/>',
    "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "package": '<path d="M11 21.73a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73z"/><path d="M12 22V12"/><path d="m3.3 7 7.7 4.73a2 2 0 0 0 2 0L20.7 7"/><path d="m7.5 4.27 9 5.15"/>',
    "card": '<rect width="20" height="14" x="2" y="5" rx="2"/><path d="M2 10h20"/>',
    "file": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M16 13H8"/><path d="M16 17H8"/><path d="M10 9H8"/>',
    "layers": '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
    "book": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "mail": '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "bag": '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/>',
    "megaphone": '<path d="m3 11 18-5v12L3 14v-3z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/>',
    "workflow": '<rect width="8" height="8" x="3" y="3" rx="2"/><path d="M7 11v4a2 2 0 0 0 2 2h4"/><rect width="8" height="8" x="13" y="13" rx="2"/>',
    "code": '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>',
    "braces": '<path d="M8 3H7a2 2 0 0 0-2 2v5a2 2 0 0 1-2 2 2 2 0 0 1 2 2v5c0 1.1.9 2 2 2h1"/><path d="M16 21h1a2 2 0 0 0 2-2v-5c0-1.1.9-2 2-2a2 2 0 0 1-2-2V5a2 2 0 0 0-2-2h-1"/>',
    "copy": '<rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
    "lock": '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
}
SERVICE_ICONS = ["bag", "megaphone", "workflow", "code", "shield", "braces"]


def icon(name: str, size: int = 16, stroke: float = 2) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def money(n: int) -> str:
    return f"{n:,}".replace(",", " " if LANG == "de" else ",")


# ---- frame

def head(title: str, desc: str) -> str:
    key, slug = CUR
    robots = "" if SITE["launch"] else '<meta name="robots" content="noindex, nofollow">\n'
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
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{HOST}{u(key, slug)}">
<meta property="og:locale" content="{T('en_GB', 'de_AT')}">
<meta property="og:image" content="{BASE}assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f9f8f4">
<link rel="icon" href="{a('assets/favicon.svg')}" type="image/svg+xml">
<link rel="stylesheet" href="{a('assets/site.css')}?v={SITE['updated']}">
<script src="{a('assets/site.js')}?v={SITE['updated']}" defer></script>
</head>
<body>
<div class="studio-site">
<a href="#main" class="skip-link">{T('Skip to content', 'Zum Inhalt')}</a>
"""


def wordmark() -> str:
    return (f'<a href="{u("home")}" class="wordmark" aria-label="{BRAND}"><span class="brand-mark">k<span>.</span></span>'
            f'<span>kontor<span class="wordmark-light">studio</span></span></a>')


def header() -> str:
    key, slug = CUR
    other = "en" if LANG == "de" else "de"
    nav = "".join(f'<a class="btn btn-nav" href="{u(k)}"{" aria-current=\"page\"" if key == k else ""}>{T(*NAMES[k])}</a>'
                  for k in ("services", "work", "process"))
    mobile = "".join(f'<a class="btn btn-nav" href="{u(k)}">{T(*NAMES[k])}</a>' for k in ("services", "work", "process", "contact"))
    return f"""<header class="site-header">
<div class="header-inner">
{wordmark()}
<nav class="desktop-nav" aria-label="{T('Main navigation', 'Hauptnavigation')}">{nav}</nav>
<div class="header-actions">
<a class="btn btn-nav language-link" href="{u(key, slug, other)}" hreflang="{other}" lang="{other}" aria-label="{T('Auf Deutsch wechseln', 'Switch to English')}">{icon('globe', 14)}{other.upper()}</a>
<a class="btn btn-studio header-contact" href="{u('contact')}">{T(*NAMES['contact'])}{icon('up-right')}</a>
<button class="btn btn-ghost mobile-toggle" id="menu-btn" aria-expanded="false" aria-controls="menu" aria-label="{T('Menu', 'Menü')}">{icon('menu')}</button>
</div>
</div>
<nav class="mobile-nav" id="menu" aria-label="{T('Mobile navigation', 'Mobile Navigation')}" hidden>{mobile}</nav>
</header>
<main id="main">
"""


def footer() -> str:
    key, slug = CUR
    other = "en" if LANG == "de" else "de"
    return f"""</main>
<footer class="site-footer">
<div class="footer-top">
{wordmark()}
<p>{T('A small studio. For good digital work.', 'Ein kleines Studio. Für gute digitale Arbeit.')}</p>
<a href="mailto:{e(EMAIL)}">{e(EMAIL)}{icon('up-right')}</a>
</div>
<div class="footer-bottom">
<span>© 2026 {BRAND} <span class="footer-location">· {T('Austria, for all of Europe', 'Österreich, für ganz Europa')}</span></span>
<div>
<a class="btn btn-nav" href="{u('imprint')}">{T(*NAMES['imprint'])}</a>
<a class="btn btn-nav" href="{u('privacy')}">{T(*NAMES['privacy'])}</a>
<a class="btn btn-nav" href="{u(key, slug, other)}" hreflang="{other}" lang="{other}">{T('Deutsch', 'English')}</a>
</div>
</div>
</footer>
</div>
</body>
</html>
"""


def page(key: str, title: str, desc: str, body: str, slug: str | None = None) -> None:
    global CUR
    CUR = (key, slug)
    target = OUT / path_of(key, LANG, slug) / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(head(title, desc) + header() + body + footer(), encoding="utf-8")


# ---- sections (as in the Lovable design)

TASKS = [("card", "Payment received", "Zahlung eingegangen", "09:41:07"), ("file", "Invoice sent", "Rechnung gesendet", "09:41:08"),
         ("package", "Shipping label printed", "Versandetikett gedruckt", "09:41:08"), ("layers", "Inventory updated", "Lagerbestand aktualisiert", "09:41:09"),
         ("book", "Added to accounting", "In der Buchhaltung verbucht", "09:41:09"), ("mail", "Thank-you email scheduled", "Danke-Mail geplant", "09:41:10")]


def order_demo() -> str:
    tasks = "".join(f'<div class="task">{icon(i, 17)}<div><span>{T(en, de)}</span><small>{t}</small></div>'
                    f'<span class="task-check">{icon("check", 12)}</span></div>' for i, en, de, t in TASKS)
    return f"""<div class="section demo-section">
<section class="order-demo" aria-label="{T('Example of an automated order', 'Beispiel einer automatisierten Bestellung')}">
<div class="demo-topline"><span><span class="status-dot"></span> {T('LESS ROUTINE. MORE ROOM TO GROW.', 'WENIGER ROUTINE. MEHR FREIRAUM.')}</span><span class="demo-tag">SHOPIFY × KONTOR</span></div>
<div class="demo-body">
<div class="order-receipt"><div class="receipt-icon">{icon('package', 21)}</div><div>
<span class="eyebrow">{T('NEW ORDER', 'NEUE BESTELLUNG')} #1042</span>
<h3>{T('A good start.', 'Ein guter Anfang.')}</h3>
<p>{T('1 × House espresso', '1 × Hausespresso')}<span>16,00 €</span></p>
<span class="payment-label">{icon('check', 12)} {T('Paid by card', 'Mit Karte bezahlt')}</span>
</div></div>
<div class="order-connector">{icon('up-right', 20)}</div>
<div class="task-grid">{tasks}</div>
</div>
<div class="demo-bottom"><span>{T('Six tasks. Three seconds. Nobody typed a thing.', 'Sechs Aufgaben. Drei Sekunden. Niemand hat etwas getippt.')}</span>
<span>{icon('shield', 15)} {T('The watch', 'Die Wache')}<span class="watch-note"> · {T('Example: 720 checks / month', 'Beispiel: 720 Prüfungen / Monat')}</span></span></div>
</section>
</div>
"""


def price_tag(s: dict) -> str:
    month = f' <small>/ {T("month", "Monat")}</small>' if s.get("monthly") else ""
    return f'<span>{T("from", "ab")} <strong>{money(s["price"])} €</strong>{month}</span>'


def vat_note() -> str:
    if not LEGAL.get("vat_note"):
        return ""
    return T("Final prices. As a small business, we do not charge VAT (§ 6 (1) 27 Austrian VAT Act).",
             "Endpreise. Als Kleinunternehmen berechnen wir keine Umsatzsteuer (§ 6 Abs. 1 Z 27 UStG).")


def services_section() -> str:
    cards = "".join(
        f'<a href="{u("services", s["slug"])}" class="service-card"><div class="service-top">{icon(SERVICE_ICONS[i], 22, 1.4)}<span>0{i + 1}</span></div>'
        f'<h3>{e(F(s, "name"))}</h3><p>{e(F(s, "card"))}</p><div class="service-bottom">{price_tag(s)}{icon("up-right", 20)}</div></a>'
        for i, s in enumerate(SERVICES))
    return f"""<section class="section services-section">
<div class="section-heading"><div><span class="eyebrow">{T('WHAT WE DO', 'WAS WIR MACHEN')}</span>
<h2>{T('Six areas. <em>One studio.</em>', 'Sechs Bereiche. <em>Ein Studio.</em>')}</h2></div>
<p>{T('A clear scope. An agreed price. And a solution that fits your business.', 'Ein klarer Umfang. Ein vereinbarter Preis. Und eine Lösung, die zu Ihnen passt.')}</p></div>
<div class="services-grid">{cards}</div>
<p class="price-note">{vat_note()}</p>
</section>
"""


def work_item(w: dict, n: int) -> str:
    name = F(w, "name")
    pics = (f'<img class="desktop-preview" src="{a("assets/work/" + w["slug"] + "-desktop.webp")}" alt="{e(name)} {T("on a computer screen", "auf einem Bildschirm")}" loading="lazy" decoding="async">'
            f'<img class="phone-preview" src="{a("assets/work/" + w["slug"] + "-phone.webp")}" alt="{e(name)} {T("on a phone", "auf dem Handy")}" loading="lazy" decoding="async">')
    if w.get("url"):
        visual = (f'<a href="{e(w["url"])}" target="_blank" rel="noreferrer" class="work-visual {w["tint"]}-visual" aria-label="{e(name)}">'
                  f'{pics}<span class="project-open">{icon("up-right", 22)}</span></a>')
        link = f'<a class="text-link" href="{e(w["url"])}" target="_blank" rel="noreferrer">{e(w["host"])}{icon("up-right")}</a>'
    else:
        visual = f'<div class="work-visual {w["tint"]}-visual">{pics}<span class="project-open" title="{T("Private", "Privat")}">{icon("lock", 18)}</span></div>'
        link = f'<span class="text-link is-private">{icon("lock", 14)}{T("Private: shown as pictures, no public address", "Privat: gezeigt als Bilder, ohne öffentliche Adresse")}</span>'
    return (f'<article class="work-item">{visual}<div class="work-meta"><span>{e(F(w, "kind")).upper()}</span><span>0{n}</span></div>'
            f'<h3>{e(name)}</h3><p>{e(F(w, "text"))}</p>{link}</article>')


def work_section(items: list | None = None) -> str:
    items = items if items is not None else WORK
    return f"""<section class="section work-section">
<div class="section-heading"><div><span class="eyebrow">{T('FROM THE STUDIO', 'AUS DER WERKSTATT')}</span>
<h2>{T('Not just concepts. <em>Real work.</em>', 'Nicht nur Entwürfe. <em>Echte Arbeit.</em>')}</h2></div>
<p>{T('Designed, built and up and running. Two of them you can try for yourself.', 'Gestaltet, gebaut und in Betrieb. Zwei davon können Sie selbst ausprobieren.')}</p></div>
<div class="work-grid">{"".join(work_item(w, WORK.index(w) + 1) for w in items)}</div>
</section>
"""


def process_section() -> str:
    steps = T([("Send an inquiry", "Your name, your idea and what matters to you. That is all we need to get started."),
               ("Receive a fixed price", "Within one working day: what we will build, when it will be ready and one price for everything. Take your time to decide."),
               ("Build & handover", "A landing page in 1–2 weeks, a full shop in a few weeks. Handed over so you can run it yourself.")],
              [("Anfrage senden", "Ihr Name, Ihre Idee und was Ihnen wichtig ist. Mehr braucht es für den Anfang nicht."),
               ("Fixpreis erhalten", "Innerhalb eines Werktags: was wir bauen, bis wann und ein Preis für alles. Sie entscheiden in Ruhe."),
               ("Umsetzung & Übergabe", "Eine Landingpage in 1–2 Wochen, ein kompletter Shop in wenigen Wochen. Übergeben, damit Sie ihn selbst führen.")])
    grid = "".join(f'<div class="process-step"><span class="step-number">0{i}</span><h3>{t}</h3><p>{d}</p></div>' for i, (t, d) in enumerate(steps, 1))
    return f"""<section class="section process-section">
<span class="eyebrow">{T('HOW WE WORK', 'SO ARBEITEN WIR')}</span>
<h2>{T('A good plan.<br>No <em>surprises.</em>', 'Ein guter Plan.<br>Keine <em>Überraschungen.</em>')}</h2>
<div class="process-grid">{grid}</div>
</section>
"""


def contact_section(preselect: str = "shops-and-websites") -> str:
    opts = "".join(f'<option value="{e(F(s, "name"))}"{" selected" if s["slug"] == preselect else ""}>{e(F(s, "name"))}</option>' for s in SERVICES)
    opts += f'<option value="{T("Something else", "Etwas anderes")}">{T("Something else", "Etwas anderes")}</option>'
    return f"""<section class="contact-section section">
<div class="contact-layout">
<div><span class="eyebrow">{T('THE FIRST STEP', 'DER ERSTE SCHRITT')}</span>
<h2>{T('What do you have <em>in mind?</em>', 'Was haben Sie <em>vor?</em>')}</h2>
<p>{T('Tell us about your project. Within one working day, you will receive a fixed-price quote. No commitment, no payment details.', 'Erzählen Sie uns von Ihrem Projekt. Innerhalb eines Werktags erhalten Sie ein Fixpreis-Angebot. Unverbindlich, ohne Zahlungsdaten.')}</p>
<a class="contact-email" href="mailto:{e(EMAIL)}">{e(EMAIL)}{icon('up-right', 18)}</a></div>
<form class="inquiry-form" id="brief" data-email="{e(EMAIL)}" novalidate>
<div class="form-row">
<label>{T('Your name', 'Ihr Name')}<input class="field" name="name" autocomplete="name" required maxlength="100" placeholder="{T('First and last name', 'Vor- und Nachname')}"></label>
<label>{T('Email address', 'E-Mail-Adresse')}<input class="field" name="email" type="email" autocomplete="email" required maxlength="255" placeholder="name@unternehmen.at"></label>
</div>
<label>{T('What is your project?', 'Worum geht es?')}<select class="field project-select" name="project">{opts}</select></label>
<label>{T('Your project', 'Ihr Projekt')}<textarea class="field" name="message" required maxlength="3000" rows="4" placeholder="{T('What would you like to build? What matters to you?', 'Was möchten Sie bauen? Was ist Ihnen wichtig?')}"></textarea></label>
<div class="form-bottom"><span>{T('Your inquiry is prepared as an email.', 'Ihre Anfrage wird als E-Mail vorbereitet.')}</span>
<button type="submit" class="btn btn-studio">{T('Prepare inquiry', 'Anfrage vorbereiten')}{icon('up-right')}</button></div>
<p role="alert" class="form-error" id="brief-error" hidden data-msg="{T('Please enter your name, a valid email address and a message.', 'Bitte geben Sie Ihren Namen, eine gültige E-Mail-Adresse und eine Nachricht ein.')}"></p>
<div class="draft-result" id="brief-note" role="status" hidden>
<p>{icon('check')}{T('Your inquiry is ready. Send it with your email app.', 'Ihre Anfrage ist bereit. Senden Sie sie mit Ihrem E-Mail-Programm.')}</p>
<div class="draft-actions">
<a class="btn btn-studio" id="brief-mail" href="#">{icon('mail')}{T('Open email', 'E-Mail öffnen')}</a>
<button type="button" class="btn btn-outline" id="brief-copy" data-done="{T('Copied', 'Kopiert')}" data-fail="{T('Could not copy. Please open your email app.', 'Kopieren nicht möglich. Bitte öffnen Sie Ihr E-Mail-Programm.')}">{icon('copy')}<span>{T('Copy inquiry', 'Anfrage kopieren')}</span></button>
</div></div>
</form>
</div>
</section>
"""


def intro(key: str, h1: str) -> str:
    return f'<section class="page-intro"><span class="eyebrow">KONTOR STUDIO · {T(*NAMES[key]).upper()}</span><h1>{h1}</h1></section>\n'


# ---- pages

def home() -> str:
    return f"""<section class="home-hero">
<div class="hero-eyebrow"><span class="status-dot"></span>{T('SMALL WEB STUDIO · AUSTRIA', 'KLEINES WEBSTUDIO · ÖSTERREICH')}</div>
<h1>{T('Shops, built<br>to <em>sell.</em>', 'Shops, gebaut,<br>um zu <em>verkaufen.</em>')}</h1>
<p>{T('We build Shopify stores, websites and everything around them. <br>One clear fixed price. Agreed before we begin.', 'Wir gestalten Shopify-Shops, Websites und alles rundherum. <br>Ein klarer Fixpreis. Vereinbart, bevor wir anfangen.')}</p>
<div class="hero-actions">
<a class="btn btn-studio" href="{u('contact')}">{T(*NAMES['contact'])}{icon('up-right')}</a>
<a class="btn btn-quiet" href="{u('work')}">{T('View our work', 'Arbeiten ansehen')}{icon('right')}</a>
</div>
<div class="hero-signature">{BRAND} <span>—</span> {T('Good work. Clear price.', 'Gute Arbeit. Klarer Preis.')}</div>
</section>
{order_demo()}{services_section()}{work_section()}{process_section()}{contact_section()}"""


def service_page(s: dict) -> str:
    i = SERVICES.index(s)
    offers = "".join(
        f'<div class="service-card offer-card"><div class="service-top">{icon(SERVICE_ICONS[i], 22, 1.4)}<span>0{n}</span></div>'
        f'<h3>{e(F(o, "title"))}</h3><p>{e(F(o, "text"))}</p><div class="service-bottom"><span><strong>{e(F(o, "price"))}</strong></span></div></div>'
        for n, o in enumerate(s["offers"], 1))
    others = "".join(f'<a class="chip" href="{u("services", o["slug"])}">{e(F(o, "name"))}</a>' for o in SERVICES if o is not s)
    work = [w for w in WORK if w["service"] == s["slug"]]
    return (f'<section class="page-intro"><a class="back-link" href="{u("services")}">← {T("All services", "Alle Leistungen")}</a>'
            f'<span class="eyebrow">KONTOR STUDIO · {e(F(s, "name")).upper()}</span><h1>{e(F(s, "tagline"))}</h1>'
            f'<p class="intro-text">{e(F(s, "intro"))}</p></section>\n'
            f'<section class="section services-section"><div class="services-grid offers-grid">{offers}</div><p class="price-note">{vat_note()}</p>'
            f'<div class="chips"><span class="eyebrow">{T("OTHER AREAS", "WEITERE BEREICHE")}</span>{others}</div></section>\n'
            + (work_section(work) if work else "") + contact_section(s["slug"]))


def legal(key: str) -> str:
    L = LEGAL
    mail = f'<a href="mailto:{e(L["email"])}">{e(L["email"])}</a>'
    who = f'{e(L["name"])}, {e(L["address"])}.<br>{mail}'
    if key == "imprint":
        rows = "".join(f"<br>{e(k)}: {e(v)}" for k, v in [(T("VAT ID", "UID-Nummer"), L.get("vat_id")), (T("Phone", "Telefon"), L.get("phone")),
                                                          (T("Business", "Gewerbe"), L.get("trade")), (T("Trade authority", "Gewerbebehörde"), L.get("authority"))] if v)
        return f"""<section class="section legal-content">
<h1>{T('Imprint', 'Impressum')}</h1>
<p>{T('Information under § 5 E-Commerce-Gesetz and § 25 Mediengesetz (Austria).', 'Informationen nach § 5 E-Commerce-Gesetz und Offenlegung nach § 25 Mediengesetz.')}</p>
<h2>{BRAND}</h2>
<p>{T('Owner', 'Inhaberin')}: {e(L['name'])}<br>{e(L['address'])}<br>{mail}{rows}</p>
<h2>{T('VAT', 'Umsatzsteuer')}</h2>
<p>{T('Final prices: as a small business, no VAT is charged (§ 6 (1) 27 Austrian VAT Act).', 'Endpreise: Kleinunternehmerin, gemäß § 6 Abs. 1 Z 27 UStG wird keine Umsatzsteuer berechnet.')}</p>
<h2>{T('Purpose of this site', 'Blattlinie')}</h2>
<p>{T(f'Information about the services of {BRAND}.', f'Information über die Leistungen von {BRAND}.')}</p>
</section>
"""
    if LANG == "de":
        body = f"""<p>Diese Website verwendet keine Cookies, keine Analyse- oder Werbe-Trackingdienste. Schriften und Skripte werden nicht von fremden Anbietern geladen.</p>
<h2>Verantwortlich</h2><p>{who}</p>
<h2>Hosting</h2><p>Die Seiten werden über GitHub Pages ausgeliefert (GitHub, Inc., USA). Beim Aufruf einer Seite verarbeitet GitHub Ihre IP-Adresse und die üblichen technischen Angaben der Anfrage, um die Seite auszuliefern und den Dienst zu schützen. GitHub ist nach dem EU-US Data Privacy Framework zertifiziert. Den Namensdienst der Domain betreibt Cloudflare, Inc.; er beantwortet nur, wo die Website liegt. Rechtsgrundlage: unser berechtigtes Interesse an einer sicheren Website (Art. 6 Abs. 1 lit. f DSGVO).</p>
<h2>Ihre Anfrage</h2><p>Das Anfrageformular sendet selbst nichts. Es bereitet eine E-Mail vor, die Sie in Ihrem eigenen E-Mail-Programm öffnen oder kopieren können. Wir erhalten sie nur, wenn Sie sie absenden. Wir verwenden Ihre Angaben, um Ihnen zu antworten und ein Angebot zu erstellen (Art. 6 Abs. 1 lit. b DSGVO), und bewahren sie so lange auf, wie es dafür und für gesetzliche Fristen nötig ist.</p>
<h2>Ihre Rechte</h2><p>Sie haben das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung, Datenübertragbarkeit und Widerspruch. Schreiben Sie an die oben genannte Adresse. Sie können sich auch bei der Österreichischen Datenschutzbehörde beschweren: <a href="https://dsb.gv.at" target="_blank" rel="noreferrer">dsb.gv.at</a>.</p>"""
    else:
        body = f"""<p>This website uses no cookies, no analytics and no advertising trackers. Fonts and scripts are not loaded from outside providers.</p>
<h2>Who is responsible</h2><p>{who}</p>
<h2>Hosting</h2><p>The pages are served by GitHub Pages (GitHub, Inc., USA). When you open a page, GitHub processes your IP address and the usual technical details of the request to deliver it and to protect its service. GitHub is certified under the EU-US Data Privacy Framework. The domain's name service is run by Cloudflare, Inc.; it only answers where the site is. Legal basis: our legitimate interest in running a secure website (Art. 6(1)(f) GDPR).</p>
<h2>Your inquiry</h2><p>The inquiry form sends nothing by itself. It prepares an email that you can open in your own email app or copy. We only receive it when you send it. We use your details to reply and prepare a quote (Art. 6(1)(b) GDPR), and keep them for as long as necessary for that purpose and legal retention periods.</p>
<h2>Your rights</h2><p>You have the right to access, correction, deletion, restriction, data portability and objection. Write to the address above. You may also complain to the Austrian data protection authority: <a href="https://dsb.gv.at" target="_blank" rel="noreferrer">dsb.gv.at</a>.</p>"""
    return f'<section class="section legal-content">\n<h1>{T("Privacy", "Datenschutz")}</h1>\n{body}\n</section>\n'


def not_found() -> str:
    return f"""<section class="section legal-content">
<h1>Seite nicht gefunden</h1>
<p lang="en">Page not found.</p>
<p><a href="{u('home', lang='de')}">Zur Startseite →</a><br><a href="{u('home', lang='en')}" lang="en">Home page in English →</a></p>
</section>
"""


TITLES = {"home": ("Shopify stores, built to sell", "Shopify-Shops, gebaut, um zu verkaufen"), "services": ("Services & fixed prices", "Leistungen & Fixpreise"),
          "work": ("Our work", "Unsere Arbeiten"), "process": ("How we work", "So arbeiten wir"), "contact": ("Contact & project inquiry", "Kontakt & Projektanfrage"),
          "imprint": ("Imprint", "Impressum"), "privacy": ("Privacy", "Datenschutz")}


def main() -> None:
    global LANG, CUR
    if not all(LEGAL.get(k) for k in ("name", "address", "email")) or not EMAIL:
        sys.exit("site.json needs legal.name, legal.address, legal.email and contact_email")
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for LANG in ("de", "en"):
        desc = T("Kontor Studio in Austria: Shopify stores, websites, marketing and custom software. Fixed prices, agreed before we start.",
                 "Kontor Studio in Österreich: Shopify-Shops, Websites, Marketing und individuelle Software. Fixpreise, vereinbart vor dem Start.")
        t = lambda k: f"{T(*TITLES[k])} — {BRAND}"  # noqa: E731
        page("home", t("home"), desc, home())
        page("services", t("services"), desc, intro("services", T("Good solutions.<br><em>Clear prices.</em>", "Gute Lösungen.<br><em>Klare Preise.</em>"))
             + services_section() + order_demo() + contact_section())
        for s in SERVICES:
            page("services", f"{F(s, 'name')} — {BRAND}", f"{F(s, 'tagline')} {F(s, 'intro')}", service_page(s), s["slug"])
        page("work", t("work"), desc, intro("work", T("Built. Handed over.<br><em>Up and running.</em>", "Gebaut. Übergeben.<br><em>In Betrieb.</em>")) + work_section() + contact_section())
        page("process", t("process"), desc, intro("process", T("From your idea<br>to a <em>finished project.</em>", "Von Ihrer Idee<br>zum <em>fertigen Projekt.</em>")) + process_section() + contact_section())
        page("contact", t("contact"), desc, intro("contact", T("A conversation.<br>A <em>good beginning.</em>", "Ein Gespräch.<br>Ein <em>guter Anfang.</em>")) + contact_section())
        page("imprint", t("imprint"), desc, legal("imprint"))
        page("privacy", t("privacy"), desc, legal("privacy"))
    LANG, CUR = "de", ("home", None)
    (OUT / "404.html").write_text(head(f"Seite nicht gefunden — {BRAND}", "Diese Seite gibt es nicht.") + header() + not_found() + footer(), encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    host = urlparse(BASE).hostname or ""
    if not host.endswith("github.io"):
        (OUT / "CNAME").write_text(host + "\n")
    shutil.copytree(SRC / "work", OUT / "assets" / "work")
    for f in ["favicon.svg", "og.png", "site.js"]:
        shutil.copy(SRC / f, OUT / "assets" / f)
    shutil.copy(SRC / "styles.css", OUT / "assets" / "site.css")
    print(f"built {len(list(OUT.rglob('*.html')))} pages into docs/" + ("" if SITE["launch"] else " (preview: search engines are told not to list it)"))


if __name__ == "__main__":
    main()
