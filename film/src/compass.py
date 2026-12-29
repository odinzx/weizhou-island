"""3D insert. A brass marine heading card crossing north, built from lathed sections.
Run with blender -b --factory-startup --python film/src/compass.py -- test|full.
"""

import math as m
import sys
from pathlib import Path

import bpy
from mathutils import Vector

R = Path(__file__).resolve().parent.parent
scene = bpy.context.scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
mode = sys.argv[-1]
preview = mode != "full"
scene.render.engine = "CYCLES"
try:
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"
    p.refresh_devices()
    for a in p.devices:
        a.use = a.type == "METAL"
    if any(d.use for d in p.devices):
        scene.cycles.device = "GPU"
except (KeyError, AttributeError, TypeError, ValueError, RuntimeError) as exc:
    print("Cycles GPU unavailable, using default device:", exc)
scene.cycles.samples = 20 if preview else 72
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 50 if preview else 100
scene.render.fps = 24
scene.render.film_transparent = False
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.20
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.24
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.07, 0.16, 0.21, 1)
bg.inputs[1].default_value = 0.34
root = bpy.data.objects.new("Gimballed heading disc", None)
scene.collection.objects.link(root)


def shader(name, color, metal=0, rough=0.32, worn=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    t = mat.node_tree
    bs = t.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    if name == "midnight enamel":
        bs.inputs["Specular IOR Level"].default_value = 0.16
    if worn:
        uv = t.nodes.new("ShaderNodeTexCoord")
        q = t.nodes.new("ShaderNodeTexNoise")
        q.inputs["Scale"].default_value = 128.0
        q.inputs["Detail"].default_value = 3.0
        t.links.new(uv.outputs["Object"], q.inputs["Vector"])
        ramp = t.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = tuple(0.4 * x for x in color) + (1,)
        ramp.color_ramp.elements[1].color = tuple(1.35 * x for x in color) + (1,)
        t.links.new(q.outputs[0], ramp.inputs[0])
        t.links.new(ramp.outputs[0], bs.inputs["Base Color"])
        b = t.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = worn
        b.inputs["Distance"].default_value = 0.003
        t.links.new(q.outputs[0], b.inputs["Height"])
        t.links.new(b.outputs[0], bs.inputs["Normal"])
    return mat


brass = shader("salt rubbed brass", (0.74, 0.355, 0.083), 0.88, 0.255, 0.28)
blonde = shader("polished lip", (0.96, 0.60, 0.23), 0.93, 0.155, 0.07)
ink = shader("midnight enamel", (0.009, 0.025, 0.034), 0.16, 0.54, 0.27)
inlay = shader("ivory", (0.94, 0.84, 0.62), 0.24, 0.29)
red = shader("cinnabar", (0.72, 0.028, 0.01), 0.24, 0.24)
gold = shader("gilt", (0.877, 0.535, 0.173), 0.68, 0.29)


def mesh(name, v, faces, mat, moving=False, bevel=0):
    ge = bpy.data.meshes.new(name)
    ge.from_pydata(v, [], faces)
    ge.update()
    ob = bpy.data.objects.new(name, ge)
    scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    if moving:
        ob.parent = root
    if bevel:
        md = ob.modifiers.new("Rounded edges", "BEVEL")
        md.width = bevel
        md.segments = 3
    return ob


def turn(name, section, mat, moving=False, bevel=0.002, steps=1200):
    vv = []
    ff = []
    for i in range(steps):
        a = i * m.tau / steps
        for r, z in section:
            vv.append((r * m.cos(a), r * m.sin(a), z))
    n = len(section)
    for i in range(steps):
        for j in range(n):
            a = i * n + j
            b = i * n + (j + 1) % n
            ff.append((a, (a + n) % len(vv), (b + n) % len(vv), b))
    return mesh(name, vv, ff, mat, moving, bevel)


def ring(r, w, z, mat, moving=False):
    return turn(
        "rim",
        [(r, z - 0.004), (r, z), (r - w, z), (r - w, z - 0.004)],
        mat,
        moving,
        min(0.001, w / 3),
    )


turn(
    "housing",
    [
        (2.35, -0.2),
        (2.35, 0.058),
        (2.333, 0.08),
        (2.307, 0.088),
        (2.257, 0.085),
        (2.249, 0.078),
        (2.231, 0.08),
        (2.215, 0.065),
        (2.194, 0.018),
        (2.194, -0.15),
    ],
    brass,
    False,
    0.005,
)
for r, z, w in [
    (2.323, 0.088, 0.006),
    (2.31, 0.089, 0.003),
    (2.269, 0.087, 0.008),
    (2.237, 0.082, 0.004),
    (2.199, 0.027, 0.005),
]:
    ring(r, w, z, blonde)
ring(2.255, 0.003, 0.086, ink)
turn("dial", [(2.19, -0.1), (2.19, 0), (0.32, 0), (0.32, -0.1)], ink, True)
for r, w, k in [
    (2.181, 0.003, gold),
    (2.155, 0.004, inlay),
    (2.049, 0.003, inlay),
    (1.874, 0.003, gold),
    (1.849, 0.009, gold),
    (1.844, 0.003, ink),
    (1.815, 0.002, inlay),
    (1.68, 0.003, gold),
    (1.65, 0.012, red),
    (1.60, 0.002, gold),
]:
    ring(r, w, 0.002, k, True)


def polar(deg, r, w=0, z=0.004):
    a = deg * m.pi / 180
    return (r * m.sin(a) + w * m.cos(a), r * m.cos(a) - w * m.sin(a), z)


v = []
ff = []
for d in range(360):
    r = 2.053 if d % 10 == 0 else 2.073 if d % 5 == 0 else 2.116
    a = 0.005 if d % 5 == 0 else 0.002
    j = len(v)
    v.extend([polar(d, 2.15, -a), polar(d, r, -a), polar(d, r, a), polar(d, 2.15, a)])
    ff.append((j, j + 1, j + 2, j + 3))
mesh("360 graduation ticks", v, ff, inlay, True)
for d in [0, 45, 90, 135, 180, 225, 270, 315]:
    mat = red if d == 0 else gold
    mesh(
        "north",
        [polar(d, 2.185), polar(d, 2.04, -0.032), polar(d, 2.04, 0.032)],
        [(0, 1, 2)],
        mat,
        True,
    )
    for s in [1, -1]:
        mesh(
            "compass rose",
            [polar(d, 1.85), polar(d, 1.05, s * 0.19), polar(d, 0.73)],
            [(0, 1, 2)],
            (mat if s == 1 else ink),
            True,
        )
for d in range(0, 360, 5):
    mesh(
        "dots",
        [polar(d, 1.80, -0.006), polar(d, 1.78), polar(d, 1.80, 0.006), polar(d, 1.82)],
        [(0, 1, 2, 3)],
        gold,
        True,
    )
font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf")
for deg in [*range(0, 61, 10), *range(300, 360, 10)]:
    cu = bpy.data.curves.new("scale", "FONT")
    cu.body = str(deg) if deg else "N"
    cu.font = font
    cu.size = 0.144 if deg else 0.20
    cu.extrude = 0.0009
    cu.bevel_depth = 0.0004
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("mark", cu)
    scene.collection.objects.link(ob)
    ob.parent = root
    ob.location = polar(deg, 1.966)
    ob.rotation_euler[2] = m.radians(-deg)
    ob.data.materials.append(inlay if deg else red)
# North crosses the lubber line at impact.
mesh(
    "index",
    [polar(0, 2.325, -0.033, 0.096), polar(0, 2.21, 0, 0.091), polar(0, 2.325, 0.033, 0.096)],
    [(0, 1, 2)],
    red,
)
for k in [-1, 0, 13, 14]:
    root.rotation_euler.z = m.radians(-11.3 + 1.9 * k - 0.018 * k * k)
    root.keyframe_insert(data_path="rotation_euler", frame=k)


def aim(o, p):
    o.rotation_euler = (Vector(p) - o.location).to_track_quat("-Z", "Y").to_euler()


def box(name, pt, size, energy, color):
    d = bpy.data.lights.new(name, "AREA")
    d.shape = "RECTANGLE"
    d.size = size[0]
    d.size_y = size[1]
    d.energy = energy
    d.color = color
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    o.location = pt
    aim(o, (0, 2, 0))


box("sunlit port", (-2.3, 0.3, 3), (0.71, 3.8), 270, (1, 0.72, 0.4))
box("through window", (0.1, 5, 2.3), (0.8, 2), 56, (1, 0.76, 0.39))
box("sea", (3, 2, 1.7), (1.3, 4.2), 230, (0.39, 0.67, 1))
box("high key", (-0.8, 3.3, 3.3), (1.6, 0.74), 45, (1, 0.95, 0.82))
c = bpy.data.cameras.new("Profile")
c.type = "ORTHO"
c.ortho_scale = 2.0
c.clip_start = 0.02
o = bpy.data.objects.new("Horizon", c)
scene.collection.objects.link(o)
scene.camera = o
s = 0.735
cs = m.sqrt(1 - s * s)
focus = Vector((0, 2.35 + (0.061 * cs + 0.005625) / s, 0))
o.location = focus + Vector((0, -cs, s)) * 11
aim(o, focus)
c.dof.use_dof = True
c.dof.focus_distance = 10.77
c.dof.aperture_fstop = 4.0
for k in [6] if preview else range(14):
    scene.frame_set(k)
    scene.render.filepath = str(R / "dial" / ("trial.png" if preview else f"{k:03}.png"))
    bpy.ops.render.render(write_still=True)
