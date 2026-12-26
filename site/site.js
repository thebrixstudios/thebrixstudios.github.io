// The silent sneak peek, under 5 seconds, runs once when it scrolls into view. The whole film is on YouTube.
const film = document.getElementById("film");
if (!matchMedia("(prefers-reduced-motion: reduce)").matches && !navigator.connection?.saveData) {
  film.addEventListener("ended", () => film.load()); // back to the picture of the finished build
  new IntersectionObserver(([e], seen) => {
    if (!e.isIntersecting) return;
    seen.disconnect();
    film.play().catch(() => {}); // refused, for example to save battery: the picture and link stay
  }, { threshold: .3 }).observe(film);
}
