// The silent sneak peek, under 5 seconds, runs once when it scrolls into view. The whole film is on YouTube.
const film = document.getElementById("film");
if (film) new IntersectionObserver(([e], seen) => { if (e.isIntersecting) { seen.disconnect(); film.poster = film.dataset.poster; } }, { rootMargin: "400px" }).observe(film);
if (film && !matchMedia("(prefers-reduced-motion: reduce)").matches && !navigator.connection?.saveData) {
  film.addEventListener("ended", () => film.load()); // back to the picture of the finished build
  new IntersectionObserver(([e], seen) => {
    if (!e.isIntersecting) return;
    seen.disconnect();
    film.play().catch(() => {}); // refused, for example to save battery: the picture and link stay
  }, { threshold: .3 }).observe(film);
} else if (film && !film.closest(".wall")) film.controls = true; // less movement or less data wished: only on a tap; the small one on the home page stays a picture

// The phone menu closes on a tap beside it and on Escape.
const menu = document.querySelector(".menu");
addEventListener("click", e => { if (!menu.contains(e.target)) menu.open = false; });
addEventListener("keydown", e => { if (e.key === "Escape" && menu.open) { menu.open = false; menu.firstElementChild.focus(); } });

// A link to one question opens it.
const unfold = () => { const q = document.getElementById(location.hash.slice(1)); if (q?.matches("details")) { q.open = true; q.scrollIntoView(); } };
addEventListener("hashchange", unfold); unfold();
document.querySelectorAll('a[href$="#moc"]').forEach(a => a.addEventListener("click", () => setTimeout(unfold)));

// The other pictures of a build on its card: swiped on a phone, with two arrows under a mouse. They load when they are first needed.
const mouse = matchMedia("(hover: hover)").matches;
for (const a of document.querySelectorAll(".shots[data-more]")) {
  const first = a.firstElementChild, dots = document.createElement("span"), files = a.dataset.more.split(" ").filter(Boolean);
  if (!files.length) continue;
  dots.className = "dots"; dots.ariaHidden = "true"; dots.innerHTML = "<i class=on></i>" + "<i></i>".repeat(files.length); a.after(dots);
  const rest = files.map(f => { const d = first.cloneNode(true), i = d.firstElementChild; i.removeAttribute("src"); i.removeAttribute("srcset"); i.alt = ""; i.dataset.src = a.getAttribute("href") + f; a.append(d); return i; });
  a.parentNode.addEventListener(mouse ? "pointerenter" : "touchstart", () => rest.forEach(i => { i.src = i.dataset.src; }), { once: true, passive: true });
  const at = () => Math.round(a.scrollLeft / a.clientWidth);
  a.addEventListener("scroll", () => dots.querySelectorAll("i").forEach((d, k) => d.classList.toggle("on", k === at())), { passive: true });
  if (mouse) for (const [way, path] of [[-1, "m15 5-7 7 7 7"], [1, "m9 5 7 7-7 7"]]) { // the build's own page has the same pictures with buttons for the keyboard
    const b = document.createElement("button"); b.type = "button"; b.tabIndex = -1; b.addEventListener("mousedown", e => e.preventDefault()); /* keeps the focus out: screen readers don't see these */ b.innerHTML = `<svg viewBox="0 0 24 24"><path d="${path}"/></svg>`;
    b.addEventListener("click", () => a.scrollTo({ left: (at() + way + files.length + 1) % (files.length + 1) * a.clientWidth, behavior: "instant" })); dots.append(b);
  }
}
