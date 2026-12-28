"""Step 1: turns the printable parts into light pieces for a website.

Run: python web_parts.py <output folder>
Each piece is named part__material, so the next step can colour it.
"""
import sys
from pathlib import Path
import cadquery as cq
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "resia-3d" / "source"))
import dims as d
import electronics as e
import lock
import qr
import shell
from shapes import block, cut, rod
import web_electronics as real
import web_pictures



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


def card_chip(x, y, z):
    """The gold contacts on a bank card, with thin grooves between them."""
    chip = block(x, y, z - 0.05, x + 9.6, y + 12.0, z + 0.06, 1.6)
    grooves = [block(x - 0.1, y + v, z + 0.01, x + 3.1, y + v + 0.28, z + 0.1) for v in (2.7, 5.9, 9.0)]
    grooves += [block(x + 6.5, y + v, z + 0.01, x + 9.7, y + v + 0.28, z + 0.1) for v in (2.7, 5.9, 9.0)]
    grooves += [block(x + a, y - 0.1, z + 0.01, x + a + 0.28, y + 12.1, z + 0.1) for a in (3.1, 6.3)]
    return cut(chip, *grooves)


def payment_cards():
    x = d.POCKET_X1 + 0.6
    return {f"payment-card-{side}__card{side}": block(x, d.CARD_Y, z, x + d.CARD_W, d.CARD_Y + d.CARD_L, z + d.CARD_T, 3.18)
            for side, z in (("back", 10.5), ("front", 11.5))}


def bought_parts():
    """Each bought part comes in pieces, one for each material."""
    groups = {"raspberry-pi": real.raspberry_pi(), "charger": real.charger(), "speaker-amp": real.amp(), "battery": real.battery(),
              "lock-motor": real.servo(), "microphones": real.microphones(), "speaker": real.speaker(), "buzzer": real.motor()}
    return {f"{part}-{piece}": shape for part, group in groups.items() for piece, shape in group.items()}


def pieces():
    squares, _, _ = qr.tile_squares()
    white_light, red_light = e.lights()
    chip_y = d.CARD_Y + d.CARD_L - 23.4
    shapes = {
        "front-cover__blackprint": shell.front_cover(), "logo__whiteprint": shell.logo_inlay(),
        "card-tray__greyprint": shell.card_tray(), "electronics-frame__greyprint": shell.frame(),
        "back-plate__blackprint": shell.back_plate(), "card-slider__blackprint": lock.lifter(),
        "lock-gate__orangeprint": lock.gate(), "lock-slider__orangeprint": lock.slider(), "lock-pins__whiteprint": lock.pins(),
        "servo-arm__cream": e.servo_arm(), "qr-tile__whiteprint": qr.tile_base(), "qr-squares__blackprint": squares,
        "mic-ring__rubber": lock.mic_gasket(), "magnets__magnet": real.magnets(), "screws__metal": real.screws(),
        "end-switches__chip": e.end_switches(), "light-white__lampwhite": white_light, "light-red__lampred": red_light,
        "id-card__idcard": e.id_card(), "card-chip__gold": card_chip(d.POCKET_X1 + 4.4, chip_y, 11.5 + d.CARD_T),
        **payment_cards(), **bought_parts(),
    }
    smooth = ("front-cover", "logo", "id-card", "payment-card", "card-slider")
    return {name: mesh_of(shape, 0.03, 0.12) if name.startswith(smooth) else mesh_of(shape) for name, shape in shapes.items()}


def phone():
    """A plain phone with no brand, 71.6 x 147.6 x 7.8 mm."""
    body = block(-0.1, -0.8, -7.8, 71.5, 146.8, 0, 13)
    body = body.faces(">Z").edges().fillet(1.8).faces("<Z").edges().fillet(1.8)
    glass = block(1.5, 0.8, -0.3, 69.9, 145.2, 0.06, 11.4).faces(">Z").edges().fillet(0.05)
    bump = block(5.0, 108.0, -0.2, 24.0, 142.0, 2.2, 9.0).faces(">Z").edges().fillet(0.9)
    lenses = [rod(14.5, y, 2.0, 3.6, 13.0).faces(">Z").edges().fillet(0.4) for y in (117.5, 132.5)]
    lens_glass = [rod(14.5, y, 3.55, 3.7, 10.4) for y in (117.5, 132.5)]
    return {"phone-body__phone": mesh_of(body, 0.06, 0.24), "phone-back__phoneglass": mesh_of(glass, 0.06, 0.24), "phone-bump__phoneglass": mesh_of(bump, 0.06, 0.26),
            "phone-lens-rings__metal": trimesh.util.concatenate([mesh_of(p, 0.06, 0.26) for p in lenses]),
            "phone-lenses__glass": trimesh.util.concatenate([mesh_of(p, 0.06, 0.26) for p in lens_glass])}


def write_glb(items, path):
    scene = trimesh.Scene()
    for name, mesh in items.items():
        mesh.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(name=name))
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    path.write_bytes(scene.export(file_type="glb"))
    print(path.name, sum(len(m.faces) for m in items.values()), "triangles")


def main(folder):
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    write_glb(pieces(), out / "wallet-pieces.glb")
    write_glb(phone(), out / "phone-pieces.glb")
    web_pictures.draw_all(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
