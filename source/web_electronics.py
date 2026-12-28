"""Detailed versions of the bought parts, for the website only. Sizes come from the same dims.py."""
import math
import cadquery as cq
import dims as d
from shapes import block, rod, cut

PI_TOP = d.Z_DECK_LO - d.PI_STANDOFF
PI_LOW = PI_TOP - 1.4
SMALL_LOW = d.Z_DECK_LO - d.PCB_T
MAGNET_COUNT, MAGNET_GAP = 18, 0.5       # pieces in the ring, and degrees between them


def many(shapes):
    """Lots of separate little solids as one shape, without slow joining."""
    solids = [s for shape in shapes for v in shape.vals() for s in v.Solids()]
    return cq.Workplane(obj=cq.Compound.makeCompound(solids))


def rod_x(y, z, x1, x2, size):
    return cq.Workplane(obj=cq.Solid.makeCylinder(size / 2, x2 - x1, cq.Vector(x1, y, z), cq.Vector(1, 0, 0)))


def tube(x, y, z1, z2, outside, inside):
    return rod(x, y, z1, z2, outside).cut(rod(x, y, z1 - 0.1, z2 + 0.1, inside))


def _board(x, y, w, h, low, top, corner, holes, size):
    return cut(block(x, y, low, x + w, y + h, top, corner), *[rod(a, b, low - 1, top + 1, size) for a, b in holes])


def _chip(x, y, w, h, low, tall):
    """A black chip with a small dot at pin 1."""
    body = block(x, y, low - tall, x + w, y + h, low).faces("<Z").edges().chamfer(0.12)
    return body.cut(rod(x + 0.8, y + h - 0.8, low - tall - 0.1, low - tall + 0.06, 0.6))


def _port(x, y, wide, deep, tall, low):
    """A metal socket that opens to the left, with a hollow mouth."""
    shell = block(x, y - wide / 2, low - tall, x + deep, y + wide / 2, low)
    return shell.cut(block(x - 0.1, y - wide / 2 + 0.35, low - tall + 0.35, x + deep - 1.2, y + wide / 2 - 0.35, low - 0.3))


def _gold(pins, holes, low, top, hole_ring, hole_size):
    """Gold rings around the solder holes and the screw holes."""
    return many([tube(a, b, low - 0.04, top + 0.04, 1.78, 0.98) for a, b in pins]
                + [tube(a, b, low - 0.04, top + 0.04, hole_ring, hole_size) for a, b in holes])


def raspberry_pi():
    x, y = d.PI_X, d.PI_Y
    holes = [(x + a, y + b) for a in (3.5, 26.5) for b in (3.5, 61.5)]
    pins = [(x + d.PI_W - d.PI_HOLE + side * 1.27, y + 8.37 + i * 2.54) for i in range(20) for side in (-1, 1)]
    board = _board(x, y, d.PI_W, d.PI_L, PI_LOW, PI_TOP, 3.0, holes, 2.75)
    board = board.cut(many([rod(a, b, PI_LOW - 1, PI_TOP + 1, 1.0) for a, b in pins]))
    ports = [_port(x - 0.8, y + c, w - 0.8, deep, tall, PI_LOW)
             for (c, w), tall, deep in zip(d.PI_PORTS, (3.3, 2.7, 2.7), (6.6, 5.0, 5.0))]
    shield = block(x + 6.5, y + 20, PI_LOW - 1.2, x + 21.5, y + 35, PI_LOW, 0.8).faces("<Z").edges().fillet(0.3)
    slot = block(x + 10.8, y + 1.6, PI_LOW - 1.4, x + 22.8, y + 13, PI_LOW)
    slot = slot.cut(block(x + 13.5, y + 1.5, PI_LOW - 1.5, x + 20.1, y + 4.2, PI_LOW - 1.1))
    card = block(x + 11.3, y - 2.2, PI_LOW - 1.1, x + 22.3, y + 3, PI_LOW - 0.35)
    chips = [_chip(x + 7.5, y + 37.6, 12, 12, PI_LOW, 1.0), _chip(x + 16.8, y + 16.0, 2.6, 2.6, PI_LOW, 0.7), card]
    spots = [(8 + 1.6 * i, 52.0) for i in range(6)] + [(5.2, 26 + 1.5 * i) for i in range(5)]
    spots += [(20.6, 38 + 1.7 * i) for i in range(6)] + [(8 + 1.8 * i, 15.6) for i in range(4)]
    bits = [block(x + a, y + b, PI_LOW - 0.45, x + a + 1.0, y + b + 0.5, PI_LOW) for a, b in spots]
    return {"board__pipicture": board, "chip__chip": many(chips), "metal__metal": many([*ports, shield, slot]),
            "bits__bits": many(bits), "pads__gold": _gold(pins, holes, PI_LOW, PI_TOP, 5.6, 2.75)}


def charger():
    x, y, low, top = d.CH_X, d.CH_Y, SMALL_LOW, d.Z_DECK_LO
    holes = [(x + v, y + u) for v in (2.54, 16.51) for u in (2.54, 26.67)]
    pins = [(x + 2.6 + 2.0 * i, y + 23.4) for i in range(8)]
    usb = block(x + 5.03, y - 0.8, low - 3.2, x + 14.03, y + 6.6, low).edges("|Y").fillet(1.3)
    usb = usb.cut(block(x + 5.4, y - 0.9, low - 2.85, x + 13.66, y + 5, low - 0.35).edges("|Y").fillet(0.95))
    tongue = block(x + 6.2, y - 0.2, low - 1.95, x + 12.9, y + 5, low - 1.25)
    cx, cy = x + 14.1, y + 13.97
    socket = block(cx - 4, cy - 4, low - 5.5, cx + 4, cy + 4, low).cut(block(cx - 0.1, cy - 3.3, low - 4.8, cx + 4.1, cy + 3.3, low - 0.8))
    chips = [_chip(x + 3.6, y + 12.0, 3, 3, low, 0.8), _chip(x + 4.0, y + 17.6, 2.4, 2.4, low, 0.8),
             block(x + 2.9, y + 7.6, low - 1.6, x + 6.4, y + 11.0, low, 0.5), tongue]
    bits = [block(x + a, y + b, low - 0.5, x + a + 0.9, y + b + 1.5, low) for a, b in ((8.0, 9.0), (8.0, 11.5), (8.0, 17.8), (1.8, 14), (7.4, 14.2))]
    return {"board__chargerpicture": _board(x, y, d.CH_W, d.CH_L, low, top, 2.0, holes, 2.5), "chip__chip": many(chips), "metal__metal": usb,
            "socket__cream": socket, "bits__bits": many(bits), "pads__gold": _gold(pins, holes, low, top, 4.4, 2.5)}


def amp():
    x, y, low, top = d.AMP_X, d.AMP_Y, SMALL_LOW, d.Z_DECK_LO
    holes = [(x + u, y + d.AMP_L - 16.51) for u in (2.54, 15.24)]
    pins = [(x + 1.27 + 2.54 * i, y + d.AMP_L - 1.6) for i in range(7)]
    bits = [block(x + a, y + b, low - 0.6, x + a + 1.5, y + b + 0.9, low) for a, b in ((4.4, 11.4), (4.4, 9.6), (12.2, 11.4), (12.2, 9.6), (12.2, 7.8))]
    return {"board__amppicture": _board(x, y, d.AMP_W, d.AMP_L, low, top, 1.6, holes, 2.5), "chip__chip": _chip(x + 7.4, y + 7.4, 3, 3, low, 0.8),
            "bits__bits": many(bits), "pads__gold": _gold(pins, holes, low, top, 4.4, 2.5)}


def battery():
    cx, cy = (d.BAT_X + d.BAT_X2) / 2, (d.BAT_Y + d.BAT_Y2) / 2
    pouch = block(cx - 14.5, cy - 18, 3.9, cx + 14.5, cy + 15.2, 8.65, 2.0).faces("<Z or >Z").edges().fillet(1.0)
    end = block(cx - 14.0, cy + 14.9, 4.5, cx + 14.0, cy + 18, 8.1, 0.8)
    points = [(cx + 8, cy + 17.4, 6.3), (cx + 8.4, cy + 18.8, 5.4), (cx + 12.0, cy + 18.6, 4.4), (cx + 13.0, cy + 12.0, 3.4)]
    wires = [cq.Workplane("XZ", origin=(points[0][0] + s, points[0][1], points[0][2])).circle(0.5).sweep(
        cq.Workplane("XY").spline([(a + s, b, c) for a, b, c in points])) for s in (0, 1.3)]
    return {"pouch__batterypicture": pouch, "tape__kapton": end, "wire-red__wirered": wires[0], "wire-black__chip": wires[1]}


def servo():
    x, y, top = d.SERVO_X, d.SERVO_Y, d.Z_DECK_LO
    low = top - d.SERVO_H
    base = block(x, y, top - 1.0, x + d.SERVO_L, y + d.SERVO_W, top, 0.5)
    ends = [block(x + a, y + 8.6, low + 0.4, x + a + 1.6, y + 14.6, top - 0.9) for a in (0.4, 19.2)]
    gears = [rod_x(y + 4.0, low + 2.9, x + 16.6, x + 18.2, 3.0), rod_x(y + 9.2, low + 2.9, x + 16.6, x + 18.2, 5.4)]
    rail, screw = rod_x(y + 13.2, low + 1.6, x + 1, x + 20, 1.2), rod_x(y + 10.4, low + 2.2, x + 1, x + 20, 1.5)
    can = rod_x(y + 4.0, low + 2.9, x + 2.4, x + 13.2, 5.2).edges().fillet(0.4)
    return {"frame__cream": many([*ends, *gears]), "board__pcbgreen": base, "metal__metal": many([can, rail, screw])}


def microphones():
    z = d.Z_BACK_TOP
    places = (d.CONTACT_MIC, d.AIR_MIC)
    pins = [(x + s * 4.9, y + v) for x, y in places for s in (-1, 1) for v in (-2.54, 0, 2.54)]
    boards = [rod(x, y, z, z + 1.4, 2 * d.MIC_R) for x, y in places]
    cans = [block(x - 2.36, y - 1.88, z + 1.4, x + 2.36, y + 1.88, z + 2.4).faces(">Z").edges().fillet(0.2) for x, y in places]
    rings = [tube(x, y, z + 1.36, z + 1.44, 13.7, 12.3) for x, y in places] + [tube(a, b, z + 1.36, z + 1.44, 1.9, 0.95) for a, b in pins]
    bits = [block(x - 1.6 + 1.5 * i, y + 3.4, z + 1.4, x - 0.7 + 1.5 * i, y + 3.9, z + 1.8) for x, y in places for i in range(3)]
    return {"boards__chip": many(boards), "cans__metal": many(cans), "pads__gold": many(rings), "bits__bits": many(bits)}


def _wedge(z1, z2, a1, a2):
    def at(radius, angle):
        return d.MAG_X + radius * math.cos(angle), d.MAG_Y + radius * math.sin(angle)

    middle = (a1 + a2) / 2
    outline = cq.Workplane("XY").moveTo(*at(23, a1)).lineTo(*at(27.05, a1)).threePointArc(at(27.05, middle), at(27.05, a2))
    return outline.lineTo(*at(23, a2)).threePointArc(at(23, middle), at(23, a1)).close().extrude(z2 - z1).translate((0, 0, z1))


def magnets():
    """The ring is a set of small magnets side by side, like a real one."""
    z1, z2, half = d.RING_SKIN + 0.05, d.RING_SKIN + 1.55, 180 / MAGNET_COUNT - MAGNET_GAP / 2
    ring = [_wedge(z1, z2, *[math.radians(360 * i / MAGNET_COUNT + side * half) for side in (-1, 1)]) for i in range(MAGNET_COUNT)]
    bar = [block(d.MAG_X - 3, d.MAG_Y - b, z1, d.MAG_X + 3, d.MAG_Y - a, z2) for a, b in ((31.18, 40.7), (40.9, 50.49))]
    return many([*ring, *bar])


def speaker():
    x, y, low, top = d.SPK_X, d.SPK_Y, d.Z_DECK_LO - d.SPK_H, d.Z_DECK_LO
    frame = block(x, y, low, x + d.SPK_L, y + d.SPK_W, top, 1.2)
    frame = frame.cut(block(x + 1.2, y + 1.2, low - 0.1, x + d.SPK_L - 1.2, y + d.SPK_W - 1.2, low + 0.5, 0.8))
    return {"frame__chip": frame, "dome__metal": block(x + 3.6, y + 3, low + 0.15, x + d.SPK_L - 3.6, y + d.SPK_W - 3, low + 0.6, 1.4)}


def motor():
    x, y, r, h = d.MOTOR
    z = d.Z_BACK_TOP
    return {"can__metal": rod(x, y, z + 0.1, z + h, 2 * r).faces(">Z").edges().fillet(0.4), "tape__kapton": rod(x, y, z, z + 0.1, 2 * r + 0.3)}


def screws():
    """The four screws you can see from the phone side."""
    heads = []
    for x, y in d.CORNER_SCREWS + d.TOP_SCREWS:
        head = rod(x, y, 0.35, 1.2, d.SCREW_HEAD - 0.35).faces("<Z").edges().fillet(0.12)
        cross = [block(x - a, y - b, 0.2, x + a, y + b, 0.95) for a, b in ((1.05, 0.22), (0.22, 1.05))]
        heads.append(cut(head, *cross))
    return many(heads)
