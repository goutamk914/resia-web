// Keeps the 3D wallet in the middle of the page and moves it as you scroll.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import walletFile from './wallet.js';
import phoneFile from './phone.js';
import { STOPS, WINDOWS, CARDS_RISING, GATE_OPENING } from './stops.js';
import { camera3D, clearPlastic, dress, paint, studio } from './look.js';
import { makePointers } from './pointers.js';
import { makePlay } from './play.js';

const $ = id => document.getElementById(id);
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const stacked = matchMedia('(max-width:799px) and (min-height:521px),(orientation:portrait)'); // words above and below the wallet; same rule as page.css
const UNITS = 100;                       // the model is in metres, so 1 unit here is 10 mm
const DEG = Math.PI / 180;
const SMOOTH = ['turn', 'tilt', 'wide', 'tall', 'lift', 'apart'];
const GLIDE = .11, SNAPPY = .3;          // how quickly things follow the scroll, and your finger
const STEP = 1000 / 60, MOST_STEPS = 12;
const SLOW_FRAME = 40, SLOW_LIMIT = 1500, SETTLE = 1500;  // milliseconds. After this much slow drawing the picture gets simpler
const SHARPNESS = [2, 1.5, 1];           // the most detail to draw at each level. Level 0 also has the camera effects
const SEE_THROUGH = ['front-cover', 'card-tray'], IN_THE_WAY = ['id-card'];
const CLEAR_TINT = new THREE.Color('#eef1f6'), CLEAR_ROUGHNESS = .08;

const stage = $('stage'), sections = [...document.querySelectorAll('main > section')];
const frames = sections.map(section => section.firstElementChild);
const rooms = frames.map(frame => frame.querySelector('.room'));
const scene = new THREE.Scene();
scene.background = new THREE.Color();
scene.environmentIntensity = .8;
const camera = new THREE.PerspectiveCamera(24, 1, 1, 400);
const pivot = new THREE.Group();         // turns with the scroll and with your finger
const parts = new Map(), clips = {}, solid = new Map(), clear = new Map();
const stops = STOPS.map(stop => ({ ...stop, colour: new THREE.Color(stop.ground) }));
const ground = stops[0].colour.clone(), now = { ...STOPS[0], cards: 0 }, room = { x: 0, y: 0, w: 1, h: 1 };
let renderer, film, wall, phone, mixer, lamp, redGlow, play, drawPointers;
let startedAt = 0, lastTime = 0, owed = 0, slowFor = 0, level = 0, ppu = 40, intro = calm ? 1 : 0, lastDraw = '';
let nudge = { x: 0, y: 0 }, nudged = { x: 0, y: 0 };

const ease = t => t * t * (3 - 2 * t);
const clamp = (v, low, high) => Math.min(Math.max(v, low), high);
const within = (t, [from, to]) => ease(clamp((t - from) / (to - from), 0, 1));
const mix = (a, b, t) => a + (b - a) * t;

// ---------- where the page is ----------

/** Which section is in place, and how far the next one has come up the screen. */
function scrollSpot() {
  const tops = sections.map(section => section.getBoundingClientRect().top);
  const at = Math.max(tops.filter(top => top <= 1).length - 1, 0);
  return [at, at + 1 < tops.length ? clamp(1 - tops[at + 1] / innerHeight, 0, 1) : 0];
}

/** How clearly a section's words show, from 0 to 1. They fade as they pass the wallet. */
function showing(frame) {
  return clamp(1.25 - Math.abs(frame.getBoundingClientRect().top) / innerHeight * 3.2, 0, 1);
}

function windowFor(name, a, b) {
  if (name === 'lock' && b.lock < a.lock) return GATE_OPENING;
  if (name === 'cards' && b.cards > a.cards) return CARDS_RISING;
  return WINDOWS[name];
}

/** The free space between the words, measured from the page itself, so the wallet always fits and stays centred. */
function space(at, t) {
  const [a, b] = [at, Math.min(at + 1, rooms.length - 1)].map(i => {
    const box = rooms[i].getBoundingClientRect(), top = frames[i].getBoundingClientRect().top;
    return { x: box.left + box.width / 2, y: box.top - top + box.height / 2, w: box.width, h: box.height };
  });
  return { x: mix(a.x, b.x, t), y: mix(a.y, b.y, t), w: mix(a.w, b.w, t), h: mix(a.h, b.h, t) };
}

function wanted([at, raw]) {
  const a = stops[at], b = stops[Math.min(at + 1, stops.length - 1)], t = calm ? Math.round(raw) : raw, trip = within(t, [.12, .88]);
  const smooth = SMOOTH.map(name => [name, mix(a[name], b[name], trip)]);
  const timed = Object.keys(WINDOWS).map(name => [name, mix(a[name], b[name], within(t, windowFor(name, a, b)))]);
  return { ...Object.fromEntries([...smooth, ...timed]), colour: a.colour.clone().lerp(b.colour, within(t, [.3, .7])), space: space(at, trip) };
}

// ---------- drawing ----------

function playClip(name, part) {
  const action = clips[name];
  action.time = clamp(part, 0, 1) * action.getClip().duration * .9999;
}

/** Turns the front of the wallet into clear plastic so you can see the lock behind it. */
function seeThrough(amount) {
  SEE_THROUGH.forEach(name => {
    const mesh = parts.get(name), glass = clear.get(name), black = solid.get(name), on = amount > .01;
    mesh.material = on ? glass : black;
    mesh.castShadow = amount < .5;
    if (!on) return;
    glass.transmission = amount;
    glass.color.copy(black.color).lerp(CLEAR_TINT, amount);
    glass.roughness = mix(black.roughness, CLEAR_ROUGHNESS, amount);
  });
  IN_THE_WAY.forEach(name => {
    const mesh = parts.get(name);
    mesh.visible = amount < .6;
    mesh.material.opacity = 1 - clamp(amount / .6, 0, 1);
  });
}

function aim() {
  const w = stage.clientWidth, h = stage.clientHeight;
  ppu = Math.max(Math.min(room.w / now.wide, room.h / now.tall), 1);   // never zero, even when the words fill the screen
  camera.position.set(0, 0, h / ppu / 2 / Math.tan(camera.fov / 2 * DEG));
  camera.setViewOffset(w, h, w / 2 - room.x, h / 2 - room.y, w, h);
}

/** The red light in the top edge is on while the gate is shut, and it glows on the plastic around it. */
function shine() {
  const lit = now.lock > .9;
  lamp.emissiveIntensity = lit ? 1.3 : 0;
  redGlow.intensity = lit ? 18 : 0;
}

function pose(time) {
  const { state } = play, sway = calm ? 0 : Math.sin(time / 1900) * 1.2;
  const buzzing = !calm && (performance.now() < state.shakeUntil || (now.lock > .55 && now.lock < .985));
  playClip('rise', intro);
  playClip('cards-up', now.cards);
  playClip('lock', now.lock);
  playClip('pull-apart', now.apart);
  mixer.update(0);
  seeThrough(now.clear);
  scene.background.copy(level ? ground : paint(ground));   // only the camera effects shift the background colour
  wall.material.opacity = (.22 - .19 * now.apart) * (level ? .5 : 1);
  pivot.rotation.set(clamp(now.tilt + state.pitch + nudged.y * 3, -50, 60) * DEG, (now.turn + sway + state.yaw + nudged.x * 4) * DEG, 0);
  pivot.position.set(buzzing ? Math.sin(time / 14) * .05 : 0, now.lift, 0);
  phone.visible = now.phone > .02;
  phone.position.set(0, -32 * (1 - now.phone), -3 * (1 - now.phone));
  shine();
  aim();
}

function resize() {
  const w = stage.clientWidth, h = stage.clientHeight, ratio = Math.min(devicePixelRatio, SHARPNESS[level]);
  renderer.setPixelRatio(ratio);
  renderer.setSize(w, h, false);
  film.size(w, h, ratio);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  lastDraw = '';
}

// ---------- moving ----------

function follow({ colour, space: goalRoom, ...goal }) {
  const { over } = play.state, glide = calm ? 1 : GLIDE;
  [...SMOOTH, ...Object.keys(WINDOWS)].forEach(name => {
    const held = name in over, gap = (held ? over[name] : goal[name]) - now[name];
    now[name] += Math.abs(gap) < .0004 ? gap : gap * (held && !calm ? SNAPPY : glide);
  });
  Object.keys(room).forEach(key => { room[key] = mix(room[key], goalRoom[key], glide); });
  ground.lerp(colour, glide);
  nudged = { x: mix(nudged.x, nudge.x, .06), y: mix(nudged.y, nudge.y, .06) };
}

/** Reloading halfway down the page skips the opening and starts at that section. */
function startHere() {
  const spot = scrollSpot(), { colour, space: here, ...goal } = wanted(spot);
  Object.assign(room, here);
  if (spot[0] === 0 && spot[1] < .5) return;
  intro = 1;
  Object.assign(now, goal);
  ground.copy(colour);
}

/** Slow computers get a simpler picture instead of a jerky one. */
function watchSpeed(gap, age) {
  if (level === SHARPNESS.length - 1 || document.hidden || age < clips.rise.getClip().duration * 1000 + SETTLE) return;
  slowFor = gap > SLOW_FRAME ? slowFor + gap : Math.max(slowFor - gap, 0);
  if (slowFor < SLOW_LIMIT) return;
  slowFor = 0;
  level += 1;
  resize();
}

function update(time) {
  const gap = Math.min(time - lastTime, 400), spot = scrollSpot(), goal = wanted(spot);
  lastTime = time;
  watchSpeed(gap, time - startedAt);
  if (intro < 1) intro = Math.min((time - startedAt) / 1000 / clips.rise.getClip().duration, 1);
  if (intro < .96) goal.cards = 0;                     // the wallet comes up first, then the slider
  play.enter(spot[1] > .5 ? spot[0] + 1 : spot[0]);
  owed = Math.min(owed + gap / STEP, MOST_STEPS);
  for (; owed >= 1; owed -= 1) {
    follow(goal);
    play.step();
  }
}

/** Fades the words in and out, and draws the lines from them to the wallet. */
function drawWords() {
  const strengths = new Map(frames.map(frame => [frame, showing(frame)]));
  strengths.forEach((strength, frame) => {
    frame.style.opacity = strength;
    frame.classList.toggle('gone', strength < .1);
  });
  drawPointers(camera, stage, note => {
    const crowded = stacked.matches && note.dataset.pick && note.getAttribute('aria-pressed') !== 'true';
    return intro < 1 || crowded ? 0 : strengths.get(note.closest('.frame'));
  }, stacked.matches);
}

function frame(time) {
  requestAnimationFrame(frame);
  if (!startedAt) startedAt = lastTime = time;
  update(time);
  if (stage.getBoundingClientRect().bottom < 0 || document.hidden) return;
  pose(time);
  scene.updateMatrixWorld(true);
  drawWords();
  const still = calm ? JSON.stringify([now, room, play.state, ground]) : '';
  if (still && still === lastDraw) return;
  lastDraw = still;
  if (level) renderer.render(scene, camera);
  else film.draw(calm ? 0 : time / 1000);
}

// ---------- setting up ----------

function load(text) {
  const bytes = Uint8Array.from(atob(text), c => c.charCodeAt(0));
  return new Promise((done, fail) => { new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parse(bytes.buffer, '', done, fail); });
}

function plainNumbers(attribute) {
  const values = new Float32Array(attribute.count * 3);
  for (let i = 0; i < attribute.count; i++) values.set([attribute.getX(i), attribute.getY(i), attribute.getZ(i)], i * 3);
  return new THREE.BufferAttribute(values, 3);
}

/** The small file squeezes every part's shape. This puts it back to real sizes, so the printed lines are the right width. */
function realSize(mesh) {
  const { geometry } = mesh;
  geometry.setAttribute('position', plainNumbers(geometry.attributes.position));
  geometry.setAttribute('normal', plainNumbers(geometry.attributes.normal));
  geometry.applyMatrix4(mesh.matrix);
  mesh.position.set(0, 0, 0);
  mesh.quaternion.identity();
  mesh.scale.set(1, 1, 1);
  mesh.updateMatrix();
}

function prepare(model) {
  model.scene.scale.setScalar(UNITS);
  model.scene.traverse(item => {
    if (!item.isMesh) return;
    const name = item.userData.name || item.name;
    item.userData.part = name;
    realSize(item);
    dress(item, name);
    item.castShadow = item.receiveShadow = true;
    if (item.material.map) item.material.map.anisotropy = 8;
    parts.set(name, item);
  });
}

function addLights() {
  const sun = new THREE.DirectionalLight(0xfff4e8, 2.1);
  sun.position.set(-14, 22, 30);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.radius = 14;
  sun.shadow.bias = -.0005;
  sun.shadow.normalBias = .02;
  Object.assign(sun.shadow.camera, { left: -20, right: 20, top: 20, bottom: -20, near: 5, far: 90 });
  wall = new THREE.Mesh(new THREE.PlaneGeometry(300, 300), new THREE.ShadowMaterial({ color: 0x1b1040, opacity: .24 }));
  wall.position.z = -11;
  wall.receiveShadow = true;
  scene.add(sun, wall, pivot);
}

/** Room light for reflections. A browser can drop its 3D memory in the background, so this runs again after that. */
function lightRoom() {
  scene.environment = studio(renderer);
  lastDraw = '';
}

/** Throws if the browser can't do 3D, so start() can show a message. */
function setUpRenderer() {
  renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: true });
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  lightRoom();
  film = camera3D(renderer, scene, camera);
  $('view').addEventListener('webglcontextrestored', lightRoom);
}

function addModels(wallet, phoneModel) {
  prepare(wallet);
  prepare(phoneModel);
  SEE_THROUGH.forEach(name => {
    solid.set(name, parts.get(name).material);
    clear.set(name, clearPlastic());
  });
  IN_THE_WAY.forEach(name => { parts.get(name).material.transparent = true; });
  lamp = parts.get('light-red').material;
  lamp.color.set('#4a070b');
  lamp.roughness = 1;                      // a shiny light would reflect the room and look pink
  lamp.emissive.set('#ff0000');
  redGlow = new THREE.PointLight('#ff0a14', 0, 1.3);
  redGlow.position.set(0, 5.45, -.295);    // just above the light's tip, measured from the middle of the wallet
  parts.get('light-red').add(redGlow);
  phone = new THREE.Group().add(phoneModel.scene);
  pivot.add(wallet.scene, phone);
  mixer = new THREE.AnimationMixer(wallet.scene);
  ['rise', 'cards-up', 'lock', 'pull-apart'].forEach(name => {
    clips[name] = mixer.clipAction(THREE.AnimationClip.findByName(wallet.animations, name)).play();
    clips[name].paused = true;
  });
}

async function start() {
  setUpRenderer();
  addLights();
  const [wallet, phoneModel] = await Promise.all([load(walletFile), load(phoneFile)]);
  addModels(wallet, phoneModel);
  play = makePlay({ canvas: $('view'), camera, parts, wallet: wallet.scene, pixelsPerUnit: () => ppu, now, calm });
  drawPointers = makePointers($('leads'), parts);
  new ResizeObserver(resize).observe(stage);
  resize();
  if (!calm && matchMedia('(pointer: fine)').matches) {
    addEventListener('pointermove', e => { nudge = { x: e.clientX / innerWidth * 2 - 1, y: e.clientY / innerHeight * 2 - 1 }; });
  }
  startHere();
  $('wait').remove();
  requestAnimationFrame(frame);
}

start().catch(error => {
  console.error(error);
  document.body.classList.add('flat');
  document.querySelectorAll('main button, main input').forEach(control => { control.disabled = true; });
  if ($('wait')) $('wait').textContent = 'The 3D wallet didn’t load. Reload the page, or try another browser.';
});
