// Moves the 3D wallet as the page scrolls.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import walletFile from './wallet.js';
import phoneFile from './phone.js';

const $ = id => document.getElementById(id);
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const stacked = matchMedia('(max-width:799px) and (min-height:521px),(orientation:portrait)'); // text sits under the wallet; same rule as page.html
const LABEL_ROOM = 900;                  // narrower than this, the part labels would overlap
const WIDE = 1.68;                       // window shape the side-by-side scenes were framed for
const UNITS = 100;                       // the model is in metres, so 1 unit here is 10 mm
const DEG = Math.PI / 180;
const SEE_THROUGH = ['front-cover', 'logo', 'card-tray', 'id-card'];
const SMOOTH = ['turn', 'tilt', 'zoom', 'lift', 'apart'];

// One stop for each section of the page. Angles are in degrees. zoom is how much of the
// screen height you see, in units of 10 mm, so a smaller number is closer.
const STOPS = [
  { ground: '#cdbffa', turn: -24, tilt: 5, zoom: 17, lift: 0, cards: 1, lock: 0, apart: 0, phone: 0, clear: 0 },
  { ground: '#cdbffa', turn: -34, tilt: 6, zoom: 22, lift: -2.6, cards: 0, lock: 0, apart: 0, phone: 1, clear: 0 },
  { ground: '#dcd2ff', turn: -52, tilt: 14, zoom: 15, lift: -1, cards: 1, lock: 0, apart: 0, phone: 0, clear: 0 },
  { ground: '#ffd23f', turn: 16, tilt: 30, zoom: 9.6, lift: -3.6, cards: 0, lock: 1, apart: 0, phone: 0, clear: 1 },
  { ground: '#cdbffa', turn: 200, tilt: 6, zoom: 16, lift: 0, cards: 0, lock: 0, apart: 0, phone: 0, clear: 0 },
  { ground: '#efeaff', turn: 232, tilt: 16, zoom: 21, lift: 0, cards: 0, lock: 0, apart: 1, phone: 0, clear: 0 },
];
// Part of the trip between two stops when each thing moves. The cards go down before the gate shuts.
const WINDOWS = { cards: [.05, .5], lock: [.6, .95], clear: [.35, .75], phone: [.1, .9] };
const CARDS_RISING = [.45, .95], GATE_OPENING = [.05, .3];
const LABELS = [
  ['front-cover', 'Front cover'], ['payment-card-front', 'Cards'], ['card-tray', 'Card tray'], ['electronics-frame', 'Frame'],
  ['raspberry-pi-board', 'Small computer'], ['battery', 'Battery'], ['lock-motor', 'Lock motor'], ['microphones', 'Two microphones'],
  ['magnets', 'Magnets'], ['qr-tile', 'Unlock code'],
];

const stage = $('stage'), sections = [...document.querySelectorAll('main > section[data-stop]')];
const panels = sections.map(section => section.firstElementChild);
let renderer;
const scene = new THREE.Scene();
scene.environmentIntensity = .75;
const camera = new THREE.PerspectiveCamera(24, 1, 1, 400);
const sun = new THREE.DirectionalLight(0xfff6ee, 2.4);
sun.position.set(-14, 22, 30);
sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
sun.shadow.radius = 7;
sun.shadow.bias = -.0006;
sun.shadow.normalBias = .03;
Object.assign(sun.shadow.camera, { left: -20, right: 20, top: 20, bottom: -20, near: 5, far: 90 });
const wall = new THREE.Mesh(new THREE.PlaneGeometry(300, 300), new THREE.ShadowMaterial({ color: 0x1b1040, opacity: .2 }));
wall.position.z = -15;
wall.receiveShadow = true;
scene.add(sun, wall);

const pivot = new THREE.Group();         // turns with the scroll
scene.add(pivot);
const parts = new Map(), clips = {};
const stops = STOPS.map(stop => ({ ...stop, colour: new THREE.Color(stop.ground) }));
const now = { ...STOPS[0], cards: 0 }, colour = new THREE.Color(STOPS[0].ground);
let phone, mixer, lamp, startedAt = 0, intro = calm ? 1 : 0, lastDraw = '';
let nudge = { x: 0, y: 0 }, nudged = { x: 0, y: 0 };

const ease = t => t * t * (3 - 2 * t);
const within = (t, [from, to]) => ease(Math.min(Math.max((t - from) / (to - from), 0), 1));
const mix = (a, b, t) => a + (b - a) * t;

/** Which stop the page is at, and how far it is toward the next. On phones this follows the text panels. */
function scrollSpot() {
  const middle = innerHeight * (stacked.matches ? .75 : .5);
  const centres = (stacked.matches ? panels : sections).map(s => { const box = s.getBoundingClientRect(); return box.top + box.height / 2; });
  const next = centres.findIndex(y => y > middle);
  if (next === 0) return [0, 0];
  if (next < 0) return [sections.length - 1, 0];
  return [next - 1, (middle - centres[next - 1]) / (centres[next] - centres[next - 1])];
}

function windowFor(name, a, b) {
  if (name === 'lock' && b.lock < a.lock) return GATE_OPENING;
  if (name === 'cards' && b.cards > a.cards) return CARDS_RISING;
  return WINDOWS[name];
}

function wanted() {
  const [at, raw] = scrollSpot(), a = stops[at], b = stops[Math.min(at + 1, stops.length - 1)];
  const t = calm ? Math.round(raw) : raw;
  const smooth = SMOOTH.map(name => [name, mix(a[name], b[name], within(t, [.12, .88]))]);
  const timed = Object.keys(WINDOWS).map(name => [name, mix(a[name], b[name], within(t, windowFor(name, a, b)))]);
  return { ...Object.fromEntries([...smooth, ...timed]), colour: a.colour.clone().lerp(b.colour, within(t, [.3, .7])) };
}

function play(name, part) {
  const action = clips[name];
  action.time = Math.min(Math.max(part, 0), 1) * action.getClip().duration * .9999;
}

function fade(amount) {
  SEE_THROUGH.forEach(name => {
    const mesh = parts.get(name), { material } = mesh, clear = amount > .01;
    if (material.transparent !== clear) { material.transparent = clear; material.depthWrite = !clear; material.needsUpdate = true; }
    material.opacity = mix(1, name === 'front-cover' ? .1 : .07, amount);
    mesh.castShadow = amount < .5;
    if (name === 'id-card') mesh.visible = amount < .9;
  });
}

function aim() {
  const w = stage.clientWidth, h = stage.clientHeight, narrow = stacked.matches;
  const room = narrow ? Math.max(now.zoom * 1.12, now.zoom * (.82 + .22 * now.apart) / camera.aspect) : now.zoom * Math.max(1, WIDE / camera.aspect);
  camera.position.set(0, 0, room / 2 / Math.tan(camera.fov / 2 * DEG));
  // Slide the picture sideways or up so the words have clear space.
  if (narrow) camera.setViewOffset(w, h, 0, h * .2, w, h);
  else camera.setViewOffset(w, h, -w * .2, 0, w, h);
}

function pose(time) {
  const sway = calm ? 0 : Math.sin(time / 1700) * 1.6;
  const buzzing = !calm && now.lock > .55 && now.lock < .985;
  play('rise', intro);
  play('cards-up', now.cards);
  play('lock', now.lock);
  play('pull-apart', now.apart);
  mixer.update(0);
  fade(now.clear);
  lamp.emissiveIntensity = now.lock > .9 ? 1 : 0;
  wall.material.opacity = .2 - .12 * now.apart;
  pivot.rotation.set((now.tilt + nudged.y * 5) * DEG, (now.turn + sway + nudged.x * 9) * DEG, 0);
  pivot.position.set(buzzing ? Math.sin(time / 14) * .05 : 0, now.lift, 0);
  phone.visible = now.phone > .02;
  phone.position.set(0, -32 * (1 - now.phone), -3 * (1 - now.phone));
  aim();
  stage.style.background = `#${colour.getHexString()}`;
}

const tags = LABELS.map(([name, text]) => {
  const tag = document.createElement('span');
  tag.textContent = text;
  $('labels').append(tag);
  return { name, tag };
});

function edgePoint(mesh, up) {
  const { min, max } = mesh.geometry.boundingBox;
  return mesh.localToWorld(new THREE.Vector3((min.x + max.x) / 2, up ? max.y : min.y, (min.z + max.z) / 2)).project(camera);
}

function labelRow(row, up, w, h) {
  const level = up ? Math.max(84, Math.min(...row.map(p => p.y)) - 56) : Math.min(h - 40, Math.max(...row.map(p => p.y)) + 34);
  let edge = w * .4;
  const spots = row.map(p => { const x = Math.max(edge, p.x - p.wide / 2); edge = x + p.wide + 14; return x; });
  const over = Math.max(0, edge - 14 - (w - 16));
  return row.map((p, i) => {
    const x = spots[i] - over;
    p.tag.style.transform = `translate(${x}px,${level}px)`;
    return `<path d="M${x + p.wide / 2} ${up ? level + 26 : level}L${p.x} ${p.y}"/><circle cx="${p.x}" cy="${p.y}" r="3"/>`;
  }).join('');
}

function drawLabels() {
  const w = stage.clientWidth, h = stage.clientHeight, on = now.apart > .93 && !stacked.matches && w >= LABEL_ROOM;
  $('labels').hidden = !on;
  $('leads').style.display = on ? '' : 'none';
  if (!on) return;
  const placed = tags.map(({ name, tag }, i) => {
    const up = i % 2 === 0, p = edgePoint(parts.get(name), up);
    return { tag, up, x: (p.x + 1) / 2 * w, y: (1 - p.y) / 2 * h, wide: tag.offsetWidth };
  }).sort((a, b) => a.x - b.x);
  $('leads').innerHTML = [true, false].map(up => labelRow(placed.filter(p => p.up === up), up, w, h)).join('');
}

function resize() {
  const w = stage.clientWidth, h = stage.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  lastDraw = '';
}

function follow(goal) {
  const speed = calm ? 1 : .11;
  for (const name of [...SMOOTH, ...Object.keys(WINDOWS)]) {
    const gap = goal[name] - now[name];
    now[name] += Math.abs(gap) < .0004 ? gap : gap * speed;
  }
  colour.lerp(goal.colour, speed);
  nudged = { x: mix(nudged.x, nudge.x, .06), y: mix(nudged.y, nudge.y, .06) };
}

/** Reloading halfway down the page skips the opening and starts at that section. */
function skipOpening() {
  if (scrollSpot()[0] === 0) return;
  const { colour: ground, ...goal } = wanted();
  intro = 1;
  Object.assign(now, goal);
  colour.copy(ground);
}

function frame(time) {
  requestAnimationFrame(frame);
  if (!startedAt) startedAt = time;
  const age = (time - startedAt) / 1000, goal = wanted();
  if (intro < 1) intro = Math.min(age / clips.rise.getClip().duration, 1);
  if (intro < .96) goal.cards = 0;                     // the wallet comes up first, then the slider
  follow(goal);
  if (stage.getBoundingClientRect().bottom < 0 || document.hidden) return;
  const still = calm ? JSON.stringify([now, colour]) : '';
  if (still && still === lastDraw) return;
  lastDraw = still;
  pose(time);
  scene.updateMatrixWorld(true);
  renderer.render(scene, camera);
  drawLabels();
}

function load(text) {
  const bytes = Uint8Array.from(atob(text), c => c.charCodeAt(0));
  return new Promise((done, fail) => { new GLTFLoader().parse(bytes.buffer, '', done, fail); });
}

function prepare(model) {
  model.scene.scale.setScalar(UNITS);
  model.scene.traverse(item => {
    if (!item.isMesh) return;
    item.castShadow = item.receiveShadow = true;
    item.geometry.computeBoundingBox();
    if (item.material.map) item.material.map.anisotropy = 8;
  });
}

/** Soft room light for reflections. A browser can drop its 3D memory in the background, so this runs again after that. */
function lightRoom() {
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .03).texture;
  lastDraw = '';
}

/** Throws if the browser can't do 3D, so start() can show a message. */
function setUpRenderer() {
  renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  lightRoom();
  $('view').addEventListener('webglcontextrestored', lightRoom);
}

async function start() {
  setUpRenderer();
  const [wallet, phoneModel] = await Promise.all([load(walletFile), load(phoneFile)]);
  prepare(wallet);
  prepare(phoneModel);
  wallet.scene.traverse(item => { if (item.isMesh) parts.set(item.userData.name || item.name, item); });
  [...SEE_THROUGH, 'light-red'].forEach(name => { parts.get(name).material = parts.get(name).material.clone(); });
  lamp = parts.get('light-red').material;
  lamp.emissive.set('#ff0a14');
  phone = new THREE.Group().add(phoneModel.scene);
  pivot.add(wallet.scene, phone);
  mixer = new THREE.AnimationMixer(wallet.scene);
  for (const name of ['rise', 'cards-up', 'lock', 'pull-apart']) {
    clips[name] = mixer.clipAction(THREE.AnimationClip.findByName(wallet.animations, name)).play();
    clips[name].paused = true;
  }
  const watcher = new ResizeObserver(resize);
  watcher.observe(stage);
  resize();
  if (!calm && matchMedia('(pointer: fine)').matches) {
    addEventListener('pointermove', e => { nudge = { x: e.clientX / innerWidth * 2 - 1, y: e.clientY / innerHeight * 2 - 1 }; });
  }
  skipOpening();
  $('wait').remove();
  requestAnimationFrame(frame);
}

start().catch(error => {
  console.error(error);
  if ($('wait')) $('wait').textContent = 'The 3D wallet didn’t load. Reload the page, or try another browser.';
});
