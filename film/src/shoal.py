"""Reef school. Fully modeled fish, waves propagated through the tail, layered at
different depths. Render transparent RGBA frames for the original underwater plate.
Usage: blender -b --factory-startup -t 8 --python film/src/shoal.py -- test|full
"""

import math as m
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sin, cos, pi = m.sin, m.cos, m.pi
R = Path(__file__).resolve().parent.parent
(R / "shoal").mkdir(exist_ok=True)
scene = bpy.context.scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
mode = sys.argv[-1]
scene.render.engine = "CYCLES"
try:
    pref = bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type = "METAL"
    pref.refresh_devices()
    for device in pref.devices:
        device.use = device.type == "METAL"
    if any(device.use for device in pref.devices):
        scene.cycles.device = "GPU"
except Exception as err:
    print(err)
scene.cycles.samples = 12 if mode != "full" else 36
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 3
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.render.film_transparent = True
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.225
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.71
scene.world.use_nodes = True
back = scene.world.node_tree.nodes["Background"]
back.inputs[0].default_value = (0.016, 0.19, 0.29, 1)
back.inputs[1].default_value = 0.54


def material(label, base, metal, rough):
    a = bpy.data.materials.new(label)
    a.use_nodes = True
    b = a.node_tree.nodes["Principled BSDF"]
    for k, v in [("Base Color", (*base, 1)), ("Metallic", metal), ("Roughness", rough)]:
        b.inputs[k].default_value = v
    return a


# Countershading, yellow caudal lobes, eye ring, black pupil and pectoral fins.
mats = [
    material(*row)
    for row in [
        ("silver", (0.38, 0.62, 0.73), 0.84, 0.21),
        ("belly", (0.73, 0.81, 0.77), 0.65, 0.31),
        ("golden line", (0.94, 0.681, 0.164), 0.49, 0.33),
        ("lapis", (0.034, 0.19, 0.315), 0.38, 0.36),
        ("dorsal blue", (0.016, 0.065, 0.137), 0.54, 0.31),
        ("tail", (0.84, 0.447, 0.073), 0.32, 0.39),
        ("iris", (0.51, 0.69, 0.74), 0.67, 0.26),
        ("eye", (0.0017, 0.0035, 0.012), 0.19, 0.12),
        ("fin", (0.098, 0.214, 0.269), 0.47, 0.385),
        ("gills", (0.025, 0.105, 0.188), 0.32, 0.43),
    ]
]
# A set of waterline sections, nose to caudal peduncle: x, half width, upper, lower.
profile = [
    (-0.52, 0.005, 0.006, 0.012),
    (-0.488, 0.023, 0.035, 0.036),
    (-0.452, 0.035, 0.052, 0.051),
    (-0.404, 0.047, 0.073, 0.067),
    (-0.361, 0.052, 0.084, 0.079),
    (-0.318, 0.058, 0.092, 0.088),
    (-0.259, 0.063, 0.104, 0.098),
    (-0.153, 0.065, 0.108, 0.107),
    (-0.051, 0.062, 0.102, 0.099),
    (0.05, 0.053, 0.088, 0.087),
    (0.142, 0.039, 0.066, 0.064),
    (0.218, 0.029, 0.044, 0.04),
    (0.287, 0.018, 0.024, 0.023),
    (0.337, 0.010, 0.015, 0.015),
    (0.373, 0.011, 0.017, 0.018),
]
verts = []
faces = []
ids = []


def vertex(p):
    verts.append(p)
    return len(verts) - 1


def face(poly, idx):
    faces.append(poly)
    ids.append(idx)


M = 30
for i, (x, w, top, bottom) in enumerate(profile):
    ring = len(verts)
    for j in range(M):
        a = j * 2 * pi / M
        vertex((x, w * cos(a), sin(a) * (top if j <= M // 2 else bottom)))
    if not i:
        continue
    for j in range(M):
        a = j * 2 * pi / M + pi / M
        z = sin(a)
        idx = 1 if z < -0.41 else 0 if z < 0.05 else 2 if z < 0.294 else 3 if z < 0.72 else 4
        if i in (1, 2):
            idx = 4 if z > 0 else 0
        k = (j + 1) % M
        face((ring + j - M, ring + k - M, ring + k, ring + j), idx)
face(tuple(reversed(range(M))), 4)
face(tuple(range(len(verts) - M, len(verts))), 3)


def fin(poly, idx):
    face(tuple(vertex(v) for v in poly), idx)


for side in [-1, 1]:
    # Thick, triangular pectoral, swept aft.
    fin(
        [
            (-0.331, 0.063 * side, -0.006),
            (-0.273, 0.061 * side, -0.009),
            (-0.108, 0.095 * side, -0.055),
            (-0.226, 0.088 * side, -0.052),
            (-0.288, 0.076 * side, -0.037),
        ],
        8,
    )
    fin(
        [
            (-0.349, 0.052 * side, 0.069),
            (-0.305, 0.063 * side, -0.026),
            (-0.336, 0.052 * side, -0.065),
            (-0.312, 0.063 * side, -0.025),
        ],
        9,
    )
    for rad, y, mat in [(0.0215, 0.047, 6), (0.0155, 0.052, 7), (0.005, 0.0543, 1)]:
        eye = []
        for j in range(16):
            a = 2 * j * pi / 16
            eye.append(
                (
                    -0.407 + rad * cos(a) - (0.005 if mat == 1 else 0),
                    side * y,
                    0.024 + rad * sin(a) + (0.005 if mat == 1 else 0),
                )
            )
        fin(eye, mat)
    fin(
        [
            (0.314, 0.0, side * 0.001),
            (0.37, 0.0, side * 0.041),
            (0.525, 0.0, side * 0.124),
            (0.494, 0.0, side * 0.078),
            (0.409, 0.0, side * 0.001),
        ],
        5,
    )
fin(
    [
        (-0.23, 0, 0.095),
        (-0.105, 0, 0.177),
        (-0.083, 0, 0.152),
        (0.112, 0, 0.085),
        (0.216, 0, 0.056),
        (0.23, 0, 0.037),
        (-0.133, 0, 0.083),
    ],
    8,
)
fin([(-0.081, 0, -0.081), (0.138, 0, -0.092), (0.257, 0, -0.036), (0.274, 0, -0.021)], 8)
fin([(-0.223, 0, -0.089), (-0.112, 0, -0.163), (-0.09, 0, -0.095)], 8)
base = bpy.data.meshes.new("Pelagic fusilier")
base.from_pydata(verts, [], faces)
base.update()
for mat in mats:
    base.materials.append(mat)
for i, p in enumerate(base.polygons):
    p.material_index = ids[i]
    p.use_smooth = i < (len(profile) - 1) * M
# Instances share a phase group, but their banks, separation, speeds, and turns differ.
rigs = []
for b in range(13):
    ob = bpy.data.objects.new("Wave train %02d" % b, base.copy())
    scene.collection.objects.link(ob)
    ob.shape_key_add(name="Rest")
    rig = []
    for p, phase in enumerate([0.0, 0.5 * pi]):
        key = ob.shape_key_add(name="Undulation %d" % p)
        key.slider_min = -1.0
        key.slider_max = 1.0
        for j, (x, y, z) in enumerate(verts):
            a = (x + 0.525) / 1.05
            amp = 0.095 * (0.033 + a**3.7)
            key.data[j].co = (
                x,
                y + amp * sin(phase - 5.8 * a),
                z + 0.005 * sin(phase - 5.1 * a) * a * a,
            )
        rig.append(key)
    for k in range(-1, 26):
        for p, key in enumerate(rig):
            key.value = cos((15.8 + 1.8 * sin(3.41 * b)) * k / 24.0 + b * 2.64 - p * pi * 0.5)
            key.keyframe_insert("value", frame=k)
    rigs.append(ob)
rng = random.Random(3057)
uf = rng.uniform
for i in range(146):
    ob = rigs[i] if i < len(rigs) else rigs[i % len(rigs)].copy()
    if i >= len(rigs):
        ob.animation_data_clear()
        scene.collection.objects.link(ob)
    ob.name = "Silver fusilier %03d" % i
    d = uf(5.55, 7.77) if i < 10 else uf(7.11, 12.0) if i < 61 else uf(13.93, 24.0)
    length = uf(0.335, 0.563) * (1.245 if i < 10 else 1.043)
    ob.scale = (length, length, length * uf(0.94, 1.07))
    high = uf(-1.0, 1.0)
    x0 = uf(-0.395, 0.43) * 15.74
    u = uf(0.0, pi * 2)
    elev = max(-0.089, min(0.092, rng.gauss(0, 0.048)))
    turn = uf(-0.49, 0.48)
    for k in range(-1, 26, 2):
        t = k / 24.0
        depth = d + 0.41 * sin(t * 2.5 + u) + turn * t * 0.63
        xx = x0 + (0.49 - t) * (6.09 + 0.55 * high) + 0.086 * sin(u + 3.0 * t)
        x = xx * (0.30 + 0.70 * d / 10)
        angle = 0.461 * xx + t * 2.34 + 0.52
        z = (
            0.218 + elev + 0.056 * cos(angle) - 0.026 * sin(0.366 * x0 + t * 3.11)
        ) * d + 0.109 * sin(u + t * 2.75)
        if i < 10:
            z -= 0.001 * d
        ob.location = (x, depth, z)
        yaw = turn + 0.31 * cos(t * 3.4 + u) + 0.155 * sin(angle)
        pitch = 0.158 * sin(angle) + 0.066 * cos(u + t * 4.5) - 0.075
        bank = 0.50 * sin(t * 4.3 + u) + 0.22 * high
        ob.rotation_euler = (bank, pitch, yaw)
        for field in ("location", "rotation_euler"):
            ob.keyframe_insert(field, frame=k)


def area(name, pt, target, size, energy, rgb):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size = size[0]
    data.size_y = size[1]
    data.energy = energy
    data.color = rgb
    lamp = bpy.data.objects.new(name, data)
    scene.collection.objects.link(lamp)
    lamp.location = pt
    lamp.rotation_euler = (Vector(target) - lamp.location).to_track_quat("-Z", "Y").to_euler()


area("Surface", (-6.0, 9.0, 10.0), (0.0, 9.0, 1.8), (7.0, 6.0), 2770, (0.66, 0.96, 1))
area("Through the chop", (1.0, 2.0, 6.1), (0.0, 10.0, 1.0), (8.0, 0.86), 745, (0.75, 0.96, 1.0))
area("Reef bounce", (-3.0, 5.0, -2.0), (0.0, 8.0, 2.0), (8.0, 5.0), 296, (0.183, 0.647, 0.96))
area("Rim", (8.0, 9.0, 6.0), (0.0, 12.0, 2.0), (1.5, 6.0), 1607, (0.16, 0.56, 0.93))
camdata = bpy.data.cameras.new("Port")
camdata.lens = 20.25
camdata.sensor_width = 36
camdata.sensor_fit = "HORIZONTAL"
cam = bpy.data.objects.new("Diver", camdata)
scene.collection.objects.link(cam)
cam.rotation_euler = (pi * 0.5, 0, 0)
cam.location = (0, 0, 0)
scene.camera = cam
# Crop the render region, preserving pixel coordinates and a full canvas.
scene.render.use_border = True
scene.render.border_min_y = 0.435
scene.render.border_max_y = 1.0
scene.render.use_crop_to_border = False
for k in range(24) if mode == "full" else [12]:
    scene.frame_set(k)
    scene.render.filepath = str(R / "shoal" / ("trial.png" if mode != "full" else f"{k:03d}.png"))
    bpy.ops.render.render(write_still=True)
