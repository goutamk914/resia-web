// Step 3: adds the named motions and makes the files smaller.
// Run: node add_motion.mjs <work folder> <output folder>
import { NodeIO, getBounds } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, meshopt, prune, weld } from '@gltf-transform/functions';
import { MeshoptEncoder } from 'meshoptimizer';
import { mkdirSync, statSync } from 'node:fs';

const [work, out] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const TO_METRES = 0.01;                                     // the pieces are drawn at 1 unit = 10 mm
const STROKE = .84, DWELL = .15, GATE_LIFT = .27, CARD_LIFT = 2.8;
// where each layer goes when the wallet is pulled apart (toward the front is plus)
const APART = { 'layer-cover': 9.4, 'layer-id': 7.6, 'layer-tray': 5.6, 'layer-cards': 3.4, 'layer-frame': 0,
  'layer-lock': -2.6, 'layer-electronics': -3.4, 'layer-mics': -5.4, 'layer-magnets': -6.6, 'layer-back': -8.4 };

const ease = t => t * t * (3 - 2 * t);
const easeOut = t => 1 - (1 - t) ** 3;
const spin = (axis, angle) => { const s = Math.sin(angle / 2); return [axis[0] * s, axis[1] * s, axis[2] * s, Math.cos(angle / 2)]; };
const gateRise = travel => Math.min(Math.max((travel - DWELL) / (STROKE - 2 * DWELL), 0), 1) * GATE_LIFT;

function clip(doc, name, seconds, moves, steps = 24) {
  const buffer = doc.getRoot().listBuffers()[0], animation = doc.createAnimation(name);
  const times = Float32Array.from({ length: steps + 1 }, (_, i) => i / steps * seconds);
  const input = doc.createAccessor(`${name}-times`).setType('SCALAR').setArray(times).setBuffer(buffer);
  for (const [node, path, value] of moves) {
    const values = Float32Array.from([...times].flatMap(t => value(t / seconds)));
    const output = doc.createAccessor(`${name}-values`).setType(path === 'rotation' ? 'VEC4' : 'VEC3').setArray(values).setBuffer(buffer);
    const sampler = doc.createAnimationSampler().setInput(input).setOutput(output).setInterpolation('LINEAR');
    animation.addSampler(sampler).addChannel(doc.createAnimationChannel().setTargetNode(node).setTargetPath(path).setSampler(sampler));
  }
}

function addMotion(doc) {
  const node = name => doc.getRoot().listNodes().find(n => n.getName() === name) ?? (() => { throw new Error(`Missing ${name}`); })();
  const root = node('resia-wallet').setScale([TO_METRES, TO_METRES, TO_METRES]);
  const layers = root.listChildren();
  const turn = doc.createNode('turn'), risingSpin = doc.createNode('rise-spin').addChild(turn), rise = doc.createNode('rise').addChild(risingSpin);
  layers.forEach(layer => turn.addChild(layer));
  root.addChild(rise);
  clip(doc, 'rise', 2.4, [
    [rise, 'translation', t => [0, -9 * (1 - easeOut(t)), 0]],
    [rise, 'rotation', t => spin([1, 0, 0], -Math.PI / 2 * (1 - easeOut(Math.min(t * 1.15, 1))))],
    [risingSpin, 'rotation', t => spin([0, 1, 0], Math.PI * 2 * (easeOut(t) - 1))],
  ], 48);
  clip(doc, 'turn', 10, [[turn, 'rotation', t => spin([0, 1, 0], Math.PI * 2 * t)]], 32);
  clip(doc, 'cards-up', .9, [[node('cards-and-slider'), 'translation', t => [0, CARD_LIFT * ease(t), 0]]]);
  clip(doc, 'lock', .8, [
    [node('slider-moves'), 'translation', t => [STROKE * ease(t), 0, 0]],
    [node('gate-moves'), 'translation', t => [0, 0, gateRise(STROKE * ease(t))]],
  ]);
  clip(doc, 'pull-apart', 1.4, Object.entries(APART).filter(([, z]) => z).map(([name, z]) => [node(name), 'translation', t => [0, 0, z * ease(t)]]));
}

async function save(from, to, change) {
  const doc = await io.read(`${work}/${from}`);
  change(doc);
  await doc.transform(dedup(), weld(), prune({ keepLeaves: false }));
  const plain = `${out}/${to}.glb`, small = `${out}/${to}-small.glb`;
  await io.write(plain, doc);
  await doc.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeNormal: 10 }));
  await io.write(small, doc);
  const box = getBounds(doc.getRoot().listScenes()[0]);
  console.log(to, 'mm', box.max.map((v, i) => +((v - box.min[i]) * 1000).toFixed(1)).join(' x '),
    '| clips', doc.getRoot().listAnimations().map(a => a.getName()).join(', ') || 'none', '| KB', [plain, small].map(f => Math.round(statSync(f).size / 1024)).join(' / '));
}

await save('wallet-plain.glb', 'resia-wallet', addMotion);
await save('phone-plain.glb', 'phone', doc => doc.getRoot().listNodes().find(n => n.getName() === 'phone').setScale([TO_METRES, TO_METRES, TO_METRES]));
