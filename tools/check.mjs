// Checks for the built site, in a real browser.
//
//   python3 build.py && python3 -m http.server 4321 --bind 127.0.0.1 --directory docs &
//   node tools/check.mjs fit           measure the headline so both lines end at the same width (writes content/fit.json)
//   node tools/check.mjs test          layout, the sketches, the ticks, the brief, links: exits 1 on any failure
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

// The pages of one language: the home page and the six part pages, found through the links in the foot.
async function pagesOf(browser, dir) {
  const { ctx, page } = await open(browser, BASE + dir, 1280, 800);
  const parts = await page.evaluate(() => [...document.querySelectorAll(".foot a[data-part]")].map((a) => ({ key: a.dataset.part, url: a.href })));
  await ctx.close();
  return [{ key: "home", url: BASE + dir }, ...parts];
}

async function fit(browser) {
  const out = {};
  for (const [lang, dir] of Object.entries(LANGS)) {
    out[lang] = {};
    for (const { key, url } of await pagesOf(browser, dir)) {
      const { ctx, page } = await open(browser, url, 1280, 800);
      out[lang][key] = await page.evaluate(async () => {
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
  }
  fs.writeFileSync(path.join(ROOT, "content/fit.json"), JSON.stringify(out, null, 1) + "\n");
  console.log("content/fit.json:", Object.entries(out).map(([lang, pages]) => `${lang} ${Object.keys(pages).length} pages`).join(", "));
}

async function test(browser) {
  const fails = [];
  const ok = (cond, what) => { if (!cond) fails.push(what); };
  for (const [lang, dir] of Object.entries(LANGS)) {
    const pages = await pagesOf(browser, dir);
    ok(pages.length === 7, `${lang}: expected the home page and six part pages, found ${pages.length}`);

    // layout: nothing wider than the screen, the headline fills its box, no errors
    for (const { key, url } of pages) {
      for (const width of [1440, 1024, 768, 390, 360, 320]) {
        const { ctx, page, errors } = await open(browser, url, width, 900, width < 500 ? { deviceScaleFactor: 3 } : {});
        const m = await page.evaluate(() => {
          const box = document.querySelector(".poster-box").getBoundingClientRect().width;
          const [a, b] = [...document.querySelectorAll(".poster span")].map((s) => { const r = document.createRange(); r.selectNodeContents(s); return r.getBoundingClientRect().width; });
          const wide = [...document.querySelectorAll("main *, header *, footer *")].filter((el) => el.getBoundingClientRect().right > window.innerWidth + 1 && !el.closest(".frame__tabs") && getComputedStyle(el).position !== "absolute").map((el) => el.className || el.tagName).slice(0, 3);
          return { over: document.documentElement.scrollWidth - window.innerWidth, box, a, b, wide };
        });
        const at = `${lang} ${key} ${width}`;
        ok(m.over <= 0, `${at}: the page is ${m.over}px wider than the screen`);
        ok(m.wide.length === 0, `${at}: parts reach past the screen: ${m.wide.join(", ")}`);
        ok(Math.abs(m.a - m.b) / m.box < 0.012, `${at}: headline lines differ (${m.a.toFixed(1)} vs ${m.b.toFixed(1)})`);
        ok(Math.max(m.a, m.b) <= m.box + 0.5, `${at}: headline wider than its box (${Math.max(m.a, m.b).toFixed(1)} > ${m.box.toFixed(1)})`);
        ok(Math.max(m.a, m.b) >= m.box * 0.97, `${at}: headline does not fill its box (${Math.max(m.a, m.b).toFixed(1)} of ${m.box.toFixed(1)})`);
        ok(errors.length === 0, `${at}: console errors: ${errors.join(" | ")}`);
        await ctx.close();
      }
    }

    // the home page: the sketch, its five views, the ticks, the receipt, the brief
    for (const width of [1440, 390]) {
      const at = `${lang} home ${width}`;
      const { ctx, page, errors } = await open(browser, BASE + dir, width, 900, { permissions: ["clipboard-read", "clipboard-write"] });
      const before = (await page.textContent("#mock-h")).trim();
      await page.fill("#sk-name", "Atelier Nord");
      ok((await page.textContent("#mock-brand")) === "Atelier Nord", `${at}: the sketch does not take the brand name`);
      ok((await page.textContent("#sk-tab")) === "Atelier Nord", `${at}: the window tab does not take the brand name`);
      await page.locator('#sketch-form input[name="cat"][value="ceramics"]').check({ force: true });
      ok((await page.textContent("#mock-h")).trim() !== before, `${at}: the sketch headline does not follow what is sold`);
      ok((await page.getAttribute("#mock .mock__card use", "href")) === "#p-mug", `${at}: the product pictures do not follow what is sold`);
      await page.locator('#sketch-form input[name="look"][value="night"]').check({ force: true });
      ok((await page.getAttribute("#mock", "data-look")) === "night", `${at}: the look does not change`);
      const drawn = await page.evaluate(() => { const u = document.querySelector("#mock .mock__pic svg"); const r = u.getBoundingClientRect(); return r.width > 20 && r.height > 20; });
      ok(drawn, `${at}: a product picture has no size`);
      ok((await page.inputValue("#bf-brand")) === "Atelier Nord", `${at}: the brief does not take the brand from the sketch`);

      const caption = await page.textContent("#sk-caption");
      for (const view of ["found", "orders", "extras", "month", "shop"]) {
        await page.click(`#tab-${view}`);
        ok(await page.isVisible(`#view-${view}`), `${at}: the view ${view} does not open`);
        ok((await page.locator(".view:visible").count()) === 1, `${at}: more than one view is open after choosing ${view}`);
        if (view !== "shop") {
          ok((await page.textContent("#sk-caption")) !== caption, `${at}: the caption does not follow the view ${view}`);
          ok((await page.textContent(`#view-${view}`)).includes("Atelier Nord") || view === "orders", `${at}: the view ${view} does not carry the brand`);
          ok((await page.evaluate((v) => document.querySelector(`#view-${v}`).scrollWidth - document.querySelector(`#view-${v}`).clientWidth, view)) <= 1, `${at}: the view ${view} is wider than the window`);
        }
        if (view === "orders") {
          await page.waitForTimeout(3600);
          ok((await page.locator("#run .is-wait").count()) === 0, `${at}: the order's jobs did not all finish`);
        }
        if (view === "extras") {
          const one = await page.textContent("#ex-total");
          await page.locator('input[name="set"][value="2"]').check({ force: true });
          const two = await page.textContent("#ex-total");
          ok(one === "CHF 32.00" && two === "CHF 60.80", `${at}: the set builder counts wrongly (${one}, ${two})`);
          await page.fill('input[name="engrave"]', "Anna");
          ok((await page.textContent("#ex-total")) === "CHF 69.80" && (await page.textContent("#ex-engraved")).includes("Anna"), `${at}: the engraving is not counted or shown`);
        }
      }
      ok((await page.textContent("#sk-caption")) === caption, `${at}: the caption does not return with the first view`);

      // ticks and the receipt
      await page.locator("#pick-shop_new").check();
      await page.locator("#pick-care_plan").check();
      ok((await page.locator("#rc-lines li").count()) === 2, `${at}: two ticked lines do not make two receipt lines`);
      ok((await page.textContent("#rc-once dd")).replace(/\D/g, "") === "2900", `${at}: the receipt adds up the one-off prices wrongly`);
      ok((await page.textContent("#rc-month dd")).replace(/\D/g, "") === "290", `${at}: the receipt adds up the monthly prices wrongly`);
      ok(/\(2\)/.test(await page.textContent("#top-cta")), `${at}: the button at the top does not count the ticks`);
      await page.click("#sk-cta");
      ok(await page.isChecked("#pick-shop_first"), `${at}: the sketch button does not add the free first version`);
      await page.click("#rc-lines li:first-child .receipt__x");
      ok(!(await page.isChecked("#pick-shop_new")), `${at}: removing a receipt line does not untick it`);

      // the ticks follow the visitor to another page
      const care = pages.find((p) => p.key === "care").url;
      await page.goto(care, { waitUntil: "networkidle" });
      ok(await page.isChecked("#pick-care_plan"), `${at}: a tick does not follow to the next page`);
      ok((await page.textContent("#view-month")).includes("Atelier Nord"), `${at}: the brand does not follow to the next page`);
      await page.fill('#brief-form input[name="sells"]', "Mugs and vases");
      await page.fill('#brief-form input[name="email"]', "someone@example.org");
      await page.click('#brief-form button[type="submit"]');
      await page.waitForTimeout(200);
      ok(((await page.textContent("#brief-note")) || "").length > 20, `${at}: no message after sending the brief`);
      ok(await page.isVisible("#brief-copy"), `${at}: no copy button after sending the brief`);
      const copied = await page.evaluate(() => navigator.clipboard.readText().catch(() => ""));
      ok(copied.includes("Atelier Nord") && copied.includes("Mugs and vases") && copied.includes("someone@example.org") && /290/.test(copied), `${at}: the copied brief misses the brand, a field or the ticked line: ${JSON.stringify(copied.slice(0, 160))}`);
      await page.click("#rc-clear");
      ok((await page.locator("#rc-lines li").count()) === 0 && !(await page.isChecked("#pick-care_plan")), `${at}: emptying the brief leaves ticks behind`);
      ok(errors.length === 0, `${at}: console errors after using the page: ${errors.join(" | ")}`);
      await ctx.close();
    }

    // the marketing page: every stop of the slider gives a plan whose parts add up
    {
      const url = pages.find((p) => p.key === "marketing").url;
      const { ctx, page, errors } = await open(browser, url, 1280, 900);
      const raw = await (await page.request.get(url)).text();
      const served = (raw.match(/id="bd-steps">(.*?)<\/ol>/s) || ["", ""])[1].replace(/<[^>]+>/g, "").replace(/&#x27;/g, "'").replace(/&amp;/g, "&");
      ok(served.length > 40 && served === (await page.textContent("#bd-steps")), `${lang} marketing: the plan the page is built with differs from the one the script works out`);
      const stops = Number(await page.getAttribute("#bd-range", "max"));
      for (let i = 0; i <= stops; i++) {
        const got = await page.evaluate((n) => {
          const r = document.querySelector("#bd-range");
          r.value = n; r.dispatchEvent(new Event("input", { bubbles: true }));
          const chf = (id) => { const el = document.querySelector(id); return el.hidden ? 0 : Number(el.querySelector("dd").textContent.replace(/\D/g, "")); };
          return { b: Number(document.querySelector("#bd-sum").textContent.replace(/\D/g, "")), fee: chf("#bd-fee"), ads: chf("#bd-ads"), rest: chf("#bd-rest"),
                   steps: document.querySelectorAll("#bd-steps li").length, text: document.querySelector("#bd-steps").textContent, name: document.querySelector("#bd-name").textContent };
        }, i);
        ok(got.fee + got.ads + got.rest === got.b, `${lang} marketing: at CHF ${got.b} the plan does not add up (${got.fee} + ${got.ads} + ${got.rest})`);
        ok(got.steps === 3 && !/[{}]/.test(got.text) && got.name.length > 3, `${lang} marketing: at CHF ${got.b} the plan is incomplete`);
      }
      for (const width of [1440, 1024, 390, 320]) {                            // the largest sum must still fit
        await page.setViewportSize({ width, height: 900 });
        const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
        ok(over <= 0, `${lang} marketing ${width}: with the largest sum the page is ${over}px wider than the screen`);
      }
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.evaluate(() => { const r = document.querySelector("#bd-range"); r.value = 8; r.dispatchEvent(new Event("input", { bubbles: true })); });
      await page.click("#bd-cta");
      ok(await page.isChecked("#pick-mkt_m") && await page.isChecked("#pick-mkt_plan"), `${lang} marketing: the budget button does not tick the plan it shows`);
      ok(errors.length === 0, `${lang} marketing: console errors: ${errors.join(" | ")}`);
      await ctx.close();
    }

    // the workshop page: the drawing follows the choices, three steps at most
    {
      const { ctx, page, errors } = await open(browser, pages.find((p) => p.key === "workshop").url, 1280, 900);
      ok((await page.locator("#flow li").count()) === 5, `${lang} workshop: the drawing does not start with a trigger, three steps and an end`);
      ok((await page.locator('#flow-form input[name="then"]:disabled').count()) === 5, `${lang} workshop: a fourth step can be chosen`);
      const say = await page.textContent("#flow-say");
      await page.locator('#flow-form input[name="then"][value="read"]').uncheck({ force: true });
      await page.locator('#flow-form input[name="then"][value="doc"]').check({ force: true });
      await page.locator('#flow-form input[name="when"][value="order"]').check({ force: true });
      ok((await page.textContent("#flow-say")) !== say && (await page.locator("#flow li").count()) === 5, `${lang} workshop: the drawing does not follow the choices`);
      await page.click("#flow-cta");
      ok(await page.isChecked("#pick-ws_drawing"), `${lang} workshop: the drawing button does not tick the free drawing`);
      ok(errors.length === 0, `${lang} workshop: console errors: ${errors.join(" | ")}`);
      await ctx.close();
    }

    // every link on every page leads somewhere
    const seen = new Set();
    const { ctx, page } = await open(browser, BASE + dir, 1280, 800);
    for (const { key, url } of pages) {
      await page.goto(url, { waitUntil: "networkidle" });
      const hrefs = await page.evaluate(() => [...new Set([...document.querySelectorAll("a[href]")].map((a) => a.href))]);
      for (const href of hrefs) {
        if (!href.startsWith(BASE)) continue;
        const [address, hash] = href.split("#");
        if (!seen.has(address)) {
          seen.add(address);
          const res = await page.request.get(address);
          ok(res.status() === 200, `${lang} ${key}: link ${href} answers ${res.status()}`);
        }
        if (hash && address === url) ok(await page.locator("#" + hash).count() === 1, `${lang} ${key}: nothing on the page is called #${hash}`);
      }
      ok((await page.locator("h1").count()) === 1, `${lang} ${key}: the page needs exactly one main headline`);
    }
    await page.goto(BASE + dir, { waitUntil: "networkidle" });
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(600);
    const broken = await page.evaluate(() => [...document.images].filter((i) => !i.complete || !i.naturalWidth).map((i) => i.src));
    ok(broken.length === 0, `${lang}: pictures that did not load: ${broken.join(", ")}`);
    await ctx.close();
  }
  if (fails.length) { console.log("FAILED\n" + fails.map((f) => "  - " + f).join("\n")); process.exitCode = 1; }
  else console.log("all checks passed (two languages, seven pages each, six screen widths, the sketches, the ticks, the brief, links, pictures)");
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
      <div style="display:flex;justify-content:space-between;align-items:center">${mark}<span style="font-weight:600;font-size:26px">Shops, websites, marketing, programming</span></div>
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
