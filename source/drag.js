// Turning the wallet with a finger, the mouse or the arrow keys, and dragging the slider on it.
import { SPOTS } from './stops.js';
import { locate } from './pointers.js';

const TURN_SPEED = .34, TILT_SPEED = .16, MOST_TILT = 32, KEY_PUSH = 3;
const KNOB_REACH = 40;                     // how close to the slider a press has to be, in pixels
const TAP = 6;                             // a press that moves less than this is a tap
const CARD_LIFT = 2.8;                     // how far the cards rise, in units of 10 mm

export function makeDrag({ canvas, camera, parts, pixelsPerUnit, now }, { state, slider, onTurn, onTap }) {
  let drag = null;

  function nearKnob(event) {
    const [part, spot, direction] = SPOTS.slider, box = canvas.getBoundingClientRect();
    const knob = locate(parts.get(part), spot, direction, camera, box);
    return knob.shown && Math.hypot(event.clientX - knob.x, event.clientY - knob.y) < KNOB_REACH;
  }

  function press(event) {
    if (event.button || drag) return;
    drag = { id: event.pointerId, knob: nearKnob(event), x: event.clientX, y: event.clientY, startX: event.clientX, startY: event.clientY, cards: now.cards, moved: false };
    state.spin = 0;
    canvas.setPointerCapture(event.pointerId);
  }

  function turn(dx, dy) {
    state.yaw += dx * TURN_SPEED;
    state.spin = dx * TURN_SPEED;
    state.pitch = Math.min(Math.max(state.pitch + dy * TILT_SPEED, -MOST_TILT), MOST_TILT);
    onTurn();
  }

  function move(event) {
    if (!drag) {
      canvas.style.cursor = nearKnob(event) ? 'ns-resize' : '';
      return;
    }
    if (event.pointerId !== drag.id) return;            // a second finger
    const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
    const moved = drag.moved || Math.hypot(event.clientX - drag.startX, event.clientY - drag.startY) > TAP;
    drag = { ...drag, x: event.clientX, y: event.clientY, moved };
    if (!moved) return;
    if (drag.knob) slider.moveTo(drag.cards + (drag.startY - event.clientY) / (pixelsPerUnit() * CARD_LIFT));
    else turn(dx, dy);
  }

  function release(event) {
    if (!drag || event.pointerId !== drag.id) return;
    const { moved, knob } = drag;
    drag = null;
    if (moved || event.type !== 'pointerup') {
      if (knob) slider.letGo();
      return;
    }
    if (knob) slider.push();
    else onTap(event);
  }

  function key(event) {
    const way = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!way) return;
    event.preventDefault();
    state.spin = way * KEY_PUSH;
    onTurn();
  }

  canvas.addEventListener('pointerdown', press);
  canvas.addEventListener('pointermove', move);
  canvas.addEventListener('pointerup', release);
  canvas.addEventListener('pointercancel', release);
  canvas.addEventListener('keydown', key);
  canvas.addEventListener('touchstart', event => { if (nearKnob(event.touches[0])) event.preventDefault(); }, { passive: false });
  return { isActive: () => drag !== null };
}
