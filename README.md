# Kontor Studio studio website

Plain static pages in German (default, at the root) and English (under /en/), built by `build.py` into `docs/` and served by GitHub Pages
(https://kontorstudio.eu/, DNS at Cloudflare, domain at INWX).

**Design (redo 2026-12-17):** "the merchant's office": Kontor green (`#0f3d34`) and brass (`#d6b35f`) on a cool paper
ground; Instrument Serif for display, Geist for text and figures (both self-hosted, subset, OFL, `src/fonts`). Nine
services of equal weight, each with its own page; the white-label app (Alongo) and security & backups have the richest
pages. Real screens only, in browser and phone frames drawn in CSS. No outside requests of any kind.

Pages: home, Leistungen (+ nine service pages), Arbeiten, Prozess, Kontakt, Ratgeber (+ guides), Impressum, Datenschutz, 404;
English under /en/. Old service addresses (`shops-und-websites`, `werkstatt` and their English twins) are small redirect pages to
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
| A guide's text | `src/guides/<slug>.de.md` and `.en.md`: five header lines, `---`, then headings (`## `), paragraphs, lists (`- `), `**bold**`, links `[text](svc:shopify)`, `[text](page:contact)`, `[text](guide:slug)`, `[text](demo:)`, and `{{prices shopify 0 1 3}}` for lines of the price list |
| A new guide | add it to `guides` in `site.json` (both slugs, its service, the date) and write the two text files |
| Page titles and descriptions | `SEO` in `build.py` (`{0}`, `{1}` … are that service's offer prices) |

Build and check:

```
python3 build.py
python3 -m http.server 4321 --bind 127.0.0.1 --directory docs &
(cd tools/axe && npm i)           # once: axe-core for the accessibility run (installed in tools/axe only)
node tools/check.mjs test         # also: shots [dir], og, size
```

The site is launched (`"launch": true` since 2026-12-20). The build also writes `sitemap.xml`, `robots.txt`, `llms.txt`,
`.well-known/security.txt`, the IndexNow key file, and structured data on every service and guide page.

**Protection:** the pages are stored at GitHub Pages and served through Cloudflare, which adds the security headers
(GitHub Pages cannot). The Content-Security-Policy contains the fingerprint of the one inline script in the page head;
the build writes the whole policy to `tools/csp.txt`. After changing that script (or the redirect pages' style): build,
push, then `python3 ~/growth/tools/kontor_shield.py policy`, otherwise browsers refuse the script.
The privacy page says what Cloudflare and GitHub process; keep it true if the hosting changes.

**Languages:** German is the default (`/`), English sits under `/en/`. In `site.json` every text has its German twin
in `<key>_de`; in `build.py` texts are written `T("English", "Deutsch")`.
**Legal:** the imprint and privacy texts are built from `legal` in `site.json`.
