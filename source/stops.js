// What each section of the page shows, and the spots on the wallet the words point at.

// One stop for each section. Angles are in degrees. wide and tall are how much space the wallet needs there,
// in units of 10 mm, so smaller numbers bring it closer. lift moves it up or down.
export const STOPS = [
  { ground: '#cdbffa', turn: -27, tilt: 7, wide: 8.4, tall: 14.2, lift: -1.4, cards: 1, lock: 0, apart: 0, phone: 0, clear: 0 },
  { ground: '#cdbffa', turn: -30, tilt: 6, wide: 8.8, tall: 16.2, lift: -2.1, cards: 0, lock: 0, apart: 0, phone: 1, clear: 0 },
  { ground: '#dcd2ff', turn: -40, tilt: 13, wide: 8.2, tall: 14, lift: -1.4, cards: 1, lock: 0, apart: 0, phone: 0, clear: 0 },
  { ground: '#a9d8f2', turn: -15, tilt: 30, wide: 7.8, tall: 10.6, lift: -.8, cards: 0, lock: 1, apart: 0, phone: 0, clear: 1 },
  { ground: '#cdbffa', turn: 203, tilt: 7, wide: 8.2, tall: 12, lift: 0, cards: 0, lock: 0, apart: 0, phone: 0, clear: 0 },
  { ground: '#e6deff', turn: 232, tilt: 15, wide: 20.6, tall: 13.6, lift: -.2, cards: 0, lock: 0, apart: 1, phone: 0, clear: 0 },
];

// Which part of the trip between two stops each thing moves in. The cards go down before the gate shuts.
export const WINDOWS = { cards: [.05, .5], lock: [.6, .95], clear: [.35, .75], phone: [.1, .9] };
export const CARDS_RISING = [.45, .95];
export const GATE_OPENING = [.05, .3];

// Spots on the wallet: [part, place in millimetres (x right, y up, z away from the phone), which way that face points]
const FRONT = [0, 0, 1], RIGHT = [1, 0, 0], BACK = [0, 0, -1], ANY = null;
export const SPOTS = {
  slider: ['card-slider', [73, 26.8, 11.3], RIGHT],
  cards: ['payment-card-front', [48, 84, 13.1], FRONT],
  idSlot: ['front-cover', [35.7, 90.8, 17.1], FRONT],
  magnets: ['back-plate', [71.2, 60, 1.4], RIGHT],
  camera: ['phone-lens-rings', [18, 132.5, 3.6], FRONT],
  gate: ['lock-gate', [14, 93.2, 9.2], ANY],
  light: ['light-red', [40.2, 103, 5.7], ANY],      // just beside it, so the dot doesn't cover the light
  mic: ['mic-funnel', [15.2, 73, -.4], BACK],
  code: ['qr-sticker', [24, 60.5, .1], BACK],
  frontCover: ['front-cover', [67.5, 58, 14.9], ANY],
  innerCards: ['card-slider', [73, 27, 11.3], ANY],
  tray: ['card-tray', [62, 60, 11], ANY],
  frame: ['electronics-frame', [66, 3, 4], ANY],
  board: ['main-board-board', [35, 20, 5.8], ANY],
  battery: ['battery-pouch', [46, 48, 3], ANY],
  motor: ['lock-motor-case', [58, 80, 2.5], ANY],
  innerMic: ['mic-board-board', [12, 75, 5.3], ANY],
  ring: ['magnets', [50, 94, .7], ANY],
  innerCode: ['qr-sticker', [22, 70, .1], ANY],
};

// The pieces that light up when you pick a part in the last section.
export const GROUPS = {
  frontCover: ['front-cover'], innerCards: ['payment-card-front', 'payment-card-second', 'payment-card-third', 'payment-card-back', 'card-chip', 'card-slider'],
  tray: ['card-tray'], frame: ['electronics-frame'], board: ['main-board-board', 'main-board-chip', 'main-board-metal'],
  battery: ['battery-pouch', 'battery-tape'], motor: ['lock-motor-case', 'motor-arm', 'lock-slider', 'lock-gate'],
  innerMic: ['mic-funnel', 'mic-board-board', 'mic-board-can'], ring: ['magnets'], innerCode: ['qr-sticker'],
};
