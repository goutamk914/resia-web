// Joins up everything a visitor can touch: the slider, the lock, the pretend call and picking parts.
import * as THREE from 'three';
import { GROUPS } from './stops.js';
import { hint, makeCall } from './call.js';
import { makeDrag } from './drag.js';

const $ = id => document.getElementById(id);
const SLOWING = .93, HOMING = .9, LEVELLING = .96;
const REFUSES_AT = .035, LET_GO_AFTER = 260;   // a locked slider gives this much, for this many milliseconds
const LOCK = 3, INSIDE = 5;                    // section numbers
const PICKED = '#ff6a1f', PLAIN = '#000000';

/** The slider that lifts the cards. It barely moves while the gate is shut. */
function makeSlider({ state, set, shake, isLocked, now }) {
  const cardsUp = () => (state.over.cards ?? now.cards) > .5;

  function moveTo(value) {
    if (isLocked() && value > .02) {
      const words = 'It won’t move. The gate is holding your cards in.';
      set('cards', Math.min(value, REFUSES_AT));
      shake(.35);
      hint(words);
      $('news').textContent = words;
      return;
    }
    set('cards', Math.min(Math.max(value, 0), 1));
    $('slide').value = Math.round(state.over.cards * 100);
  }

  function letGo() {
    if (isLocked()) set('cards', 0);
    $('news').textContent = '';
  }

  function push() {
    moveTo(cardsUp() ? 0 : 1);
    setTimeout(letGo, LET_GO_AFTER);
  }

  $('slide').addEventListener('input', event => moveTo(event.target.value / 100));
  document.querySelectorAll('[data-push]').forEach(button => button.addEventListener('click', push));
  return { moveTo, letGo, push };
}

/** Lights up one part and explains it, from its button or from a tap on the wallet. */
function makePicker({ canvas, camera, parts, wallet }, state) {
  const ray = new THREE.Raycaster();

  function pick(spot) {
    state.picked = state.picked === spot ? null : spot;
    document.querySelectorAll('[data-pick]').forEach(button => {
      const on = button.dataset.spot === state.picked;
      button.setAttribute('aria-pressed', on);
      if (on) $('about').textContent = button.dataset.pick;
    });
    if (!state.picked) $('about').textContent = $('about').dataset.start;
    const chosen = state.picked ? GROUPS[state.picked] : [];
    parts.forEach((mesh, name) => {
      if (name === 'light-red' || !mesh.material.emissive) return;
      mesh.material.emissive.set(chosen.includes(name) ? PICKED : PLAIN);
      mesh.material.emissiveIntensity = .32;
    });
  }

  function pickAt(event) {
    const box = canvas.getBoundingClientRect();
    ray.setFromCamera(new THREE.Vector2((event.clientX - box.left) / box.width * 2 - 1, 1 - (event.clientY - box.top) / box.height * 2), camera);
    const hit = ray.intersectObject(wallet, true)[0]?.object.userData.part;
    const spot = Object.keys(GROUPS).find(key => GROUPS[key].includes(hit));
    if (spot) pick(spot);
  }

  document.querySelectorAll('[data-pick]').forEach(button => button.addEventListener('click', () => pick(button.dataset.spot)));
  return { pickAt, clear: () => { if (state.picked) pick(state.picked); } };
}

export function makePlay(view) {
  const state = { yaw: 0, pitch: 0, spin: 0, over: {}, shakeUntil: 0, picked: null };
  let section = 0, goingHome = false;
  const set = (name, value) => { state.over = { ...state.over, [name]: value }; };
  const shake = seconds => { state.shakeUntil = performance.now() + (view.calm ? 0 : seconds * 1000); };
  const isLocked = () => (state.over.lock ?? (section === LOCK ? 1 : 0)) > .5;

  const slider = makeSlider({ state, set, shake, isLocked, now: view.now });
  const picker = makePicker(view, state);
  const call = makeCall({ set, shake });
  const drag = makeDrag(view, {
    state, slider,
    onTurn: () => { goingHome = false; },
    onTap: event => { if (section === INSIDE) picker.pickAt(event); },
  });
  $('apart').addEventListener('input', event => set('apart', event.target.value / 100));

  /** Called when a different section reaches the middle of the screen. Everything goes back to how it started. */
  function enter(next) {
    if (next === section) return;
    section = next;
    goingHome = true;
    state.over = {};
    call.reset();
    picker.clear();
    $('slide').value = 100;
    $('apart').value = 100;
  }

  function step() {
    if (drag.isActive()) return;
    state.yaw += state.spin;
    state.spin *= SLOWING;
    state.pitch *= LEVELLING;
    if (!goingHome) return;
    state.yaw = (((state.yaw + 180) % 360 + 360) % 360 - 180) * HOMING;
    state.spin = 0;
  }

  return { state, enter, step };
}
