const film = document.getElementById("film"), play = document.getElementById("play");
const steps = [...document.querySelectorAll(".steps button")];
document.querySelector(".jump").hidden = false; // the buttons need this script, so they only show with it

// Until someone plays the film, a silent clip under 5 seconds runs once when it scrolls into view.
const full = film.src;
if (!matchMedia("(prefers-reduced-motion: reduce)").matches && !navigator.connection?.saveData) {
  film.src = film.dataset.preview;
  film.muted = true;
  film.loop = film.controls = play.hidden = false;
  new IntersectionObserver(([e], seen) => {
    if (!e.isIntersecting) return;
    seen.disconnect();
    if (!play.hidden) film.play().catch(() => {}); // refused, for example to save battery: the picture and button stay
  }, { threshold: .3 }).observe(film);
}
function start(at, sound) {
  if (!play.hidden) {
    film.src = full;
    film.muted = !sound;
    film.loop = film.controls = play.hidden = true;
  }
  const jump = () => { film.currentTime = at; };
  if (film.readyState) jump(); else film.addEventListener("loadedmetadata", jump, { once: true });
  film.play().catch(() => {}); // a browser may refuse to start it; the controls still work
}
play.addEventListener("click", () => { start(0, true); film.focus({ preventScroll: true }); }); // the button is gone, so the keyboard moves to the film
for (const b of steps) b.addEventListener("click", () => {
  if (!film.currentTime) film.muted = true; // with reduced motion or data saving there is no Play button, so start() leaves the sound alone
  start(Number(b.dataset.at), false); // no surprise noise: the film's own volume button turns the sound on
  film.scrollIntoView({ block: "nearest", behavior: "instant" }); // on phones the buttons sit below the video
});
film.addEventListener("timeupdate", () => {
  if (!play.hidden) return; // the preview has its own times
  const now = steps.findLast(b => film.currentTime >= Number(b.dataset.at));
  for (const b of steps) b.setAttribute("aria-current", b === now);
});
