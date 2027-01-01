// The build as a 3D model to turn. Fetched only when somebody asks for it; model.bin comes from our own tools (model3d.py).
{
const button = document.querySelector(".three");
const VERTEX = `#version 300 es
in vec3 p, n; in float c; uniform mat4 m; uniform mat3 turn; uniform vec4 colours[32]; out vec3 normal; flat out vec4 colour;
void main() { gl_Position = m * vec4(p, 1); normal = turn * n; colour = colours[int(c)]; }`;
const PIECE = `#version 300 es
precision highp float; in vec3 normal; flat in vec4 colour; out vec4 o; // flat: rounding must not make a solid piece a little clear
void main() {
  vec3 n = normalize(normal) * (gl_FrontFacing ? 1. : -1.), key = normalize(vec3(-.45, .75, .65)), base = pow(colour.rgb, vec3(2.2));
  float shine = pow(max(dot(n, normalize(key + vec3(0, 0, 1))), 0.), 70.), rim = pow(1. - max(n.z, 0.), 4.);
  vec3 light = base * (mix(.3, .62, n.y * .5 + .5) + .85 * max(dot(n, key), 0.) + .22 * max(n.z, 0.)) + .08 * shine + .07 * rim;
  o = vec4(pow(light, vec3(1. / 2.2)), 1) * (colour.a < 1. ? min(1., colour.a * mix(1., .4, min(colour.r, min(colour.g, colour.b))) + .5 * shine + .3 * rim) : 1.); // clear pieces let more through than coloured ones
}`;
const EDGE = `#version 300 es
precision mediump float; out vec4 o; void main() { o = vec4(0, 0, 0, .34); }`;
const SHADOW = [`#version 300 es
in vec3 p; uniform mat4 m; uniform float low; out vec2 q; void main() { q = p.xy; gl_Position = m * vec4(p.x * 1.15, low, p.y * 1.15, 1); }`, `#version 300 es
precision mediump float; in vec2 q; out vec4 o; void main() { o = vec4(0, 0, 0, .34 * pow(max(0., 1. - length(q)), 1.3)); }`];

const unpack = async answer => {
  if (!answer.ok) throw Error(answer.status);
  const data = await new Response(answer.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer(), size = new DataView(data).getUint32(0, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, size))); let at = 4 + size;
  const bytes = n => new Uint8Array(data, (at += n) - n, n);
  const numbers = (n, size, Kind) => { const b = bytes(n * size), out = new Uint8Array(n * size); for (let s = 0; s < size; s++) for (let k = 0; k < n; k++) out[k * size + s] = b[s * n + k]; return new Kind(out.buffer); };
  const points = n => { const d = numbers(n * 3, 2, Int16Array), out = new Int16Array(n * 3); for (let a = 0; a < 3; a++) for (let k = 0, v = 0; k < n; k++) out[k * 3 + a] = v += d[a * n + k]; return out; };
  const places = points(head.vertices), flat = bytes(head.vertices * 3), rest = new Int8Array(head.vertices * 4), colour = bytes(head.vertices);
  for (let k = 0; k < head.vertices; k++) { for (let a = 0; a < 3; a++) rest[k * 4 + a] = flat[a * head.vertices + k]; rest[k * 4 + 3] = colour[k]; }
  const order = numbers(head.all, 4, Int32Array); for (let k = 1; k < order.length; k++) order[k] += order[k - 1];
  return { ...head, places, rest, order, lines: points(head.edges) };
};

const draw = (canvas, model, start, still, below) => {
  const gl = canvas.getContext("webgl2", { antialias: true, premultipliedAlpha: true });
  if (!gl) throw Error("This browser can't show 3D.");
  const program = (...parts) => {
    const p = gl.createProgram();
    parts.forEach((text, k) => { const s = gl.createShader(k ? gl.FRAGMENT_SHADER : gl.VERTEX_SHADER); gl.shaderSource(s, text); gl.compileShader(s); gl.attachShader(p, s); });
    gl.bindAttribLocation(p, 0, "p"); gl.bindAttribLocation(p, 1, "n"); gl.bindAttribLocation(p, 2, "c"); gl.linkProgram(p); return p;
  };
  const fill = (kind, data) => { gl.bindBuffer(kind, gl.createBuffer()); gl.bufferData(kind, data, gl.STATIC_DRAW); };
  const set = f => { const a = gl.createVertexArray(); gl.bindVertexArray(a); f(); gl.enableVertexAttribArray(0); return a; };
  const pieces = program(VERTEX, PIECE), edges = program(VERTEX, EDGE), shadow = program(...SHADOW), put = (p, name) => gl.getUniformLocation(p, name);
  const solid = set(() => {
    fill(gl.ARRAY_BUFFER, model.places); gl.vertexAttribPointer(0, 3, gl.SHORT, true, 6, 0);
    fill(gl.ARRAY_BUFFER, model.rest); gl.vertexAttribPointer(1, 3, gl.BYTE, true, 4, 0); gl.vertexAttribPointer(2, 1, gl.UNSIGNED_BYTE, false, 4, 3); gl.enableVertexAttribArray(1); gl.enableVertexAttribArray(2);
    fill(gl.ELEMENT_ARRAY_BUFFER, model.order);
  });
  const lines = set(() => { fill(gl.ARRAY_BUFFER, model.lines); gl.vertexAttribPointer(0, 3, gl.SHORT, true, 6, 0); });
  const floor = set(() => { fill(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0])); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); });
  gl.useProgram(pieces); gl.uniform4fv(put(pieces, "colours"), model.colours.flat());
  gl.enable(gl.DEPTH_TEST); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.polygonOffset(1, 1);

  const view = { side: start, up: .35, near: 1 }, hands = new Map(); let spin = !still, asked = false, before;
  const paint = now => {
    asked = false;
    if (!canvas.isConnected) return gl.getExtension("WEBGL_lose_context")?.loseContext();
    if (spin) { view.side += Math.min(50, now - (before ?? now)) * .0005; before = now; if (view.side > start + 2 * Math.PI) spin = false; else ask(); }
    const dots = Math.min(devicePixelRatio, 2), w = canvas.width = Math.round(canvas.clientWidth * dots), h = canvas.height = Math.round(canvas.clientHeight * dots);
    const open = .27, foot = below() * dots, size = Math.min(w, h - foot) / Math.tan(open), up = foot / h, lift = w < h ? 1 + .25 * Math.max(0, Math.min(1, view.up / .35)) : 1, far = 1.06 / Math.sin(open) / Math.min(3.5, view.near * lift); // the whole model fits above the buttons, however it is turned; an upright screen has room for more, seen from above
    const a = Math.cos(view.side), b = Math.sin(view.side), c = Math.cos(view.up), s = Math.sin(view.up), turn = [a, s * b, -c * b, 0, c, s, b, -s * a, c * a], z0 = Math.max(.02, far - 1.3), z1 = far + 2.3, q = (z0 + z1) / (z0 - z1), t = 2 * z0 * z1 / (z0 - z1);
    const m = []; for (let k = 0; k < 3; k++) { const [x, y, z] = turn.slice(k * 3); m.push(x * size / w, y * size / h - z * up, z * q, -z); } m.push(0, far * up, -far * q + t, far);
    gl.viewport(0, 0, w, h); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const use = (p, array) => { gl.useProgram(p); gl.bindVertexArray(array); gl.uniformMatrix4fv(put(p, "m"), false, m); };
    gl.enable(gl.BLEND); gl.depthMask(false);
    if (view.up > 0) { use(shadow, floor); gl.uniform1f(put(shadow, "low"), model.low); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
    gl.depthMask(true); gl.disable(gl.BLEND); use(pieces, solid); gl.uniformMatrix3fv(put(pieces, "turn"), false, turn);
    gl.enable(gl.POLYGON_OFFSET_FILL); gl.drawElements(gl.TRIANGLES, model.opaque, gl.UNSIGNED_INT, 0); gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.enable(gl.BLEND); gl.depthMask(false); use(edges, lines); gl.drawArrays(gl.LINES, 0, model.edges);
    use(pieces, solid); gl.drawElements(gl.TRIANGLES, model.all - model.opaque, gl.UNSIGNED_INT, model.opaque * 4); gl.depthMask(true);
  };
  const ask = () => { if (!asked) { asked = true; requestAnimationFrame(paint); } };
  const move = (side, up, near = 1) => { spin = false; canvas.parentNode.classList.add("used"); view.side += side; view.up = Math.max(-1.5, Math.min(1.5, view.up + up)); view.near = Math.max(.7, Math.min(3.5, view.near * near)); ask(); };
  const apart = () => { const [a, b] = hands.values(); return Math.hypot(a[0] - b[0], a[1] - b[1]); };
  canvas.addEventListener("pointerdown", e => { spin = false; canvas.setPointerCapture(e.pointerId); hands.set(e.pointerId, [e.clientX, e.clientY]); });
  canvas.addEventListener("pointermove", e => {
    const was = hands.get(e.pointerId); if (!was) return;
    const two = hands.size === 2 && apart(); hands.set(e.pointerId, [e.clientX, e.clientY]);
    if (two) move(0, 0, apart() / two); else if (hands.size === 1) move((e.clientX - was[0]) * .009, (e.clientY - was[1]) * .009);
  });
  for (const e of ["pointerup", "pointercancel"]) canvas.addEventListener(e, e => hands.delete(e.pointerId));
  canvas.addEventListener("wheel", e => { e.preventDefault(); move(0, 0, Math.exp(-Math.max(-60, Math.min(60, e.deltaY)) * .003)); }, { passive: false });
  new ResizeObserver(ask).observe(canvas); ask();
  return move;
};

const KEYS = { ArrowLeft: [-.2, 0], ArrowRight: [.2, 0], ArrowUp: [0, .15], ArrowDown: [0, -.15], "+": [0, 0, 1.2], "=": [0, 0, 1.2], "-": [0, 0, 1 / 1.2] };
button.hidden = !("DecompressionStream" in window && "WebGL2RenderingContext" in window);
button.addEventListener("click", async () => {
  const box = document.createElement("dialog"), name = document.querySelector("h1").textContent; box.className = "model"; box.ariaLabel = `${name} in 3D`;
  box.innerHTML = `<canvas tabindex="0" role="img"></canvas><p role="status">Loading the 3D model…</p><div class="turns"><button type="button" class="round" data-key="ArrowLeft" aria-label="Turn left"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m15 5-7 7 7 7"/></svg></button><button type="button" class="round" data-key="ArrowUp" aria-label="See it from higher up"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 15 7-7 7 7"/></svg></button><button type="button" class="round" data-key="-" aria-label="Zoom out"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14"/></svg></button><button type="button" class="round" data-key="+" aria-label="Zoom in"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></button><button type="button" class="round" data-key="ArrowDown" aria-label="See it from lower down"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 9 7 7 7-7"/></svg></button><button type="button" class="round" data-key="ArrowRight" aria-label="Turn right"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 5 7 7-7 7"/></svg></button></div><button type="button" class="round zoom" aria-label="Close"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>`;
  for (const b of box.querySelectorAll("button")) b.title = b.ariaLabel;
  const canvas = box.firstChild, say = box.querySelector("p"); canvas.ariaLabel = `${name} as a 3D model. The arrow keys turn it, plus and minus change its size.`;
  box.querySelector(".zoom").addEventListener("click", () => box.close()); box.addEventListener("close", () => { box.remove(); document.body.style.overflow = ""; button.focus({ preventScroll: true }); }); // Safari doesn't do that by itself after a tap
  canvas.addEventListener("webglcontextlost", () => box.close()); // a phone may take it away in the background; a new tap brings it back
  document.body.append(box); document.body.style.overflow = "hidden"; box.showModal();
  try {
    const model = await unpack(await fetch(button.dataset.model)); if (!box.open) return; // closed while it was loading
    const move = draw(canvas, model, button.dataset.side * Math.PI / 180, matchMedia("(prefers-reduced-motion: reduce)").matches, () => canvas.clientHeight - say.offsetTop);
    say.textContent = "Drag to turn it, pinch or scroll to zoom."; box.classList.add("ready");
    const key = k => KEYS[k] && (move(...KEYS[k]), true);
    box.addEventListener("keydown", e => { if (!e.ctrlKey && !e.metaKey && !e.altKey && key(e.key)) e.preventDefault(); });
    box.addEventListener("click", e => { const b = e.target.closest("[data-key]"); if (b) key(b.dataset.key); });
  } catch (e) { say.textContent = e.message.includes("3D") ? e.message : "Unable to load the 3D model. Check your connection, then open it again."; }
});
}
