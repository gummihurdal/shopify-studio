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
B = urlparse(BASE).path  # "/shopify-studio/"


def e(s: str) -> str:
    return html.escape(s, quote=True)


def u(path: str = "") -> str:
    return B + path


# ---- the frame of every page

def head(title: str, desc: str, path: str) -> str:
    robots = "" if SITE["launch"] else '<meta name="robots" content="noindex, nofollow">\n'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}<link rel="canonical" href="{BASE}{path}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{BASE}{path}">
<meta property="og:image" content="{BASE}assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#fbf9f5">
<link rel="icon" href="{u('assets/favicon.svg')}" type="image/svg+xml">
<link rel="preload" href="{u('assets/fonts/geist-latin-wght-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{u('assets/fonts/instrument-serif-latin-400-normal.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{u('assets/site.css')}?v={SITE['updated']}">
<script src="{u('assets/site.js')}?v={SITE['updated']}" defer></script>
</head>
<body>
"""


def logo() -> str:
    return (f'<a href="{u()}" class="flex items-center gap-2 font-display text-2xl tracking-tight">'
            f'<span class="grid h-7 w-7 place-items-center rounded-full bg-accent-brand text-sm font-sans font-semibold text-primary-foreground">{e(BRAND[0])}</span>{e(BRAND)}</a>')


def header(active: str) -> str:
    def nav(href: str, label: str, key: str) -> str:
        on = " text-foreground" if active == key else ""
        cur = ' aria-current="page"' if active == key else ""
        return f'<a href="{u(href)}" class="hover:text-foreground{on}"{cur}>{label}</a>'
    return f"""<header class="sticky top-0 z-40 border-b border-border/60 bg-background/80 backdrop-blur-md">
<div class="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
{logo()}
<nav class="hidden items-center gap-8 text-sm text-muted-foreground md:flex">
{nav('services/', 'Services', 'services')}
{nav('how-it-works/', 'How it works', 'how')}
<a href="{u('start/')}" class="rounded-full bg-primary px-4 py-2 text-primary-foreground hover:opacity-90">Start a project</a>
</nav>
<button class="md:hidden -mr-3 px-3 py-3 text-sm font-medium" id="menu-btn" aria-expanded="false" aria-controls="menu">Menu</button>
</div>
<nav id="menu" class="border-t border-border px-6 py-4 md:hidden" hidden>
<div class="flex flex-col text-lg [&>a]:py-3 [&>a]:border-b [&>a]:border-border/60 [&>a:last-child]:border-0">
<a href="{u('services/')}">Services</a>
<a href="{u('how-it-works/')}">How it works</a>
<a href="{u('start/')}" class="text-accent-brand">Start a project →</a>
</div>
</nav>
</header>
<main id="main">
"""


def footer() -> str:
    items = "".join(f'<li><a href="{u("services/" + s["slug"] + "/")}" class="text-muted-foreground hover:text-foreground">{e(s["name"])}</a></li>' for s in SERVICES)
    return f"""</main>
<footer class="mt-20 md:mt-32 border-t border-border">
<div class="mx-auto grid max-w-6xl gap-10 px-6 py-14 md:grid-cols-4">
<div class="md:col-span-2">
{logo()}
<p class="mt-4 max-w-sm text-sm text-muted-foreground">A studio in {e(CITY)} for online shops and everything around them. Fixed prices, agreed before we start.</p>
</div>
<div>
<p class="eyebrow">Services</p>
<ul class="mt-4 space-y-2 text-sm">{items}</ul>
</div>
<div>
<p class="eyebrow">Studio</p>
<ul class="mt-4 space-y-2 text-sm text-muted-foreground">
<li>{e(CITY)}, working across Europe</li>
<li>Prices in euros</li>
{legal_links()}
<li><a href="{u('start/')}" class="hover:text-foreground">Send a brief</a></li>
</ul>
</div>
</div>
<div class="mx-auto max-w-6xl px-6 pb-10 text-xs text-muted-foreground">© 2026 {e(BRAND)}</div>
</footer>
</body>
</html>
"""


def page(path: str, title: str, desc: str, active: str, body: str) -> None:
    target = OUT / path / "index.html" if path else OUT / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(head(title, desc, path) + header(active) + body + footer(), encoding="utf-8")


# ---- the pages

WORK = SITE["work"]


def work_card(w: dict) -> str:
    return (f'<article class="flex flex-col">'
            f'<a href="{e(w["url"])}" rel="noopener" class="group relative block pr-[14%] pb-[8%]">'
            f'<div class="overflow-hidden rounded-2xl border border-border bg-card shadow-[0_30px_60px_-30px_oklch(0.18_0.01_60/0.25)]">'
            f'<div class="flex items-center gap-2 border-b border-border bg-paper px-4 py-2.5"><span class="h-2 w-2 rounded-full bg-border"></span><span class="h-2 w-2 rounded-full bg-border"></span><span class="h-2 w-2 rounded-full bg-border"></span>'
            f'<span class="ml-auto rounded-full bg-card px-3 py-0.5 text-xs text-muted-foreground">{e(w["host"])}</span></div>'
            f'<img src="{u("assets/work/" + w["slug"] + "-desktop.webp")}" width="1600" height="1067" alt="{e(w["name"])} on a computer screen" loading="lazy" decoding="async" class="block h-auto w-full transition duration-500 group-hover:scale-[1.02]"></div>'
            f'<div class="absolute right-0 bottom-0 w-[22%] overflow-hidden rounded-[1.1rem] border-[5px] border-foreground bg-foreground shadow-xl">'
            f'<img src="{u("assets/work/" + w["slug"] + "-phone.webp")}" width="560" height="1212" alt="{e(w["name"])} on a phone" loading="lazy" decoding="async" class="block h-auto w-full"></div></a>'
            f'<p class="eyebrow mt-8">{e(w["kind"])}</p>'
            f'<h3 class="mt-3 font-display text-4xl">{e(w["name"])}</h3>'
            f'<p class="mt-3 max-w-lg text-muted-foreground">{e(w["text"])}</p>'
            f'<a href="{e(w["url"])}" rel="noopener" class="mt-5 inline-block text-sm font-medium text-accent-brand hover:underline">Visit {e(w["host"])} →</a></article>')


def work_section() -> str:
    return f"""<section class="mx-auto max-w-6xl px-6 pt-24">
<div class="flex flex-wrap items-end justify-between gap-6">
<div><p class="eyebrow">Our work</p><h2 class="mt-4 font-display text-5xl md:text-6xl">Built and running.</h2></div>
<p class="max-w-sm text-muted-foreground">A Shopify shop and an app, both designed and built by us. Open them and try them.</p>
</div>
<div class="mt-14 grid gap-16 md:grid-cols-2 md:gap-10">{"".join(work_card(w) for w in WORK)}</div>
</section>
"""

STEPS = [("Payment received", "09:41:07"), ("Invoice sent to customer", "09:41:08"), ("Shipping label printed", "09:41:08"),
         ("Stock corrected: 12 → 11", "09:41:09"), ("Booked in the accounts", "09:41:09"), ("Thank-you mail scheduled", "09:41:10")]


def home() -> str:
    steps = "".join(
        f'<li class="flex items-center gap-3 text-sm animate-in fade-in slide-in-from-left-2 fill-mode-both" style="animation-delay:{i * 180}ms;animation-duration:500ms">'
        f'<span class="grid h-5 w-5 shrink-0 place-items-center rounded-full bg-accent-brand text-[10px] text-primary-foreground">✓</span>'
        f'<span class="min-w-0 flex-1">{e(t)}</span><span class="font-mono text-xs text-muted-foreground">{t2}</span></li>'
        for i, (t, t2) in enumerate(STEPS))
    stats = "".join(f'<div><dt class="font-display text-3xl">{a}</dt><dd class="mt-1 text-xs text-muted-foreground">{b}</dd></div>'
                    for a, b in [("1–2 weeks", "for a landing page"), ("Fixed", "price before we start"), ("6", "disciplines")])
    cards = "".join(
        f'<a href="{u("services/" + s["slug"] + "/")}" class="group flex flex-col bg-card p-8 transition hover:bg-background">'
        f'<span class="font-mono text-xs text-muted-foreground">{s["no"]}</span>'
        f'<h3 class="mt-8 font-display text-3xl">{e(s["name"])}</h3>'
        f'<p class="mt-3 flex-1 text-sm text-muted-foreground">{e(s["tagline"])}</p>'
        f'<span class="mt-8 text-sm">From <strong class="font-medium">{e(s["from"])}</strong> <span class="ml-1 inline-block transition group-hover:translate-x-1 text-accent-brand">→</span></span></a>'
        for s in SERVICES)
    how = "".join(
        f'<div class="border-t border-foreground pt-6"><span class="font-display text-5xl text-accent-brand">{i}</span>'
        f'<h3 class="mt-4 text-lg font-medium">{t}</h3><p class="mt-2 text-muted-foreground">{d}</p></div>'
        for i, (t, d) in enumerate([
            ("Send a brief", "Your name, what you sell, how it should feel. Five minutes."),
            ("Get a fixed price", "Within one working day: what we build, by when, and one price for all of it."),
            ("We build, you launch", "A landing page in one to two weeks, a complete shop in a few. Handed over so you can run it."),
        ], 1))
    return f"""<section class="mx-auto grid max-w-6xl gap-16 px-6 pt-20 pb-24 md:grid-cols-[1.15fr_1fr] md:pt-28">
<div>
<p class="eyebrow">Shopify studio · {e(CITY)}</p>
<h1 class="mt-6 font-display text-6xl leading-[0.95] md:text-8xl">Shopify shops.<br><em class="text-accent-brand">Built to sell.</em></h1>
<p class="mt-8 max-w-lg text-lg text-muted-foreground">From a landing page to a complete store: designed, built and handed over so you can run it yourself. You get a fixed price before any work begins.</p>
<div class="mt-10 flex flex-wrap items-center gap-4">
<a href="{u('start/')}" class="rounded-full bg-primary px-6 py-3.5 text-sm font-medium text-primary-foreground transition hover:opacity-90">Start a project →</a>
<a href="{u('services/')}" class="px-2 py-3.5 text-sm font-medium underline-offset-4 hover:underline">See services &amp; prices</a>
</div>
<dl class="mt-16 grid max-w-md grid-cols-3 gap-6 border-t border-border pt-6">{stats}</dl>
</div>
<div class="relative self-start">
<div class="rounded-2xl border border-border bg-card p-6 shadow-[0_30px_60px_-30px_oklch(0.18_0.01_60/0.25)]">
<div class="flex items-center justify-between"><p class="eyebrow">Order 1042</p><span class="rounded-full bg-paper px-3 py-1 text-xs">Paid by card</span></div>
<p class="mt-4 font-display text-3xl">1 × House espresso</p>
<p class="text-sm text-muted-foreground">€16.00</p>
<ol class="mt-6 space-y-3">{steps}</ol>
<p class="mt-6 border-t border-border pt-4 text-sm text-muted-foreground">Six jobs in three seconds. Nobody typed anything.</p>
</div>
<div class="absolute -bottom-12 -left-6 hidden rounded-xl border border-border bg-card px-4 py-3 text-sm shadow-lg md:block">
<p class="eyebrow">The watch · example</p>
<p class="mt-1">720 checks a month. <span class="text-accent-brand">Alarm on the first fault.</span></p>
</div>
</div>
</section>

<section class="border-y border-border bg-paper">
<div class="mx-auto max-w-6xl px-6 py-24">
<div class="flex flex-wrap items-end justify-between gap-6">
<div><p class="eyebrow">What we do</p><h2 class="mt-4 font-display text-5xl md:text-6xl">Six parts. One studio.</h2></div>
<p class="max-w-sm text-muted-foreground">Every job starts with a fixed price, agreed before any work begins.</p>
</div>
<div class="mt-14 grid gap-px overflow-hidden rounded-2xl border border-border bg-border md:grid-cols-3">{cards}</div>
</div>
</section>

{work_section()}
<section class="mx-auto max-w-6xl px-6 py-24">
<p class="eyebrow">How it works</p>
<h2 class="mt-4 max-w-2xl font-display text-5xl md:text-6xl">One price, agreed before we start.</h2>
<div class="mt-14 grid gap-10 md:grid-cols-3">{how}</div>
</section>

<section class="mx-auto max-w-6xl px-6">
<div class="rounded-3xl bg-primary px-8 py-16 text-primary-foreground md:px-16 md:py-20">
<h2 class="max-w-3xl font-display text-5xl leading-tight md:text-7xl">Tell us what you sell. <em class="text-accent-brand">We'll build the shop.</em></h2>
<a href="{u('start/')}" class="mt-10 inline-block rounded-full bg-primary-foreground px-6 py-3.5 text-sm font-medium text-primary transition hover:opacity-90">Start my brief →</a>
</div>
</section>
"""


def services_index() -> str:
    blocks = ""
    for s in SERVICES:
        n = len(s["offers"])
        lis = "".join(
            f'<li class="bg-card p-5{" sm:col-span-2" if n % 2 and i == n - 1 else ""}"><div class="flex items-baseline justify-between gap-3">'
            f'<h3 class="min-w-0 font-medium">{e(o["title"])}</h3><span class="shrink-0 text-sm">{e(o["price"])}</span></div></li>'
            for i, o in enumerate(s["offers"]))
        blocks += (f'<section class="grid gap-8 py-12 md:grid-cols-[1fr_2fr]"><div>'
                   f'<span class="font-mono text-xs text-muted-foreground">{s["no"]}</span>'
                   f'<h2 class="mt-2 font-display text-4xl">{e(s["name"])}</h2>'
                   f'<p class="mt-3 text-sm text-muted-foreground">{e(s["tagline"])}</p>'
                   f'<a href="{u("services/" + s["slug"] + "/")}" class="mt-5 inline-block text-sm text-accent-brand hover:underline">Details →</a></div>'
                   f'<ul class="grid gap-px overflow-hidden rounded-xl border border-border bg-border sm:grid-cols-2">{lis}</ul></section>')
    return f"""<div class="mx-auto max-w-6xl px-6 pt-20">
<p class="eyebrow">Services &amp; prices</p>
<h1 class="mt-4 font-display text-6xl md:text-7xl">Clear work. Clear prices.</h1>
<p class="mt-6 max-w-xl text-lg text-muted-foreground">Prices in euros. Every job starts with a fixed quote, so the invoice never surprises you.</p>
<div class="mt-16 divide-y divide-border border-y border-border">{blocks}</div>
</div>
"""


def service(s: dict) -> str:
    offers = "".join(
        f'<article class="flex flex-col rounded-2xl border border-border bg-card p-8">'
        f'<div class="flex items-center justify-between"><span class="font-mono text-xs text-muted-foreground">0{i}</span></div>'
        f'<h2 class="mt-6 font-display text-3xl">{e(o["title"])}</h2>'
        f'<p class="mt-3 flex-1 text-muted-foreground">{e(o["text"])}</p>'
        f'<p class="mt-8 border-t border-border pt-4 text-lg font-medium">{e(o["price"])}</p></article>'
        for i, o in enumerate(s["offers"], 1))
    others = "".join(f'<a href="{u("services/" + o["slug"] + "/")}" class="rounded-full border border-border px-4 py-2 text-sm hover:border-foreground">{e(o["name"])}</a>'
                     for o in SERVICES if o["slug"] != s["slug"])
    return f"""<div class="mx-auto max-w-6xl px-6 pt-16">
<a href="{u('services/')}" class="text-sm text-muted-foreground hover:text-foreground">← All services</a>
<div class="mt-10 grid gap-10 md:grid-cols-[1fr_1fr]">
<div><span class="font-mono text-xs text-muted-foreground">{s['no']} / 06</span><h1 class="mt-3 font-display text-6xl md:text-7xl">{e(s['name'])}</h1></div>
<div class="md:pt-8"><p class="text-2xl leading-snug">{e(s['tagline'])}</p><p class="mt-4 text-muted-foreground">{e(s['intro'])}</p></div>
</div>
<div class="mt-16 grid gap-5 md:grid-cols-2">{offers}</div>
<div class="mt-12 flex flex-wrap items-center gap-4">
<a href="{u('start/')}" class="rounded-full bg-primary px-6 py-3.5 text-sm font-medium text-primary-foreground hover:opacity-90">Ask for a fixed quote →</a>
</div>
{"".join('<div class="mt-24 max-w-3xl"><p class="eyebrow mb-8">Our work in this part</p>' + work_card(w) + '</div>' for w in WORK if w["service"] == s["slug"])}
<div class="mt-24"><p class="eyebrow">Other parts of the studio</p><div class="mt-6 flex flex-wrap gap-3">{others}</div></div>
</div>
"""


def how_page() -> str:
    steps = [("Your brief", "Five minutes", "Your brand name, what you sell and the look you want. Tick the services that interest you."),
             ("A fixed price", "Within one working day", "What we build, by when, and one price for all of it. No surprises, no hourly creep."),
             ("The build", "One to two weeks for a landing page", "Built in Shopify with your products and words, on a private link until you say go. A complete shop takes a few weeks."),
             ("Launch & care", "Ongoing", "We hand over a shop you can run yourself — and watch it every hour if you'd like.")]
    lis = "".join(f'<li class="grid gap-4 py-10 md:grid-cols-[80px_1fr_2fr]"><span class="font-display text-5xl text-accent-brand">{i}</span>'
                  f'<div><h2 class="text-xl font-medium">{e(t)}</h2><p class="mt-1 text-sm text-muted-foreground">{e(w)}</p></div>'
                  f'<p class="text-lg text-muted-foreground">{e(d)}</p></li>' for i, (t, w, d) in enumerate(steps, 1))
    return f"""<div class="mx-auto max-w-6xl px-6 pt-20">
<p class="eyebrow">How it works</p>
<h1 class="mt-4 max-w-3xl font-display text-6xl md:text-7xl">Four steps. One fixed price.</h1>
<ol class="mt-16 divide-y divide-border border-y border-border">{lis}</ol>
<a href="{u('start/')}" class="mt-12 inline-block rounded-full bg-primary px-6 py-3.5 text-sm font-medium text-primary-foreground hover:opacity-90">Write my brief →</a>
</div>
"""


def start_page() -> str:
    field = "mt-2 w-full rounded-xl border border-input bg-card px-4 py-3 outline-hidden focus:border-ring"
    chip = "rounded-full border px-4 py-2 text-sm transition border-border hover:border-foreground"
    on_look = " aria-pressed:border-foreground aria-pressed:bg-primary aria-pressed:text-primary-foreground"
    on_pick = " aria-pressed:border-accent-brand aria-pressed:bg-accent-brand aria-pressed:text-primary-foreground"
    looks = "".join(f'<button type="button" data-look="{l}" aria-pressed="{"true" if l == "Natural" else "false"}" class="{chip}{on_look}">{l}</button>' for l in ["Natural", "Bold", "Night"])
    picks = "".join(f'<button type="button" data-pick="{e(s["name"])}" aria-pressed="{"true" if i == 0 else "false"}" class="{chip}{on_pick}">{e(s["name"])}</button>' for i, s in enumerate(SERVICES))
    return f"""<div class="mx-auto grid max-w-6xl gap-16 px-6 pt-20 md:grid-cols-[1fr_1.3fr]">
<div>
<p class="eyebrow">Your brief</p>
<h1 class="mt-4 font-display text-6xl">Five minutes now. A fixed price tomorrow.</h1>
<p class="mt-6 text-muted-foreground">No payment details, no obligation. Within one working day you get what we would build, by when, and one price for all of it.</p>
</div>
<form id="brief" data-email="{e(SITE['contact_email'])}" class="space-y-8 rounded-2xl border border-border bg-card p-8">
<div class="grid gap-6 sm:grid-cols-2">
<label class="text-sm font-medium">Brand name<input name="brand" required class="{field}" placeholder="Alpenröst"></label>
<label class="text-sm font-medium">What you sell<input name="sells" required class="{field}" placeholder="Coffee"></label>
</div>
<fieldset><legend class="text-sm font-medium">Look</legend><div class="mt-3 flex gap-2" id="looks">{looks}</div></fieldset>
<fieldset><legend class="text-sm font-medium">Interested in</legend><div class="mt-3 flex flex-wrap gap-2" id="picks">{picks}</div></fieldset>
<label class="block text-sm font-medium">Anything else<textarea name="notes" rows="4" class="{field}" placeholder="Shop address, deadlines, ideas…"></textarea></label>
<button class="w-full rounded-full bg-primary px-6 py-4 text-sm font-medium text-primary-foreground hover:opacity-90">Send my brief →</button>
<p id="brief-note" class="text-sm text-muted-foreground" hidden></p>
</form>
</div>
"""


def not_found() -> str:
    return f"""<div class="mx-auto max-w-6xl px-6 py-32">
<h1 class="font-display text-5xl">Page not found</h1>
<a href="{u()}" class="mt-6 inline-block text-accent-brand">Back to the start →</a>
</div>
"""


# ---- imprint and privacy (Austria: ECG §5, MedienG §25, GDPR art. 13)

LEGAL = SITE.get("legal", {})


def imprint_ready() -> bool:
    return all(LEGAL.get(k) for k in ("name", "address", "email"))


def legal_links() -> str:
    imp = f'<li><a href="{u("imprint/")}" class="hover:text-foreground">Imprint</a></li>' if imprint_ready() else ""
    return imp + f'<li><a href="{u("privacy/")}" class="hover:text-foreground">Privacy</a></li>'


def prose(eyebrow: str, title: str, body: str) -> str:
    return f"""<div class="mx-auto max-w-3xl px-6 pt-20">
<p class="eyebrow">{e(eyebrow)}</p>
<h1 class="mt-4 font-display text-6xl">{e(title)}</h1>
<div class="mt-10 space-y-6 text-muted-foreground [&_h2]:mt-10 [&_h2]:text-xl [&_h2]:font-medium [&_h2]:text-foreground [&_a]:underline">{body}</div>
</div>
"""


def imprint_page() -> str:
    L = LEGAL
    rows = [("Owner", L["name"] + (f" ({L['business_name']})" if L.get("business_name") else "")),
            ("Address", L["address"]), ("Email", L["email"]), ("Phone", L.get("phone", "")),
            ("VAT ID", L.get("vat_id", "")), ("Business", L.get("trade", "")),
            ("Supervisory authority", L.get("authority", "")), ("Member of", L.get("chamber", "") if L.get("trade") else "")]
    dl = "".join(f'<p><span class="text-foreground">{e(k)}:</span> {e(v)}</p>' for k, v in rows if v)
    return prose("Imprint", "Imprint", f"""<p>Information under § 5 E-Commerce-Gesetz and § 25 Mediengesetz (Austria).</p>
{dl}
<p><span class="text-foreground">Purpose of this site:</span> information about the services of {e(BRAND)}.</p>
<p>The EU platform for online dispute resolution: <a href="https://ec.europa.eu/consumers/odr">ec.europa.eu/consumers/odr</a>.</p>""")


def privacy_page() -> str:
    who = (f"{e(LEGAL['name'])}, {e(LEGAL['address'])}, {e(LEGAL['email'])}" if imprint_ready()
           else f"{e(BRAND)}, the studio named in the imprint")
    return prose("Privacy", "Privacy", f"""<p>This site is small on purpose: no cookies, no analytics, no tracking, no advertising, no outside fonts or scripts.</p>
<h2>Who is responsible</h2><p>{who}.</p>
<h2>Hosting</h2><p>The pages are served by GitHub Pages (GitHub, Inc., USA). When you open a page, GitHub processes your IP address and the usual technical details of the request to deliver it and to protect its service. GitHub takes part in the EU-US Data Privacy Framework. The domain's name service is run by Cloudflare, Inc.; it only answers where the site is, it does not see the pages you visit. Legal basis: our legitimate interest in running a safe website (Art. 6(1)(f) GDPR).</p>
<h2>Your brief</h2><p>The brief form sends nothing by itself. It opens your own email program with the brief filled in, or copies it for you. We only receive it if you send it. We use it to answer you and to make a quote (Art. 6(1)(b) GDPR) and keep it as long as needed for that and for the periods the law requires.</p>
<h2>Your rights</h2><p>You can ask what we hold about you and have it corrected, deleted, restricted or handed over, and you can object to its use. Write to the address above. You may also complain to the Austrian data protection authority (Datenschutzbehörde, dsb.gv.at).</p>""")


# ---- writing it all out

def main() -> None:
    if SITE["launch"] and not SITE["contact_email"]:
        sys.exit("launch needs contact_email in site.json")
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    page("", f"{BRAND} — Shopify shops, built to sell", "A studio in Austria for Shopify shops, landing pages, marketing, automation and custom software. Fixed prices, agreed before we start.", "home", home())
    page("services/", f"Services & prices — {BRAND}", "Shops, marketing, automation, programming, care and custom software. Clear prices in euros.", "services", services_index())
    for s in SERVICES:
        page(f"services/{s['slug']}/", f"{s['name']} — {BRAND}", f"{s['tagline']} {s['intro']}", "services", service(s))
    page("how-it-works/", f"How it works — {BRAND}", "Brief, fixed price, build, launch. One price, agreed before we start.", "how", how_page())
    page("start/", f"Start your brief — {BRAND}", "Tell us what you sell. A fixed price within one working day.", "start", start_page())
    page("privacy/", f"Privacy — {BRAND}", "How this site handles your data: no cookies, no tracking.", "privacy", privacy_page())
    if imprint_ready():
        page("imprint/", f"Imprint — {BRAND}", f"Imprint of {BRAND}.", "imprint", imprint_page())
    else:
        print("note: imprint not built: fill legal.name, legal.address and legal.email in site.json")
    (OUT / "404.html").write_text(head(f"Page not found — {BRAND}", "This page does not exist.", "404.html") + header("") + not_found() + footer(), encoding="utf-8")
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
