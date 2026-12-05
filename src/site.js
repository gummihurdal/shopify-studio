/* Vorab: the sketches, the ticks in the price lists and the brief. No library, nothing leaves the browser. */
(function () {
  "use strict";
  var dataEl = document.getElementById("site-data");
  if (!dataEl) return;
  var D = JSON.parse(dataEl.textContent);
  function $(id) { return document.getElementById(id); }
  function all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function fill(template, v) { return template.replace(/\{(\w+)\}/g, function (m, k) { return v[k] !== undefined ? v[k] : m; }); }
  function num(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, D.sep); }
  function money(n) { return "CHF " + num(n); }
  var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* What follows a visitor from page to page is kept in this browser only. */
  var mem = {
    get: function (key, fallback) {
      try { var v = localStorage.getItem("vorab." + key); return v === null ? fallback : JSON.parse(v); } catch (err) { return fallback; }
    },
    set: function (key, value) {
      try { localStorage.setItem("vorab." + key, JSON.stringify(value)); } catch (err) { /* storage switched off: the page still works */ }
    }
  };

  /* ---- the sketch: one brand, shown wherever an element carries data-t, data-shape or data-look */
  var S = D.sketch, cats = {};
  S.cats.forEach(function (c) { cats[c.id] = c; });
  var kept = mem.get("sketch", {}) || {};
  var state = {
    name: typeof kept.name === "string" ? kept.name.slice(0, 28) : "",
    cat: cats[kept.cat] ? kept.cat : S.cat,
    look: S.looks[kept.look] ? kept.look : S.look,
    set: 1, engrave: ""
  };
  var mock = $("mock");

  function address(name) {
    var s = name.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ß/g, "ss").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
    return s || S.slug;
  }
  function lastMonth() {
    var d = new Date();
    d.setDate(1);
    d.setMonth(d.getMonth() - 1);
    var m = new Intl.DateTimeFormat(D.lang, { month: "long" }).format(d);
    return m.charAt(0).toUpperCase() + m.slice(1);
  }
  function vars() {
    var c = cats[state.cat], typed = state.name.trim();
    var v = { name: typed || S.noname, slug: typed ? address(typed) : S.slug, cat: c.label, h: c.h, month: lastMonth() };
    c.items.forEach(function (item, i) { v["p" + (i + 1)] = item[0]; v["c" + (i + 1)] = String(item[1]); });
    return v;
  }
  function sketchLine() { return fill(S.line, { cat: cats[state.cat].label, look: S.looks[state.look] }); }
  function sketched() { return Boolean(state.name.trim()) || state.cat !== S.cat || state.look !== S.look; }

  function total() {
    var out = $("ex-total");
    if (!out) return;
    var unit = cats[state.cat].items[0][1], off = 0, text = state.engrave.trim();
    S.sets.forEach(function (s) { if (s[0] === state.set) off = s[1]; });
    var sum = unit * state.set * (100 - off) / 100 + (text ? S.engraving : 0);
    out.textContent = "CHF " + sum.toFixed(2);
    $("ex-calc").textContent = fill(S.each, { n: String(state.set), c: String(unit) }) + (off ? ", " + fill(S.off, { p: String(off) }) : "");
    var tag = $("ex-engraved");
    tag.hidden = !text;
    tag.textContent = text ? fill(S.engraved, { text: text }) : "";
  }

  function draw() {
    var v = vars(), c = cats[state.cat];
    all("[data-t]").forEach(function (el) { el.textContent = fill(el.getAttribute("data-t"), v); });
    all("use[data-shape]").forEach(function (u) { u.setAttribute("href", "#p-" + c.items[Number(u.getAttribute("data-shape")) - 1][2]); });
    all("[data-look]").forEach(function (el) { el.setAttribute("data-look", state.look); });
    var h = $("mock-h");
    if (h) {
      h.textContent = "";
      (c.h.match(/[^.!?]+[.!?]?/g) || [c.h]).forEach(function (part) {          /* one sentence a line */
        var line = document.createElement("span");
        line.textContent = part.trim();
        if (line.textContent) { h.appendChild(line); h.appendChild(document.createTextNode(" ")); }
      });
    }
    if (mock) mock.setAttribute("aria-label", fill(S.aria, { name: v.name, cat: c.label, look: S.looks[state.look] }));
    total();
  }

  function swap() {
    if (!mock) return;
    mock.classList.add("is-built");
    mock.classList.remove("is-swap");
    void mock.offsetWidth;                       /* lets the short change animation start again */
    mock.classList.add("is-swap");
  }

  /* The brief takes the brand from the sketch for as long as nobody has typed another one into it. */
  var briefBrand = $("bf-brand"), carried = "";
  function carry() {
    if (!briefBrand) return;
    if (briefBrand.value === carried) { briefBrand.value = state.name.trim(); carried = briefBrand.value; }
  }

  /* ---- the views of the sketch: tabs of the small browser window */
  var tabs = all('.frame__tab[role="tab"]'), view = tabs.length ? tabs[0].getAttribute("data-view") : "";
  function show(name, focus) {
    view = name;
    tabs.forEach(function (tab) {
      var on = tab.getAttribute("data-view") === name, pane = $("view-" + tab.getAttribute("data-view"));
      tab.setAttribute("aria-selected", on ? "true" : "false");
      tab.tabIndex = on ? 0 : -1;
      pane.hidden = !on;
      pane.classList.toggle("is-in", on);
      if (on && focus) tab.focus();
    });
    var meta = S.views[name], more = $("sk-more");
    if (meta) {
      $("sk-caption").textContent = meta.caption;
      if (more) { more.textContent = meta.more; more.setAttribute("href", meta.href); }
    }
    if (name === "orders") run();
  }
  /* On a narrow screen the row of tabs scrolls; it fades at the right edge for as long as more follows. */
  var strip = document.querySelector(".frame__tabs");
  function more() { if (strip) strip.classList.toggle("is-more", strip.scrollWidth - strip.clientWidth - strip.scrollLeft > 4); }
  if (strip) { strip.addEventListener("scroll", more, { passive: true }); window.addEventListener("resize", more); }
  tabs.forEach(function (tab, i) {
    tab.addEventListener("click", function () {
      show(tab.getAttribute("data-view"));
      if (strip && strip.scrollWidth > strip.clientWidth) strip.scrollLeft = Math.max(0, tab.offsetLeft - (strip.clientWidth - tab.offsetWidth) / 2);
    });
    tab.addEventListener("keydown", function (ev) {
      var to = ev.key === "ArrowRight" ? i + 1 : ev.key === "ArrowLeft" ? i - 1 : ev.key === "Home" ? 0 : ev.key === "End" ? tabs.length - 1 : null;
      if (to === null) return;
      ev.preventDefault();
      show(tabs[(to + tabs.length) % tabs.length].getAttribute("data-view"), true);
    });
  });

  /* One order doing its own paperwork: the six jobs tick themselves off, one after the other. */
  var runTimer = 0;
  function run() {
    var list = $("run");
    if (!list) return;
    var items = all("li", list), done = list.parentNode.querySelector(".run__done"), i = 0;
    clearTimeout(runTimer);
    if (calm) { items.concat([done]).forEach(function (el) { el.classList.remove("is-wait"); }); return; }
    items.concat([done]).forEach(function (el) { el.classList.add("is-wait"); });
    (function next() {
      if (i < items.length) { runTimer = setTimeout(function () { items[i++].classList.remove("is-wait"); next(); }, i ? 420 : 500); }
      else runTimer = setTimeout(function () { done.classList.remove("is-wait"); }, 420);
    })();
  }
  if ($("run-again")) $("run-again").addEventListener("click", run);

  /* ---- the drawing of one routine (the workshop page) */
  var F = D.flow, flowForm = $("flow-form"), flowNow = null;
  function flowDraw(changed) {
    if (!F || !flowForm) return;
    if (!flowNow) {
      flowNow = { when: (flowForm.querySelector('input[name="when"]:checked') || {}).value, then: all('input[name="then"]:checked', flowForm).map(function (el) { return el.value; }) };
    } else if (changed && changed.name === "when") {
      flowNow.when = changed.value;
    } else if (changed) {
      var at = flowNow.then.indexOf(changed.value);
      if (changed.checked && at < 0) flowNow.then.push(changed.value);
      if (!changed.checked && at >= 0) flowNow.then.splice(at, 1);
    }
    all('input[name="then"]', flowForm).forEach(function (el) { el.disabled = !el.checked && flowNow.then.length >= 3; });
    var list = $("flow");
    list.textContent = "";
    function box(text, cls) { var li = document.createElement("li"); li.textContent = text; if (cls) li.className = cls; list.appendChild(li); }
    box(F.when[flowNow.when][0], "flow__when");
    flowNow.then.forEach(function (k) { box(F.then[k][0]); });
    box(F.end, "flow__end");
    var say = F.when[flowNow.when][1] + (flowNow.then.length ? ": " + flowNow.then.map(function (k) { return F.then[k][1]; }).join(", ") : "") + ".";
    $("flow-say").textContent = say;
    return say;
  }

  /* ---- the budget slider (the marketing page). The same rule as budget_plan() in build.py. */
  var B = D.budget, range = $("bd-range"), budgetNow = null;
  function plan(b) {
    var k = B.k;
    if (b <= 0) return { key: "free", fee: 0, ads: 0, rest: 0 };
    if (b < k.s) return { key: "save", fee: 0, ads: 0, rest: b, n: Math.ceil(k.piece / b) };
    if (b < k.s + k.adsMin) return { key: "s_noads", fee: k.s, ads: 0, rest: b - k.s };
    if (b < k.m + k.adsMin) return { key: "s_ads", fee: k.s, ads: b - k.s, rest: 0 };
    if (b <= k.m + k.cap) return { key: "m", fee: k.m, ads: b - k.m, rest: 0 };
    if (b < k.l + k.cap) return { key: "m_rest", fee: k.m, ads: k.cap, rest: b - k.m - k.cap };
    if (b <= k.l + k.pctFrom) return { key: "l", fee: k.l, ads: b - k.l, rest: 0 };
    var ads = Math.floor(b / (1 + k.pct / 100) / 10 + 0.5) * 10;
    return { key: "l_pct", fee: b - ads, ads: ads, rest: 0 };
  }
  function budgetDraw() {
    if (!B || !range) return;
    var b = B.stops[Number(range.value)], p = plan(b), text = B.plans[p.key];
    budgetNow = { b: b, key: p.key, name: text.name };
    $("bd-sum").textContent = money(b);
    range.setAttribute("aria-valuetext", money(b));
    $("bd-name").textContent = text.name;
    $("bd-zero").hidden = b !== 0;
    $("bd-bar").hidden = b === 0;
    ["fee", "ads", "rest"].forEach(function (key) {
      var line = $("bd-" + key);
      line.hidden = !p[key];
      line.querySelector("dd").textContent = money(p[key]);
      $("bd-bar").querySelector(".bar--" + key).style.flexGrow = p[key];
    });
    $("bd-rest").querySelector("span").textContent = p.key === "m_rest" ? B.rest : B.saved;
    var steps = $("bd-steps");
    steps.textContent = "";
    text.steps.forEach(function (s) {
      var li = document.createElement("li");
      li.textContent = fill(s, { a: num(p.ads), r: num(p.rest), n: String(p.n || ""), p: String(B.k.pct) });
      steps.appendChild(li);
    });
  }

  /* ---- everything a visitor changes in a sketch arrives here */
  function keep() { mem.set("sketch", { name: state.name, cat: state.cat, look: state.look }); }
  document.addEventListener("input", function (ev) {
    var t = ev.target, key = t.getAttribute ? t.getAttribute("data-sk") : null;
    if (t === range) { budgetDraw(); return; }
    if (!key) return;
    if (key === "name") { state.name = t.value; if (mock) mock.classList.add("is-built"); draw(); carry(); keep(); }
    else if (key === "cat" || key === "look") { state[key] = t.value; draw(); swap(); keep(); }
    else if (key === "set") { state.set = Number(t.value); total(); }
    else if (key === "engrave") { state.engrave = t.value; total(); }
    else if (key === "when" || key === "then") { flowDraw(t); }
  });

  /* ---- the ticks in the price lists and the receipt they collect in */
  var picks = (mem.get("picks", []) || []).filter(function (id) { return D.rows[id]; });
  var notes = mem.get("notes", {}) || {};
  function label(id) { var r = D.rows[id], f = D.fmt[r[2]]; return r[1] === null ? f : f.replace("{m}", money(r[1])); }

  function receipt() {
    var lines = $("rc-lines");
    if (!lines) return;
    var once = 0, month = 0, from = false;
    lines.textContent = "";
    picks.forEach(function (id) {
      var r = D.rows[id], li = document.createElement("li"), name = document.createElement("span"), cost = document.createElement("span"), x = document.createElement("button");
      name.textContent = r[0];
      cost.className = "receipt__price";
      cost.textContent = label(id);
      x.type = "button"; x.className = "receipt__x"; x.value = id; x.textContent = "×";
      x.setAttribute("aria-label", D.brief.remove.replace("{name}", r[0]));
      li.appendChild(name); li.appendChild(cost); li.appendChild(x);
      lines.appendChild(li);
      if (r[2] === "from" || r[2] === "fix") { once += r[1]; from = from || r[2] === "from"; }
      if (r[2] === "month") month += r[1];
    });
    $("rc-empty").hidden = picks.length > 0;
    $("rc-add").hidden = picks.indexOf($("rc-add").value) >= 0;
    $("rc-clear").hidden = picks.length === 0;
    $("rc-sums").hidden = !(once || month);
    $("rc-once").hidden = !once;
    $("rc-once").querySelector("dt").textContent = from ? D.brief.onceFrom : D.brief.once;
    $("rc-once").querySelector("dd").textContent = money(once);
    $("rc-month").hidden = !month;
    $("rc-month").querySelector("dd").textContent = money(month);
  }
  function sync() {
    all("input.pick").forEach(function (el) { el.checked = picks.indexOf(el.value) >= 0; });
    receipt();
    var cta = $("top-cta");
    if (cta) cta.textContent = picks.length ? D.ctaCount.replace("{n}", picks.length) : D.cta;
  }
  function pick(id, on) {
    var at = picks.indexOf(id);
    if (!D.rows[id]) return;
    if (on && at < 0) picks.push(id);
    if (!on && at >= 0) picks.splice(at, 1);
    mem.set("picks", picks);
    sync();
  }
  document.addEventListener("change", function (ev) {
    var t = ev.target;
    if (t.classList && t.classList.contains("pick")) pick(t.value, t.checked);
  });
  var box = $("receipt");
  if (box) {
    box.addEventListener("click", function (ev) {
      var t = ev.target;
      if (t.classList.contains("receipt__x") || t.id === "rc-add") pick(t.value, t.id === "rc-add");
      if (t.id === "rc-clear") { picks = []; notes = {}; mem.set("picks", picks); mem.set("notes", notes); sync(); }
    });
  }

  /* "Turn this into my brief": the sketch in front of the visitor goes onto the list. */
  function note(key, text) { notes[key] = text; mem.set("notes", notes); }
  if ($("sk-cta")) $("sk-cta").addEventListener("click", function () {
    var first = { shop: "shop_first", found: "mkt_plan", orders: "auto_list", extras: "code_sketch", month: "care_trial" }[view || ""];
    var only = all(".view");
    if (!first && only.length === 1) first = { "view-shop": "shop_first", "view-orders": "auto_list", "view-extras": "code_sketch", "view-month": "care_trial" }[only[0].id];
    if (first) pick(first, true);
    carry();
  });
  if ($("bd-cta")) $("bd-cta").addEventListener("click", function () {
    if (!budgetNow) return;
    note("budget", fill(B.line, { b: num(budgetNow.b), plan: budgetNow.name }));
    pick("mkt_plan", true);
    pick(B.pick[budgetNow.key], true);
  });
  if ($("flow-cta")) $("flow-cta").addEventListener("click", function () {
    note("flow", fill(F.line, { text: flowDraw() }));
    pick(F.pick, true);
    carry();
  });

  /* ---- the brief: the form becomes an email in the visitor's own mail program */
  var brief = $("brief-form"), status = $("brief-note"), copyBtn = $("brief-copy"), lastBrief = "";

  function briefText() {
    var L = D.brief.labels, f = new FormData(brief), lines = [];
    function add(name, value) { value = String(value || "").trim(); if (value) lines.push(name + ": " + value); }
    add(L.brand, f.get("brand"));
    add(L.sells, f.get("sells"));
    add(L.site, f.get("site"));
    if (picks.length) {
      lines.push(L.ticked + ":");
      picks.forEach(function (id) { lines.push("- " + D.rows[id][0] + " (" + label(id) + ")"); });
    }
    if (sketched()) add(L.sketch, sketchLine());
    Object.keys(notes).forEach(function (key) { if (notes[key]) lines.push(notes[key]); });
    add(L.email, f.get("email"));
    var own = String(f.get("notes") || "").trim();
    if (own) lines.push("", L.notes + ":", own);
    return lines.join("\n");
  }

  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text).catch(function () { return legacyCopy(text); });
    return Promise.resolve(legacyCopy(text));
  }
  function legacyCopy(text) {
    var area = document.createElement("textarea");
    area.value = text; area.setAttribute("readonly", ""); area.style.cssText = "position:fixed;left:-99rem;top:0";
    document.body.appendChild(area); area.select();
    try { document.execCommand("copy"); } catch (err) { /* nothing more to try */ }
    area.remove();
  }

  if (brief) {
    brief.addEventListener("submit", function (ev) {
      ev.preventDefault();
      if (!brief.reportValidity()) return;
      lastBrief = briefText();
      var brand = String(new FormData(brief).get("brand") || "").trim() || state.name.trim() || S.noname;
      if (D.mail) {
        window.location.href = "mailto:" + D.mail + "?subject=" + encodeURIComponent(D.brief.subject.replace("{brand}", brand)) + "&body=" + encodeURIComponent(lastBrief);
        status.textContent = D.brief.sent;
      } else {
        copy(lastBrief);
        status.textContent = D.brief.nomail;
      }
      copyBtn.hidden = false;
      copyBtn.textContent = D.brief.copy;
    });
    copyBtn.addEventListener("click", function () {
      copy(lastBrief || briefText());
      copyBtn.textContent = D.brief.copied;
    });
  }

  /* ---- the menu of the small screens closes when it has done its job */
  var menu = document.querySelector("details.menu");
  if (menu) {
    document.addEventListener("click", function (ev) { if (menu.open && (!menu.contains(ev.target) || ev.target.closest("a"))) menu.open = false; });
    document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && menu.open) { menu.open = false; menu.querySelector("summary").focus(); } });
  }

  /* ---- start: put what this browser remembers back into the page */
  all('[data-sk="name"]').forEach(function (el) { el.value = state.name; });
  ["cat", "look"].forEach(function (key) {
    var el = document.querySelector('input[data-sk="' + key + '"][value="' + state[key] + '"]');
    if (el) el.checked = true;
  });
  var setEl = document.querySelector('input[data-sk="set"]:checked'), engraveEl = document.querySelector('[data-sk="engrave"]');
  if (setEl) state.set = Number(setEl.value);
  if (engraveEl) state.engrave = engraveEl.value;
  if (mock) setTimeout(function () { mock.classList.add("is-built"); }, 1500);
  draw();
  more();
  carry();
  flowDraw();
  budgetDraw();
  sync();
  if (!tabs.length && $("run")) run();
})();
