// The building steps: a strip of pictures with one bar for all of them. Without this, the strip can still be swiped and shows its words.
const strip = document.querySelector(".pages"), pages = [...strip.children], slide = document.getElementById("slide"), say = document.getElementById("say");
const prev = document.getElementById("prev"), next = document.getElementById("next"), at = document.getElementById("at"), kept = "page of " + location.pathname;
const stored = () => { try { return sessionStorage.getItem(kept); } catch { return null; } }; // only in this tab, and gone when it is closed
const called = id => pages.find(p => p.id === id);
let now, still, hand = false;
const go = behavior => strip.scrollTo({ left: now.offsetLeft - pages[0].offsetLeft, behavior });
const show = (page, quiet) => {
  if (page === now) return;
  now = page;
  const k = pages.indexOf(now), held = document.activeElement;
  if (!quiet) { try { history.replaceState(history.state, "", "#" + now.id); } catch {} try { sessionStorage.setItem(kept, now.id); } catch {} }
  pages.forEach((p, i) => { p.inert = p !== now; if (Math.abs(i - k) < 2) p.querySelector("img").loading = "eager"; });
  slide.value = k + 1;
  slide.setAttribute("aria-valuetext", `Page ${k + 1} of ${pages.length}`);
  at.lastElementChild.innerHTML = `<b>Page ${k + 1}</b> of ${pages.length}`;
  prev.disabled = k === 0; next.disabled = k === pages.length - 1;
  if (held === prev && prev.disabled) next.focus({ preventScroll: true }); else if (held === next && next.disabled) prev.focus({ preventScroll: true });
  say.replaceChildren(...now.querySelector(".do").cloneNode(true).childNodes);
};
const step = way => { if (!pages[pages.indexOf(now) + way]) return; hand = false; show(pages[pages.indexOf(now) + way]); go(matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"); };
prev.addEventListener("click", () => step(-1));
next.addEventListener("click", () => step(1));
strip.addEventListener("keydown", e => { const way = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (way) { e.preventDefault(); step(way); } });
slide.addEventListener("input", () => { show(pages[slide.value - 1]); go("instant"); });
// Only a hand may change the page by moving the strip. When the browser moves it (a turned phone, another window size), it is put back.
const settle = () => {
  clearTimeout(still);
  still = setTimeout(() => {
    if (hand) { hand = false; show(pages[Math.round(strip.scrollLeft / (pages[1].offsetLeft - pages[0].offsetLeft))] ?? now); } // none: pulled past the first or last page
    else if (Math.abs(strip.scrollLeft - now.offsetLeft + pages[0].offsetLeft) > 2) go("instant");
  }, 150);
};
for (const e of ["touchmove", "wheel"]) strip.addEventListener(e, () => { hand = true; settle(); }, { passive: true });
show(called(location.hash.slice(1)) ?? called(stored()) ?? pages[0], true);
strip.addEventListener("scroll", settle);
new ResizeObserver(() => { hand = false; go("instant"); settle(); }).observe(strip);
addEventListener("hashchange", () => { const p = called(location.hash.slice(1)); if (p) { show(p); go("instant"); } });

// All pages at a glance.
at.addEventListener("click", () => {
  const box = document.createElement("dialog"); box.className = "over"; box.ariaLabel = "All pages";
  box.innerHTML = `<div class="top"><h2>All ${pages.length} pages</h2><button type="button" class="round" aria-label="Close"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div><ul>` + pages.map((p, k) => `<li><button type="button" aria-current="${p === now}" aria-label="Page ${k + 1}"><img src="small-${k + 1}.webp" width="240" height="172" alt="" loading="lazy">${k + 1}</button></li>`).join("") + "</ul>";
  box.addEventListener("click", e => {
    if (e.detail > 1) return; // the second tap of a double one that opened this
    const li = e.target.closest("li");
    if (li) { show(pages[[...li.parentNode.children].indexOf(li)]); go("instant"); }
    if (li || e.target === box || e.target.closest(".round")) box.close();
  });
  box.addEventListener("close", () => { box.remove(); at.focus({ preventScroll: true }); }); // Safari doesn't do that by itself after a tap
  document.body.append(box); box.showModal(); box.querySelector("[aria-current=true]").focus();
});

// The steps over the whole window. Not the browser's own full screen: an iPhone only has that for videos.
const steps = document.getElementById("steps"), big = document.getElementById("big"), grow = big.innerHTML;
const isBig = () => steps.classList.contains("big");
let closing = false, closed = -1e3, spot = [0, 0];
const close = () => { if (!closing) { closing = true; history.back(); } }; // once, also after a double click
const size = on => {
  steps.classList.toggle("big", on);
  document.body.style.overflow = on ? "hidden" : "";
  big.innerHTML = on ? '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>' : grow;
  big.ariaLabel = on ? "Close full screen" : "Full screen";
  for (const e of [...document.body.children, ...steps.parentNode.children]) if (!e.contains(steps)) e.inert = on;
};
// It gets its own place in the history, so that a phone's Back button closes it and doesn't leave the page.
big.addEventListener("click", () => {
  if (isBig()) return close();
  history.scrollRestoration = "manual";
  history.pushState({ big: true }, "", "#" + now.id);
  size(true);
});
// In full screen a swipe below the picture turns the page too. Not from the window's edge: that is the phone's own Back.
let from;
steps.addEventListener("touchstart", e => { const t = e.touches[0]; from = isBig() && e.touches.length === 1 && t.clientX > 24 && t.clientX < innerWidth - 24 && !e.target.closest(".pages, .ctrl") ? t : null; }, { passive: true });
steps.addEventListener("touchend", e => { if (!from) return; const x = e.changedTouches[0].clientX - from.clientX, y = e.changedTouches[0].clientY - from.clientY; from = null; if (Math.abs(x) > 40 && Math.abs(x) > 1.5 * Math.abs(y)) step(x < 0 ? 1 : -1); });
addEventListener("keydown", e => { if (e.key === "Escape" && isBig() && !document.querySelector("dialog[open]")) close(); });
addEventListener("click", e => { const same = Math.hypot(e.clientX - spot[0], e.clientY - spot[1]) < 40; spot = [e.clientX, e.clientY]; if (e.target.closest("dialog")) closed = performance.now(); else if (e.detail && same && performance.now() - closed < 400) { e.preventDefault(); e.stopPropagation(); } }, true); // the second tap of a double one would hit what lies behind
addEventListener("popstate", () => {
  const on = !!history.state?.big;
  closing = false;
  if (on === isBig()) return;
  size(on);
  if (on) return;
  closed = performance.now();
  history.replaceState(null, "", "#" + now.id);
  setTimeout(() => { history.scrollRestoration = "auto"; }, 500); // at once, and the browser would still move the page
  document.getElementById("viewer").scrollIntoView({ behavior: "instant" });
});
if (history.state?.big) size(true); // loaded again in the middle of it

// The parts list: sorted, colours apart or together, and the first 18 until somebody asks for all.
const list = document.querySelector(".parts"), all = document.querySelector(".all"), by = document.getElementById("by"), group = document.getElementById("group"), apart = document.getElementById("apart");
const tiles = [...list.children]; let every = false;
const draw = () => {
  const together = group.ariaPressed === "true", count = li => together ? tiles.reduce((n, t) => n + (t.dataset.p === li.dataset.p ? +t.dataset.q : 0), 0) : +li.dataset.q;
  const colour = li => together && tiles.some(t => t.dataset.p === li.dataset.p && t.dataset.c !== li.dataset.c) ? "Several colours" : li.dataset.c;
  const some = tiles.filter((li, i) => !together || tiles.findIndex(t => t.dataset.p === li.dataset.p) === i);
  some.sort((a, b) => (by.value === "c" ? colour(a).localeCompare(colour(b)) : 0) || count(b) - count(a));
  for (const li of some) {
    li.querySelector("b").textContent = "x" + count(li);
    li.querySelector(".col").textContent = colour(li);
  }
  list.replaceChildren(...some);
  all.hidden = every || some.length <= 18;
  list.classList.toggle("few", !all.hidden);
  all.textContent = `Show all ${some.length} parts`;
};
for (const b of [group, apart]) b.addEventListener("click", () => { group.ariaPressed = String(b === group); apart.ariaPressed = String(b === apart); draw(); });
by.addEventListener("change", draw);
all.addEventListener("click", () => { every = true; draw(); list.children[18].tabIndex = -1; list.children[18].focus(); });
draw();

// The parts list for BrickLink. Given as a promise, because Safari only copies straight from the tap.
const copy = document.getElementById("copy"), copied = document.getElementById("copied");
copy.hidden = !(navigator.clipboard && "ClipboardItem" in window);
copy.addEventListener("click", async () => {
  const text = fetch("parts-bricklink.xml").then(r => { if (!r.ok) throw Error(r.status); return r.text(); }).then(t => new Blob([t], { type: "text/plain" }));
  try { await navigator.clipboard.write([new ClipboardItem({ "text/plain": text })]); copied.textContent = "Copied. Now paste it on BrickLink's upload page."; }
  catch { copied.textContent = "Unable to copy the list. Save it as a file, open that and copy the text."; }
});
