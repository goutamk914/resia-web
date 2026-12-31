# Resia website kit

Everything you need to put the moving 3D wallet on a website.

| File | What it's for |
|---|---|
| `index.html` | The finished page. The wallet stays in the middle and the notes around it point at its parts. Open it in any browser, even offline |
| `resia-wallet-web.glb` | The 3D wallet, with five motions built in (4 MB) |
| `phone.glb` | A plain phone with no brand, for the "snaps on" scene |
| `resia-wallet-loop.mp4` | An 8-second looping video, like the one WiFind uses |
| `resia-wallet-poster.jpg` | A still picture to show while the video loads |
| `source/logo.svg` | The logo, a shield with a card slot |
| `source/` | The code, if you want to change it |

## What people can do on the page

- Drag the wallet to turn it.
- Push the black slider, on the wallet or with the control next to it, to bring all four cards up.
- Play a pretend scam call and watch the yellow gate shut and the red light in the top edge come on. The slider won't move until a trusted person opens it.
- Pull the layers apart and tap any part to see what it does.

## The five motions

| Name | What happens |
|---|---|
| `rise` | The wallet comes up, stands and turns once |
| `turn` | One slow full turn, made to loop |
| `cards-up` | The slider goes up and lifts the cards |
| `lock` | The motor turns and the gate shuts over the cards |
| `pull-apart` | The layers spread out to show the inside |

Play `cards-up` and `lock` one at a time. In real life the gate can't shut while the cards are up.

## Pick one way to use it

**1. Use the finished page.** Change the words in `source/page.html`, then rebuild (see the end). Or edit the words straight in `index.html`. They're near the top, right after the styles.

**2. Paste the 3D wallet into another site.** Put `resia-wallet-web.glb` next to your page and paste this:

```html
<script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/4.4.0/model-viewer.min.js"></script>

<model-viewer id="wallet" src="resia-wallet-web.glb" alt="The Resia wallet in 3D"
  animation-name="rise" camera-controls disable-zoom shadow-intensity="1"
  camera-orbit="25deg 80deg 0.5m" max-camera-orbit="auto auto 0.6m"
  style="width:100%;height:600px"></model-viewer>
<button id="cards">Slide the cards up</button>

<script>
  const wallet = document.getElementById('wallet');
  const play = (name) => {
    wallet.animationName = name;
    wallet.currentTime = 0;
    wallet.updateComplete.then(() => wallet.play({ repetitions: 1 }));
  };
  wallet.addEventListener('load', () => play('rise'));
  document.getElementById('cards').addEventListener('click', () => play('cards-up'));
</script>
```

It has to be on a website or a local server. It won't load if you just double-click the file.

**3. Use the video.** This is what WiFind does, and it works in any website builder:

```html
<video src="resia-wallet-loop.mp4" poster="resia-wallet-poster.jpg" autoplay muted loop playsinline style="width:100%"></video>
```

## A prompt for an AI website builder

Upload `resia-wallet-web.glb`, then paste this:

> Build a one-page product site for Resia, a magnetic phone wallet designed to lock your cards when a call sounds like a scam. Use Three.js and the file resia-wallet-web.glb. It's in meters, so scale it up by 100. It has five animation clips: rise, turn, cards-up, lock and pull-apart. Keep the wallet fixed on screen while the page scrolls. On load, play rise, then cards-up. As people scroll, match each clip's time to the scroll position: cards-up for "Push the slider, take your card", lock for "A scam call shuts the gate", and pull-apart for "What's inside". Run cards-up backward before lock. For lock, make the parts named front-cover, card-tray and id-card see-through so the gate is visible. Use lilac (#cdbffa), near-black (#191427) and light blue (#a9d8f2) behind the yellow gate in the lock scene. Keep the outside black, and the gate and the lock slider yellow. Say clearly that this is a design and the first prototype hasn't been built. Respect reduced-motion settings and make it work on phones.

## Before you share it

- **It's a design, not a tested product.** The page says so at the bottom. Keep that line until the prototype works.
- **The QR code is a placeholder.** It goes to `example.com`.
- **The cards and ID are made-up samples.** The phone isn't a real model.
- **There's no contact button yet.** Add one with an address you're happy to make public.

## Rebuild the page

| File in `source` | What it does |
|---|---|
| `page.html`, `page.css` | The words and the layout |
| `stops.js` | How the wallet stands in each section, and which part each note points at |
| `app.js` | Scrolling, the camera and the speed settings for slower computers |
| `look.js` | The plastic, the lights and the shadows |
| `pointers.js` | The lines from the notes to the parts |
| `play.js`, `drag.js`, `call.js` | The sliders and picking parts, dragging, and the pretend call |

You need Node.js and Python 3. From the `source` folder:

```bash
npm install && bash build.sh
```

## Put changes online

Push to `main`, and GitHub updates the live page by itself. Only `index.html` is published. Everything else stays in this repo.

The page asks search engines not to list it. When you want people to find it, delete the `robots` line in `source/page.html` and rebuild.

## Change the wallet itself

This one is harder. You need Blender, plus Python with `cadquery`, `trimesh`, `numpy` and `pillow`. The `resia-4card` folder has to sit next to this one, because the shapes and the lock's movements come from there. It isn't in this repo. Colors are at the top of `make_model.py`. Each part's material is the word after `__` in `web_parts.py`.

From the `source` folder, after `npm install`:

```bash
python3 web_parts.py work
```

```bash
blender -b -P make_model.py -- work glb
```

```bash
node add_motion.mjs work work/out
```

```bash
cp work/out/resia-wallet-small.glb work/out/phone-small.glb models/ && cp work/out/resia-wallet.glb ../resia-wallet-web.glb && cp work/out/phone.glb ../phone.glb && bash build.sh
```

To make the video again, this saves 240 pictures into `work/frames`. It takes a while. Then `ffmpeg` joins them:

```bash
blender -b -P make_model.py -- work video 0 239
```

```bash
ffmpeg -y -framerate 30 -i work/frames/f%04d.png -c:v libx264 -crf 19 -pix_fmt yuv420p -movflags +faststart -an ../resia-wallet-loop.mp4
```
