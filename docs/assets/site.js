// Kontor Studio: phone menu, gentle reveal of the work pictures, and the inquiry form.
// Nothing is sent anywhere: the form prepares an email for the visitor's own mail program.
(() => {
  const btn = document.getElementById("menu-btn"), menu = document.getElementById("menu");
  if (btn && menu) {
    const set = (open) => {
      menu.hidden = !open;
      btn.setAttribute("aria-expanded", String(open));
      document.documentElement.style.overflow = open ? "hidden" : "";
    };
    btn.addEventListener("click", () => set(menu.hidden));
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && !menu.hidden) { set(false); btn.focus(); }
    });
    matchMedia("(min-width: 1101px)").addEventListener("change", (m) => { if (m.matches) set(false); });
  }

  // reveal: pictures fade in once when they come into view
  const items = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    const io = new IntersectionObserver((es) => es.forEach((en) => {
      if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
    }), { rootMargin: "0px 0px -8% 0px" });
    items.forEach((el) => io.observe(el));
  } else items.forEach((el) => el.classList.add("in"));

  const form = document.getElementById("brief");
  if (!form) return;
  const de = document.documentElement.lang.startsWith("de");
  const err = document.getElementById("brief-error"), note = document.getElementById("brief-note");
  const mail = document.getElementById("brief-mail"), copy = document.getElementById("brief-copy");
  let text = "";
  form.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const f = new FormData(form);
    const v = (k) => String(f.get(k) || "").trim();
    const name = v("name"), email = v("email"), msg = v("message"), company = v("company");
    if (!name || !msg || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      err.textContent = err.dataset.msg; err.hidden = false; note.hidden = true;
      form.querySelector(!name ? '[name="name"]' : !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? '[name="email"]' : '[name="message"]').focus();
      return;
    }
    err.hidden = true;
    const project = v("project") || (de ? "Etwas anderes" : "Something else");
    text = [name, company, email, project].filter(Boolean).join("\n") + "\n\n" + msg;
    const subject = (de ? "Anfrage: " : "Inquiry: ") + project + " — Kontor Studio";
    mail.href = `mailto:${form.dataset.email}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(text)}`;
    note.hidden = false;
    mail.focus();
  });
  copy.addEventListener("click", async () => {
    const label = copy.querySelector("span");
    try { await navigator.clipboard.writeText(text); label.textContent = copy.dataset.done; }
    catch { err.textContent = copy.dataset.fail; err.hidden = false; }
  });
})();
