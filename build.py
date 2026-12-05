#!/usr/bin/env python3
"""Builds the Kontor Studio site into docs/ (served by GitHub Pages).

The design is Lovable's (project 3e7808fd-4146-4e2d-98d3-b7b46ad245c0, 2026-12-05), copied page by
page with the same Tailwind classes: home, services, one page per service, how it works, start.
Services and prices live in site.json only. The stylesheet is compiled by Tailwind v4 from
src/styles.css (tools/tw, `npm i` there once).
"""
from __future__ import annotations

import html
import json
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
SRC, OUT = ROOT / "src", ROOT / "docs"
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
SERVICES = SITE["services"]
BRAND, CITY = SITE["brand"], SITE["city"]
BASE = SITE["base_url"]
HOST = BASE[: -len(urlparse(BASE).path)] if urlparse(BASE).path != "/" else BASE[:-1]
B = urlparse(BASE).path  # "/shopify-studio/"


def e(s: str) -> str:
    return html.escape(s, quote=True)


LANG = "de"  # set per pass in main(): German at the root, English under /en/
CUR = ""     # path of the page being written, for the language switch


def T(en, de):
    return de if LANG == "de" else en


def F(o: dict, k: str) -> str:
    """A field of site.json in the current language (German in <key>_de)."""
    return o.get(k + "_de", o[k]) if LANG == "de" else o[k]


def u(path: str = "", lang: str | None = None) -> str:
    return B + ("en/" if (lang or LANG) == "en" else "") + path


def a(path: str) -> str:
    """Shared files (assets) sit once at the root for both languages."""
    return B + path


# ---- the frame of every page

def head(title: str, desc: str, path: str) -> str:
    robots = "" if SITE["launch"] else '<meta name="robots" content="noindex, nofollow">\n'
    return f"""<!doctype html>
<html lang="{LANG}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}<link rel="canonical" href="{HOST}{u(path)}">
<link rel="alternate" hreflang="de" href="{HOST}{u(path, 'de')}">
<link rel="alternate" hreflang="en" href="{HOST}{u(path, 'en')}">
<link rel="alternate" hreflang="x-default" href="{HOST}{u(path, 'de')}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{HOST}{u(path)}">
<meta property="og:locale" content="{T('en_GB', 'de_AT')}">
<meta property="og:image" content="{BASE}assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#fbf9f5">
<link rel="icon" href="{a('assets/favicon.svg')}" type="image/svg+xml">
<link rel="preload" href="{a('assets/fonts/geist-latin-wght-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{a('assets/fonts/instrument-serif-latin-400-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{a('assets/site.css')}?v={SITE['updated']}">
<script src="{a('assets/site.js')}?v={SITE['updated']}" defer></script>
</head>
<body>
"""


def logo() -> str:
    return (f'<a href="{u()}" class="flex items-center gap-2 font-display text-2xl tracking-tight">'
            f'<span class="grid h-7 w-7 place-items-center rounded-full bg-accent-brand text-sm font-sans font-semibold text-primary-foreground">{e(BRAND[0])}</span>{e(BRAND)}</a>')


def switch(long: bool = False) -> str:
    other = "en" if LANG == "de" else "de"
    label = ("English" if other == "en" else "Deutsch") if long else other.upper()
    return f'<a href="{u(CUR, other)}" hreflang="{other}" lang="{other}" class="hover:text-foreground">{label}</a>'


def header(active: str) -> str:
    def nav(href: str, label: str, key: str) -> str:
        on = " text-foreground" if active == key else ""
        cur = ' aria-current="page"' if active == key else ""
        return f'<a href="{u(href)}" class="hover:text-foreground{on}"{cur}>{label}</a>'
    return f"""<header class="sticky top-0 z-40 border-b border-border/60 bg-background/80 backdrop-blur-md">
<div class="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
{logo()}
<nav class="hidden items-center gap-8 text-sm text-muted-foreground md:flex">
{nav('services/', T('Services', 'Leistungen'), 'services')}
{nav('how-it-works/', T('How it works', 'So arbeiten wir'), 'how')}
{switch()}
<a href="{u('start/')}" class="rounded-full bg-primary px-4 py-2 text-primary-foreground hover:opacity-90">{T('Start a project', 'Projekt starten')}</a>
</nav>
<button class="md:hidden -mr-3 px-3 py-3 text-sm font-medium" id="menu-btn" aria-expanded="false" aria-controls="menu" data-open="{T('Menu', 'Menü')}" data-close="{T('Close', 'Schließen')}">{T('Menu', 'Menü')}</button>
</div>
<nav id="menu" class="border-t border-border px-6 py-4 md:hidden" hidden>
<div class="flex flex-col text-lg [&>a]:py-3 [&>a]:border-b [&>a]:border-border/60 [&>a:last-child]:border-0">
<a href="{u('services/')}">{T('Services', 'Leistungen')}</a>
<a href="{u('how-it-works/')}">{T('How it works', 'So arbeiten wir')}</a>
{switch(long=True)}
<a href="{u('start/')}" class="text-accent-brand">{T('Start a project', 'Projekt starten')} →</a>
</div>
</nav>
</header>
<main id="main">
"""


def footer() -> str:
    items = "".join(f'<li><a href="{u("services/" + s["slug"] + "/")}" class="text-muted-foreground hover:text-foreground">{e(F(s, "name"))}</a></li>' for s in SERVICES)
    return f"""</main>
<footer class="mt-20 md:mt-32 border-t border-border">
<div class="mx-auto grid max-w-6xl gap-10 px-6 py-14 md:grid-cols-4">
<div class="md:col-span-2">
{logo()}
<p class="mt-4 max-w-sm text-sm text-muted-foreground">{T(f"A studio in {CITY} for online shops and everything around them. Fixed prices, agreed before we start.", "Ein Studio in Österreich für Online-Shops und alles rundherum. Fixpreise, vereinbart vor dem Start.")}</p>
</div>
<div>
<p class="eyebrow">{T("Services", "Leistungen")}</p>
<ul class="mt-4 space-y-2 text-sm">{items}</ul>
</div>
<div>
<p class="eyebrow">Studio</p>
<ul class="mt-4 space-y-2 text-sm text-muted-foreground">
<li>{T(f"{CITY}, working across Europe", "Österreich, für ganz Europa")}</li>
<li>{T("Prices in euros, no VAT", "Preise in Euro, ohne USt.") if LEGAL.get("vat_note") else T("Prices in euros", "Preise in Euro")}</li>
{legal_links()}
<li><a href="{u('start/')}" class="hover:text-foreground">{T("Send a brief", "Anfrage senden")}</a></li>
</ul>
</div>
</div>
<div class="mx-auto max-w-6xl px-6 pb-10 text-xs text-muted-foreground">© 2026 {e(BRAND)}</div>
</footer>
</body>
</html>
"""


def page(path: str, title: str, desc: str, active: str, body: str) -> None:
    global CUR
    CUR = path
    root = OUT / "en" if LANG == "en" else OUT
    target = root / path / "index.html" if path else root / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(head(title, desc, path) + header(active) + body + footer(), encoding="utf-8")


# ---- the pages

WORK = SITE["work"]


def work_card(w: dict) -> str:
    """A project with screen and phone pictures. A private project (no url) is shown as pictures only, without a link."""
    url = w.get("url", "")
    wrap_open = f'<a href="{e(url)}" rel="noopener" class="group relative block pr-[14%] pb-[8%]">' if url else '<div class="group relative block pr-[14%] pb-[8%]">'
    wrap_close = "</a>" if url else "</div>"
    label = e(w["host"]) if url else T("Private project", "Privates Projekt")
    name = F(w, "name")
    visit = (f'<a href="{e(url)}" rel="noopener" class="mt-5 inline-block text-sm font-medium text-accent-brand hover:underline">{T("Visit", "Zu")} {e(w["host"])} →</a>' if url
             else f'<p class="mt-5 text-sm text-muted-foreground">{T("Private: shown as pictures, no public address.", "Privat: gezeigt als Bilder, ohne öffentliche Adresse.")}</p>')
    return (f'<article class="flex flex-col">{wrap_open}'
            f'<div class="overflow-hidden rounded-2xl border border-border bg-card shadow-[0_30px_60px_-30px_oklch(0.18_0.01_60/0.25)]">'
            f'<div class="flex items-center gap-2 border-b border-border bg-paper px-4 py-2.5"><span class="h-2 w-2 rounded-full bg-border"></span><span class="h-2 w-2 rounded-full bg-border"></span><span class="h-2 w-2 rounded-full bg-border"></span>'
            f'<span class="ml-auto rounded-full bg-card px-3 py-0.5 text-xs text-muted-foreground">{label}</span></div>'
            f'<img src="{a("assets/work/" + w["slug"] + "-desktop.webp")}" width="1600" height="1067" alt="{e(name)} {T("on a computer screen", "auf einem Bildschirm")}" loading="lazy" decoding="async" class="block h-auto w-full transition duration-500 group-hover:scale-[1.02]"></div>'
            f'<div class="absolute right-0 bottom-0 w-[22%] overflow-hidden rounded-[1.1rem] border-[5px] border-foreground bg-foreground shadow-xl">'
            f'<img src="{a("assets/work/" + w["slug"] + "-phone.webp")}" width="560" height="1212" alt="{e(name)} {T("on a phone", "auf einem Handy")}" loading="lazy" decoding="async" class="block h-auto w-full"></div>{wrap_close}'
            f'<p class="eyebrow mt-8">{e(F(w, "kind"))}</p>'
            f'<h3 class="mt-3 font-display text-4xl">{e(name)}</h3>'
            f'<p class="mt-3 max-w-lg text-muted-foreground">{e(F(w, "text"))}</p>'
            f'{visit}</article>')


def work_section() -> str:
    return f"""<section class="mx-auto max-w-6xl px-6 pt-24">
<div class="flex flex-wrap items-end justify-between gap-6">
<div><p class="eyebrow">{T("Our work", "Unsere Arbeit")}</p><h2 class="mt-4 font-display text-5xl md:text-6xl">{T("Built and running.", "Gebaut und in Betrieb.")}</h2></div>
<p class="max-w-sm text-muted-foreground">{T("A Shopify shop, an app and a private trading platform, all designed and built by us.", "Ein Shopify-Shop, eine App und eine private Trading-Plattform, alles von uns gestaltet und gebaut.")}</p>
</div>
<div class="mt-14 grid gap-16 md:grid-cols-2 md:gap-10">{"".join(work_card(w) for w in WORK)}</div>
</section>
"""

STEPS = [(("Payment received", "Zahlung eingegangen"), "09:41:07"), (("Invoice sent to customer", "Rechnung an Kunden gesendet"), "09:41:08"),
         (("Shipping label printed", "Versandetikett gedruckt"), "09:41:08"), (("Stock corrected: 12 → 11", "Lager korrigiert: 12 → 11"), "09:41:09"),
         (("Booked in the accounts", "In der Buchhaltung verbucht"), "09:41:09"), (("Thank-you mail scheduled", "Danke-Mail geplant"), "09:41:10")]


def home() -> str:
    steps = "".join(
        f'<li class="flex items-center gap-3 text-sm animate-in fade-in slide-in-from-left-2 fill-mode-both" style="animation-delay:{i * 180}ms;animation-duration:500ms">'
        f'<span class="grid h-5 w-5 shrink-0 place-items-center rounded-full bg-accent-brand text-[10px] text-primary-foreground">✓</span>'
        f'<span class="min-w-0 flex-1">{e(T(*t))}</span><span class="font-mono text-xs text-muted-foreground">{t2}</span></li>'
        for i, (t, t2) in enumerate(STEPS))
    stats = "".join(f'<div><dt class="font-display text-3xl">{a}</dt><dd class="mt-1 text-xs text-muted-foreground">{b}</dd></div>'
                    for a, b in [(T("1–2 weeks", "1–2 Wochen"), T("for a landing page", "für eine Landingpage")), (T("Fixed", "Fix"), T("price before we start", "Preis vor dem Start")), ("6", T("disciplines", "Bereiche"))])
    cards = "".join(
        f'<a href="{u("services/" + s["slug"] + "/")}" class="group flex flex-col bg-card p-8 transition hover:bg-background">'
        f'<span class="font-mono text-xs text-muted-foreground">{s["no"]}</span>'
        f'<h3 class="mt-8 font-display text-3xl">{e(F(s, "name"))}</h3>'
        f'<p class="mt-3 flex-1 text-sm text-muted-foreground">{e(F(s, "tagline"))}</p>'
        f'<span class="mt-8 text-sm">{T("From", "Ab")} <strong class="font-medium">{e(F(s, "from").removeprefix("ab "))}</strong> <span class="ml-1 inline-block transition group-hover:translate-x-1 text-accent-brand">→</span></span></a>'
        for s in SERVICES)
    how = "".join(
        f'<div class="border-t border-foreground pt-6"><span class="font-display text-5xl text-accent-brand">{i}</span>'
        f'<h3 class="mt-4 text-lg font-medium">{T(*t)}</h3><p class="mt-2 text-muted-foreground">{T(*d)}</p></div>'
        for i, (t, d) in enumerate([
            (("Send a brief", "Anfrage senden"), ("Your name, what you sell, how it should feel. Five minutes.", "Ihr Name, was Sie verkaufen, wie es wirken soll. Fünf Minuten.")),
            (("Get a fixed price", "Fixpreis erhalten"), ("Within one working day: what we build, by when, and one price for all of it.", "Innerhalb eines Werktags: was wir bauen, bis wann, und ein Preis für alles.")),
            (("We build, you launch", "Wir bauen, Sie starten"), ("A landing page in one to two weeks, a complete shop in a few. Handed over so you can run it.", "Eine Landingpage in ein bis zwei Wochen, ein kompletter Shop in wenigen. Übergeben, damit Sie ihn selbst führen.")),
        ], 1))
    return f"""<section class="mx-auto grid max-w-6xl gap-16 px-6 pt-20 pb-24 md:grid-cols-[1.15fr_1fr] md:pt-28">
<div>
<p class="eyebrow">{T(f"Shopify studio · {CITY}", "Shopify-Studio · Österreich")}</p>
<h1 class="mt-6 font-display text-6xl leading-[0.95] md:text-8xl">{T("Shopify shops.", "Shopify-Shops.")}<br><em class="text-accent-brand">{T("Built to sell.", "Gebaut, um zu verkaufen.")}</em></h1>
<p class="mt-8 max-w-lg text-lg text-muted-foreground">{T("From a landing page to a complete store: designed, built and handed over so you can run it yourself. You get a fixed price before any work begins.", "Von der Landingpage bis zum kompletten Shop: gestaltet, gebaut und übergeben, damit Sie ihn selbst führen können. Den Fixpreis bekommen Sie, bevor die Arbeit beginnt.")}</p>
<div class="mt-10 flex flex-wrap items-center gap-4">
<a href="{u('start/')}" class="rounded-full bg-primary px-6 py-3.5 text-sm font-medium text-primary-foreground transition hover:opacity-90">{T("Start a project", "Projekt starten")} →</a>
<a href="{u('services/')}" class="px-2 py-3.5 text-sm font-medium underline-offset-4 hover:underline">{T("See services &amp; prices", "Leistungen &amp; Preise")}</a>
</div>
<dl class="mt-16 grid max-w-md grid-cols-3 gap-6 border-t border-border pt-6">{stats}</dl>
</div>
<div class="relative self-start">
<div class="rounded-2xl border border-border bg-card p-6 shadow-[0_30px_60px_-30px_oklch(0.18_0.01_60/0.25)]">
<div class="flex items-center justify-between"><p class="eyebrow">{T("Order 1042", "Bestellung 1042")}</p><span class="rounded-full bg-paper px-3 py-1 text-xs">{T("Paid by card", "Mit Karte bezahlt")}</span></div>
<p class="mt-4 font-display text-3xl">{T("1 × House espresso", "1 × Hausespresso")}</p>
<p class="text-sm text-muted-foreground">{T("€16.00", "16,00 €")}</p>
<ol class="mt-6 space-y-3">{steps}</ol>
<p class="mt-6 border-t border-border pt-4 text-sm text-muted-foreground">{T("Six jobs in three seconds. Nobody typed anything.", "Sechs Aufgaben in drei Sekunden. Niemand hat etwas getippt.")}</p>
</div>
<div class="absolute -bottom-12 -left-6 hidden rounded-xl border border-border bg-card px-4 py-3 text-sm shadow-lg md:block">
<p class="eyebrow">{T("The watch · example", "Die Wache · Beispiel")}</p>
<p class="mt-1">{T("720 checks a month.", "720 Prüfungen im Monat.")} <span class="text-accent-brand">{T("Alarm on the first fault.", "Alarm beim ersten Fehler.")}</span></p>
</div>
</div>
</section>

<section class="border-y border-border bg-paper">
<div class="mx-auto max-w-6xl px-6 py-24">
<div class="flex flex-wrap items-end justify-between gap-6">
<div><p class="eyebrow">{T("What we do", "Was wir machen")}</p><h2 class="mt-4 font-display text-5xl md:text-6xl">{T("Six parts. One studio.", "Sechs Bereiche. Ein Studio.")}</h2></div>
<p class="max-w-sm text-muted-foreground">{T("Every job starts with a fixed price, agreed before any work begins.", "Jeder Auftrag beginnt mit einem Fixpreis, vereinbart bevor die Arbeit beginnt.")}</p>
</div>
<div class="mt-14 grid gap-px overflow-hidden rounded-2xl border border-border bg-border md:grid-cols-3">{cards}</div>
</div>
</section>

{work_section()}
<section class="mx-auto max-w-6xl px-6 py-24">
<p class="eyebrow">{T("How it works", "So arbeiten wir")}</p>
<h2 class="mt-4 max-w-2xl font-display text-5xl md:text-6xl">{T("One price, agreed before we start.", "Ein Preis, vereinbart vor dem Start.")}</h2>
<div class="mt-14 grid gap-10 md:grid-cols-3">{how}</div>
</section>

<section class="mx-auto max-w-6xl px-6">
<div class="rounded-3xl bg-primary px-8 py-16 text-primary-foreground md:px-16 md:py-20">
<h2 class="max-w-3xl font-display text-5xl leading-tight md:text-7xl">{T("Tell us what you sell.", "Sagen Sie uns, was Sie verkaufen.")} <em class="text-accent-brand">{T("We'll build the shop.", "Wir bauen den Shop.")}</em></h2>
<a href="{u('start/')}" class="mt-10 inline-block rounded-full bg-primary-foreground px-6 py-3.5 text-sm font-medium text-primary transition hover:opacity-90">{T("Start my brief", "Anfrage starten")} →</a>
</div>
</section>
"""


def services_index() -> str:
    blocks = ""
    for s in SERVICES:
        n = len(s["offers"])
        lis = "".join(
            f'<li class="bg-card p-5{" sm:col-span-2" if n % 2 and i == n - 1 else ""}"><div class="flex items-baseline justify-between gap-3">'
            f'<h3 class="min-w-0 font-medium">{e(F(o, "title"))}</h3><span class="shrink-0 text-sm">{e(F(o, "price"))}</span></div></li>'
            for i, o in enumerate(s["offers"]))
        blocks += (f'<section class="grid gap-8 py-12 md:grid-cols-[1fr_2fr]"><div>'
                   f'<span class="font-mono text-xs text-muted-foreground">{s["no"]}</span>'
                   f'<h2 class="mt-2 font-display text-4xl">{e(F(s, "name"))}</h2>'
                   f'<p class="mt-3 text-sm text-muted-foreground">{e(F(s, "tagline"))}</p>'
                   f'<a href="{u("services/" + s["slug"] + "/")}" class="mt-5 inline-block text-sm text-accent-brand hover:underline">Details →</a></div>'
                   f'<ul class="grid gap-px overflow-hidden rounded-xl border border-border bg-border sm:grid-cols-2">{lis}</ul></section>')
    return f"""<div class="mx-auto max-w-6xl px-6 pt-20">
<p class="eyebrow">{T("Services &amp; prices", "Leistungen &amp; Preise")}</p>
<h1 class="mt-4 font-display text-6xl md:text-7xl">{T("Clear work. Clear prices.", "Klare Arbeit. Klare Preise.")}</h1>
<p class="mt-6 max-w-xl text-lg text-muted-foreground">{T("Prices in euros. Every job starts with a fixed quote, so the invoice never surprises you.", "Preise in Euro. Jeder Auftrag beginnt mit einem Fixpreis-Angebot, damit Sie die Rechnung nie überrascht.")} {vat_line()}</p>
<div class="mt-16 divide-y divide-border border-y border-border">{blocks}</div>
</div>
"""


def service(s: dict) -> str:
    offers = "".join(
        f'<article class="flex flex-col rounded-2xl border border-border bg-card p-8">'
        f'<div class="flex items-center justify-between"><span class="font-mono text-xs text-muted-foreground">0{i}</span></div>'
        f'<h2 class="mt-6 font-display text-3xl">{e(F(o, "title"))}</h2>'
        f'<p class="mt-3 flex-1 text-muted-foreground">{e(F(o, "text"))}</p>'
        f'<p class="mt-8 border-t border-border pt-4 text-lg font-medium">{e(F(o, "price"))}</p></article>'
        for i, o in enumerate(s["offers"], 1))
    others = "".join(f'<a href="{u("services/" + o["slug"] + "/")}" class="rounded-full border border-border px-4 py-2 text-sm hover:border-foreground">{e(F(o, "name"))}</a>'
                     for o in SERVICES if o["slug"] != s["slug"])
    return f"""<div class="mx-auto max-w-6xl px-6 pt-16">
<a href="{u('services/')}" class="text-sm text-muted-foreground hover:text-foreground">← {T("All services", "Alle Leistungen")}</a>
<div class="mt-10 grid gap-10 md:grid-cols-[1fr_1fr]">
<div><span class="font-mono text-xs text-muted-foreground">{s['no']} / 06</span><h1 class="mt-3 font-display text-6xl md:text-7xl">{e(F(s, 'name'))}</h1></div>
<div class="md:pt-8"><p class="text-2xl leading-snug">{e(F(s, 'tagline'))}</p><p class="mt-4 text-muted-foreground">{e(F(s, 'intro'))}</p></div>
</div>
<div class="mt-16 grid gap-5 md:grid-cols-2">{offers}</div>
<div class="mt-12 flex flex-wrap items-center gap-4">
<a href="{u('start/')}" class="rounded-full bg-primary px-6 py-3.5 text-sm font-medium text-primary-foreground hover:opacity-90">{T("Ask for a fixed quote", "Fixpreis anfragen")} →</a>
</div>
{"".join('<div class="mt-24 max-w-3xl"><p class="eyebrow mb-8">' + T("Our work in this part", "Unsere Arbeit in diesem Bereich") + '</p>' + work_card(w) + '</div>' for w in WORK if w["service"] == s["slug"])}
<div class="mt-24"><p class="eyebrow">{T("Other parts of the studio", "Weitere Bereiche des Studios")}</p><div class="mt-6 flex flex-wrap gap-3">{others}</div></div>
</div>
"""


def how_page() -> str:
    steps = [T(("Your brief", "Five minutes", "Your brand name, what you sell and the look you want. Tick the services that interest you."),
               ("Ihre Anfrage", "Fünf Minuten", "Ihr Markenname, was Sie verkaufen und der gewünschte Stil. Wählen Sie die Leistungen, die Sie interessieren.")),
             T(("A fixed price", "Within one working day", "What we build, by when, and one price for all of it. No surprises, no hourly creep."),
               ("Ein Fixpreis", "Innerhalb eines Werktags", "Was wir bauen, bis wann, und ein Preis für alles. Keine Überraschungen, keine ausufernden Stunden.")),
             T(("The build", "One to two weeks for a landing page", "Built in Shopify with your products and words, on a private link until you say go. A complete shop takes a few weeks."),
               ("Der Bau", "Ein bis zwei Wochen für eine Landingpage", "Gebaut in Shopify mit Ihren Produkten und Worten, auf einem privaten Link, bis Sie Ja sagen. Ein kompletter Shop dauert einige Wochen.")),
             T(("Launch & care", "Ongoing", "We hand over a shop you can run yourself — and watch it every hour if you'd like."),
               ("Start & Betreuung", "Laufend", "Wir übergeben einen Shop, den Sie selbst führen können, und schauen auf Wunsch jede Stunde nach ihm."))]
    lis = "".join(f'<li class="grid gap-4 py-10 md:grid-cols-[80px_1fr_2fr]"><span class="font-display text-5xl text-accent-brand">{i}</span>'
                  f'<div><h2 class="text-xl font-medium">{e(t)}</h2><p class="mt-1 text-sm text-muted-foreground">{e(w)}</p></div>'
                  f'<p class="text-lg text-muted-foreground">{e(d)}</p></li>' for i, (t, w, d) in enumerate(steps, 1))
    return f"""<div class="mx-auto max-w-6xl px-6 pt-20">
<p class="eyebrow">{T("How it works", "So arbeiten wir")}</p>
<h1 class="mt-4 max-w-3xl font-display text-6xl md:text-7xl">{T("Four steps. One fixed price.", "Vier Schritte. Ein Fixpreis.")}</h1>
<ol class="mt-16 divide-y divide-border border-y border-border">{lis}</ol>
<a href="{u('start/')}" class="mt-12 inline-block rounded-full bg-primary px-6 py-3.5 text-sm font-medium text-primary-foreground hover:opacity-90">{T("Write my brief", "Anfrage schreiben")} →</a>
</div>
"""


def start_page() -> str:
    field = "mt-2 w-full rounded-xl border border-input bg-card px-4 py-3 outline-hidden focus:border-ring"
    chip = "rounded-full border px-4 py-2 text-sm transition border-border hover:border-foreground"
    on_look = " aria-pressed:border-foreground aria-pressed:bg-primary aria-pressed:text-primary-foreground"
    on_pick = " aria-pressed:border-accent-brand aria-pressed:bg-accent-brand aria-pressed:text-primary-foreground"
    looks = "".join(f'<button type="button" data-look="{l}" aria-pressed="{"true" if l in ("Natural", "Natürlich") else "false"}" class="{chip}{on_look}">{l}</button>' for l in T(["Natural", "Bold", "Night"], ["Natürlich", "Kräftig", "Nacht"]))
    picks = "".join(f'<button type="button" data-pick="{e(F(s, "name"))}" aria-pressed="{"true" if i == 0 else "false"}" class="{chip}{on_pick}">{e(F(s, "name"))}</button>' for i, s in enumerate(SERVICES))
    return f"""<div class="mx-auto grid max-w-6xl gap-16 px-6 pt-20 md:grid-cols-[1fr_1.3fr]">
<div>
<p class="eyebrow">{T("Your brief", "Ihre Anfrage")}</p>
<h1 class="mt-4 font-display text-6xl">{T("Five minutes now. A fixed price tomorrow.", "Fünf Minuten jetzt. Ein Fixpreis morgen.")}</h1>
<p class="mt-6 text-muted-foreground">{T("No payment details, no obligation. Within one working day you get what we would build, by when, and one price for all of it.", "Keine Zahlungsdaten, keine Verpflichtung. Innerhalb eines Werktags erhalten Sie, was wir bauen würden, bis wann, und einen Preis für alles.")}</p>
</div>
<form id="brief" data-email="{e(SITE['contact_email'])}" class="space-y-8 rounded-2xl border border-border bg-card p-8">
<div class="grid gap-6 sm:grid-cols-2">
<label class="text-sm font-medium">{T("Brand name", "Markenname")}<input name="brand" required class="{field}" placeholder="Alpenröst"></label>
<label class="text-sm font-medium">{T("What you sell", "Was Sie verkaufen")}<input name="sells" required class="{field}" placeholder="{T("Coffee", "Kaffee")}"></label>
</div>
<fieldset><legend class="text-sm font-medium">{T("Look", "Stil")}</legend><div class="mt-3 flex flex-wrap gap-2" id="looks">{looks}</div></fieldset>
<fieldset><legend class="text-sm font-medium">{T("Interested in", "Interesse an")}</legend><div class="mt-3 flex flex-wrap gap-2" id="picks">{picks}</div></fieldset>
<label class="block text-sm font-medium">{T("Anything else", "Sonst noch etwas")}<textarea name="notes" rows="4" class="{field}" placeholder="{T("Shop address, deadlines, ideas…", "Shop-Adresse, Termine, Ideen…")}"></textarea></label>
<button class="w-full rounded-full bg-primary px-6 py-4 text-sm font-medium text-primary-foreground hover:opacity-90">{T("Send my brief", "Anfrage senden")} →</button>
<p id="brief-note" class="text-sm text-muted-foreground" hidden></p>
</form>
</div>
"""


def not_found() -> str:
    return f"""<div class="mx-auto max-w-6xl px-6 py-32">
<h1 class="font-display text-5xl">Seite nicht gefunden</h1>
<p class="mt-3 text-muted-foreground" lang="en">Page not found.</p>
<a href="{u('', 'de')}" class="mt-6 inline-block text-accent-brand">Zur Startseite →</a>
<a href="{u('', 'en')}" class="mt-2 block text-sm text-muted-foreground hover:text-foreground" lang="en">Home page in English →</a>
</div>
"""


# ---- imprint and privacy (Austria: ECG §5, MedienG §25, GDPR art. 13)

LEGAL = SITE.get("legal", {})


def imprint_ready() -> bool:
    return all(LEGAL.get(k) for k in ("name", "address", "email"))


def vat_line() -> str:
    """Small business (Kleinunternehmerin): no VAT is charged, and the price says so."""
    if not LEGAL.get("vat_note"):
        return ""
    return T("Final prices: as a small business no VAT is charged (§ 6 (1) 27 Austrian VAT Act).",
             "Endpreise: Kleinunternehmerin, gemäß § 6 Abs. 1 Z 27 UStG wird keine Umsatzsteuer berechnet.")


def legal_links() -> str:
    imp = f'<li><a href="{u("imprint/")}" class="hover:text-foreground">{T("Imprint", "Impressum")}</a></li>' if imprint_ready() else ""
    return imp + f'<li><a href="{u("privacy/")}" class="hover:text-foreground">{T("Privacy", "Datenschutz")}</a></li>'


def prose(eyebrow: str, title: str, body: str) -> str:
    return f"""<div class="mx-auto max-w-3xl px-6 pt-20">
<p class="eyebrow">{e(eyebrow)}</p>
<h1 class="mt-4 font-display text-6xl">{e(title)}</h1>
<div class="mt-10 space-y-6 text-muted-foreground [&_h2]:mt-10 [&_h2]:text-xl [&_h2]:font-medium [&_h2]:text-foreground [&_a]:underline">{body}</div>
</div>
"""


def imprint_page() -> str:
    L = LEGAL
    rows = [(T("Owner", "Inhaberin"), L["name"] + (f" ({L['business_name']})" if L.get("business_name") else "")),
            (T("Address", "Anschrift"), L["address"]), ("E-Mail", L["email"]), (T("Phone", "Telefon"), L.get("phone", "")),
            (T("VAT ID", "UID-Nummer"), L.get("vat_id", "")), (T("Business", "Gewerbe"), L.get("trade", "")),
            (T("Supervisory authority", "Gewerbebehörde"), L.get("authority", "")),
            (T("Member of", "Mitglied der"), L.get("chamber", "") if L.get("trade") else "")]
    dl = "".join(f'<p><span class="text-foreground">{e(k)}:</span> {e(v)}</p>' for k, v in rows if v)
    t = T("Imprint", "Impressum")
    return prose(t, t, f"""<p>{T("Information under § 5 E-Commerce-Gesetz and § 25 Mediengesetz (Austria).", "Informationen nach § 5 E-Commerce-Gesetz und Offenlegung nach § 25 Mediengesetz.")}</p>
{dl}
<p>{vat_line()}</p>
<p><span class="text-foreground">{T("Purpose of this site", "Blattlinie")}:</span> {T(f"information about the services of {BRAND}.", f"Information über die Leistungen von {BRAND}.")}</p>""")


def privacy_page() -> str:
    who = (f"{e(LEGAL['name'])}, {e(LEGAL['address'])}, {e(LEGAL['email'])}" if imprint_ready()
           else e(T(f"{BRAND}, the studio named in the imprint", f"{BRAND}, das im Impressum genannte Studio")))
    t = T("Privacy", "Datenschutz")
    if LANG == "de":
        body = f"""<p>Diese Website ist bewusst schlank: keine Cookies, keine Statistik, kein Tracking, keine Werbung, keine fremden Schriften oder Skripte.</p>
<h2>Verantwortlich</h2><p>{who}.</p>
<h2>Hosting</h2><p>Die Seiten werden über GitHub Pages ausgeliefert (GitHub, Inc., USA). Beim Aufruf einer Seite verarbeitet GitHub Ihre IP-Adresse und die üblichen technischen Angaben der Anfrage, um die Seite auszuliefern und den Dienst zu schützen. GitHub ist nach dem EU-US Data Privacy Framework zertifiziert. Den Namensdienst der Domain betreibt Cloudflare, Inc.; er beantwortet nur, wo die Website liegt, und sieht nicht, welche Seiten Sie besuchen. Rechtsgrundlage: unser berechtigtes Interesse an einer sicheren Website (Art. 6 Abs. 1 lit. f DSGVO).</p>
<h2>Ihre Anfrage</h2><p>Das Anfrageformular sendet selbst nichts. Es öffnet Ihr eigenes E-Mail-Programm mit der ausgefüllten Anfrage oder kopiert sie für Sie. Wir erhalten sie nur, wenn Sie sie absenden. Wir verwenden sie, um Ihnen zu antworten und ein Angebot zu erstellen (Art. 6 Abs. 1 lit. b DSGVO), und bewahren sie so lange auf, wie es dafür und für gesetzliche Fristen nötig ist.</p>
<h2>Ihre Rechte</h2><p>Sie haben das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung, Datenübertragbarkeit und Widerspruch. Schreiben Sie an die oben genannte Adresse. Sie können sich auch bei der Österreichischen Datenschutzbehörde beschweren (dsb.gv.at).</p>"""
    else:
        body = f"""<p>This site is small on purpose: no cookies, no analytics, no tracking, no advertising, no outside fonts or scripts.</p>
<h2>Who is responsible</h2><p>{who}.</p>
<h2>Hosting</h2><p>The pages are served by GitHub Pages (GitHub, Inc., USA). When you open a page, GitHub processes your IP address and the usual technical details of the request to deliver it and to protect its service. GitHub is certified under the EU-US Data Privacy Framework. The domain's name service is run by Cloudflare, Inc.; it only answers where the site is, it does not see the pages you visit. Legal basis: our legitimate interest in running a safe website (Art. 6(1)(f) GDPR).</p>
<h2>Your brief</h2><p>The brief form sends nothing by itself. It opens your own email program with the brief filled in, or copies it for you. We only receive it if you send it. We use it to answer you and to make a quote (Art. 6(1)(b) GDPR) and keep it as long as needed for that and for the periods the law requires.</p>
<h2>Your rights</h2><p>You can ask what we hold about you and have it corrected, deleted, restricted or handed over, and you can object to its use. Write to the address above. You may also complain to the Austrian data protection authority (Datenschutzbehörde, dsb.gv.at).</p>"""
    return prose(t, t, body)


# ---- writing it all out

def main() -> None:
    if SITE["launch"] and not SITE["contact_email"]:
        sys.exit("launch needs contact_email in site.json")
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    global LANG, CUR
    for LANG in ("de", "en"):
        page("", T(f"{BRAND} — Shopify shops, built to sell", f"{BRAND} — Shopify-Shops, gebaut, um zu verkaufen"),
             T("A studio in Austria for Shopify shops, landing pages, marketing, automation and custom software. Fixed prices, agreed before we start.",
               "Ein Studio in Österreich für Shopify-Shops, Landingpages, Marketing, Automatisierung und eigene Software. Fixpreise, vereinbart vor dem Start."), "home", home())
        page("services/", T(f"Services & prices — {BRAND}", f"Leistungen & Preise — {BRAND}"),
             T("Shops, marketing, automation, programming, care and custom software. Clear prices in euros.",
               "Shops, Marketing, Automatisierung, Programmierung, Betreuung und eigene Software. Klare Preise in Euro."), "services", services_index())
        for s in SERVICES:
            page(f"services/{s['slug']}/", f"{F(s, 'name')} — {BRAND}", f"{F(s, 'tagline')} {F(s, 'intro')}", "services", service(s))
        page("how-it-works/", T(f"How it works — {BRAND}", f"So arbeiten wir — {BRAND}"),
             T("Brief, fixed price, build, launch. One price, agreed before we start.", "Anfrage, Fixpreis, Bau, Start. Ein Preis, vereinbart vor dem Start."), "how", how_page())
        page("start/", T(f"Start your brief — {BRAND}", f"Anfrage starten — {BRAND}"),
             T("Tell us what you sell. A fixed price within one working day.", "Sagen Sie uns, was Sie verkaufen. Ein Fixpreis innerhalb eines Werktags."), "start", start_page())
        page("privacy/", T(f"Privacy — {BRAND}", f"Datenschutz — {BRAND}"), T("How this site handles your data: no cookies, no tracking.", "Wie diese Website mit Ihren Daten umgeht: keine Cookies, kein Tracking."), "privacy", privacy_page())
        if imprint_ready():
            page("imprint/", T(f"Imprint — {BRAND}", f"Impressum — {BRAND}"), T(f"Imprint of {BRAND}.", f"Impressum von {BRAND}."), "imprint", imprint_page())
    LANG, CUR = "de", ""
    if not imprint_ready():
        print("note: imprint not built: fill legal.name, legal.address and legal.email in site.json")
    (OUT / "404.html").write_text(head(f"Seite nicht gefunden — {BRAND}", "Diese Seite gibt es nicht.", "404.html") + header("") + not_found() + footer(), encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    host = urlparse(BASE).hostname or ""
    if not host.endswith("github.io"):
        (OUT / "CNAME").write_text(host + "\n")  # GitHub Pages custom domain
    shutil.copytree(SRC / "fonts", OUT / "assets" / "fonts")
    shutil.copytree(SRC / "work", OUT / "assets" / "work")
    for f in ["favicon.svg", "og.png", "site.js"]:
        shutil.copy(SRC / f, OUT / "assets" / f)
    tw = ROOT / "tools" / "tw" / "node_modules" / ".bin" / "tailwindcss"
    if not tw.exists():
        sys.exit("Tailwind missing: run `npm i` in tools/tw")
    # Tailwind resolves its imports from the folder of the input file, so the input sits next to its node_modules.
    css_in = ROOT / "tools" / "tw" / "in.css"
    css_in.write_text((SRC / "styles.css").read_text(encoding="utf-8").replace('@source "../build.py"', f'@source "{ROOT / "build.py"}"').replace('@source "./site.js"', f'@source "{SRC / "site.js"}"'), encoding="utf-8")
    subprocess.run([str(tw), "-i", str(css_in), "-o", str(OUT / "assets" / "site.css"), "--minify"], check=True, capture_output=True)
    print(f"built {len(list(OUT.rglob('*.html')))} pages into docs/" + ("" if SITE["launch"] else " (preview: search engines are told not to list it)"))


if __name__ == "__main__":
    main()
