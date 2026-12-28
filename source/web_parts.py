"""Step 1: turns the printable parts into light pieces for a website.

Run: python web_parts.py <output folder>
Each piece is named part__material, so the next step can colour it.
"""
import sys
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "resia-3d" / "source"))
import dims as d
import electronics as e
import lock
import qr
import shell
from shapes import block, label, rod

PI_LOW = d.Z_DECK_LO - d.PI_STANDOFF - 1.4
SMALL_LOW = d.Z_DECK_LO - d.PCB_T
CARD_PX = 12          # pixels per millimetre on the card pictures


def mesh_of(shape, tolerance=0.05, angle=0.2):
    pieces = []
    for solid in [s for v in shape.vals() for s in v.Solids()]:
        points, faces = solid.tessellate(tolerance, angle)
        piece = trimesh.Trimesh([p.toTuple() for p in points], faces, process=False)
        piece.merge_vertices(digits_vertex=4)
        piece.update_faces(piece.nondegenerate_faces())
        pieces.append(piece)
    result = trimesh.util.concatenate(pieces)
    result.remove_unreferenced_vertices()
    return result


def split_board(shape, low, metal_test):
    """Board stays board coloured. Anything standing on it is metal or black plastic."""
    mesh = mesh_of(shape)
    centre = mesh.triangles_center
    raised = centre[:, 2] < low - 0.02
    metal = raised & metal_test(centre)
    groups = {"board": ~raised, "metal": metal, "chip": raised & ~metal}
    return {name: mesh.submesh([mask], append=True) for name, mask in groups.items() if mask.any()}


def pi_pads():
    x0, y0 = d.PI_X + d.PI_W - d.PI_HOLE, d.PI_Y + 8.37
    pads = [rod(x0 + side * 1.27, y0 + i * 2.54, PI_LOW - 0.05, PI_LOW + 0.02, 1.6) for i in range(20) for side in (-1, 1)]
    return trimesh.util.concatenate([mesh_of(p, 0.1, 0.6) for p in pads])


def logo_paint():
    """Colour for the bottom of the engraved letters."""
    return label("RESIA", d.WIDTH / 2, 20.0, d.Z_FRONT - 0.42, 9.0, 0.06, font="Avenir Next", kind="bold")


def pieces():
    squares, _, _ = qr.tile_squares()
    pi = split_board(e.raspberry_pi(), PI_LOW, lambda c: (c[:, 0] < d.PI_X + 5.2) | (c[:, 1] < d.PI_Y + 1.2))
    charger = split_board(e.charger(), SMALL_LOW, lambda c: c[:, 1] < d.CH_Y + 7.0)
    amp = split_board(e.amp(), SMALL_LOW, lambda c: np.zeros(len(c), bool))
    found = {
        "front-cover__shell": mesh_of(shell.front_cover(), 0.03, 0.12), "logo__paint": mesh_of(logo_paint()),
        "card-tray__graphite": mesh_of(shell.card_tray()), "electronics-frame__graphite": mesh_of(shell.frame()),
        "back-plate__shell": mesh_of(shell.back_plate(), 0.06, 0.3),
        "card-slider__accent": mesh_of(lock.lifter()), "lock-gate__accent": mesh_of(lock.gate()),
        "lock-pins__metal": mesh_of(lock.pins()), "lock-slider__brass": mesh_of(lock.slider()),
        "servo-arm__white": mesh_of(e.servo_arm()), "lock-motor__chip": mesh_of(e.servo_body()),
        "qr-tile__white": mesh_of(qr.tile_base()), "qr-squares__ink": mesh_of(squares),
        "mic-ring__soft": mesh_of(lock.mic_gasket()), "microphones__violet": mesh_of(e.microphones()),
        "magnets__metal": mesh_of(e.magnets()), "battery__foil": mesh_of(e.battery()),
        "speaker__chip": mesh_of(e.speaker()), "buzzer__metal": mesh_of(e.motor()),
        "end-switches__chip": mesh_of(e.end_switches()),
        "light-white__lampwhite": mesh_of(e.lights()[0]), "light-red__lampred": mesh_of(e.lights()[1]),
        "raspberry-pi-pads__brass": pi_pads(), "id-card__idcard": mesh_of(e.id_card(), 0.03, 0.12),
    }
    x = d.POCKET_X1 + 0.6
    for name, z in (("payment-card-back__cardback", 10.5), ("payment-card-front__cardfront", 11.5)):
        found[name] = mesh_of(block(x, d.CARD_Y, z, x + d.CARD_W, d.CARD_Y + d.CARD_L, z + d.CARD_T, 3.18), 0.03, 0.12)
    for board, split, colour in (("raspberry-pi", pi, "pcbgreen"), ("charger", charger, "pcbblue"), ("speaker-amp", amp, "pcbblue")):
        for kind, mesh in split.items():
            found[f"{board}-{kind}__{colour if kind == 'board' else kind}"] = mesh
    return found


def phone():
    """A plain phone with no brand, 71.6 x 147.6 x 7.8 mm."""
    body = block(-0.1, -0.8, -7.8, 71.5, 146.8, 0, 13)
    body = body.faces(">Z").edges().fillet(1.8).faces("<Z").edges().fillet(1.8)
    bump = block(5.0, 108.0, -0.2, 24.0, 142.0, 2.2, 9.0).faces(">Z").edges().fillet(0.9)
    lenses = [rod(14.5, y, 2.0, 3.6, 13.0).faces(">Z").edges().fillet(0.4) for y in (117.5, 132.5)]
    glass = [rod(14.5, y, 3.55, 3.7, 10.4) for y in (117.5, 132.5)]
    return {"phone-body__phone": mesh_of(body, 0.06, 0.24), "phone-bump__phone": mesh_of(bump, 0.06, 0.26),
            "phone-lens-rings__metal": trimesh.util.concatenate([mesh_of(p, 0.06, 0.26) for p in lenses]),
            "phone-lenses__glass": trimesh.util.concatenate([mesh_of(p, 0.06, 0.26) for p in glass])}


def write_glb(items, path):
    scene = trimesh.Scene()
    for name, mesh in items.items():
        mesh.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(name=name))
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    path.write_bytes(scene.export(file_type="glb"))
    print(path.name, sum(len(m.faces) for m in items.values()), "triangles")


def font(size, bold=True):
    return ImageFont.truetype("/System/Library/Fonts/Avenir Next.ttc", size, index=0 if bold else 5)


def card_picture(path, top, bottom, ink, title, chip=True):
    w, h = round(d.CARD_W * CARD_PX), round(d.CARD_L * CARD_PX)
    ramp = np.linspace(0, 1, h)[:, None, None]
    pixels = np.array(top) * (1 - ramp) + np.array(bottom) * ramp
    image = Image.fromarray(np.broadcast_to(pixels, (h, w, 3)).astype("uint8").copy())
    draw = ImageDraw.Draw(image, "RGBA")
    for i, radius in enumerate((430, 330, 230)):
        draw.ellipse([w - radius, 250 - radius // 2, w + radius, 250 + radius * 1.5], fill=(255, 255, 255, 16 + 6 * i))
    draw.text((44, 40), title, font=font(44), fill=ink)
    if chip:
        box = [44, 128, 44 + 105, 128 + 128]
        draw.rounded_rectangle(box, 18, fill=(233, 196, 106))
        for y in (170, 212):
            draw.line([box[0], y, box[2], y], fill=(150, 112, 40), width=4)
        draw.line([96, 128, 96, 170], fill=(150, 112, 40), width=4)
        draw.line([96, 212, 96, 256], fill=(150, 112, 40), width=4)
        for i in range(3):
            draw.arc([w - 150 - i * 18, 150 - i * 18, w - 70 + i * 18, 230 + i * 18], -45, 45, fill=ink, width=7)
    draw.text((44, h - 110), "0000 0000 0000 0000", font=font(40), fill=ink)
    image.save(path, optimize=True)


def main(folder):
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    write_glb(pieces(), out / "wallet-pieces.glb")
    write_glb(phone(), out / "phone-pieces.glb")
    card_picture(out / "cardfront.png", (92, 64, 226), (48, 28, 150), (255, 255, 255), "Sample card")
    card_picture(out / "cardback.png", (255, 176, 64), (240, 140, 40), (255, 255, 255), "Sample card")
    card_picture(out / "idcard.png", (246, 243, 236), (214, 226, 222), (52, 60, 72), "Sample ID", chip=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
