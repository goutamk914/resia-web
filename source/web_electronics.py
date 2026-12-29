"""Detailed versions of the bought parts, for the website only. Sizes come from the same dims.py."""
import math
import cadquery as cq
import dims as d
import electronics as e
from shapes import block, rod, rod_y, cut

BOARD_LOW, BOARD_TOP = d.XIAO_FACE_Z, d.XIAO_FACE_Z + d.XIAO_PCB_T      # the chips face the phone, so "low" is the busy side
SWITCH_LOW = d.Z_DECK_LO - 1.0
MAGNET_COUNT, MAGNET_GAP = 18, 0.5       # pieces in the ring, and degrees between them
RING_IN, RING_OUT = d.MAGNET_ID / 2, d.MAGNET_OD / 2


def many(shapes):
    """Lots of separate little solids as one shape, without slow joining."""
    solids = [s for shape in shapes for v in shape.vals() for s in v.Solids()]
    return cq.Workplane(obj=cq.Compound.makeCompound(solids))


def tube(x, y, z1, z2, outside, inside):
    return rod(x, y, z1, z2, outside).cut(rod(x, y, z1 - 0.1, z2 + 0.1, inside))


def _chip(x, y, w, h, low, tall):
    """A black chip with a small dot at pin 1."""
    body = block(x, y, low - tall, x + w, y + h, low).faces("<Z").edges().chamfer(0.12)
    return body.cut(rod(x + 0.8, y + h - 0.8, low - tall - 0.1, low - tall + 0.06, 0.6))


def _drilled(board, pins, low, top):
    """The board with its solder holes, and the gold rings around them."""
    holes = many([rod(a, b, low - 1, top + 1, 1.0) for a, b in pins])
    return board.cut(holes), many([tube(a, b, low - 0.04, top + 0.04, 1.8, 0.98) for a, b in pins])


def main_board():
    """Seeed XIAO nRF52840: Bluetooth, charger and light on one small board."""
    x, y, low = d.XIAO_X, d.XIAO_Y, BOARD_LOW
    pins = [(x + side, y + d.XIAO_L / 2 + (i - 3) * 2.54) for side in (1.4, d.XIAO_W - 1.4) for i in range(7)]
    board, pads = _drilled(block(x, y, low, x + d.XIAO_W, y + d.XIAO_L, BOARD_TOP, 1.5), pins, low, BOARD_TOP)
    shield = block(x + 2.9, y + 6.9, low - 1.8, x + 15.0, y + 17.4, low, 0.6).faces("<Z").edges().fillet(0.3)
    usb, tongue = _usb(x + d.XIAO_W / 2, y, low)
    reset = block(x + 2.3, y + 0.8, low - 0.8, x + 4.0, y + 3.0, low)
    bits = [block(x + a, y + b, low - 0.45, x + a + 0.9, y + b + 0.5, low) for a, b in ((3.4, 18.3), (3.4, 19.4), (9.6, 18.4), (9.6, 19.5), (3.2, 5.6), (13.6, 5.6))]
    return {"board__boardpicture": board, "metal__metal": many([shield, usb]), "antenna__cream": block(x + 5.2, y + 18.6, low - 0.9, x + 8.8, y + 20.4, low),
            "chip__chip": many([tongue, reset]), "bits__bits": many(bits), "pads__gold": pads}


def mic_board():
    """Adafruit 3492: a tiny microphone in a metal can, on its own board. The can faces the phone."""
    x, y, face = d.MIC_X - d.MIC_U, d.MIC_Y - d.MIC_V, d.MIC_TOP_Z + d.MIC_CAN_H
    top, pins = face + d.MIC_PCB_T, [(x + d.MIC_W / 2 + (i - 2) * 2.54, y + 2.4) for i in range(5)]
    board, pads = _drilled(block(x, y, face, x + d.MIC_W, y + d.MIC_L, top, 2.5), pins, face, top)
    mounts = [(x + u, y + v) for u, v in d.MIC_HOLES]
    board = board.cut(many([rod(a, b, face - 1, top + 1, d.MIC_HOLE_D) for a, b in mounts]))
    rings = [tube(a, b, face - 0.04, top + 0.04, 3.7, d.MIC_HOLE_D - 0.02) for a, b in mounts]
    can = block(d.MIC_X - 1.5, d.MIC_Y - 1.5, d.MIC_TOP_Z, d.MIC_X + 1.5, d.MIC_Y + 2.5, face).faces("<Z").edges().fillet(0.25)
    bits = [block(x + a, y + b, face - 0.7, x + a + w, y + b + h, face) for a, b, w, h in ((9.2, 5.0, 1.2, 2.2), (11.2, 4.6, 1.2, 2.4), (2.4, 5.2, 2.2, 1.0))]
    return {"board__micpicture": board, "pads__gold": many([pads, *rings]), "can__metal": can.cut(rod(d.MIC_X, d.MIC_Y, d.MIC_TOP_Z - 1, d.MIC_TOP_Z + 0.5, 0.6)),
            "bits__bits": many(bits)}


def _usb(middle, y, low):
    """The USB-C socket, with a hollow mouth at the bottom edge of the wallet."""
    front, half, tall = y - d.XIAO_USB_OUT, d.XIAO_USB_W / 2, d.XIAO_USB_H
    shell = block(middle - half, front, low - tall, middle + half, y + 5.6, low).edges("|Y").fillet(1.3)
    mouth = block(middle - half + 0.35, front - 0.1, low - tall + 0.35, middle + half - 0.35, y + 4.2, low - 0.35).edges("|Y").fillet(0.95)
    return shell.cut(mouth), block(middle - 3.3, front + 0.6, low - 2.0, middle + 3.3, y + 4.3, low - 1.3)


def light():
    """The board's own light. It shows through a slot in the bottom edge."""
    return block(d.LIGHT_X - 0.9, d.XIAO_Y + 0.2, BOARD_LOW - 0.9, d.LIGHT_X + 0.9, d.XIAO_Y + 1.3, BOARD_LOW)


def battery():
    x, y, low = d.BAT_X, d.BAT_Y, d.Z_BACK_TOP + 0.6
    top, right, end = low + d.BAT_T, x + d.BAT_W, y + d.BAT_L
    pouch = block(x, y, low, right, end - 2.8, top, 2.0).faces("<Z or >Z").edges().fillet(1.0)
    tape = block(x + 0.5, end - 3.1, low + 0.6, right - 0.5, end, top - 0.55, 0.8)
    points = [(right - 6.5, end - 0.6, 5.4), (right - 5.5, end + 2.0, 5.2), (right - 0.5, end + 3.4, 5.0), (right + 3.6, end - 1.0, 5.0)]
    wires = [cq.Workplane("XZ", origin=(points[0][0], points[0][1], points[0][2] + s)).circle(0.5).sweep(
        cq.Workplane("XY").spline([(a, b, c + s) for a, b, c in points])) for s in (0, 1.3)]
    return {"pouch__batterypicture": pouch, "tape__kapton": tape, "wire-red__wirered": wires[0], "wire-black__chip": wires[1]}


def servo():
    """A tiny servo lying flat. Its shaft points up the page."""
    x1, y1, z1 = d.SHAFT_X - d.SHAFT_FROM_LEFT, d.SERVO_TOP_Y - d.SERVO_L, d.SERVO_Z
    x2, z2 = x1 + d.SERVO_W, z1 + d.SERVO_T
    case = block(x1, y1, z1, x2, d.SERVO_TOP_Y, z2).edges().fillet(0.4)
    seams = [block(x1 - 1, y1 + v, z1 - 1, x2 + 1, y1 + v + 0.25, z2 + 1).cut(block(x1 + 0.2, y1, z1 + 0.2, x2 - 0.2, d.SERVO_TOP_Y, z2 - 0.2)) for v in (3.2, 12.6)]
    ears = block(x1 - d.EAR_REACH, y1 + d.EAR_Y, d.PIVOT_Z - d.EAR_W / 2, x2 + d.EAR_REACH, y1 + d.EAR_Y + d.EAR_T, d.PIVOT_Z + d.EAR_W / 2)
    shaft = rod_y(d.SHAFT_X, d.PIVOT_Z, d.SERVO_TOP_Y - 0.1, d.SERVO_TOP_Y + 0.15, 2.9)
    return {"case__servoblue": many([cut(case, *seams), ears]), "shaft__metal": shaft}


def power_switch():
    x, y, low, side = d.POWER_X, d.POWER_Y, SWITCH_LOW, d.POWER_S
    pins = [(x + 1.27 + 2.54 * i, y + side - 1.5) for i in range(6)]
    board, pads = _drilled(block(x, y, low, x + side, y + side, d.Z_DECK_LO, 0.5), pins, low, d.Z_DECK_LO)
    chips = [_chip(x + 2.0, y + 6.4, 4.4, 3.6, low, 1.2), _chip(x + 8.4, y + 6.4, 4.4, 3.6, low, 1.2), _chip(x + 6.2, y + 2.0, 2.4, 2.4, low, 0.8)]
    bits = [block(x + a, y + b, low - 0.5, x + a + 1.4, y + b + 0.8, low) for a, b in ((2.2, 2.2), (2.2, 3.8), (10.6, 2.2), (10.6, 3.8))]
    return {"board__switchpicture": board, "chip__chip": many(chips), "bits__bits": many(bits), "pads__gold": pads}


def shut_switch():
    z2, middle = d.Z_DECK_LO, d.SW_Y + d.SW_L / 2
    case = block(d.SW_X, d.SW_Y, z2 - d.SW_T, d.SW_X + d.SW_T, d.SW_Y + d.SW_L, z2)
    button = block(d.SW_X + d.SW_T - 0.1, middle - 1, z2 - 2.6, d.SW_X + d.SW_T + d.SW_BUTTON, middle + 1, z2 - 0.9)
    return {"case__metal": case, "button__chip": button}


def buzz_parts():
    transistor, diode, resistor = e.buzz_parts()
    return {"dark__chip": many([transistor, diode]), "resistor__cream": resistor}


def motor():
    x, y, r, h = d.BUZZ
    z = d.Z_BACK_TOP
    return {"can__metal": rod(x, y, z + 0.1, z + h, 2 * r).faces(">Z").edges().fillet(0.4), "tape__kapton": rod(x, y, z, z + 0.1, 2 * r + 0.3)}


def _wedge(z1, z2, a1, a2):
    def at(radius, angle):
        return d.MAG_X + radius * math.cos(angle), d.MAG_Y + radius * math.sin(angle)

    middle = (a1 + a2) / 2
    outline = cq.Workplane("XY").moveTo(*at(RING_IN, a1)).lineTo(*at(RING_OUT, a1)).threePointArc(at(RING_OUT, middle), at(RING_OUT, a2))
    return outline.lineTo(*at(RING_IN, a2)).threePointArc(at(RING_IN, middle), at(RING_IN, a1)).close().extrude(z2 - z1).translate((0, 0, z1))


def magnets():
    """The ring is a set of small magnets side by side, like a real one."""
    z1, half = d.RING_SKIN + 0.05, 180 / MAGNET_COUNT - MAGNET_GAP / 2
    z2, middle, reach, wide = z1 + d.MAGNET_T, d.MAG_Y - (d.ORIENT_TOP + d.ORIENT_BOTTOM) / 2, d.MAGNET_BAR_L / 2, d.MAGNET_BAR_W / 2
    ring = [_wedge(z1, z2, *[math.radians(360 * i / MAGNET_COUNT + side * half) for side in (-1, 1)]) for i in range(MAGNET_COUNT)]
    bar = [block(d.MAG_X - wide, middle + a, z1, d.MAG_X + wide, middle + b, z2) for a, b in ((-reach, -0.1), (0.1, reach))]
    return many([*ring, *bar])


def screws():
    """The four screws you can see from the phone side."""
    heads = []
    for x, y in d.CORNER_SCREWS + d.TOP_SCREWS:
        head = rod(x, y, 0.35, 1.2, d.SCREW_HEAD - 0.35).faces("<Z").edges().fillet(0.12)
        cross = [block(x - a, y - b, 0.2, x + a, y + b, 0.95) for a, b in ((1.05, 0.22), (0.22, 1.05))]
        heads.append(cut(head, *cross))
    return many(heads)
