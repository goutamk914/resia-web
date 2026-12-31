"""Step 1: turns the printable parts into light pieces for a website.

Run: python web_parts.py <output folder>
Each piece is named part__material, so the next step can colour it.
"""
import json
import sys
from pathlib import Path
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "resia-4card" / "source"))
import dims as d
import electronics as e
import lock
import qr
import shell
from shapes import block, cut, rod
import web_electronics as real
import web_pictures

MIDDLE = (d.WIDTH / 2, d.HEIGHT / 2, d.Z_FRONT / 2)      # pointers.js has the same numbers
CARDS = ("back", "third", "second", "front")             # from the phone outward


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
    return {f"payment-card-{place}__card{place}": e.card(i) for i, place in enumerate(CARDS)}


def bought_parts():
    """Each bought part comes in pieces, one for each material."""
    groups = {"main-board": real.main_board(), "mic-board": real.mic_board(), "power-switch": real.power_switch(), "battery": real.battery(), "lock-motor": real.servo(),
              "shut-switch": real.shut_switch(), "buzz-parts": real.buzz_parts(), "buzzer": real.motor()}
    return {f"{part}-{piece}": shape for part, group in groups.items() for piece, shape in group.items()}


def pieces():
    chip_y, front_card = d.CARD_Y + d.CARD_L - 23.4, e.card(d.CARD_COUNT - 1).val().BoundingBox().zmax
    light, light_legs = e.light_pieces()
    shapes = {
        "front-cover__blackprint": shell.front_cover(),      # the logo is engraved in it
        "card-tray__blackprint": shell.card_tray(), "electronics-frame__blackprint": shell.frame(),
        "back-plate__blackprint": shell.back_plate(), "card-slider__blackprint": lock.lifter(),
        "lock-gate__yellowprint": lock.gate(), "lock-slider__yellowprint": lock.slider(), "gate-pegs__yellowprint": lock.pegs(),
        "motor-arm__cream": lock.motor_arm(), "arm-screw__metal": lock.arm_screw(), "qr-sticker__vinyl": qr.sticker(), "qr-ink__ink": qr.sticker_ink(),
        "mic-funnel__rubber": lock.mic_funnel(), "magnets__magnet": real.magnets(), "screws__metal": real.screws(),
        "light-red__lampred": light, "light-legs__metal": light_legs,
        "id-card__idcard": e.id_card(), "card-chip__gold": card_chip(d.CARD_X + 3.8, chip_y, front_card),
        **payment_cards(), **bought_parts(),
    }
    smooth = ("front-cover", "light-red", "id-card", "payment-card", "card-slider")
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


def motion():
    """The sizes the lock moves by, for add_motion.mjs, so the website always matches the CAD. In millimetres."""
    return {"middle": MIDDLE, "crank": d.CRANK_R, "shaft": [d.SHAFT_X, d.PIVOT_Z], "gateLift": d.GATE_LIFT,
            "rampStart": d.RAMP_START, "rampEnd": d.RAMP_END, "cardLift": d.LIFT_STROKE}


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
    (out / "motion.json").write_text(json.dumps(motion()), encoding="utf-8")
    web_pictures.draw_all(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
