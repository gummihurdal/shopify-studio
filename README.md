# Kontor Studio studio website

Plain static pages in German (default, at the root) and English (under /en/), built by `build.py` into `docs/` and served by GitHub Pages
(https://kontorstudio.eu/, DNS at Cloudflare, domain at INWX).

**Design (redo 2026-12-17):** "the merchant's office": Kontor green (`#0f3d34`) and brass (`#d6b35f`) on a cool paper
ground; Instrument Serif for display, Geist for text and figures (both self-hosted, subset, OFL, `src/fonts`). Nine
services of equal weight, each with its own page; the white-label app (Alongo) and security & backups have the richest
pages. Real screens only, in browser and phone frames drawn in CSS. No outside requests of any kind.

Pages: home, Leistungen (+ nine service pages), Arbeiten, Prozess, Kontakt, Impressum, Datenschutz, 404; English under
/en/. Old service addresses (`shops-und-websites`, `werkstatt` and their English twins) are small redirect pages to
the Shopify and app development pages (`redirects` in `site.json`).

**Prices:** the owner's figures in `site.json` (EUR). New offers carry no figure: "Nach Umfang" / "Angebot nach einem
ersten Gespräch". Nothing is free (the test checks the wording).

| To change | Edit |
|---|---|
| Services, offers, prices, work, redirects | `site.json` |
| Page layouts and other texts | `build.py` |
| Colours, type, layout | `src/styles.css` |
| Phone menu, reveal, inquiry form | `src/site.js` |
| Pictures | `src/work/*.webp` (Alongo screens copied from the app's `public/site/`) |

Build and check:

```
python3 build.py
python3 -m http.server 4321 --bind 127.0.0.1 --directory docs &
(cd tools/axe && npm i)           # once: axe-core for the accessibility run (installed in tools/axe only)
node tools/check.mjs test         # also: shots [dir], og, size
```

The site is a preview (`"launch": false`: search engines are asked not to list it).

**Languages:** German is the default (`/`), English sits under `/en/`. In `site.json` every text has its German twin
in `<key>_de`; in `build.py` texts are written `T("English", "Deutsch")`.
**Legal:** the imprint and privacy texts are built from `legal` in `site.json`.
