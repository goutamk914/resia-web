// Draws a line from each note on the page to the exact spot on the wallet it talks about.
import * as THREE from 'three';
import { SPOTS } from './stops.js';

const MIDDLE = [35.7, 51.5, 8.65];         // the middle of the wallet, in millimetres. Same as MIDDLE in web_parts.py
const TURNED_AWAY = .06;                   // hide the dot once its side of the wallet faces away
const GAP = 8;
const at = new THREE.Vector3(), out = new THREE.Vector3(), eye = new THREE.Vector3();

/** Where a spot on the wallet is on the screen, and whether you can see that side of it. */
export function locate(mesh, [x, y, z], direction, camera, box) {
  at.set((x - MIDDLE[0]) / 10, (y - MIDDLE[1]) / 10, (z - MIDDLE[2]) / 10);
  mesh.localToWorld(at);
  const facing = direction ? out.set(...direction).transformDirection(mesh.matrixWorld).dot(eye.copy(camera.position).sub(at).normalize()) : 1;
  at.project(camera);
  return { x: box.left + (at.x + 1) / 2 * box.width, y: box.top + (1 - at.y) / 2 * box.height, shown: facing > TURNED_AWAY };
}

/** Where the line leaves the note: from the side nearest the spot, level with its first line. */
function leave(note, spot, stacked) {
  const box = note.getBoundingClientRect();
  if (stacked) return { x: Math.min(Math.max(spot.x, box.left + 16), box.right - 16), y: spot.y < box.top ? box.top - 2 : box.bottom + 2, down: true };
  const right = spot.x > box.left + box.width / 2;
  return { x: right ? box.right + GAP : box.left - GAP, y: box.top + Math.min(16, box.height / 2), down: false };
}

function route(from, to) {
  if (from.down) return `M${from.x} ${from.y}L${to.x} ${to.y}`;
  const bend = from.x + (to.x - from.x) * .42;
  return `M${from.x} ${from.y}L${bend} ${from.y}L${to.x} ${to.y}`;
}

export function makePointers(svg, parts) {
  const notes = [...document.querySelectorAll('[data-spot]')].map(note => {
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'g');
    line.innerHTML = '<path class="halo"/><path class="line"/><circle class="ring" r="9"/><circle class="dot" r="4"/>';
    svg.append(line);
    const [part, spot, direction] = SPOTS[note.dataset.spot];
    return { note, line, spot, direction, mesh: parts.get(part), paths: line.querySelectorAll('path'), dots: line.querySelectorAll('circle'), strength: 0 };
  });

  /** strengthOf(note) is how clearly its section is showing, from 0 to 1. */
  return function draw(camera, stage, strengthOf, stacked) {
    const box = stage.getBoundingClientRect();
    notes.forEach(item => {
      const wanted = strengthOf(item.note);
      const spot = wanted > .01 && item.mesh ? locate(item.mesh, item.spot, item.direction, camera, box) : null;
      item.strength += ((spot?.shown ? wanted : 0) - item.strength) * .2;
      const hidden = !spot || item.strength < .02;
      item.line.style.display = hidden ? 'none' : '';
      if (hidden) return;
      const d = route(leave(item.note, spot, stacked), spot);
      item.line.style.opacity = item.strength;
      item.paths.forEach(path => path.setAttribute('d', d));
      item.dots.forEach(dot => { dot.setAttribute('cx', spot.x); dot.setAttribute('cy', spot.y); });
      item.line.classList.toggle('on', item.note.matches(':hover,:focus-visible,[aria-pressed=true]'));
    });
  };
}
