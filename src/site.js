// Kontor Studio: phone menu, the order example and the inquiry form.
// Nothing is sent anywhere: the form prepares an email for the visitor's own mail program.
(() => {
  const btn = document.getElementById("menu-btn"), menu = document.getElementById("menu");
  if (btn && menu) btn.addEventListener("click", () => {
    menu.hidden = !menu.hidden;
    btn.setAttribute("aria-expanded", String(!menu.hidden));
  });

  // the order example: the six tasks tick off one by one, then start again
  const tasks = [...document.querySelectorAll(".order-demo .task")];
  if (tasks.length) {
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let step = still ? tasks.length : 0;
    const paint = () => tasks.forEach((t, i) => t.classList.toggle("is-complete", step > i));
    paint();
    if (!still) setInterval(() => { step = step >= 10 ? 0 : step + 1; paint(); }, 500);
  }

  const form = document.getElementById("brief");
  if (!form) return;
  const de = document.documentElement.lang.startsWith("de");
  const err = document.getElementById("brief-error"), note = document.getElementById("brief-note");
  const mail = document.getElementById("brief-mail"), copy = document.getElementById("brief-copy");
  let text = "";
  form.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const f = new FormData(form);
    const name = String(f.get("name") || "").trim(), email = String(f.get("email") || "").trim(), msg = String(f.get("message") || "").trim();
    if (!name || !msg || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      err.textContent = err.dataset.msg; err.hidden = false; note.hidden = true; return;
    }
    err.hidden = true;
    text = `${name}\n${email}\n${f.get("project")}\n\n${msg}`;
    const subject = de ? "Projektanfrage — Kontor Studio" : "Project inquiry — Kontor Studio";
    mail.href = `mailto:${form.dataset.email}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(text)}`;
    note.hidden = false;
  });
  copy.addEventListener("click", async () => {
    const label = copy.querySelector("span");
    try { await navigator.clipboard.writeText(text); label.textContent = copy.dataset.done; }
    catch { err.textContent = copy.dataset.fail; err.hidden = false; }
  });
})();
