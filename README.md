# Shopify studio website

A small, fast website for a Shopify studio, in English and German. It is plain HTML, CSS and one
script, built by one Python file, and served by GitHub Pages from the `docs/` folder.

The page opens with a live sketch: a visitor types a brand name, picks what they sell and a look,
and a small shop draws itself in the browser. Nothing they type is sent anywhere.

## Change something

| To change | Edit |
|---|---|
| Name, prices, contact address, company details, launch switch | `site.json` |
| English texts | `content/en.json` |
| German texts | `content/de.json` |
| Layout and colours | `src/site.css` |
| The sketch and the brief form | `src/site.js` |
| The pictures in the work section | `src/work/` |

Then build:

```
python3 build.py
```

`build.py` needs only Python 3. It writes the whole site into `docs/`. Commit `docs/` with your
change; GitHub Pages serves what is on the `main` branch.

Prices are written once, in `site.json`, and placed into both languages by the build
(`{chf:new_shop}` in a text becomes "CHF 2,900" in English and "CHF 2’900" in German).

## Preview and launch

While `"launch"` is `false` in `site.json`, every page asks search engines not to list it.

Before setting it to `true`, fill in:

1. `contact_email`: the address the brief form writes to. Until it is set, the form only copies the brief.
2. `legal`: the name and address shown in the imprint and on the privacy page.
3. `base_url`: the final address of the site, if it moves to a domain of its own.

The build refuses to launch while the first two are empty. The imprint and privacy texts are a
careful draft, not legal advice; have them checked for your case.

## Check it in a browser

```
npm install                 # once: Playwright
npm run serve &             # the built site on http://127.0.0.1:4321/
npm test                    # layout on six screen widths, the sketch, the brief, links, pictures
node tools/check.mjs shots  # full-page pictures into shots/
node tools/check.mjs fit    # after changing the headline: makes both lines end at the same width
node tools/check.mjs og     # after changing the headline: the picture shown when the address is shared
```

## Typeface

Archivo, by Omnibus-Type, under the SIL Open Font License (`src/fonts/OFL.txt`). The font file is
served from this site; nothing is loaded from other servers.
