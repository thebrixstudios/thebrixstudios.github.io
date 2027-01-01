// Search, level, category and order of the list of builds. Everything happens on this page; nothing typed here is sent anywhere else.
const list = document.querySelector(".cards"), items = [...list.children], words = document.getElementById("q"), sort = document.getElementById("sort");
const wish = new URLSearchParams(location.search);
words.value = wish.get("q") ?? "";
const first = document.getElementById(wish.get("category") ?? "");
if (first?.name === "category") first.checked = true;
const rank = document.getElementById(wish.get("level") ?? "");
if (rank?.name === "level") rank.checked = true;
if (["few", "many"].includes(wish.get("sort"))) sort.value = wish.get("sort");
const plain = t => " " + t.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim(), found = new Map(items.map(i => [i, plain(i.dataset.find)]));
const picked = name => document.querySelector(`[name=${name}]:checked`);
const draw = () => {
  const level = picked("level").value, kind = picked("category"), ask = plain(words.value).split(" ").filter(Boolean), odd = words.value.trim() && !ask.length; // only signs: nothing has that name
  let n = 0;
  for (const i of items) {
    const has = i.dataset.in.split(" ");
    i.hidden = odd || !((level === "All" || has.includes(level)) && (kind.value === "any" || has.includes(kind.value)) && (ask.every(w => found.get(i).includes(" " + w)) || found.get(i).includes(" " + ask.join(""))));
    n += !i.hidden;
  }
  list.append(...[...items].sort((a, b) => (b.dataset.pieces - a.dataset.pieces) * { new: 0, few: -1, many: 1 }[sort.value]));
  document.getElementById("count").textContent = `${n} build${n === 1 ? "" : "s"}` + (kind.value === "any" ? "" : ` in ${kind.parentNode.textContent}`) + (ask.length || odd ? ` for \u201c${words.value.trim()}\u201d` : "");
  document.getElementById("none").hidden = n > 0;
  const now = new URLSearchParams();
  if (ask.length || odd) now.set("q", words.value.trim());
  if (kind.value !== "any") now.set("category", kind.value);
  if (level !== "All") now.set("level", level);
  if (sort.value !== "new") now.set("sort", sort.value);
  try { history.replaceState(null, "", location.pathname + (now.size ? "?" + now : "")); } catch {} // Safari stops after 100 in 10 seconds
};
for (const e of [...document.querySelectorAll(".pick"), sort]) e.addEventListener("change", draw);
words.addEventListener("input", draw);
words.form.addEventListener("submit", e => { e.preventDefault(); list.scrollIntoView({ block: "nearest" }); });
draw();
addEventListener("pageshow", draw); // after Back the browser sets the buttons again by itself
