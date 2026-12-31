"""Step 2: colours the pieces, joins them into moving groups, then saves a GLB or renders video frames.

Run: blender -b -P make_model.py -- <work folder> glb
     blender -b -P make_model.py -- <work folder> video <first frame> <last frame>
     blender -b -P make_model.py -- <work folder> still <frame> <width> <height> <file>
"""
import json
import math
import sys
from pathlib import Path
import bmesh
import bpy
from mathutils import Matrix

MM = 0.1                          # one Blender unit is 10 mm
FPS, LAST_FRAME = 30, 240
LILAC = "#c9bbf7"

# colour or picture, roughness, metalness. The web page adds the printed lines on top of the "print" ones.
LOOKS = {
    "blackprint": ("#1d1d20", .42, 0), "yellowprint": ("#f7bd0a", .4, 0), "vinyl": ("#f3f1ea", .32, 0), "ink": ("#161618", .45, 0),
    "rubber": ("#26262a", .85, 0), "chip": ("#131316", .5, 0), "cream": ("#e4dfd0", .5, 0), "bits": ("#8d8577", .5, .2),
    "metal": ("#c3c6cc", .3, 1), "magnet": ("#b9bbc0", .24, 1), "gold": ("#d8ae5c", .3, 1),
    "kapton": ("#b9641b", .3, 0), "wirered": ("#a81a16", .45, 0), "servoblue": ("#274a86", .35, 0), "lampred": ("#7a0e14", .22, 0),
    "phone": ("#9fadbd", .34, 1), "phoneglass": ("#a9b9cc", .38, .1), "glass": ("#07080c", .06, 0),
    "cardfront": ("cardfront.jpg", .34, 0), "cardsecond": ("cardsecond.jpg", .34, 0), "cardthird": ("cardthird.jpg", .34, 0), "cardback": ("cardback.jpg", .34, 0), "idcard": ("idcard.jpg", .42, 0),
    "boardpicture": ("boardpicture.jpg", .38, 0), "switchpicture": ("switchpicture.jpg", .38, 0), "micpicture": ("micpicture.jpg", .38, 0),
    "batterypicture": ("batterypicture.jpg", .34, .75),
}
ROUND_EDGES = {"front-cover": .028, "card-tray": .02, "electronics-frame": .02, "card-slider": .028, "lock-gate": .025,
               "lock-slider": .018, "payment-card-front": .012, "payment-card-second": .012, "payment-card-third": .012, "payment-card-back": .012, "id-card": .012}

# moving group -> (parent, how the names of the parts inside it start)
GROUPS = {
    "resia-wallet": (None, []),
    "layer-cover": ("resia-wallet", ["front-cover"]),
    "layer-id": ("resia-wallet", ["id-card"]),
    "layer-tray": ("resia-wallet", ["card-tray"]),
    "layer-cards": ("resia-wallet", []),
    "cards-and-slider": ("layer-cards", ["payment-card", "card-chip", "card-slider"]),
    "layer-frame": ("resia-wallet", ["electronics-frame"]),
    "layer-lock": ("resia-wallet", []),
    "gate-moves": ("layer-lock", ["lock-gate", "gate-pegs"]),
    "slider-moves": ("layer-lock", ["lock-slider"]),
    "layer-electronics": ("resia-wallet", ["main-board", "mic-board", "power-switch", "battery", "lock-motor", "shut-switch", "buzz-parts", "light-"]),
    "arm-moves": ("layer-electronics", ["motor-arm"]),
    "screw-moves": ("layer-electronics", ["arm-screw"]),
    "layer-mics": ("resia-wallet", ["mic-funnel", "buzzer"]),
    "layer-magnets": ("resia-wallet", ["magnets"]),
    "layer-back": ("resia-wallet", ["back-plate", "qr-", "screws"]),
}


def linear(hex_colour):
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels] + [1]


def material(name, work):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    colour, rough, metal = LOOKS[name]
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = made.node_tree.nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    if colour.endswith(".jpg"):
        picture = made.node_tree.nodes.new("ShaderNodeTexImage")
        picture.image = bpy.data.images.load(str(work / colour))
        made.node_tree.links.new(picture.outputs["Color"], shader.inputs["Base Color"])
    else:
        shader.inputs["Base Color"].default_value = linear(colour)
    return made


def map_picture(mesh, two_sided=False):
    """Lay the picture flat over a part. Cards have the front on the left half of the picture and the back on the right."""
    layer = mesh.uv_layers.new(name="UVMap")
    xs, zs = [v.co.x for v in mesh.vertices], [v.co.z for v in mesh.vertices]
    x0, z0, w, h = min(xs), min(zs), max(xs) - min(xs), max(zs) - min(zs)
    for face in mesh.polygons:
        behind = two_sided and face.normal.y > .5
        for index in face.loop_indices:
            point = mesh.vertices[mesh.loops[index].vertex_index].co
            u = (point.x - x0) / w
            layer.data[index].uv = ((1 - u / 2 if behind else u / 2) if two_sided else u, (point.z - z0) / h)


def round_edges(item, width):
    """Real plastic never has razor-sharp edges, and the small rounding is what catches the light."""
    shape = bmesh.new()
    shape.from_mesh(item.data)
    bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=.0002)
    bmesh.ops.dissolve_limit(shape, angle_limit=math.radians(.6), verts=shape.verts, edges=shape.edges)
    shape.to_mesh(item.data)
    shape.free()
    bevel = item.modifiers.new("edges", "BEVEL")
    bevel.width, bevel.segments, bevel.limit_method, bevel.angle_limit = width, 2, "ANGLE", math.radians(38)
    bevel.use_clamp_overlap, bevel.miter_outer, bevel.harden_normals = True, "MITER_ARC", False
    bpy.ops.object.modifier_apply(modifier="edges")


def flat_faces_stay_flat(item):
    """Without this, big flat faces pick up streaks from the rounded edges next to them."""
    even = item.modifiers.new("even", "WEIGHTED_NORMAL")
    even.mode, even.weight, even.keep_sharp = "FACE_AREA", 100, True
    bpy.ops.object.modifier_apply(modifier="even")


def load(path, work):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    added = [o for o in bpy.data.objects if o not in before]
    x, y, z = json.loads((work / "motion.json").read_text())["middle"]
    move = Matrix.Scale(MM, 4) @ Matrix.Translation((-x, z, -y))
    parts = {}
    for item in [o for o in added if o.type == "MESH"]:
        name, look = item.data.name.split(".")[0].split("__")
        item.data.transform(item.matrix_world)
        item.parent = None
        item.matrix_world = Matrix.Identity(4)
        item.data.transform(move)
        item.name = item.data.name = name
        item.data.materials.clear()
        item.data.materials.append(material(look, work))
        bpy.context.view_layer.objects.active = item
        bpy.ops.object.select_all(action="DESELECT")
        item.select_set(True)
        if name in ROUND_EDGES:
            round_edges(item, ROUND_EDGES[name])
        if LOOKS[look][0].endswith(".jpg"):
            map_picture(item.data, two_sided="card" in look)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50 if name in ROUND_EDGES else 32))
        flat_faces_stay_flat(item)
        parts[name] = item
    for item in [o for o in added if o.type != "MESH"]:
        bpy.data.objects.remove(item)
    return parts


def empty(name, parent=None):
    item = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(item)
    item.parent = parent
    return item


def build(work):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = load(work / "wallet-pieces.glb", work)
    groups = {}
    for name, (parent, names) in GROUPS.items():
        groups[name] = empty(name, groups.get(parent))
        for part in [p for p in parts if p.startswith(tuple(names))]:
            parts[part].parent = groups[name]
    left_out = [n for n, o in parts.items() if o.parent is None]
    if left_out:
        raise SystemExit(f"Parts with no group: {left_out}")
    return parts, groups


def save_glb(path, root):
    bpy.ops.object.select_all(action="DESELECT")
    for item in [root, *root.children_recursive]:
        item.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_yup=True,
                              export_animations=False, export_apply=False, export_tangents=False)


# ---------- video ----------

def key(item, path, frames, index=-1):
    """frames: {frame: value}. Every move eases in and out."""
    for frame, value in frames.items():
        if index >= 0:
            getattr(item, path)[index] = value
        else:
            setattr(item, path, value)
        item.keyframe_insert(path, index=index, frame=frame)


def light(name, place, size, power, colour, target):
    data = bpy.data.lights.new(name, "AREA")
    data.shape, data.size, data.energy, data.color = "DISK", size, power, linear(colour)[:3]
    item = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(item)
    item.location = place
    aim = item.constraints.new("TRACK_TO")
    aim.target, aim.track_axis, aim.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"


def backdrop():
    """A floor that curves up into a wall, like a photo studio."""
    floor_z, back, radius, half = -7.6, 26, 14, 90
    profile = [(-90, floor_z)] + [(back - radius + radius * math.sin(a), floor_z + radius - radius * math.cos(a))
                                  for a in [math.pi / 2 * i / 16 for i in range(17)]] + [(back, 90)]
    points = [(x, y, z) for y, z in profile for x in (-half, half)]
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(profile) - 1)]
    mesh = bpy.data.meshes.new("backdrop")
    mesh.from_pydata(points, [], faces)
    mesh.shade_smooth()
    look = bpy.data.materials.new("backdrop")
    look.use_nodes = True
    look.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = linear(LILAC)
    look.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    mesh.materials.append(look)
    bpy.context.collection.objects.link(bpy.data.objects.new("backdrop", mesh))


def matte_logo(cover):
    """The bottom of the engraved logo isn't polished, so it catches the light differently and you can see the shape."""
    matte = cover.data.materials[0].copy()
    matte.name = "engraved"
    shader = matte.node_tree.nodes["Principled BSDF"].inputs
    shader["Base Color"].default_value, shader["Roughness"].default_value = linear("#3a3a40"), .85
    cover.data.materials.append(matte)
    front = min(v.co.y for v in cover.data.vertices)
    for face in cover.data.polygons:
        if face.normal.y < -.9 and .03 < face.center.y - front < .08:
            face.material_index = 1


def film(parts, groups):
    scene = bpy.context.scene
    matte_logo(parts["front-cover"])
    scene.render.fps, scene.frame_start, scene.frame_end = FPS, 0, LAST_FRAME - 1
    root, cards = groups["resia-wallet"], groups["cards-and-slider"]
    stand = empty("stand")
    root.parent = stand
    rad = math.radians
    lying = (rad(-88), 0, 0)
    key(stand, "location", {0: (0, 0, -6.6), 6: (0, 0, -6.6), 34: (0, 0, .3), 54: (0, 0, 0), 213: (0, 0, 0), 239: (0, 0, -6.6)})
    key(stand, "rotation_euler", {0: lying, 14: lying, 52: (rad(-4), 0, 0), 205: (rad(-4), 0, 0), 231: lying, 239: lying})
    key(root, "rotation_euler", {0: 0, 8: 0, 60: rad(335), 92: rad(335), 150: rad(402), 176: rad(385), 205: rad(385), 239: rad(360)}, 2)
    key(cards, "location", {58: 0, 82: 2.8, 158: 2.8, 176: 0}, 2)
    shake = {f: (0.05 if (f // 2) % 2 else -0.05) for f in range(184, 204, 2)}
    key(root, "location", {0: 0, 182: 0, **shake, 205: 0}, 0)
    lamp = parts["light-red"].data.materials[0].node_tree.nodes["Principled BSDF"].inputs
    lamp["Emission Color"].default_value = linear("#ff0a14")
    for frame, glow in {0: 0, 178: 0, 182: 2.2, 212: 2.2, 222: 0}.items():
        lamp["Emission Strength"].default_value = glow
        lamp["Emission Strength"].keyframe_insert("default_value", frame=frame)
    aim = empty("aim")
    key(aim, "location", {0: (0, 0, -3.2), 60: (0, 0, .2), 92: (0, 0, .7), 140: (0, 0, .7), 166: (0, 0, .7), 208: (0, 0, .3), 239: (0, 0, -3.2)})
    eye = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    bpy.context.collection.objects.link(eye)
    eye.data.lens, scene.camera = 45, eye
    key(eye, "location", {0: (0, -34, 12), 60: (0, -36, 4), 92: (0, -35, 4), 140: (-4, -32, 8), 166: (-3, -26, 12), 208: (0, -27, 13), 239: (0, -34, 12)})
    look = eye.constraints.new("TRACK_TO")
    look.target, look.track_axis, look.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
    middle = empty("middle")
    light("key", (-16, -22, 24), 16, 6800, "#fff4ea", middle)
    light("fill", (20, -16, 8), 18, 2600, "#efeaff", middle)
    light("rim", (12, 16, 18), 10, 3600, "#ffffff", middle)
    light("top", (-2, 2, 26), 12, 1800, "#ffffff", middle)
    backdrop()
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = linear("#d9d0ff")
    world.node_tree.nodes["Background"].inputs[1].default_value = .55
    scene.world = world


def picture_settings(width, height, samples):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.eevee.taa_render_samples = samples
    scene.eevee.use_raytracing = True
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.render.image_settings.file_format = "PNG"


def main(args):
    work, job = Path(args[0]), args[1]
    parts, groups = build(work)
    if job == "glb":
        save_glb(work / "wallet-plain.glb", groups["resia-wallet"])
        bpy.ops.wm.read_factory_settings(use_empty=True)
        phone = load(work / "phone-pieces.glb", work)
        root = empty("phone")
        for item in phone.values():
            item.parent = root
        save_glb(work / "phone-plain.glb", root)
        return
    film(parts, groups)
    scene = bpy.context.scene
    if job == "still":
        picture_settings(int(args[3]), int(args[4]), 48)
        scene.frame_set(int(args[2]))
        scene.render.filepath = args[5]
        bpy.ops.render.render(write_still=True)
        return
    picture_settings(1920, 1080, 16)
    scene.frame_start, scene.frame_end = int(args[2]), int(args[3])
    scene.render.filepath = str(work / "frames" / "f")
    bpy.ops.render.render(animation=True)


main(sys.argv[sys.argv.index("--") + 1:])
