// Checks for the built site, in a real browser.
//
//   python3 build.py && python3 -m http.server 4321 --bind 127.0.0.1 --directory docs &
//   node tools/check.mjs fit           measure the headline so both lines end at the same width (writes content/fit.json)
//   node tools/check.mjs test          layout, the sketch, the brief, links: exits 1 on any failure
//   node tools/check.mjs shots <dir>   full-page pictures, desktop and phone, both languages
//   node tools/check.mjs og            the picture shown when the address is shared (writes src/og.png)
//
// Needs Playwright: npm i -D playwright (and a Chromium it can start).
import { chromium } from "playwright";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const BASE = process.env.SITE_URL || "http://127.0.0.1:4321/";
const LANGS = { en: "", de: "de/" };
const mode = process.argv[2] || "test";

function launch() {
  // An installed headless Chromium is used when the package's own browser is not there.
  const cache = path.join(os.homedir(), ".cache/ms-playwright");
  const build = fs.existsSync(cache) ? fs.readdirSync(cache).filter((d) => d.startsWith("chromium_headless_shell-")).sort().pop() : null;
  const exe = build ? path.join(cache, build, "chrome-headless-shell-linux64/chrome-headless-shell") : null;
  return chromium.launch(exe && fs.existsSync(exe) ? { executablePath: exe } : {});
}

async function open(browser, url, width, height, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width, height }, ...opts });
  const page = await ctx.newPage();
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", (err) => errors.push(String(err)));
  await page.goto(url, { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  return { ctx, page, errors };
}

async function fit(browser) {
  const out = {};
  for (const [lang, dir] of Object.entries(LANGS)) {
    const { ctx, page } = await open(browser, BASE + dir, 1280, 800);
    out[lang] = await page.evaluate(async () => {
      await document.fonts.load('850 100px "Archivo"');
      const lines = [...document.querySelectorAll(".poster span")].map((s) => s.textContent);
      const width = (text, stretch) => {
        const s = document.createElement("span");
        s.textContent = text;
        s.style.cssText = `position:absolute;visibility:hidden;white-space:nowrap;font:850 100px "Archivo";letter-spacing:-0.012em;text-rendering:geometricPrecision;font-stretch:${stretch}%`;
        document.body.appendChild(s);
        const w = s.getBoundingClientRect().width;
        s.remove();
        return w;
      };
      const solve = (wish) => {
        // The shorter line takes the wider cut; the longer one is narrowed until both end together.
        const firstLonger = width(lines[0], wish) > width(lines[1], wish);
        const long = firstLonger ? lines[0] : lines[1], short = firstLonger ? lines[1] : lines[0];
        let top = wish;
        if (width(long, 62) > width(short, top)) {
          // Even the narrowest cut of the long line is too wide: widen the short line until it can be met.
          let a = top, b = 125;
          for (let i = 0; i < 40; i++) { const mid = (a + b) / 2; if (width(long, 62) > width(short, mid)) a = mid; else b = mid; }
          top = Math.ceil(b * 100) / 100;
        }
        const target = width(short, top);
        let lo = 62, hi = top;
        for (let i = 0; i < 40; i++) { const mid = (lo + hi) / 2; if (width(long, mid) > target) hi = mid; else lo = mid; }
        const narrow = Math.floor(lo * 100) / 100;
        const widest = Math.max(target, width(long, narrow));
        const k = Math.floor((100 * 100 / widest) * 0.99 * 1000) / 1000;       // font size in hundredths of the box width
        return { w1: firstLonger ? narrow : top, w2: firstLonger ? top : narrow, k };
      };
      return { wide: solve(125), narrow: solve(92) };
    });
    await ctx.close();
  }
  fs.writeFileSync(path.join(ROOT, "content/fit.json"), JSON.stringify(out, null, 2) + "\n");
  console.log("content/fit.json:", JSON.stringify(out));
}

async function test(browser) {
  const fails = [];
  const ok = (cond, what) => { if (!cond) fails.push(what); };
  for (const [lang, dir] of Object.entries(LANGS)) {
    for (const width of [1440, 1024, 768, 390, 360, 320]) {
      const { ctx, page, errors } = await open(browser, BASE + dir, width, 900, width < 500 ? { deviceScaleFactor: 3 } : {});
      const m = await page.evaluate(() => {
        const box = document.querySelector(".poster-box").getBoundingClientRect().width;
        const [a, b] = [...document.querySelectorAll(".poster span")].map((s) => { const r = document.createRange(); r.selectNodeContents(s); return r.getBoundingClientRect().width; });
        return { over: document.documentElement.scrollWidth - window.innerWidth, box, a, b };
      });
      ok(m.over <= 0, `${lang} ${width}: the page is ${m.over}px wider than the screen`);
      ok(Math.abs(m.a - m.b) / m.box < 0.012, `${lang} ${width}: headline lines differ (${m.a.toFixed(1)} vs ${m.b.toFixed(1)})`);
      ok(Math.max(m.a, m.b) <= m.box + 0.5, `${lang} ${width}: headline wider than its box (${Math.max(m.a, m.b).toFixed(1)} > ${m.box.toFixed(1)})`);
      ok(Math.max(m.a, m.b) >= m.box * 0.97, `${lang} ${width}: headline does not fill its box (${Math.max(m.a, m.b).toFixed(1)} of ${m.box.toFixed(1)})`);
      ok(errors.length === 0, `${lang} ${width}: console errors: ${errors.join(" | ")}`);
      await ctx.close();
    }
    for (const width of [1440, 390]) {
      const { ctx, page, errors } = await open(browser, BASE + dir, width, 900);
      const before = (await page.textContent("#mock-h")).trim();
      await page.fill("#sk-name", "Atelier Nord");
      ok((await page.textContent("#mock-brand")) === "Atelier Nord", `${lang} ${width}: the sketch does not take the brand name`);
      ok((await page.textContent("#sk-tab")) === "Atelier Nord", `${lang} ${width}: the window tab does not take the brand name`);
      await page.locator('#sketch-form input[name="cat"][value="ceramics"]').check({ force: true });
      ok((await page.textContent("#mock-h")).trim() !== before, `${lang} ${width}: the sketch headline does not follow what is sold`);
      ok((await page.getAttribute("#mock .mock__card use", "href")) === "#p-mug", `${lang} ${width}: the product pictures do not follow what is sold`);
      await page.locator('#sketch-form input[name="look"][value="night"]').check({ force: true });
      ok((await page.getAttribute("#mock", "data-look")) === "night", `${lang} ${width}: the look does not change`);
      const drawn = await page.evaluate(() => { const u = document.querySelector("#mock .mock__pic svg"); const r = u.getBoundingClientRect(); return r.width > 20 && r.height > 20; });
      ok(drawn, `${lang} ${width}: a product picture has no size`);
      ok((await page.inputValue("#bf-brand")) === "Atelier Nord", `${lang} ${width}: the brief does not take the brand from the sketch`);
      await page.click("#sk-cta");
      await page.fill('#brief-form input[name="sells"]', "Mugs and vases");
      await page.fill('#brief-form input[name="email"]', "someone@example.org");
      await page.click('#brief-form button[type="submit"]');
      await page.waitForTimeout(150);
      ok(((await page.textContent("#brief-note")) || "").length > 20, `${lang} ${width}: no message after sending the brief`);
      ok(await page.isVisible("#brief-copy"), `${lang} ${width}: no copy button after sending the brief`);
      const text = await page.evaluate(() => { const ta = document.querySelector("#brief-form"); return ta ? new FormData(ta).get("sells") : ""; });
      ok(text === "Mugs and vases", `${lang} ${width}: the brief lost a field`);
      ok(errors.length === 0, `${lang} ${width}: console errors after using the page: ${errors.join(" | ")}`);
      await ctx.close();
    }
    // every link on the home page and the legal pages leads somewhere
    const { ctx, page } = await open(browser, BASE + dir, 1280, 800);
    const hrefs = await page.evaluate(() => [...new Set([...document.querySelectorAll("a[href]")].map((a) => a.href))]);
    for (const href of hrefs) {
      if (!href.startsWith(BASE)) continue;
      const res = await page.request.get(href.split("#")[0]);
      ok(res.status() === 200, `${lang}: link ${href} answers ${res.status()}`);
      const hash = href.split("#")[1];
      if (hash && href.split("#")[0] === BASE + dir) ok(await page.locator("#" + hash).count() === 1, `${lang}: nothing on the page is called #${hash}`);
    }
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(600);
    const broken = await page.evaluate(() => [...document.images].filter((i) => !i.complete || !i.naturalWidth).map((i) => i.src));
    ok(broken.length === 0, `${lang}: pictures that did not load: ${broken.join(", ")}`);
    await ctx.close();
  }
  if (fails.length) { console.log("FAILED\n" + fails.map((f) => "  - " + f).join("\n")); process.exitCode = 1; }
  else console.log("all checks passed (two languages, six screen widths, the sketch, the brief, links, pictures)");
}

async function shots(browser) {
  const dir = path.resolve(process.argv[3] || path.join(ROOT, "shots"));
  fs.mkdirSync(dir, { recursive: true });
  for (const [lang, sub] of Object.entries(LANGS)) {
    for (const [name, width, height] of [["desktop", 1440, 900], ["phone", 390, 844]]) {
      const { ctx, page } = await open(browser, BASE + sub, width, height, { reducedMotion: "reduce" });
      await page.evaluate(async () => {
        for (const img of document.images) img.loading = "eager";               // a full-page picture never scrolls, so nothing would ask for them
        await Promise.all([...document.images].map((img) => img.decode().catch(() => null)));
      });
      await page.waitForTimeout(300);
      await page.screenshot({ path: path.join(dir, `${lang}-${name}.png`), fullPage: true });
      await ctx.close();
    }
  }
  console.log("pictures in", dir);
}

async function og(browser) {
  const { ctx, page } = await open(browser, BASE, 1200, 630);
  await page.evaluate(() => {
    const h1 = document.querySelector(".poster").outerHTML, mark = document.querySelector(".mark").outerHTML;
    document.body.innerHTML = `<div style="width:1200px;height:630px;padding:64px 72px;display:flex;flex-direction:column;justify-content:space-between;background:#f1f5f3">
      <div style="display:flex;justify-content:space-between;align-items:center">${mark}<span style="font-weight:600;font-size:26px">Shopify studio, Zürich</span></div>
      <div style="container-type:inline-size;width:1056px">${h1}</div>
      <div><span class="tag" style="font-size:34px">First version of your shop: CHF 0</span></div></div>`;
    document.querySelector(".mark").style.fontSize = "44px";
  });
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(ROOT, "src/og.png"), clip: { x: 0, y: 0, width: 1200, height: 630 } });
  await ctx.close();
  console.log("src/og.png written");
}

const browser = await launch();
try {
  if (mode === "fit") await fit(browser);
  else if (mode === "shots") await shots(browser);
  else if (mode === "og") await og(browser);
  else await test(browser);
} finally {
  await browser.close();
}
