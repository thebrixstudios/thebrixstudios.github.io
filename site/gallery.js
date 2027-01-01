// The pictures of the build: small ones and arrows bring up a large one, and the lens shows it over the whole window.
{ // its names stay apart from those of steps.js
const views = document.querySelector(".views"), thumbs = [...document.querySelectorAll(".thumbs button")];
let chosen = 0, hand = false, still;
const at = () => Math.round(views.scrollLeft / views.clientWidth);
const to = k => { hand = false; chosen = (k + thumbs.length) % thumbs.length; views.scrollTo({ left: chosen * views.clientWidth, behavior: "instant" }); };
thumbs.forEach((b, k) => b.addEventListener("click", () => to(k)));
document.querySelector(".back").addEventListener("click", () => to(at() - 1));
document.querySelector(".next").addEventListener("click", () => to(at() + 1));
new ResizeObserver(() => to(chosen)).observe(views); // the same picture after the window changed
for (const e of ["touchmove", "wheel", "keydown"]) views.addEventListener(e, () => { hand = true; }, { passive: true });
views.addEventListener("scroll", () => {
  clearTimeout(still);
  still = setTimeout(() => { if (!hand && at() !== chosen) to(chosen); hand = false; }, 200);
  if (hand) chosen = at();
  thumbs.forEach((b, k) => b.setAttribute("aria-current", k === chosen));
});
document.querySelector(".zoom").addEventListener("click", () => {
  const box = document.createElement("dialog"), close = document.createElement("button");
  box.ariaLabel = "Larger picture"; close.className = "round zoom"; close.ariaLabel = "Close"; close.textContent = "\u00d7";
  box.append(views.children[at()].cloneNode(true), close);
  box.addEventListener("click", e => { if (e.detail < 2) box.close(); }); // anywhere, also beside the picture
  box.addEventListener("close", () => { box.remove(); document.querySelector(".zoom").focus({ preventScroll: true }); }); // Safari doesn't do that by itself after a tap
  document.body.append(box); box.showModal();
});
}
