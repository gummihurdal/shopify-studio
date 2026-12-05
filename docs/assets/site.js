// Kontor Studio: the phone menu and the brief form. Nothing is sent anywhere until the visitor sends the mail.
(() => {
  const btn = document.getElementById("menu-btn"), menu = document.getElementById("menu");
  if (btn && menu) {
    btn.addEventListener("click", () => {
      const open = menu.hidden;
      menu.hidden = !open;
      btn.setAttribute("aria-expanded", String(open));
      btn.textContent = open ? btn.dataset.close : btn.dataset.open;
    });
  }

  const de = document.documentElement.lang === "de";
  const form = document.getElementById("brief");
  if (!form) return;
  const press = (b, on) => b.setAttribute("aria-pressed", on ? "true" : "false");
  form.querySelectorAll("[data-look]").forEach((b) => b.addEventListener("click", () => {
    form.querySelectorAll("[data-look]").forEach((x) => press(x, x === b));
  }));
  form.querySelectorAll("[data-pick]").forEach((b) => b.addEventListener("click", () => press(b, b.getAttribute("aria-pressed") !== "true")));

  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const f = new FormData(form);
    const look = form.querySelector('[data-look][aria-pressed="true"]')?.dataset.look || "";
    const picked = [...form.querySelectorAll('[data-pick][aria-pressed="true"]')].map((b) => b.dataset.pick);
    const body = de
      ? `Marke: ${f.get("brand")}\nVerkauft: ${f.get("sells")}\nStil: ${look}\nInteresse an: ${picked.join(", ")}\n\n${f.get("notes") || ""}`
      : `Brand: ${f.get("brand")}\nSells: ${f.get("sells")}\nLook: ${look}\nInterested in: ${picked.join(", ")}\n\n${f.get("notes") || ""}`;
    const to = form.dataset.email;
    if (to) {
      window.location.href = `mailto:${to}?subject=${encodeURIComponent((de ? "Anfrage: " : "Brief: ") + f.get("brand"))}&body=${encodeURIComponent(body)}`;
      return;
    }
    // Preview: no contact address yet, so the brief is copied for the visitor instead of mailed.
    const note = document.getElementById("brief-note");
    try { await navigator.clipboard.writeText(body); note.textContent = de ? "Ihre Anfrage ist kopiert. Die Adresse des Studios folgt in Kürze." : "Your brief is copied. The studio's address follows soon."; }
    catch { note.textContent = de ? "Die Adresse des Studios folgt in Kürze. Bitte bewahren Sie eine Kopie Ihrer Anfrage auf." : "The studio's address follows soon. Please keep a copy of your brief."; }
    note.hidden = false;
  });
})();
