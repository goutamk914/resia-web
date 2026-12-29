// The pretend scam call: what each person says, when the gate shuts, and the trusted person who opens it.
const $ = id => document.getElementById(id);

// [seconds after pressing play, who is talking, what they say]
const CALL = [
  [.5, 'Caller', 'This is your bank. Someone is using your account right now.'],
  [3, 'Caller', 'Don’t hang up. Buy two gift cards and read me the numbers.'],
  [5.6, 'Resia app', 'Warning sign: a caller wants gift card numbers. Locking your cards.'],
  [7.4, 'Resia app', 'Locked. Everyone you trust just got an alert.'],
];
const SHUT_AT = 5.9, DONE_AT = 7.4;

/** The words under "Push the slider". */
export function hint(words) {
  $('try').lastElementChild.textContent = words;
}

function say(who, words) {
  const line = document.createElement('li'), name = document.createElement('b');
  line.className = who === 'Caller' ? 'caller' : 'resia';
  name.textContent = who;
  line.append(name, ` ${words}`);
  $('talk').append(line);
}

/** set(name, value) moves part of the wallet, and shake(seconds) buzzes it. */
export function makeCall({ set, shake }) {
  let timers = [];

  function stop() {
    timers.forEach(clearTimeout);
    timers = [];
  }

  function shut() {
    set('cards', 0);
    set('lock', 1);
    shake(1.5);
  }

  function play() {
    stop();
    $('talk').replaceChildren();
    $('trusted').hidden = true;
    hint('Push it now, then try again once the gate shuts.');
    set('lock', 0);
    set('cards', 0);
    timers = [
      ...CALL.map(([after, who, words]) => setTimeout(() => say(who, words), after * 1000)),
      setTimeout(shut, SHUT_AT * 1000),
      setTimeout(() => { $('trusted').hidden = false; }, DONE_AT * 1000),
    ];
  }

  function open() {
    stop();
    set('lock', 0);
    say('Trusted person', 'I called to check on them. It was a scam, so I’m opening the wallet.');
    $('call').focus({ preventScroll: true });          // this button is about to disappear, so keep the keyboard's place
    $('trusted').hidden = true;
    hint('It’s open again. Push the slider.');
  }

  function reset() {
    stop();
    $('talk').replaceChildren();
    $('trusted').hidden = false;
    hint('Go on, push the slider. It’s locked.');
  }

  $('call').addEventListener('click', play);
  $('trusted').addEventListener('click', open);
  return { reset };
}
