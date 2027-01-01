// The product page that page.py writes. Data comes from <script id=data>, the meshes from <script id=mesh> (gzip, base64).
(async () => {
const D = JSON.parse(document.getElementById("data").textContent), T = THREE, $ = s => document.querySelector(s);
const view = $("#view"), stage = $("#stage"), story = $("#story"), box = $("#labels"), steps = [...document.querySelectorAll(".step")];
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, V = a => new T.Vector3(...a);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = x => (x = clamp(x), x * x * x * (x * (6 * x - 15) + 10)), mix = (a, b, t) => a + (b - a) * t;

// the big name behind the product fills the width
const name = $("#name span"), big = () => { name.style.fontSize = "100px"; name.style.fontSize = Math.min(100 * innerWidth * .97 / name.offsetWidth, innerHeight * .62) + "px"; };
await document.fonts.ready; big();

let gl;
try { gl = new T.WebGLRenderer({canvas: view, antialias: true, alpha: true}); } catch { view.hidden = true; $("#poster").style.display = "block"; return; }
gl.toneMapping = T.NeutralToneMapping; gl.toneMappingExposure = 1.02; gl.shadowMap.enabled = true; gl.shadowMap.type = T.VSMShadowMap;
const scene = new T.Scene(), cam = new T.PerspectiveCamera(20, 1, 1, 1e5), root = new T.Group(); cam.up.set(0, 0, 1); scene.add(root);

// meshes
const raw = Uint8Array.from(atob($("#mesh").textContent.trim()), c => c.charCodeAt(0));
const buf = await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
const lo = V(D.mesh.lo), P = new Uint16Array(buf, 0, D.mesh.verts * 3), I = new Uint32Array(buf, D.mesh.index, D.mesh.tris * 3), N = new Int8Array(buf, D.mesh.normals, D.mesh.verts * 3);
const KIND = {"matte print": [.62, 0, 0], "satin plastic": [.44, 0, .08], "gloss plastic": [.1, 0, 1], "powder coat": [.55, 0, .1], anodised: [.36, .85, 0], "bare metal": [.24, 1, 0], wood: [.6, 0, 0], rubber: [.85, 0, 0], fabric: [.95, 0, 0]};
const skins = {}; for (const [k, s] of Object.entries(D.surfaces)) { const [r, m, c] = KIND[s.kind] || KIND["matte print"]; skins[k] = new T.MeshPhysicalMaterial({color: s.color, roughness: r, metalness: m, clearcoat: c, clearcoatRoughness: .3, envMapIntensity: 1}); }
const parts = D.parts.map(p => {
  const pos = new Float32Array(p.nv * 3), g = new T.BufferGeometry(), at = new T.Vector3(...p.lo.map((v, i) => (v + p.hi[i]) / 2));
  for (let i = 0; i < p.nv; i++) for (let k = 0; k < 3; k++) pos[i * 3 + k] = lo.getComponent(k) + P[(p.v + i) * 3 + k] * D.mesh.step;
  g.setAttribute("position", new T.BufferAttribute(pos, 3)); g.setAttribute("normal", new T.BufferAttribute(N.slice(p.v * 3, (p.v + p.nv) * 3), 3, true)); g.setIndex(new T.BufferAttribute(I.slice(p.i, p.i + p.ni), 1));
  const mesh = new T.Mesh(g, skins[p.skin]), hold = new T.Group(); mesh.castShadow = mesh.receiveShadow = true; hold.add(mesh); root.add(hold);
  const turn = D.turn.find(t => t.parts.includes(p.id));
  if (turn) { const c = V(turn.at); mesh.position.copy(c).negate(); const spin = new T.Group(); spin.position.copy(c); hold.remove(mesh); spin.add(mesh); hold.add(spin); p.spin = spin; p.axis = V(turn.axis).normalize(); p.speed = turn.speed; }
  return Object.assign(p, {mesh, hold, at, move: V(p.move), a: V(p.lo), b: V(p.hi)}); });
const far = Math.max(1e-6, ...parts.map(p => p.move.length())), whole = new T.Box3(); parts.forEach(p => { whole.expandByPoint(p.a); whole.expandByPoint(p.b); });
const size = whole.getSize(new T.Vector3()).length(), mid = whole.getCenter(new T.Vector3());

// light like in a photo studio: large soft boxes, the ground throws its colour back
const key = new T.DirectionalLight("#fff4e8", 2.7), sky = new T.HemisphereLight("#fff", "#fff", .12), floor = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShadowMaterial({opacity: .2}));
key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 9; key.shadow.blurSamples = 20; key.shadow.bias = -.0006; key.shadow.normalBias = size * .0008; floor.receiveShadow = true; floor.scale.setScalar(size * 40); scene.add(key, key.target, sky, floor);
const pm = new T.PMREMGenerator(gl), lamps = new T.Scene(), dome = new T.Mesh(new T.SphereGeometry(50, 32, 16), new T.MeshBasicMaterial({side: T.BackSide, color: "#4b4d50"})); lamps.add(dome);
const lamp = (x, y, z, w, h, v) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({color: new T.Color(v, v, v), side: T.DoubleSide})); m.position.set(x, y, z); m.lookAt(0, 0, 0); lamps.add(m); return m; };
lamp(0, 30, 4, 30, 24, 5); lamp(-32, 8, 12, 9, 36, 9); lamp(34, 6, -6, 7, 36, 7); lamp(6, 8, -36, 34, 8, 3); const bounce = lamp(0, -28, 0, 60, 60, 1);
let lit = ""; const studio = c => { const k = c.getHexString(); if (k === lit) return; lit = k; bounce.material.color.copy(c).multiplyScalar(.6); sky.groundColor.copy(c); const old = scene.environment; scene.environment = pm.fromScene(lamps, .035).texture; scene.environmentRotation.set(Math.PI / 2, 0, 0); old?.dispose(); };

// keyframes along the scroll position
const wideScreen = () => innerWidth > 820, keys = [];
const place = {first: () => wideScreen() ? [0, .02, .96, .84] : [0, -.02, .84, .66], text: () => wideScreen() ? [.24, 0, .46, .82] : [0, .15, .82, .54], apart: () => wideScreen() ? [0, .01, .93, .64] : [0, .02, .92, .86], play: () => wideScreen() ? [0, -.01, .8, .62] : [0, .0, .92, .58]};
const row = parts.reduce((a, p) => p.move.length() > a.length() ? p.move : a, new T.Vector3(0, 1, 0)).clone().normalize();      // on a narrow screen look along the row, otherwise everything gets tiny
const along = v => { const d = V(v).normalize(); if (wideScreen()) return d; const s = Math.sign(d.dot(row)) || 1, side = d.clone().addScaledVector(row, -d.dot(row)).normalize(); return row.clone().multiplyScalar(.84 * s).addScaledVector(side, .5).add(new T.Vector3(0, 0, .16)).normalize(); };
function plan() {
  keys.length = 0; const h = innerHeight;
  steps.forEach((el, i) => { const s = D.steps[i], top = el.offsetTop, len = el.offsetHeight - h, k = {dir: V(s.from).normalize(), look: s.look && V(s.look), width: s.width, apart: 0, ground: new T.Color(s.ground), where: (place[s.kind] || place.text)()};
    if (s.kind === "apart") { k.where = place.text(); const open = {...k, where: place.apart(), apart: 1, dir: along(s.open)}; keys.push({...k, y: top}, {...open, y: top + len * .55}, {...open, y: top + len * .86, dir: along(s.end || s.open)}); }
    else if (s.kind === "first") keys.push({...k, y: 0}, {...k, y: h * .12});
    else keys.push({...k, play: s.kind === "play", y: top + len * .2}, {...k, play: s.kind === "play", y: top + len * .8}); });
}
const state = {apart: 0, slide: 0, yaw: 0, pitch: 0, pick: null}, u = new T.Vector3(), w = new T.Vector3(), q = new T.Vector3(), corner = new T.Vector3();
function fit(dir, where, at) {                                            // distance and centre so that every part is inside its share of the screen
  const r = corner.set(0, 0, 1).cross(dir).normalize().clone(), up = dir.clone().cross(r), ty = Math.tan(cam.fov * Math.PI / 360) * where[3], tx = Math.tan(cam.fov * Math.PI / 360) * cam.aspect * where[2];
  let R = -1e9, L = -1e9, U = -1e9, B = -1e9; const pts = [];
  for (const p of parts) for (let i = 0; i < 8; i++) { q.set(i & 1 ? p.b.x : p.a.x, i & 2 ? p.b.y : p.a.y, i & 4 ? p.b.z : p.a.z).add(p.hold.position); const x = q.dot(r), y = q.dot(up), z = q.dot(dir);
    R = Math.max(R, x / tx + z); L = Math.max(L, -x / tx + z); U = Math.max(U, y / ty + z); B = Math.max(B, -y / ty + z); }
  const cx = (R - L) / 2 * tx, cy = (U - B) / 2 * ty, d = Math.max((R + L) / 2, (U + B) / 2);
  return at.copy(r).multiplyScalar(cx).addScaledVector(up, cy), d;       // d = height of the eye over the origin plane along dir
}
const eye = new T.Vector3(), c1 = new T.Vector3(), c2 = new T.Vector3(), ground = new T.Color(), dir = new T.Vector3();
const goal = (k, d, at) => { if (!k.look) return fit(d, k.where, at); const ty = Math.tan(cam.fov * Math.PI / 360), t = Math.max(k.width / 2 / (ty * cam.aspect * k.where[2]), k.width / 2 / (ty * k.where[3])); at.copy(k.look).addScaledVector(d, -k.look.dot(d)); return t + k.look.dot(d); };
let angle = 0, last = 0, seen = -1, dirty = true;
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000 || 0), y = scrollY - story.offsetTop; last = now;
  if (y > story.offsetHeight) return;
  if (!calm && D.turn.length) { angle += dt * D.pace; dirty = true; } if (y !== seen) { dirty = true; seen = y; }
  if (!dirty) return; dirty = false;
  let i = keys.findLastIndex(k => k.y <= y); i = clamp(i, 0, keys.length - 1); const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)], t = a === b ? 0 : ease((y - a.y) / (b.y - a.y || 1));
  const play = (a.play ? 1 - t : 0) + (b.play ? t : 0) , open = mix(a.apart, b.apart, t) + state.slide * play; state.apart = open;
  for (const p of parts) { const start = .28 * (1 - p.move.length() / far); p.hold.position.copy(p.move).multiplyScalar((wideScreen() ? 1 : .7) * ease((open - start) / (1 - start) * .999 + .0005)); if (p.spin) p.spin.quaternion.setFromAxisAngle(p.axis, angle * p.speed); }
  if (!play && !drag) { state.yaw *= .93; state.pitch *= .93; if (Math.abs(state.yaw) + Math.abs(state.pitch) > .001) dirty = true; }
  dir.copy(a.dir).lerp(b.dir, t).normalize(); dir.applyAxisAngle(u.set(0, 0, 1), -state.yaw); w.set(0, 0, 1).cross(dir).normalize(); const tilt = clamp(Math.asin(dir.z) + state.pitch, -.5, 1.35); dir.set(dir.x, dir.y, 0).normalize().multiplyScalar(Math.cos(tilt)).setZ(Math.sin(tilt));
  const d1 = goal(a, dir, c1), d2 = a === b ? d1 : goal(b, dir, c2), base = -1e9, W = [0, 1].map(k => mix(a.where[k], b.where[k], t)); if (a !== b) c1.lerp(c2, t);
  const m = mid.dot(dir), d = m + Math.exp(mix(Math.log(d1 - m), Math.log(d2 - m), t));
  eye.copy(c1).addScaledVector(dir, d); cam.position.copy(eye); cam.lookAt(w.copy(c1).addScaledVector(dir, m)); cam.near = Math.max(1, (d - m) * .05); cam.far = (d - m) + size * 12; cam.setViewOffset(innerWidth, view.clientHeight, -W[0] * innerWidth, W[1] * view.clientHeight, innerWidth, view.clientHeight);
  let low = 1e9, wide = size * .6; for (const p of parts) { low = Math.min(low, p.a.z + p.hold.position.z); wide = Math.max(wide, p.at.distanceTo(mid) * 0 + p.hold.position.length() + size * .5); }
  floor.position.set(mid.x, mid.y, low - size * .001); key.target.position.copy(mid); key.position.copy(mid).add(u.set(-.55, -.75, 1.25).multiplyScalar(size * 3)); Object.assign(key.shadow.camera, {left: -wide, right: wide, top: wide, bottom: -wide, near: size * .2, far: size * 8}); key.shadow.camera.updateProjectionMatrix();
  ground.copy(a.ground).lerp(b.ground, t); const lum = .2126 * ground.r + .7152 * ground.g + .0722 * ground.b; story.style.setProperty("--ground", "#" + ground.getHexString()); story.style.setProperty("--ink", lum > .2 ? "#161616" : "#fff"); studio(t < .5 ? a.ground : b.ground); floor.material.opacity = mix(.34, .17, lum) * (1 - .85 * ease(open * 1.4));
  steps.forEach((el, n) => { const top = y - el.offsetTop, h = innerHeight, k = D.steps[n].kind, rest = el.offsetHeight - h; let o = n ? ease((top + h * .42) / (h * .4)) : 1; if (n < steps.length - 1) o *= 1 - ease((top - rest) / (h * (wideScreen() ? .38 : .16))); if (k === 'apart' && wideScreen()) o *= 1 - ease((open - .3) / .35); el.firstElementChild.style.opacity = o; });
  const gone = clamp(y / (innerHeight * .7)); name.parentNode.style.opacity = 1 - gone; name.parentNode.style.transform = `translateY(${-gone * 18}vh)`;
  gl.render(scene, cam); tags(a.apart && b.apart ? 1 : ease((open - .9) / .1) * (1 - play));
}
// names of the parts beside the parts, sorted into rows that do not touch each other
const tag = D.parts.filter(p => p.label && !p.twin).map(p => { const el = document.createElement("div"), line = document.createElement("i"); el.append(p.label, line); box.append(el); return {p, el, line, wide: 0}; });
function tags(on) {
  box.style.opacity = on; if (on < .02 || !wideScreen()) return; const H = view.clientHeight, rows = [[], []];
  for (const g of tag) { const p = g.p; g.wide ||= g.el.offsetWidth; let top = 1e9, bottom = -1e9; for (let i = 0; i < 8; i++) { q.set(i & 1 ? p.b.x : p.a.x, i & 2 ? p.b.y : p.a.y, i & 4 ? p.b.z : p.a.z).add(p.hold.position).project(cam); top = Math.min(top, (1 - q.y) / 2 * H); bottom = Math.max(bottom, (1 - q.y) / 2 * H); }
    q.copy(p.at).add(p.hold.position).project(cam); g.x = (q.x + 1) / 2 * innerWidth; g.y = (1 - q.y) / 2 * H; g.top = top; g.bottom = bottom; }
  const sorted = [...tag].sort((a, b) => a.x - b.x), levels = [[], []], edge = [Math.min(...tag.map(g => g.top)), Math.max(...tag.map(g => g.bottom))];
  sorted.forEach((g, n) => { const s = n % 2; let l = 0; while (levels[s][l] > g.x - g.wide / 2 - 14) l++; levels[s][l] = g.x + g.wide / 2;
    const y = s ? edge[1] + 26 + l * 26 : edge[0] - 44 - l * 26, x = clamp(g.x - g.wide / 2, 12, innerWidth - g.wide - 12); g.el.style.transform = `translate(${x}px,${y}px)`; const end = g.y, len = s ? y - end : end - y - 24; g.line.style.cssText = `left:${g.x - x}px;height:${Math.max(0, len)}px;${s ? "bottom:100%" : "top:100%"}`; });
}
// drag turns it, a tap names the part
let drag = null; const ray = new T.Raycaster(), slide = $("#slide"), which = $("#which"), idle = which?.innerHTML;
view.addEventListener("pointerdown", e => { drag = {x: e.clientX, y: e.clientY, yaw: state.yaw, pitch: state.pitch, far: 0}; if (e.pointerType === "mouse") view.setPointerCapture(e.pointerId); });
view.addEventListener("pointermove", e => { if (!drag) return; const x = e.clientX - drag.x, y = e.clientY - drag.y; drag.far = Math.max(drag.far, Math.hypot(x, y)); state.yaw = drag.yaw + x * .008; if (e.pointerType === "mouse") state.pitch = drag.pitch + y * .006; dirty = true; });
const choose = p => { state.pick = p; for (const o of parts) { const same = p && o.kindId === p.kindId; if (o.glow) { o.mesh.material.dispose(); o.glow = false; } o.mesh.material = skins[o.skin]; if (same) { o.mesh.material = skins[o.skin].clone(); o.mesh.material.emissive.set(D.accent); o.mesh.material.emissiveIntensity = .55; o.glow = true; } } if (which) { which.textContent = ""; if (p) { which.append(p.name); if (p.does) { const s = document.createElement("small"); s.textContent = p.does; which.append(s); } } else which.innerHTML = idle; } dirty = true; };
view.addEventListener("pointerup", e => { const tap = drag && drag.far < 6; drag = null; dirty = true; if (!tap) return; const m = new T.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / view.clientHeight * 2); ray.setFromCamera(m, cam); const hit = ray.intersectObjects(parts.map(p => p.mesh))[0]; choose(hit ? parts.find(p => p.mesh === hit.object) : null); });
view.addEventListener("pointercancel", () => { drag = null; dirty = true; });
view.addEventListener("keydown", e => { const s = {ArrowLeft: -.15, ArrowRight: .15}[e.key]; if (s) { state.yaw += s; dirty = true; e.preventDefault(); } });
slide?.addEventListener("input", () => { state.slide = slide.value / 100; slide.style.setProperty("--at", slide.value + "%"); dirty = true; });
document.querySelectorAll(".skins button").forEach((b, n, all) => b.addEventListener("click", () => { Object.entries(D.skins[n].colors).forEach(([k, c]) => skins[k].color.set(c)); all.forEach(o => o.setAttribute("aria-pressed", o === b)); choose(state.pick); }));
const resize = () => { gl.setPixelRatio(Math.min(devicePixelRatio, 2)); gl.setSize(innerWidth, stage.clientHeight, false); cam.aspect = innerWidth / stage.clientHeight; cam.updateProjectionMatrix(); big(); plan(); dirty = true; };
let width = 0; addEventListener("resize", () => { if (innerWidth !== width || innerWidth > 820) { width = innerWidth; resize(); } }); width = innerWidth; resize();
window.page = {state, keys, go: y => scrollTo(0, y)}; requestAnimationFrame(frame);
})();
