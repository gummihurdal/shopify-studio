/* Vorab: the shop sketch and the brief. No library, nothing leaves the browser. */
(function () {
  "use strict";
  var dataEl = document.getElementById("site-data");
  if (!dataEl) return;
  var D = JSON.parse(dataEl.textContent);
  function $(id) { return document.getElementById(id); }

  /* ---- the sketch: three choices redraw the small shop */
  var mock = $("mock"), form = $("sketch-form");
  var state = { name: "", cat: D.sketch.cat, look: D.sketch.look };
  var cats = {};
  D.sketch.cats.forEach(function (c) { cats[c.id] = c; });

  function shown() { return state.name.trim() || D.sketch.noname; }
  function sketchLine() { return cats[state.cat].label + ", " + D.sketch.looks[state.look]; }

  function draw() {
    var c = cats[state.cat], name = shown();
    $("mock-brand").textContent = name;
    $("sk-tab").textContent = name;
    var h = $("mock-h");
    h.textContent = "";
    (c.h.match(/[^.!?]+[.!?]?/g) || [c.h]).forEach(function (part) {            /* one sentence a line */
      var line = document.createElement("span");
      line.textContent = part.trim();
      if (line.textContent) { h.appendChild(line); h.appendChild(document.createTextNode(" ")); }
    });
    mock.setAttribute("data-look", state.look);
    var cards = mock.querySelectorAll(".mock__card");
    c.items.forEach(function (item, i) {
      if (!cards[i]) return;
      cards[i].querySelector("use").setAttribute("href", "#p-" + item[2]);
      cards[i].querySelector(".mock__pname").textContent = item[0];
      cards[i].querySelector(".mock__price").textContent = "CHF " + item[1];
    });
    mock.setAttribute("aria-label", D.sketch.aria.replace("{name}", name).replace("{cat}", c.label).replace("{look}", D.sketch.looks[state.look]));
  }

  function swap() {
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

  if (mock && form) {
    setTimeout(function () { mock.classList.add("is-built"); }, 1500);
    form.addEventListener("input", function (ev) {
      var t = ev.target;
      if (t.name === "name") { state.name = t.value; mock.classList.add("is-built"); draw(); carry(); return; }
      if (t.name === "cat" || t.name === "look") { state[t.name] = t.value; draw(); swap(); }
    });
    var typed = form.elements.name.value;         /* a browser may restore the field after a reload */
    if (typed) { state.name = typed; }
    ["cat", "look"].forEach(function (key) {
      var picked = form.querySelector('input[name="' + key + '"]:checked');
      if (picked) state[key] = picked.value;
    });
    draw(); carry();
  }

  /* ---- the brief: the form becomes an email in the visitor's own mail program */
  var brief = $("brief-form"), note = $("brief-note"), copyBtn = $("brief-copy"), lastBrief = "";

  function briefText() {
    var L = D.brief.labels, f = new FormData(brief), lines = [];
    function add(label, value) { value = String(value || "").trim(); if (value) lines.push(label + ": " + value); }
    add(L.brand, f.get("brand"));
    add(L.sells, f.get("sells"));
    add(L.site, f.get("site"));
    add(L.want, D.brief.want[f.get("want")]);
    if (mock) add(L.sketch, sketchLine());
    add(L.email, f.get("email"));
    var notes = String(f.get("notes") || "").trim();
    if (notes) lines.push("", L.notes + ":", notes);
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
      var brand = String(new FormData(brief).get("brand") || "").trim() || shown();
      if (D.mail) {
        window.location.href = "mailto:" + D.mail + "?subject=" + encodeURIComponent(D.brief.subject.replace("{brand}", brand)) + "&body=" + encodeURIComponent(lastBrief);
        note.textContent = D.brief.sent;
      } else {
        copy(lastBrief);
        note.textContent = D.brief.nomail;
      }
      copyBtn.hidden = false;
      copyBtn.textContent = D.brief.copy;
    });
    copyBtn.addEventListener("click", function () {
      copy(lastBrief || briefText());
      copyBtn.textContent = D.brief.copied;
    });
  }
})();
