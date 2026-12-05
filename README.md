# Studio website

A fast website for a studio that builds shops and websites and does the work around them:
marketing, automation, programming, care and custom software. English and German. It is plain
HTML, CSS and one script, built by one Python file, and served by GitHub Pages from the `docs/`
folder.

## What is on it

- **Home page.** A live sketch: a visitor types a brand name, picks what they sell and a look, and
  a small shop draws itself. Five tabs show the same brand as a shop, in the search results and the
  inbox, as an order doing its own paperwork, as a made-to-measure product page, and as the monthly
  report. Below it, the six parts of the offer with their most important prices.
- **Six part pages.** Shops and websites, Marketing, Automation, Programming, Care, The workshop.
  Each opens with its own small demo (the marketing page has a budget slider, the workshop page
  draws a routine), then the full price list of the part, how the work is done, and questions.
- **The brief.** Every price line can be ticked. The ticks collect in a receipt at the foot of
  every page, which adds up the list prices and becomes part of the brief the visitor sends.
- **Imprint and privacy.**

Nothing a visitor types or ticks is sent anywhere. It is kept in the browser's own storage so
that it follows them from page to page.

## Change something

| To change | Edit |
|---|---|
| Name, prices, contact address, company details, launch switch | `site.json` |
| English texts | `content/en.json` |
| German texts | `content/de.json` |
| Layout and colours | `src/site.css` |
| The sketches, the ticks and the brief form | `src/site.js` |
| The pictures in the work section | `src/work/` |

Then build:

```
python3 build.py
```

`build.py` needs only Python 3. It writes the whole site into `docs/`. Commit `docs/` with your
change; GitHub Pages serves what is on the `main` branch.

### Service lines and prices

A service line is written once and can be shown on several pages:

- its name and description: `"rows"` in `content/en.json` and `content/de.json`, under one id;
- its price: `"prices"` in `site.json`, under the same id, as `[amount, kind]`. The kinds are
  `free`, `from`, `fix` (one exact price), `month`, `hour`, `each` and `quote` (no amount);
- where it appears: the `"groups"` of a part (its own page) and the part's `"home"` list (the four
  lines shown on the home page). The first line of `"home"` is the part's free first piece.

In a text, `{chf:id}` becomes the price of that line ("CHF 2,900" in English, "CHF 2’900" in
German) and `{n:key}` a plain number from `"numbers"` in `site.json`.

The build stops with a message when a line has no price, a price has no line, or the two
languages list different lines.

### The budget slider

The rule that splits a monthly sum into fee and ad money lives twice: `budget_plan()` in
`build.py` (for the page as it is delivered) and `plan()` in `src/site.js` (when the slider
moves). The numbers both use come from `site.json`. `npm test` compares the two.

### Headlines

Every page opens with two lines set to exactly the same width. After changing a headline, run
`node tools/check.mjs fit` with the local server running, then build again.

## Preview and launch

While `"launch"` is `false` in `site.json`, every page asks search engines not to list it.

Before setting it to `true`:

1. `contact_email`: the address the brief form writes to. Until it is set, the form only copies the brief.
2. `legal`: the name and address shown in the imprint and on the privacy page.
3. `base_url`: the final address of the site, if it moves to a domain of its own.
4. Read the pages once more as a customer would: every promise on them (the free first pieces,
   the hourly watch, the answer times) has to be one the studio can keep from the first day.

The build refuses to launch while the first two are empty. The imprint and privacy texts are a
careful draft, not legal advice; have them checked for your case.

## Check it in a browser

```
npm install                 # once: Playwright
npm run serve &             # the built site on http://127.0.0.1:4321/
npm test                    # every page on six screen widths, the sketches, the ticks, the brief, links
node tools/check.mjs shots  # full-page pictures of the two home pages into shots/
node tools/check.mjs fit    # after changing a headline: makes both lines end at the same width
node tools/check.mjs og     # after changing the home headline: the picture shown when the address is shared
```

`SITE_URL=https://… npm test` runs the same checks against the published site.

## Typeface

Instrument Serif (display lines) and Geist (everything else), both under the SIL Open Font
License (`src/fonts/OFL-*.txt`). The font files are served from this site; nothing is loaded from
other servers. The look (warm paper, ink, one vermilion accent, pill buttons, cards) follows the
Lovable design review of 2026-12-05.
