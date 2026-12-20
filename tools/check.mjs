// Checks for the Kontor Studio site.
//   python3 build.py && python3 -m http.server 4321 --bind 127.0.0.1 --directory docs &
//   node tools/check.mjs test          every page: loads, one h1, five widths without sideways scroll, no outside
//                                      request, links and pictures, language pairs, redirects, menu, form, axe
//   node tools/check.mjs shots <dir>   full-page pictures of the main pages (default: shots-redo/)
//   node tools/check.mjs og            the share picture (src/og.png)
//   node tools/check.mjs size          bytes and requests of the home page
//   SITE_URL=https://kontorstudio.eu/ node tools/check.mjs test   the same on the live site
// axe-core comes from tools/axe/node_modules (cd tools/axe && npm i); without it the accessibility run is skipped.
import { chromium } from "playwright";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const SITE = JSON.parse(fs.readFileSync(path.join(ROOT, "site.json"), "utf8"));
const BASE = process.env.SITE_URL || "http://127.0.0.1:4321/";
const HOST = new URL(BASE).host;
const DE = ["", "leistungen/", ...SITE.services.map((s) => `leistungen/${s.slug_de}/`), "arbeiten/", "prozess/", "kontakt/", "ratgeber/", ...(SITE.guides || []).map((g) => `ratgeber/${g.slug_de}/`), "impressum/", "datenschutz/"];
const EN = ["", "services/", ...SITE.services.map((s) => `services/${s.slug}/`), "work/", "process/", "contact/", "guides/", ...(SITE.guides || []).map((g) => `guides/${g.slug}/`), "imprint/", "privacy/"].map((p) => "en/" + p);
const PAGES = [...DE, ...EN];
const REDIRECTS = SITE.redirects.flatMap((r) => {
  const to = SITE.services.find((s) => s.slug === r.to);
  return [[`leistungen/${r.de}/`, `leistungen/${to.slug_de}/`], [`en/services/${r.en}/`, `en/services/${to.slug}/`]];
});
const WIDTHS = [360, 390, 768, 1280, 1920];
const AXE = path.join(ROOT, "tools/axe/node_modules/axe-core/axe.min.js");
const FREE = /CHF 0\b|€ ?0\b|\b0 €|\bfree\b|kostenlos|gratis|umsonst|costs nothing|on us\b/i;

async function open(browser, url, width, height = 900, bypassCSP = false) {
  // bypassCSP only for the accessibility run, which injects its own script; every other check runs under the site's policy
  const ctx = await browser.newContext({ viewport: { width, height }, permissions: ["clipboard-read", "clipboard-write"], bypassCSP });
  const page = await ctx.newPage();
  const errors = [], outside = [], requests = [];
  page.on("pageerror", (err) => errors.push(err.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("response", (r) => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  page.on("request", (r) => {
    requests.push(r);
    const u = new URL(r.url());
    if (!["data:", "blob:"].includes(u.protocol) && u.host !== HOST) outside.push(r.url());
  });
  const res = await page.goto(url, { waitUntil: "networkidle" });
  return { ctx, page, errors, outside, requests, status: res ? res.status() : 0 };
}

async function scrollThrough(page) {
  await page.evaluate(async () => {
    for (let y = 0; y < document.body.scrollHeight; y += 400) { window.scrollTo(0, y); await new Promise((r) => setTimeout(r, 40)); }
    window.scrollTo(0, 0);
  });
  await page.waitForTimeout(900);
}

async function test(browser) {
  const fails = [];
  const counts = { pages: 0, views: 0, internalLinks: 0, externalLinks: 0, images: 0, langPairs: 0, redirects: 0, axeRuns: 0, axeViolations: 0 };
  const ok = (c, what) => { if (!c) fails.push(what); };
  const links = new Map(), imgs = new Set(), external = new Set(), anchors = [];
  const pairOf = new Map();

  for (const p of PAGES) {
    counts.pages++;
    for (const width of WIDTHS) {
      const { ctx, page, errors, outside, status } = await open(browser, BASE + p, width);
      counts.views++;
      ok(status === 200, `/${p}: status ${status}`);
      await scrollThrough(page);
      const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      ok(over <= 0, `/${p} ${width}: ${over}px wider than the screen`);
      ok(errors.length === 0, `/${p} ${width}: ${errors.join(" | ")}`);
      ok(outside.length === 0, `/${p} ${width}: outside request ${outside.join(", ")}`);
      const broken = await page.$$eval("img", (is) => is.filter((i) => i.offsetParent !== null && i.complete && i.naturalWidth === 0).map((i) => i.src));
      ok(broken.length === 0, `/${p} ${width}: picture not shown ${broken.join(", ")}`);
      if (width === 1280) {
        ok((await page.locator("h1").count()) === 1, `/${p}: needs exactly one h1`);
        ok(!FREE.test(await page.textContent("body")), `/${p}: mentions something free`);
        const noAlt = await page.$$eval("img", (is) => is.filter((i) => !i.getAttribute("alt") || !i.getAttribute("width") || !i.getAttribute("height")).length);
        ok(noAlt === 0, `/${p}: ${noAlt} pictures without alt, width or height`);
        for (const a of await page.$$eval("a[href]", (as) => as.map((a) => a.href))) {
          const u = new URL(a);
          if (u.protocol === "mailto:") continue;
          if (u.host === HOST) {
            if (u.hash && u.pathname === new URL(BASE + p).pathname) anchors.push([p, u.hash]);
            u.hash = ""; links.set(u.toString(), p);
          } else external.add(a);
        }
        for (const s of await page.$$eval("img", (is) => is.flatMap((i) => [i.src, ...(i.getAttribute("srcset") || "").split(",").map((x) => x.trim().split(" ")[0]).filter(Boolean).map((x) => new URL(x, location.href).href)]))) imgs.add(s);
        const sw = await page.$$eval("header .lang a[hreflang]", (as) => as.map((a) => a.href));
        ok(sw.length === 1, `/${p}: needs one language link in the header`);
        if (sw.length) pairOf.set(p, new URL(sw[0]).pathname.slice(1));
        const alt = await page.$$eval('link[rel="alternate"][hreflang]', (ls) => ls.map((l) => l.hreflang));
        ok(alt.includes("de") && alt.includes("en"), `/${p}: hreflang alternates missing`);
        for (const [pp, hash] of anchors.filter(([x]) => x === p)) ok(await page.locator(hash).count() === 1, `/${p}: anchor ${hash} missing`);
      }
      await ctx.close();
    }
  }
  // links and pictures
  const ctx = await browser.newContext();
  const rq = ctx.request;
  for (const [href, on] of links) { counts.internalLinks++; const r = await rq.get(href); ok(r.ok(), `broken link ${href} on /${on}`); }
  for (const src of imgs) { counts.images++; const r = await rq.get(src); ok(r.ok() && (r.headers()["content-type"] || "").startsWith("image/"), `broken picture ${src}`); }
  counts.externalLinks = external.size;
  // language pairs: every page's switch leads to a page whose switch leads back
  for (const [p, q] of pairOf) {
    counts.langPairs++;
    ok(PAGES.includes(q), `/${p}: language link to /${q}, which is not a page`);
    ok(pairOf.get(q) === p, `/${p} -> /${q} -> /${pairOf.get(q)}: language pair does not return`);
  }
  // redirects from old addresses
  for (const [from, to] of REDIRECTS) {
    counts.redirects++;
    const { ctx: c, page } = await open(browser, BASE + from, 1280);
    await page.waitForURL("**/" + to, { timeout: 5000 }).catch(() => {});
    ok(new URL(page.url()).pathname === "/" + to, `redirect /${from} ends at ${page.url()}, not /${to}`);
    await c.close();
  }
  // 404
  { const r = await rq.get(BASE + "no-such-page/"); ok(r.status() === 404, `missing page answered ${r.status()}, not 404`); }
  await ctx.close();

  // the phone menu, with the keyboard too
  {
    const { ctx, page } = await open(browser, BASE + "en/", 390);
    await page.click("#menu-btn");
    ok(await page.isVisible("#menu"), "phone menu does not open");
    ok((await page.getAttribute("#menu-btn", "aria-expanded")) === "true", "menu button does not say it is open");
    await page.keyboard.press("Escape");
    ok(!(await page.isVisible("#menu")), "Escape does not close the menu");
    await page.click("#menu-btn");
    await page.click('#menu a[href$="/en/process/"]');
    await page.waitForLoadState();
    ok(page.url().endsWith("/en/process/"), "phone menu link does not lead to Process");
    await ctx.close();
  }
  // the services panel opens with the keyboard
  {
    const { ctx, page } = await open(browser, BASE, 1440);
    for (let i = 0; i < 6; i++) { await page.keyboard.press("Tab"); if (await page.evaluate(() => document.activeElement?.closest(".has-panel"))) break; }
    await page.waitForTimeout(300);
    ok(await page.isVisible(".panel"), "the services panel does not open on keyboard focus");
    await ctx.close();
  }
  // the hero: Alongo first, each tab shows its project alone, the showcase keeps its size, at every width and in both languages
  for (const p of ["", "en/"]) for (const width of WIDTHS) {
    const { ctx, page } = await open(browser, BASE + p, width);
    ok(await page.isVisible(".slide-alongo") && (await page.locator(".slide:visible").count()) === 1, `/${p} ${width}: the hero does not open on Alongo alone`);
    const box = () => page.evaluate(() => { const r = document.querySelector(".showcase").getBoundingClientRect(); return [r.width, r.height, r.top + scrollY, document.documentElement.scrollHeight].map(Math.round).join(","); });
    const before = await box();
    for (const k of ["grace", "bearly", "trading", "alongo"]) {
      await page.click(`label[for="sc-${k}"]`);
      ok(await page.isVisible(`.slide-${k}`) && (await page.locator(".slide:visible").count()) === 1, `/${p} ${width}: hero tab ${k} does not show its project alone`);
      ok((await box()) === before, `/${p} ${width}: hero tab ${k} changes the size of the showcase`);
      const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      ok(over <= 0, `/${p} ${width}: hero tab ${k} makes the page ${over}px wider than the screen`);
    }
    await ctx.close();
  }
  // the inquiry form, in both languages
  for (const [p, lang, pick] of [["en/contact/", "en", "Security & backups"], ["kontakt/", "de-AT", "Betreuung & Support"]]) {
    const { ctx, page } = await open(browser, BASE + p, 1280);
    ok((await page.getAttribute("html", "lang")) === lang, `/${p}: wrong language`);
    ok((await page.locator('#brief input[name="project"]').count()) === SITE.services.length + 1, `/${p}: the chooser does not list all nine services`);
    await page.click('#brief button[type="submit"]');
    ok(await page.isVisible("#brief-error"), `/${p}: empty form gives no message`);
    await page.fill('input[name="name"]', "Atelier Nord");
    await page.fill('input[name="email"]', "hallo@atelier-nord.at");
    await page.click(`#brief .chip:has-text("${pick}")`);
    await page.fill('textarea[name="message"]', "Keramik-Shop");
    await page.click('#brief button[type="submit"]');
    ok(await page.isVisible("#brief-note"), `/${p}: no draft after a filled form`);
    const href = await page.getAttribute("#brief-mail", "href");
    ok(href.startsWith(`mailto:${SITE.contact_email}?`) && decodeURIComponent(href).includes(pick), `/${p}: the email draft is wrong`);
    await page.click("#brief-copy");
    await page.waitForTimeout(200);
    const copied = await page.evaluate(() => navigator.clipboard.readText());
    ok(copied.includes("Atelier Nord") && copied.includes(pick), `/${p}: the inquiry is not copied`);
    await ctx.close();
  }
  {
    const { ctx, page } = await open(browser, BASE + "leistungen/betreuung/", 1280);
    await page.click('header .lang a[hreflang="en"]');
    await page.waitForLoadState();
    ok((await page.getAttribute("html", "lang")) === "en" && page.url().endsWith("/en/services/care/"), "the language switch does not lead to the same English page");
    await ctx.close();
  }
  // accessibility (axe), every page at 1280 and 390
  const axeFound = {};
  if (fs.existsSync(AXE)) {
    for (const p of [...PAGES, "404.html"]) {
      for (const width of [1280, 390]) {
        const { ctx, page } = await open(browser, BASE + p, width, 900, true);
        await scrollThrough(page);
        await page.addScriptTag({ path: AXE });
        const r = await page.evaluate(() => window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"] } }));
        counts.axeRuns++;
        for (const v of r.violations) {
          counts.axeViolations += v.nodes.length;
          const k = `${v.id} (${v.impact})`;
          axeFound[k] = axeFound[k] || [];
          axeFound[k].push(`/${p} ${width}: ${v.nodes.slice(0, 2).map((n) => n.target.join(" ")).join(" ; ")}`);
        }
        await ctx.close();
      }
    }
    for (const [k, where] of Object.entries(axeFound)) fails.push(`axe ${k}: ${where.length} views, e.g. ${where.slice(0, 3).join(" | ")}`);
  } else console.log("axe-core not installed in tools/axe: accessibility run skipped");

  console.log(JSON.stringify(counts));
  if (fails.length) { console.log(`${fails.length} problems:\n` + fails.join("\n")); process.exitCode = 1; }
  else console.log(`all checks passed: ${counts.pages} pages at ${WIDTHS.length} widths (${counts.views} views), ${counts.internalLinks} internal links, ${counts.images} pictures, ${counts.langPairs} language pairs, ${counts.redirects} redirects, ${counts.axeRuns} axe runs with ${counts.axeViolations} violations; ${counts.externalLinks} outside links (not fetched)`);
}

async function shots(browser) {
  const dir = path.resolve(process.argv[3] || path.join(ROOT, "shots-redo"));
  fs.mkdirSync(dir, { recursive: true });
  const list = [["", 390, "home-de-390"], ["", 1440, "home-de-1440"], ["en/", 390, "home-en-390"], ["en/", 1440, "home-en-1440"],
    ["leistungen/white-label-apps/", 1440, "white-label-de-1440"], ["en/services/white-label-apps/", 390, "white-label-en-390"],
    ["leistungen/sicherheit-und-backups/", 1440, "security-de-1440"], ["en/services/security-and-backups/", 390, "security-en-390"],
    ["en/services/shopify/", 1440, "shopify-en-1440"], ["leistungen/", 1440, "services-de-1440"],
    ["arbeiten/", 1440, "work-de-1440"], ["en/work/", 390, "work-en-390"], ["kontakt/", 1440, "contact-de-1440"], ["en/contact/", 390, "contact-en-390"]];
  for (const [p, w, name] of list) {
    const { ctx, page } = await open(browser, BASE + p, w);
    await scrollThrough(page);
    await page.screenshot({ path: path.join(dir, `${name}.png`), fullPage: true });
    await ctx.close();
  }
  console.log(list.length, "pictures in", dir);
}

async function og(browser) {
  // the share picture: the top of the German home page, without the header
  const { ctx, page } = await open(browser, BASE, 1200, 630);
  await page.addStyleTag({ content: "*{animation:none!important}.hdr{display:none}.hero{padding-top:64px;min-height:630px}.hero-pre{margin-bottom:14px}.hero .actions{display:none}" });
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(ROOT, "src/og.png"), clip: { x: 0, y: 0, width: 1200, height: 630 } });
  await ctx.close();
  console.log("src/og.png written");
}

async function size(browser) {
  for (const [label, scroll] of [["first view", false], ["after scrolling to the end", true]]) {
    const { ctx, page, requests } = await open(browser, BASE, 1440);
    if (scroll) await scrollThrough(page);
    let total = 0; const byType = {};
    for (const r of requests) {
      const res = await r.response(); if (!res) continue;
      const n = (await res.body().catch(() => Buffer.alloc(0))).length;
      total += n; const t = r.resourceType(); byType[t] = (byType[t] || 0) + n;
    }
    console.log(`home 1440, ${label}: ${requests.length} requests, ${total} bytes`, JSON.stringify(byType));
    await ctx.close();
  }
}

const mode = process.argv[2] || "test";
const cache = path.join(os.homedir(), ".cache/ms-playwright");
const build = fs.existsSync(cache) ? fs.readdirSync(cache).filter((d) => d.startsWith("chromium_headless_shell-")).sort().pop() : null;
const exe = build ? path.join(cache, build, "chrome-headless-shell-linux64/chrome-headless-shell") : null;
const browser = await chromium.launch(exe && fs.existsSync(exe) ? { executablePath: exe } : {});
try {
  if (mode === "shots") await shots(browser);
  else if (mode === "og") await og(browser);
  else if (mode === "size") await size(browser);
  else await test(browser);
} finally {
  await browser.close();
}
