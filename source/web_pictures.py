"""Draws the pictures that go on the cards, circuit boards and battery. Everything on them is made up."""
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import dims as d

CARD_PX, BOARD_PX = 14, 22      # pixels per millimetre
WHITE = (236, 238, 232)


def font(size, bold=True):
    return ImageFont.truetype("/System/Library/Fonts/Avenir Next.ttc", size, index=0 if bold else 5)


def with_back(front, colour):
    """Puts the back of the card, with its dark stripe, beside the front."""
    w, h = front.size
    both = Image.new("RGB", (w * 2, h), colour)
    both.paste(front, (0, 0))
    draw = ImageDraw.Draw(both)
    draw.rectangle([w + 60, 0, w + 200, h], fill=(18, 18, 20))
    draw.rectangle([w + 260, 90, w + 360, h - 380], fill=(232, 230, 222))
    return both


def save(image, folder, name, mirrored=False):
    """Boards face the phone, so their pictures are flipped to read the right way from that side."""
    picture = ImageOps.mirror(image) if mirrored else image
    picture.convert("RGB").save(folder / f"{name}.jpg", quality=88, optimize=True)


def waves(width, height, seed, bands):
    """Thin wavy lines, like the ones on a real bank card."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:height, 0:width] / width
    field = sum(rng.uniform(.3, 1) / k * np.sin(x * k * rng.uniform(2, 4) + y * k * rng.uniform(1, 3) + rng.uniform(0, 6)) for k in range(1, 6))
    edge = np.abs((field * bands) % 1 - .5) * 2
    return np.clip((edge - .9) / .1, 0, 1)


def card(folder, name, top, bottom, title, seed):
    w, h = round(d.CARD_W * CARD_PX), round(d.CARD_L * CARD_PX)
    ramp = np.linspace(0, 1, h)[:, None, None]
    glow = np.exp(-(((np.mgrid[0:h, 0:w][1] / w - .8) ** 2 + (np.mgrid[0:h, 0:w][0] / w - .4) ** 2) / .35))[:, :, None]
    base = np.array(top) * (1 - ramp) + np.array(bottom) * ramp + glow * 34 + waves(w, h, seed, 7)[:, :, None] * 26
    image = Image.fromarray(np.clip(base, 0, 255).astype("uint8"))
    draw = ImageDraw.Draw(image)
    draw.text((46, 44), title, font=font(46), fill=WHITE)
    for i in range(4):
        r = 14 + i * 13
        draw.arc([w - 150 - r, 190 - r, w - 150 + r, 190 + r], -42, 42, fill=WHITE, width=6)
    draw.text((46, h - 190), "0000 0000 0000 0000", font=font(48), fill=(214, 216, 224))
    draw.text((46, h - 112), "SAMPLE NAME", font=font(32, False), fill=(214, 216, 224))
    draw.text((w - 46, h - 112), "00/00", font=font(32, False), fill=(214, 216, 224), anchor="ra")
    save(with_back(image, tuple(bottom)), folder, name)


def id_card(folder):
    w, h = round(d.CARD_W * CARD_PX), round(d.CARD_L * CARD_PX)
    base = np.array((238, 236, 226)) * np.ones((h, w, 1)) - waves(w, h, 5, 12)[:, :, None] * np.array((26, 14, 8))
    image = Image.fromarray(np.clip(base, 0, 255).astype("uint8"))
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, w, 128], fill=(44, 74, 104))
    draw.text((46, 34), "Sample ID", font=font(50), fill=WHITE)
    draw.rounded_rectangle([46, 180, 336, 556], 14, fill=(196, 206, 212))
    draw.ellipse([128, 250, 254, 396], fill=(134, 148, 160))
    draw.pieslice([76, 420, 306, 720], 180, 360, fill=(134, 148, 160))
    draw.rectangle([46, 556, 336, 740], fill=(238, 236, 226))
    for i, wide in enumerate((300, 240, 280, 180)):
        draw.rounded_rectangle([376, 200 + i * 86, 376 + wide, 222 + i * 86], 8, fill=(92, 102, 114))
    draw.text((46, 640), "NOT A REAL ID", font=font(40), fill=(150, 60, 50))
    save(with_back(image, (226, 224, 214)), folder, "idcard")


def _traces(draw, rng, w, h, colour, count):
    """Copper paths under the coloured coating, turning at 45 degrees like real ones."""
    for _ in range(count):
        x, y = rng.randrange(w), rng.randrange(h)
        points = [(x, y)]
        for _ in range(rng.randrange(2, 6)):
            dx, dy = rng.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)])
            step = rng.randrange(20, 130)
            x, y = x + dx * step, y + dy * step
            points.append((x, y))
        draw.line(points, fill=colour, width=rng.choice([4, 4, 5, 8]), joint="curve")
        for px, py in (points[0], points[-1]):
            draw.ellipse([px - 7, py - 7, px + 7, py + 7], fill=colour)
            draw.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(30, 26, 20))


def _board_base(wide, tall, seed, coat, copper, count):
    w, h, rng = round(wide * BOARD_PX), round(tall * BOARD_PX), random.Random(seed)
    image = Image.new("RGB", (w, h), coat)
    _traces(ImageDraw.Draw(image), rng, w, h, copper, count)
    return image.filter(ImageFilter.GaussianBlur(.8)), rng


def _outline(draw, x, y, w, h, tall, text=""):
    """White printed outline around a part. x, y is its lower left corner in millimetres."""
    box = [(x - .3) * BOARD_PX, (tall - y - h - .3) * BOARD_PX, (x + w + .3) * BOARD_PX, (tall - y + .3) * BOARD_PX]
    draw.rectangle(box, outline=WHITE, width=3)
    if text:
        draw.text((box[0], box[1] - 26), text, font=font(22), fill=WHITE)


def _mirrored_text(image, x, y, text, size):
    """The board picture is flipped at the end, so writing is flipped here first."""
    face = font(size)
    left, top, right, bottom = face.getbbox(text)
    stamp = Image.new("L", (right + 4, bottom + 4), 0)
    ImageDraw.Draw(stamp).text((0, 0), text, font=face, fill=255)
    image.paste(WHITE, (int(x), int(y)), stamp)


def boards(folder):
    pi, rng = _board_base(d.PI_W, d.PI_L, 11, (16, 84, 52), (26, 108, 68), 210)
    draw = ImageDraw.Draw(pi)
    for x, y, w, h in ((6.5, 20, 15, 15), (7.5, 37.6, 12, 12), (10.8, 1.6, 12, 11.4), (22.6, 7, 7.7, 51)):
        _outline(draw, d.PI_W - x - w, y, w, h, d.PI_L)
    for i in range(26):
        draw.text((rng.randrange(20, pi.width - 90), rng.randrange(30, pi.height - 50)), f"{rng.choice('RCL')}{rng.randrange(1, 90)}", font=font(17), fill=WHITE)
    save(pi, folder, "pipicture", mirrored=True)
    charger, _ = _board_base(d.CH_W, d.CH_L, 23, (22, 22, 26), (36, 36, 42), 70)
    draw = ImageDraw.Draw(charger)
    _outline(draw, d.CH_W - 14.1 - 4, 13.97 - 4, 8, 8, d.CH_L)
    for text, x, y in (("USB", 3, 21), ("BAT", 1, 9.2), ("5V OUT", 6.4, 3.6)):
        _mirrored_text(charger, x * BOARD_PX, y * BOARD_PX, text, 30)
    save(charger, folder, "chargerpicture", mirrored=True)
    amp, _ = _board_base(d.AMP_W, d.AMP_L, 31, (22, 22, 26), (36, 36, 42), 55)
    draw = ImageDraw.Draw(amp)
    _outline(draw, d.AMP_W - 7.4 - 3, 7.4, 3, 3, d.AMP_L)
    for text, x, y in (("AMP", 1.6, 15.2), ("SPK + -", 8.4, 15.2)):
        _mirrored_text(amp, x * BOARD_PX, y * BOARD_PX, text, 30)
    save(amp, folder, "amppicture", mirrored=True)


def battery(folder):
    w, h = 29 * 16, 33 * 16
    rng = np.random.default_rng(3)
    crinkle = Image.fromarray((rng.random((h // 14, w // 14)) * 255).astype("uint8")).resize((w, h), Image.BICUBIC)
    tone = 186 + (np.array(crinkle)[:, :, None] / 255 - .5) * 16
    image = Image.fromarray(np.clip(tone * np.array((1.0, 1.0, 1.015)), 0, 255).astype("uint8"))
    draw = ImageDraw.Draw(image)
    for i, text in enumerate(("3.7V  500mAh", "Li-ion polymer", "+  protected")):
        draw.text((60, 170 + i * 46), text, font=font(34 if i == 0 else 27, i == 0), fill=(54, 54, 60))
    save(image, folder, "batterypicture", mirrored=True)


def draw_all(folder):
    card(folder, "cardfront", (62, 44, 170), (22, 16, 78), "Sample card", 8)
    card(folder, "cardback", (20, 108, 112), (8, 46, 58), "Sample card", 21)
    id_card(folder)
    boards(folder)
    battery(folder)
