// Makes the wallet look like a real 3D-printed object: plastic lines, studio light and camera finish.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

// Which way each printed part was stacked up, and which side sat on the print bed.
const UP_Z = new THREE.Vector3(0, 0, 1), UP_Y = new THREE.Vector3(0, 1, 0);
const NO_LOOPS = new THREE.Vector3(), OUTLINE = new THREE.Vector3(35.7, 51.5, 9);   // half width, half height, corner radius
const PRINTS = {
  'front-cover': [UP_Z, 1, OUTLINE], 'card-tray': [UP_Z, 1, OUTLINE], 'electronics-frame': [UP_Z, 1, OUTLINE], 'back-plate': [UP_Z, 1, OUTLINE],
  'card-slider': [UP_Z, -1, NO_LOOPS, true], 'lock-gate': [UP_Y, 1], 'lock-slider': [UP_Y, 1],
};

const SURFACE = /* glsl */`
uniform vec3 uAxis; uniform float uBed; uniform float uPolished; uniform vec3 uShell; uniform mat3 normalMatrix;
varying vec3 vPrintAt; varying vec3 vPrintFace;
const float LAYER = .36, LINE = .55, LOOPS = 1.5, POLISH = .3;
float speck(float n) { return fract(sin(n * 127.1) * 43758.5453); }
float speck2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float ripple(float x) { float i = floor(x), f = fract(x); return mix(speck(i), speck(i + 1.), f * f * (3. - 2. * f)); }
float cloud(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(speck2(i), speck2(i + vec2(1, 0)), f.x), mix(speck2(i + vec2(0, 1)), speck2(i + vec2(1, 1)), f.x), f.y);
}
// Slope across a row of plastic lines laid side by side. Smooth curves, so the lines never break up into dots.
float lineSlope(float at, float deep, float wobble) { return -sin(at * 6.28318) * deep + (ripple(at) - .5) * wobble; }
float visible(float at) { return 1. - smoothstep(.27, .55, fwidth(at)); }
float edgeOf(vec2 p) { vec2 q = abs(p) - uShell.xy + uShell.z; return length(max(q, 0.)) + min(max(q.x, q.y), 0.) - uShell.z; }
vec2 grain(vec2 p, float seen) {
  const float e = .35;
  return seen * vec2(cloud(p + vec2(e, 0)) - cloud(p - vec2(e, 0)), cloud(p + vec2(0, e)) - cloud(p - vec2(0, e)));
}
`;

const PRINTED_FACE = /* glsl */`
{
  vec3 face = normalize(vPrintFace);
  float along = dot(face, uAxis), flatness = smoothstep(.95, .995, abs(along));
  float layer = dot(vPrintAt, uAxis) / LAYER, seen = visible(layer);
  float side = lineSlope(layer, .3, .3) * seen + (ripple(layer * .23) - .5) * .16 * visible(layer * .23) + (ripple(layer * .06 + 9.) - .5) * .08;
  vec3 slope = (uAxis - face * along) * side * (1. - flatness);
  vec3 u = vec3(1, 0, 0), v = uAxis.y > .5 ? vec3(0, 0, 1) : vec3(0, 1, 0);
  vec2 spot = vec2(dot(vPrintAt, u), dot(vPrintAt, v));
  // The bottom of the engraved logo never touched the print bed or the polish, so it stays matte and lined.
  float engraved = uShell.x > 0. ? flatness * smoothstep(7.8, 7.95, vPrintAt.z) * smoothstep(8.35, 8.2, vPrintAt.z) * step(edgeOf(vPrintAt.xy), -4.) : 0.;
  float onBed = step(0., along * uBed) * (1. - engraved), row = (spot.x + spot.y) * .70711 / LINE;
  // Flat faces are filled with diagonal lines, inside a few loops that follow the outline of the big parts.
  vec2 across = vec2(.70711);
  float inward = -edgeOf(spot);
  if (uShell.x > 0. && inward < LOOPS) {
    row = inward / LINE;
    across = -normalize(vec2(edgeOf(spot + vec2(.05, 0)) - edgeOf(spot - vec2(.05, 0)), edgeOf(spot + vec2(0, .05)) - edgeOf(spot - vec2(0, .05))) + 1e-5);
  }
  float lines = visible(row);
  float fill = mix(lineSlope(row, .2, .16), lineSlope(row, .075, .09), onBed) * lines + (ripple(row * .27) - .5) * .05 * visible(row * .27);   // the bed side is squashed flatter
  vec2 top = across * fill + grain(spot * 2.3, visible(spot.x * 2.3)) * .05;
  slope += (u * top.x + v * top.y) * flatness;
  // The outside of the wallet is sanded and polished after printing, so only the inside keeps its lines.
  float polished = uShell.x > 0. ? max(smoothstep(-1.2, -.7, edgeOf(vPrintAt.xy)), smoothstep(7.5, 7.9, abs(vPrintAt.z))) : 0.;
  polished = max(polished, uPolished) * (1. - engraved);
  float rough = 1. - polished;
  slope *= rough;
  vec3 tilt = normalMatrix * slope;
  normal = normalize(normal - tilt + normal * dot(normal, tilt));
  float smudge = cloud(spot * .09 + along * 3.) * .6 + cloud(spot * .31 + 7.) * .4;
  float printed = roughnessFactor + (smudge - .5) * .12 - flatness * onBed * .06 + (1. - seen) * .06 * (1. - flatness);
  roughnessFactor = clamp(mix(printed, POLISH + (smudge - .5) * .05, polished), .15, 1.);
  diffuseColor.rgb *= 1. + engraved * .9;
  diffuseColor.rgb *= 1. + rough * ((ripple(layer) - .5) * .2 * seen * (1. - flatness) + (ripple(row) - .5) * .16 * lines * flatness);
}
`;

/** Adds the printed lines to a material. Works on any size because it is drawn from the part's own millimetres. */
function addPrintLines(material, [axis, bed, shell = NO_LOOPS, polished = false]) {
  material.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, { uAxis: { value: axis }, uBed: { value: bed }, uShell: { value: shell }, uPolished: { value: polished ? 1 : 0 } });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vPrintAt; varying vec3 vPrintFace;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPrintAt = position * 10.; vPrintFace = normal;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${SURFACE}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${PRINTED_FACE}`);
  };
  material.customProgramCacheKey = () => 'printed';
  return material;
}

/** Swaps the plain colours from the file for real-looking materials. */
export function dress(mesh, name) {
  const base = mesh.material;
  if (PRINTS[name]) {
    mesh.material = addPrintLines(base.clone(), PRINTS[name]);
  } else if (/^(payment-card|id-card)/.test(name)) {
    mesh.material = new THREE.MeshPhysicalMaterial({ map: base.map, roughness: .42, clearcoat: .9, clearcoatRoughness: .16 });
  } else if (/board$/.test(name)) {
    mesh.material = new THREE.MeshPhysicalMaterial({ map: base.map, color: base.color, roughness: .5, clearcoat: .55, clearcoatRoughness: .28 });
  } else {
    mesh.material = base.clone();
  }
}

/** The see-through version of a printed part, for showing the lock. */
export function clearPlastic() {
  return new THREE.MeshPhysicalMaterial({ color: '#f6f8fb', roughness: .1, transmission: 1, thickness: .1, ior: 1.45 });
}

function panel(width, height, at, power, colour) {
  const light = new THREE.Mesh(new THREE.PlaneGeometry(width, height), new THREE.MeshBasicMaterial({ color: new THREE.Color(colour).multiplyScalar(power), side: THREE.DoubleSide }));
  light.position.set(...at);
  light.lookAt(0, 0, 0);
  return light;
}

/** A photo studio around the wallet: one big soft light, a tall strip light and a bright back wall. */
export function studio(renderer) {
  const room = new THREE.Scene();
  const walls = new THREE.Mesh(new THREE.SphereGeometry(60, 32, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide,
    vertexShader: 'varying vec3 at; void main() { at = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: /* glsl */`varying vec3 at; void main() { vec3 low = vec3(.15, .13, .21), high = vec3(.6, .57, .7);
      float left = max(dot(at, normalize(vec3(-.86, .42, .42))), 0.), right = max(dot(at, normalize(vec3(.78, .3, .55))), 0.), rim = max(dot(at, normalize(vec3(.8, .22, -.55))), 0.);
      vec3 colour = mix(low, high, smoothstep(-.7, .9, at.y)) + vec3(1., .96, .92) * (3.3 * pow(left, 5.) + 1.5 * pow(right, 9.) + 1.7 * pow(rim, 6.));
      gl_FragColor = vec4(colour, 1.);
    }`,
  }));
  room.add(walls,
    panel(30, 22, [-20, 27, 24], 7.5, '#fff5ea'), panel(6, 40, [34, 6, 12], 6, '#ffffff'),
    panel(5, 34, [-38, 2, -6], 4.5, '#eee8ff'), panel(34, 8, [4, 34, -20], 6, '#ffffff'), panel(40, 14, [0, -34, 16], .9, '#d9ccff'));
  const maker = new THREE.PMREMGenerator(renderer), light = maker.fromScene(room, .012).texture;
  maker.dispose();
  room.traverse(({ geometry, material }) => { geometry?.dispose(); material?.dispose(); });
  return light;
}

const FINISH = {
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse; uniform float uTime; varying vec2 vUv;
    float noise(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + uTime) * 43758.5453); }
    void main() {
      vec4 colour = texture2D(tDiffuse, vUv);
      vec2 off = vUv - .5;
      colour.rgb *= 1. - dot(off, off) * .1;
      colour.rgb += (noise(gl_FragCoord.xy) - .5) * .016;
      gl_FragColor = colour;
    }`,
};

const TOP = .8 - .04;                      // three's neutral tone curve leaves colours under this alone
function toned({ r, g, b }) {
  const low = Math.min(r, g, b), off = low < .08 ? low - 6.25 * low * low : .04, [x, y, z] = [r - off, g - off, b - off], peak = Math.max(x, y, z);
  if (peak < TOP) return [x, y, z];
  const next = 1 - (1 - TOP) ** 2 / (peak + 1 - 2 * TOP), wash = 1 - 1 / (.15 * (peak - next) + 1);
  return [x, y, z].map(v => v * next / peak * (1 - wash) + next * wash);
}

/** The camera finish shifts colours a little. This finds the colour to paint so the background ends up as asked. */
export function paint(goal) {
  const wanted = [goal.r, goal.g, goal.b].map(v => Math.min(v, .93));
  let tries = goal.clone();
  for (let i = 0; i < 40; i++) {
    const got = toned(tries);
    tries = new THREE.Color(...['r', 'g', 'b'].map((key, n) => Math.max(tries[key] + (wanted[n] - got[n]) * .8, 0)));
  }
  return tries;
}

/** The camera finish: soft shadows in the corners, a touch of film grain and darker edges. */
export function camera3D(renderer, scene, camera) {
  const target = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  const corners = new GTAOPass(scene, camera, 1, 1);
  corners.updateGtaoMaterial({ radius: .75, distanceExponent: 1.2, thickness: 1.4, scale: 1.25, samples: 16, screenSpaceRadius: false });
  corners.blendIntensity = .95;
  const resize = corners.setSize.bind(corners);
  corners.setSize = (w, h) => resize(Math.round(w / 2), Math.round(h / 2));    // half size looks the same here and runs four times faster
  const finish = new ShaderPass(FINISH);
  [new RenderPass(scene, camera), corners, new OutputPass(), finish].forEach(pass => composer.addPass(pass));
  return {
    size(w, h, ratio) { composer.setPixelRatio(ratio); composer.setSize(w, h); },
    draw(time) { finish.uniforms.uTime.value = time % 10; composer.render(); },
  };
}
