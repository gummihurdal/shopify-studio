# Kontor Studio studio website

Plain static pages in German (default, at the root) and English (under /en/), built by `build.py` into `docs/` and served by GitHub Pages
(https://kontorstudio.eu/, DNS at Cloudflare, domain at INWX).

**Design:** an exact copy of the Lovable design (project 3e7808fd-4146-4e2d-98d3-b7b46ad245c0,
2026-12-05): the same pages (home, services, one page per service, how it works, start) with the
same Tailwind v4 classes. Warm paper, ink, one vermilion accent; Instrument Serif and Geist, served
from this site (SIL Open Font License, `src/fonts/OFL-*.txt`).

**Prices:** Shopify work at christa.dev's prices (her figures in EUR, shown here as the same numbers
in CHF): landing page from 1,000, complete Shopify shop from 5,000, own design built in Shopify
8,000–15,000, theme changes and care by task. Nothing is free.

| To change | Edit |
|---|---|
| Services, texts of the offers, prices | `site.json` |
| Page layouts and other texts | `build.py` |
| Colours and type | `src/styles.css` |
| Phone menu and brief form | `src/site.js` |

Build and check:

```
(cd tools/tw && npm i)        # once: Tailwind v4
python3 build.py
python3 -m http.server 4321 --bind 127.0.0.1 --directory docs &
node tools/check.mjs test     # also: shots <dir>, og
```

The site is a preview (`"launch": false`: search engines are asked not to list it). Until
`contact_email` is set in `site.json`, the brief form copies the brief instead of mailing it.

**Languages:** German is the default (`/`), English sits under `/en/`. In `site.json` every text has
its German twin in `<key>_de`; in `build.py` texts are written `T("English", "Deutsch")`.
**Legal:** the privacy page is built always; the imprint (Impressum) is built as soon as
`legal.name`, `legal.address` and `legal.email` are filled in `site.json`.
