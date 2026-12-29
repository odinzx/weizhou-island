"""An original tide picker. Geometry is in metres. Render one transparent
orthographic plate per pose, then place the actor and the mirror ray in Metal.
Usage: blender -b --factory-startup --python film/src/walker.py -- [test|full]
"""

import json
import math as m
import sys
from math import cos, pi, sin, sqrt
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

D = Path(__file__).resolve().parent.parent / "walk"
D.mkdir(exist_ok=True)
scene = bpy.context.scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
mode = sys.argv[-1]
scene.render.engine = "CYCLES"
try:
    pref = bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type = "METAL"
    pref.refresh_devices()
    for dev in pref.devices:
        dev.use = dev.type == "METAL"
    if any(dev.use for dev in pref.devices):
        scene.cycles.device = "GPU"
except Exception as err:
    print(err)
scene.cycles.samples = 32 if mode == "full" else 12
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.39
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.64, 0.585, 0.98, 1)
bg.inputs[1].default_value = 0.38


def material(label, color, rough=0.62, noise=0):
    mat = bpy.data.materials.new(label)
    mat.use_nodes = True
    t = mat.node_tree
    bs = t.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = rough
    if noise:
        n = t.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 53
        n.inputs["Detail"].default_value = 3.5
        b = t.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = noise
        b.inputs["Distance"].default_value = 0.0016
        t.links.new(n.outputs[0], b.inputs["Height"])
        t.links.new(b.outputs[0], bs.inputs["Normal"])
    return mat


red = material("Carmine cotton", (0.428, 0.022, 0.012), 0.89, 0.37)
seam = material("Worn red", (0.267, 0.011, 0.007), 0.81, 0.2)
indigo = material("Indigo", (0.018, 0.026, 0.047), 0.9, 0.15)
denim = material("Denim edge", (0.059, 0.079, 0.103), 0.82, 0.39)
wader = material("Wet rubber", (0.019, 0.006, 0.006), 0.31)
straw = material("Rice straw", (0.55, 0.303, 0.084), 0.76, 0.82)
ochre = material("Straw rib", (0.315, 0.147, 0.024), 0.8)
rattan = material("Wicker", (0.37, 0.171, 0.054), 0.64, 0.45)
warm = material("Wicker rim", (0.79, 0.465, 0.165), 0.54)
skin = material("Skin", (0.332, 0.132, 0.072), 0.54)
black = material("Hair", (0.012, 0.004, 0.003), 0.68)
V = Vector


def rotation(axis, r):
    return Matrix.Rotation(r, 3, axis)


def sat(x):
    return max(0.0, min(1.0, x))


def ease(x):
    x = sat(x)
    return x * x * (3.0 - 2 * x)


def point_area(label, pt, target, size, strength, rgb):
    d = bpy.data.lights.new(label, "AREA")
    d.shape = "DISK"
    d.size = size
    d.energy = strength
    d.color = rgb
    o = bpy.data.objects.new(label, d)
    scene.collection.objects.link(o)
    o.location = pt
    o.rotation_euler = (V(target) - o.location).to_track_quat("-Z", "Y").to_euler()


point_area("Sun rim", (-4.65, 4.8, 2.46), (0.0, 0.0, 0.97), 1.44, 1610, (1.0, 0.491, 0.222))
point_area("Tide pool", (-1.0, -1.1, -0.89), (0.0, 0.0, 1.2), 2.1, 9.0, (0.85, 0.33, 0.41))
point_area("Predawn sky", (1.0, -2.72, 5.0), (0.0, 0.0, 1.0), 4.0, 79.0, (0.53, 0.51, 1.0))
camdata = bpy.data.cameras.new("Tide pool")
camdata.type = "ORTHO"
camdata.ortho_scale = 2.26
cam = bpy.data.objects.new("Pool camera", camdata)
scene.collection.objects.link(cam)
cam.rotation_euler = (pi / 2, 0, 0)
cam.location = (0, -7, 0.94)
scene.camera = cam

# All independent articulated shapes are joined in a mesh to accelerate frame builds.
colors = [red, seam, indigo, denim, wader, straw, ochre, rattan, warm, skin, black]
verts = []
faces = []
matids = []


def poly(ids, c):
    faces.append(tuple(ids))
    matids.append(colors.index(c))


def loft(rings, col, closed=True):
    n = len(rings[0])
    base = len(verts)
    for r in rings:
        verts.extend(tuple(a) for a in r)
    for i in range(len(rings) - 1):
        idx = base + i * n
        for j in range(n):
            k = (j + 1) % n
            poly((idx + j, idx + k, idx + k + n, idx + j + n), col)
    if closed:
        poly([base + j for j in reversed(range(n))], col)
        poly([base + (len(rings) - 1) * n + j for j in range(n)], col)


def ring(p, u, v, n=24):
    return [p + u * cos(2 * pi * j / n) + v * sin(2 * pi * j / n) for j in range(n)]


def oval(p, r, col, M=None, n=20, steps=11):
    if M is None:
        M = Matrix.Identity(3)
    x, y, z = (M @ V(v) for v in [(r[0], 0, 0), (0, r[1], 0), (0, 0, r[2])])
    sections = []
    for j in range(steps + 1):
        a = pi * (j / steps - 0.5) * 0.998
        sections.append(ring(p + z * sin(a), x * cos(a), y * cos(a), n))
    loft(sections, col)


def tube(a, b, profile, col, n=18):
    normal = (b - a).normalized()
    axis = V((0.0, 1.0, 0.0)) if abs(normal.y) < 0.925 else V((1.0, 0, 0))
    u = axis.cross(normal).normalized()
    v = normal.cross(u).normalized()
    rings = []
    for row in profile:
        h, r = row[:2]
        r2 = r if len(row) == 2 else row[2]
        rings.append(ring(a + (b - a) * h, u * r, v * r2, n))
    loft(rings, col)


def cord(points, r, col, n=7):
    rings = []
    for i, p in enumerate(points):
        t = (points[min(len(points) - 1, i + 1)] - points[max(0, i - 1)]).normalized()
        if i == 0:
            axis = V((0, 1, 0)) if abs(t.y) < 0.96 else V((0, 0, 1))
            u = t.cross(axis).normalized()
        v = t.cross(u).normalized()
        u = v.cross(t).normalized()
        rings.append(ring(p, u * r, v * r, n))
    loft(rings, col)


def loop(center, u, v, r, col, n=32):
    pts = ring(center, u, v, n)
    cord([*pts, pts[0]], r, col)


# Time is in half-strides. Absolute stance locations never move while carrying weight.
def progress(p):
    if p < 5:
        return (p - 0.5) * 0.515 + 0.006 * sin(2 * pi * p)
    t = sat((p - 5) * 0.50)
    return 4.5 * 0.515 + (0.6045 * (3.0 - 2 * t) * t * t + 1.03 * t * (1.0 - t) ** 2)


def foot(p, near):
    start = 0 if near else -1
    k = min(6 if near else 7, 2 * m.floor((p - start) / 2) + start)
    q = p - k

    def station(j):
        return 0.515 * j if j < 6 else 3.02 if j % 2 == 0 else 2.82

    coeff = 1.0 - ease((k - 4.0) / 2.0)
    mov = ease((q - 1.10) / 0.895)
    s = station(k) * (1.0 - mov) + station(k + 2) * mov
    shift = sat((q - 1.10) / 0.90)
    tilt = (
        0.138 * (1.0 - ease(q / 0.21))
        - 0.467 * (ease((q - 0.886) / 0.396) - ease((q - 1.34) / 0.413))
        + 0.138 * ease((q - 1.708) / 0.292)
    )
    if k >= 6:
        tilt = 0.096 * (1.0 - ease(q / 0.21))
    elif k == 5:
        tilt *= 0.72
    lift = (0.092 + 0.016 * coeff) * max(0.0, sin(pi * shift)) ** 1.27 if k < 6 else 0.0
    z = 0.084 + lift + max(0.079 * sin(tilt), -0.172 * sin(tilt))
    return V(
        (progress(p) - s, (-1 if near else 1) * (0.098 + 0.025 * sin(pi * shift) ** 2), z)
    ), tilt


def place(k):
    p = k / 12 + 0.322
    s = progress(p) - progress(0.322)
    unit = 0.0693
    x = 0.856 - cos(0.333) * s * unit / 1.77777778
    y = 0.5916 + 0.262 * (x - 0.575) ** 2
    return [x, y, unit, s]


(D / "positions.json").write_text(json.dumps([place(k) for k in range(96)]))


def build(k):
    verts.clear()
    faces.clear()
    matids.clear()
    t = k / 24
    p = k / 12 + 0.322
    gait = 1.0 - ease((p - 5.0) / 2.22)
    turn = ease((p - 5.74) / 2.31)
    slide = -0.026 * sin(pi * p) * gait
    hipZ = 0.923 - 0.017 * cos(2 * pi * p) * gait + 0.016 * (1.0 - gait) + 0.003 * sin(2.42 * t)
    root = V((0.0, slide, hipZ))
    # Hip and knee. The forward knee is the intersection of femur and tibia spheres.
    for near in [True, False]:
        sign = -1 if near else 1
        ank, tilt = foot(p, near)
        hip = root + V((sign * 0.018 * cos(pi * p) * gait, sign * 0.093, 0.0))
        seg = ank - hip
        d = seg.length
        axis = seg.normalized()
        fwd = V((-1, sign * 0.051, 0.0))
        flex = (fwd - axis * fwd.dot(axis)).normalized()
        a = (0.443**2 - 0.435**2 + d**2) / (2 * d)
        knee = hip + axis * a + flex * sqrt(max(0.0004, 0.443**2 - a**2))
        tube(
            hip,
            knee,
            [
                (-0.067, 0.081, 0.069),
                (0.05, 0.087, 0.073),
                (0.25, 0.091, 0.089),
                (0.55, 0.097, 0.087),
                (0.87, 0.091, 0.081),
                (1.066, 0.083, 0.078),
            ],
            indigo,
        )
        oval(knee, (0.089, 0.082, 0.091), indigo)
        tube(
            knee,
            ank,
            [
                (-0.052, 0.088),
                (0.07, 0.091),
                (0.19, 0.085),
                (0.22, 0.097),
                (0.27, 0.093),
                (0.31, 0.081),
            ],
            indigo,
        )
        tube(
            knee,
            ank,
            [(0.248, 0.093), (0.269, 0.095), (0.32, 0.091), (0.337, 0.096), (0.35, 0.091)],
            denim,
        )
        tube(knee, ank, [(0.271, 0.065), (0.43, 0.061), (0.76, 0.044), (1.0, 0.039)], skin)
        tube(
            knee,
            ank,
            [(0.548, 0.072), (0.586, 0.074), (0.629, 0.07), (0.841, 0.058), (1.09, 0.059)],
            wader,
        )
        tube(knee, ank, [(0.554, 0.076), (0.599, 0.074)], indigo)
        sole = rotation("Y", tilt)
        oval(ank + sole @ V((-0.044, 0.0, -0.032)), (0.131, 0.062, 0.053), wader, sole)
        oval(ank + sole @ V((-0.076, 0.0, -0.054)), (0.108, 0.061, 0.028), wader, sole)
    chest = rotation("Z", -0.421 * turn + 0.103 * cos(pi * p) * gait) @ rotation(
        "Y", -0.049 - 0.056 * gait
    )

    def top(x, y, z):
        return root + chest @ V((x, y, z))

    # Shirt volume, puckered hem, shoulder yoke and collar.
    def shirt(profiles, color):
        sections = []
        for z, w, b, crease in profiles:
            section = []
            for j in range(40):
                a = j * pi / 20
                fold = crease * (
                    0.42 * sin(8 * a - 0.3 + 7 * z)
                    + 0.55 * sin(13 * a - 6 * z)
                    + 0.35 * cos(17 * a + 2 * z)
                )
                h = (
                    z
                    + 0.004 * sin(5 * a + 18 * z)
                    + 0.013 * (1.0 - ease((z + 0.102) / 0.37)) * sin(3 * a + 4.09 * t)
                )
                section.append(top(cos(a) * (w + fold) + 0.012, sin(a) * (b + fold), h))
            sections.append(section)
        loft(sections, color)

    shirt(
        [
            (-0.094, 0.176, 0.212, 0.009),
            (-0.052, 0.168, 0.209, 0.013),
            (0.034, 0.153, 0.195, 0.012),
            (0.097, 0.137, 0.177, 0.017),
            (0.125, 0.151, 0.174, 0.015),
            (0.181, 0.132, 0.176, 0.013),
            (0.23, 0.143, 0.185, 0.017),
            (0.276, 0.138, 0.186, 0.014),
            (0.37, 0.155, 0.202, 0.012),
            (0.447, 0.143, 0.212, 0.01),
            (0.498, 0.113, 0.224, 0.008),
            (0.527, 0.089, 0.172, 0.009),
            (0.561, 0.074, 0.099, 0.006),
        ],
        red,
    )
    shirt([(-0.105, 0.181, 0.214, 0.009), (-0.085, 0.176, 0.214, 0.009)], seam)
    tube(top(-0.025, 0, 0.47), top(-0.037, 0, 0.66), [(0, 0.071), (1, 0.076)], skin)
    tube(
        top(-0.014, 0, 0.522), top(-0.021, 0, 0.589), [(0, 0.108), (0.51, 0.104), (1, 0.099)], seam
    )
    # Shoulder, elbow and wrist are individualized. The laden arm has much less swing.
    for near in [True, False]:
        sign = -1 if near else 1
        shoulder = top(0.0, sign * 0.189, 0.462)
        angle = (
            (0.094 + 0.203 * cos(pi * p - 0.19) * gait)
            if near
            else 0.091 - 0.490 * cos(pi * p - 0.14) * gait
        )
        elbow = shoulder + chest @ V((0.306 * sin(angle), sign * 0.079, -0.306 * cos(angle)))
        theta = angle - (0.197 + 0.065 * gait if near else 0.46 + 0.069 * gait)
        wrist = elbow + chest @ V(
            (0.258 * sin(theta), sign * (0.086 if near else 0.012), -0.256 * cos(theta))
        )
        oval(shoulder, (0.084, 0.081, 0.073), red, chest)
        tube(
            shoulder,
            elbow,
            [
                (-0.07, 0.08),
                (0.09, 0.086),
                (0.26, 0.081),
                (0.5, 0.073),
                (0.61, 0.078),
                (0.76, 0.066),
                (0.934, 0.075),
                (1.083, 0.065),
            ],
            red,
        )
        oval(elbow, (0.071, 0.07, 0.075), red)
        tube(
            elbow,
            wrist,
            [
                (-0.048, 0.071),
                (0.109, 0.067),
                (0.188, 0.075),
                (0.25, 0.067),
                (0.341, 0.071),
                (0.54, 0.062),
                (0.65, 0.054),
                (0.771, 0.054),
                (0.816, 0.057),
                (0.925, 0.048),
            ],
            red,
        )
        tube(elbow, wrist, [(0.84, 0.054), (0.939, 0.053)], seam)
        hand = wrist + chest @ V((-0.014, sign * 0.002, -0.044))
        tube(
            wrist,
            wrist + (wrist - elbow).normalized() * 0.096,
            [(-0.5, 0.032), (0.87, 0.034)],
            skin,
        )
        oval(hand, (0.054, 0.038, 0.062), skin, chest)
        if near:
            carry = hand + chest @ V((-0.008, 0, -0.014))
    # Hand-woven shell basket. A small lag in the load relative to the hand.
    swing = 0.143 * cos(pi * p - 0.73) * gait + 0.025 * sin(5.13 * t)
    B = rotation("Z", -0.53 - 0.21 * turn) @ rotation("Y", -swing)
    bottom = carry + B @ V((0, 0, -0.477))

    def basket(x, y, z):
        return bottom + B @ V((x, y, z))

    axisX = B @ V((1.0, 0.0, 0.0))
    axisY = B @ V((0.0, 1.0, 0.0))
    rs = []
    for z, w in [
        (0, 0.113),
        (0.017, 0.127),
        (0.162, 0.154),
        (0.234, 0.161),
        (0.247, 0.158),
        (0.231, 0.146),
        (0.186, 0.141),
        (0.044, 0.117),
    ]:
        rs.append(ring(basket(0, 0, z), axisX * w, axisY * w, 34))
    loft(rs, rattan)
    for j in range(13):
        z = 0.012 + j * 0.0187
        r = 0.124 + 0.155 * z
        loop(
            basket(0, 0, z),
            axisX * r,
            axisY * r,
            0.0045 if j < 12 else 0.009,
            ochre if j % 3 else warm,
        )
    for a in [i * pi / 10 for i in range(20)]:
        tube(
            basket(0.127 * cos(a), 0.127 * sin(a), 0.009),
            basket(0.165 * cos(a), 0.165 * sin(a), 0.241),
            [(0, 0.004), (1, 0.004)],
            ochre,
            6,
        )
    handle = [
        basket(0.159 * cos(j * pi / 24), 0, 0.229 + 0.248 * sin(j * pi / 24)) for j in range(25)
    ]
    cord(handle, 0.011, warm)
    # Tilted face, tied hair, ear and traditional wide-rimmed southern straw hat.
    head = top(-0.057, 0, 0.702)
    H = (
        chest
        @ rotation("Z", -0.184 - 0.369 * turn + 0.038 * sin(1.76 * t))
        @ rotation("Y", -0.121 + 0.197 * turn + 0.034 * sin(pi * p))
    )

    def face(x, y, z):
        return head + H @ V((x, y, z))

    oval(face(0, 0, 0), (0.108, 0.09, 0.125), skin, H)
    oval(face(0.017, 0, 0.025), (0.107, 0.101, 0.127), black, H)
    oval(face(0.046, 0, -0.038), (0.074, 0.089, 0.076), black, H)
    oval(face(-0.093, 0, -0.027), (0.032, 0.023, 0.02), skin, H)
    oval(face(-0.012, -0.09, -0.038), (0.017, 0.014, 0.032), skin, H)
    # The hat is made of overlapping woven straw bands.
    brim = H @ rotation("X", -0.068 + 0.024 * sin(3 * t))
    origin = face(0.0, 0, 0.018)

    def hat(x, y, z):
        return origin + brim @ V((x, y, z))

    uHat = brim @ V((1, 0, 0))
    vHat = brim @ V((0, 1, 0))
    profile = [
        (-0.003, 0.318),
        (0.004, 0.319),
        (0.019, 0.289),
        (0.045, 0.239),
        (0.081, 0.175),
        (0.117, 0.111),
        (0.148, 0.062),
        (0.173, 0.021),
        (0.177, 0.009),
    ]
    loft([ring(hat(0, 0, h), uHat * r, vHat * r, 48) for h, r in profile], straw)
    for h, r in [(0.0, 0.321), (0.044, 0.242), (0.081, 0.179), (0.148, 0.064)]:
        loop(hat(0, 0, h), uHat * r, vHat * r, 0.0053 if h == 0 else 0.003, ochre, 48)
    for j in range(18):
        a = 2 * pi * j / 18
        cord([hat(r * cos(a), r * sin(a), h + 0.002) for h, r in profile[1:]], 0.0019, ochre, 4)
    cord(
        [
            hat(-0.04, -0.166, 0.014),
            face(-0.053, -0.079, -0.083),
            face(-0.058, 0, -0.125),
            face(-0.049, 0.074, -0.09),
            hat(-0.05, 0.161, 0.017),
        ],
        0.0048,
        ochre,
    )
    geom = bpy.data.meshes.new("Tide picker")
    geom.from_pydata(verts, [], faces)
    geom.update()
    for c in colors:
        geom.materials.append(c)
    for poly, idx in zip(geom.polygons, matids):
        poly.material_index = idx
        poly.use_smooth = True
    actor = bpy.data.objects.new("Hand basket and straw hat", geom)
    scene.collection.objects.link(actor)
    actor.rotation_euler = (0.0, 0.0, -0.333)
    return actor


for k in range(96) if mode == "full" else [0, 6, 13, 26, 68, 80, 95]:
    scene.frame_set(k)
    actor = build(k)
    scene.render.filepath = str(D / (("" if mode == "full" else "test-") + f"{k:03d}.png"))
    bpy.ops.render.render(write_still=True)
    data = actor.data
    bpy.data.objects.remove(actor, do_unlink=True)
    bpy.data.meshes.remove(data)
