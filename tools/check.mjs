// Checks for the Kontor Studio site.
//   python3 build.py && python3 -m http.server 4321 --bind 127.0.0.1 --directory docs &
//   node tools/check.mjs test          every page at five widths: nothing wider than the screen, no errors, menu, brief
//   node tools/check.mjs shots <dir>   full-page pictures of every page, desktop and phone
//   node tools/check.mjs og            the share picture (src/og.png)
//   SITE_URL=https://gummihurdal.github.io/shopify-studio/ node tools/check.mjs test   the same on the live site
// GitHub Pages serves the site under /shopify-studio/; locally docs/ is served at the root, so links are mapped.
import { chromium } from "playwright";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const SITE = JSON.parse(fs.readFileSync(path.join(ROOT, "site.json"), "utf8"));
const BASE = process.env.SITE_URL || "http://127.0.0.1:4321/";
const LIVE_PREFIX = new URL(SITE.base_url).pathname; // "/shopify-studio/"
const ONE = ["", "services/", ...SITE.services.map((s) => `services/${s.slug}/`), "how-it-works/", "start/", "privacy/", "imprint/"];
const PAGES = [...ONE, ...ONE.map((p) => "en/" + p)]; // German at the root, English under /en/

async function open(browser, url, width, height = 900) {
  const ctx = await browser.newContext({ viewport: { width, height }, permissions: ["clipboard-read", "clipboard-write"] });
  if (!process.env.SITE_URL) {
    // locally the pages are served at the root: strip the GitHub Pages folder from every request
    await ctx.route("**/*", (route) => {
      const u = new URL(route.request().url());
      if (u.host === new URL(BASE).host && u.pathname.startsWith(LIVE_PREFIX)) {
        u.pathname = "/" + u.pathname.slice(LIVE_PREFIX.length);
        return route.continue({ url: u.toString() });
      }
      return route.continue();
    });
  }
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (err) => errors.push(err.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("response", (r) => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  await page.goto(url, { waitUntil: "networkidle" });
  return { ctx, page, errors };
}

async function test(browser) {
  const fails = [];
  const ok = (c, what) => { if (!c) fails.push(what); };
  for (const p of PAGES) {
    for (const width of [1440, 1024, 768, 390, 320]) {
      const { ctx, page, errors } = await open(browser, BASE + p, width);
      const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      ok(over <= 0, `/${p} ${width}: ${over}px wider than the screen`);
      ok(errors.length === 0, `/${p} ${width}: ${errors.join(" | ")}`);
      ok((await page.locator("h1").count()) === 1, `/${p}: needs exactly one h1`);
      const text = await page.textContent("body");
      ok(!/CHF 0\b|€0\b|\b0 €|\bfree\b|kostenlos|gratis|umsonst|costs nothing|on us/i.test(text), `/${p}: mentions something free`);
      await ctx.close();
    }
  }
  // every link leads somewhere
  {
    const { ctx, page } = await open(browser, BASE, 1280);
    const seen = new Set();
    for (const p of PAGES) {
      await page.goto(BASE + p);
      for (const href of await page.$$eval("a[href]", (as) => as.map((a) => a.href))) {
        if (seen.has(href) || !href.startsWith("http")) continue;
        seen.add(href);
        const r = await page.request.get(process.env.SITE_URL ? href : href.replace(LIVE_PREFIX, "/"));
        ok(r.ok(), `broken link ${href} on /${p}`);
      }
    }
    await ctx.close();
  }
  // the phone menu
  {
    const { ctx, page } = await open(browser, BASE + "en/", 390);
    await page.click("#menu-btn");
    ok(await page.isVisible("#menu"), "phone menu does not open");
    await page.click('#menu a[href$="how-it-works/"]');
    await page.waitForLoadState();
    ok((await page.textContent("h1")).includes("Four steps"), "phone menu link does not lead to How it works");
    await ctx.close();
  }
  // the brief
  {
    const { ctx, page } = await open(browser, BASE + "en/start/", 1280);
    await page.fill('input[name="brand"]', "Atelier Nord");
    await page.fill('input[name="sells"]', "Ceramics");
    await page.click('[data-look="Night"]');
    await page.click('[data-pick="Care"]');
    ok((await page.getAttribute('[data-look="Night"]', "aria-pressed")) === "true", "look button does not press");
    ok((await page.getAttribute("#brief", "data-email")) === (SITE.contact_email || ""), "the brief form has the wrong address");
    await page.evaluate(() => { document.getElementById("brief").dataset.email = ""; }); // test the copy path, not the mail program
    await page.click('#brief button:not([type="button"])');
    await page.waitForTimeout(200);
    const copied = await page.evaluate(() => navigator.clipboard.readText());
    ok(copied.includes("Atelier Nord") && copied.includes("Look: Night") && copied.includes("Care"), "the brief is not copied");
    ok(await page.isVisible("#brief-note"), "no note after sending the brief");
    await ctx.close();
  }
  // the German brief and the language switch
  {
    const { ctx, page } = await open(browser, BASE + "start/", 1280);
    ok((await page.getAttribute("html", "lang")) === "de", "the root is not German");
    await page.fill('input[name="brand"]', "Atelier Nord");
    await page.fill('input[name="sells"]', "Keramik");
    await page.click('[data-look="Nacht"]');
    await page.click('[data-pick="Betreuung"]');
    ok((await page.getAttribute("#brief", "data-email")) === (SITE.contact_email || ""), "the brief form has the wrong address");
    await page.evaluate(() => { document.getElementById("brief").dataset.email = ""; }); // test the copy path, not the mail program
    await page.click('#brief button:not([type="button"])');
    await page.waitForTimeout(200);
    const copied = await page.evaluate(() => navigator.clipboard.readText());
    ok(copied.includes("Stil: Nacht") && copied.includes("Betreuung"), "the German brief is not copied");
    await page.click('header a[hreflang="en"]');
    await page.waitForLoadState();
    ok((await page.getAttribute("html", "lang")) === "en" && page.url().endsWith("/en/start/"), "the language switch does not lead to the English page");
    await ctx.close();
  }
  if (fails.length) { console.log(fails.join("\n")); process.exitCode = 1; }
  else console.log(`all checks passed (${PAGES.length} pages, five widths, links, menu, brief)`);
}

async function shots(browser) {
  const dir = path.resolve(process.argv[3] || path.join(ROOT, "shots"));
  fs.mkdirSync(dir, { recursive: true });
  for (const p of PAGES) {
    for (const [w, tag] of [[1440, "desktop"], [390, "phone"]]) {
      const { ctx, page } = await open(browser, BASE + p, w);
      await page.waitForTimeout(1600);
      await page.screenshot({ path: path.join(dir, `${(p.replace(/\//g, "_") || "home").replace(/_$/, "")}-${tag}.png`), fullPage: true });
      await ctx.close();
    }
  }
  console.log("pictures in", dir);
}

async function og(browser) {
  const { ctx, page } = await open(browser, BASE, 1200, 630);
  await page.evaluate(() => {
    const logo = document.querySelector("header a").outerHTML;
    document.body.innerHTML = `<div class="flex flex-col justify-between bg-background" style="width:1200px;height:630px;padding:64px 72px">
      <div class="flex items-center justify-between"><div style="transform:scale(1.6);transform-origin:left center">${logo}</div><span class="eyebrow" style="font-size:16px">Shopify-Studio · Österreich</span></div>
      <h1 class="font-display" style="font-size:120px;line-height:.95">Shopify-Shops.<br><em class="text-accent-brand">Gebaut, um zu verkaufen.</em></h1>
      <p class="text-muted-foreground" style="font-size:26px">Landingpages ab 1.000 € · komplette Shops ab 5.000 €</p></div>`;
  });
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(ROOT, "src/og.png"), clip: { x: 0, y: 0, width: 1200, height: 630 } });
  await ctx.close();
  console.log("src/og.png written");
}

const mode = process.argv[2] || "test";
// An installed headless Chromium is used when the package's own browser is not there.
const cache = path.join(os.homedir(), ".cache/ms-playwright");
const build = fs.existsSync(cache) ? fs.readdirSync(cache).filter((d) => d.startsWith("chromium_headless_shell-")).sort().pop() : null;
const exe = build ? path.join(cache, build, "chrome-headless-shell-linux64/chrome-headless-shell") : null;
const browser = await chromium.launch(exe && fs.existsSync(exe) ? { executablePath: exe } : {});
try {
  if (mode === "shots") await shots(browser);
  else if (mode === "og") await og(browser);
  else await test(browser);
} finally {
  await browser.close();
}
