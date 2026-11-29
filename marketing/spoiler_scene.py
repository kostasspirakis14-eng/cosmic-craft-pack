"""The scene of a Discord spoiler picture, from the built pack: every texel of every model face becomes a coloured quad
for Blender (spoiler_render.py). A floating grass island, the spawn's giant Cosmic Egg (cracking), pets around it,
mystery pets behind.

python -I spoiler_scene.py <pack build dir> <pet_meta.json> <out scene.json>

Positions are in VIEW units of 1/16 block: x to the right of the picture, y up, z away from the camera.
Each object has a layer: "main" is the picture, every other layer is rendered alone (a mask for a "?" silhouette).
"""
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image

BUILD, META, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
MODELS = BUILD / "assets/cosmic/models/cosmetic"
TEX = BUILD / "assets/cosmic/textures/item/cosmetic"
PET_SIZE = 1.5   # the pets a little bigger than life next to the island
CACHE = {}

# (model, layer, at (x, y, z), yaw to the picture's right in degrees, size)
EGG_AT = (0, 0, 7)
PETS = [
    ("axolotl", "main", (-27, 0, -9), 28, None),
    ("penguin", "main", (-13, 0, -13), 14, None),
    ("tiger_cub", "main", (13, 0, -13), -16, None),
    ("capybara", "main", (29, 0, -6), -30, None),
    ("astro_kitten", "main", (-31, 22, 8), 22, None),
    ("star_buddy", "main", (31, 26, 8), -18, None),
    ("space_whale", "m1", (-58, 24, 14), 42, 1.9),
    ("baby_dragon", "m2", (58, 26, 14), -42, 1.5),
]


def texture(ref):
    """The first frame of a texture, by its resource name."""
    name = ref.split("/")[-1]
    if name not in CACHE:
        p = TEX / f"{name}.png"
        img = Image.open(p).convert("RGBA")
        h = img.width
        meta = p.with_suffix(".png.mcmeta")
        if meta.exists():
            h = json.loads(meta.read_text(encoding="utf-8")).get("animation", {}).get("height", img.width)
        CACHE[name] = img.crop((0, 0, img.width, min(h, img.height)))
    return CACHE[name]


def rotate(p, rot):
    if not rot:
        return p
    o, a = rot["origin"], math.radians(rot["angle"])
    x, y, z = (p[i] - o[i] for i in range(3))
    if rot["axis"] == "x":
        y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    elif rot["axis"] == "y":
        x, z = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
    else:
        x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    return (x + o[0], y + o[1], z + o[2])


def face_pts(f, a, b):
    """Top-left, top-right and bottom-left of a face as its texture lies on it, seen from outside."""
    (x1, y1, z1), (x2, y2, z2) = a, b
    return {"north": [(x2, y2, z1), (x1, y2, z1), (x2, y1, z1)], "south": [(x1, y2, z2), (x2, y2, z2), (x1, y1, z2)],
            "east": [(x2, y2, z2), (x2, y2, z1), (x2, y1, z2)], "west": [(x1, y2, z1), (x1, y2, z2), (x1, y1, z1)],
            "up": [(x1, y2, z1), (x2, y2, z1), (x1, y2, z2)], "down": [(x1, y1, z2), (x2, y1, z2), (x1, y1, z1)]}[f]


def glows(tex, c):
    """Lit texels: the egg's cracks and band, eyes' shine is left alone."""
    r, g, b = c
    return tex in ("egg_glow",) or tex.startswith("egg_crack") and b > 170 and g > 150 and r < 170


def model_quads(name):
    """A model's faces as texel quads in Minecraft model space; then feet on y = 0, middle on x = z = 0."""
    m = json.loads((MODELS / f"{name}.json").read_text(encoding="utf-8"))
    texmap = m["textures"]
    quads = []
    for e in m["elements"]:
        for f, face in e["faces"].items():
            tl, tr, bl = (rotate(p, e.get("rotation")) for p in face_pts(f, e["from"], e["to"]))
            ref = face["texture"]
            while ref.startswith("#"):
                ref = texmap[ref[1:]]
            t = texture(ref)
            u0, v0, u1, v1 = face.get("uv", [0, 0, 16, 16])
            t = t.crop((round(min(u0, u1) / 16 * t.width), round(min(v0, v1) / 16 * t.height),
                        max(1, round(max(u0, u1) / 16 * t.width)), max(1, round(max(v0, v1) / 16 * t.height))))
            if u0 > u1:
                t = t.transpose(Image.FLIP_LEFT_RIGHT)
            if v0 > v1:
                t = t.transpose(Image.FLIP_TOP_BOTTOM)
            if face.get("rotation"):
                t = t.rotate(-face["rotation"], expand=True)
            w, h = t.size
            if w < 1 or h < 1:
                continue
            px = t.load()

            def at(i, j):
                return [tl[k] + (tr[k] - tl[k]) * i / w + (bl[k] - tl[k]) * j / h for k in range(3)]

            tex = ref.split("/")[-1]
            for j in range(h):
                for i in range(w):
                    r, g, b, a = px[i, j]
                    if a < 128:
                        continue
                    quads.append({"v": [at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)], "c": [r / 255, g / 255, b / 255],
                                  "e": glows(tex, (r, g, b))})
    xs, ys, zs = ([p[k] for q in quads for p in q["v"]] for k in range(3))
    cx, cz, lo = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2, min(ys)
    for q in quads:
        q["v"] = [[p[0] - cx, p[1] - lo, p[2] - cz] for p in q["v"]]
    return quads


def placed(quads, at, yaw, size):
    """Model space (x east = the pet's right, the face looks north, -z) to view space (x right of the picture, z away):
    the camera stands north of the pet and looks south, so the pet faces it and east is on the picture's left (x flips).
    Then yaw, size and place."""
    a = math.radians(yaw)
    out = []
    for q in quads:
        v = []
        for x, y, z in q["v"]:
            x, z = -x * size, z * size
            x, z = x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)
            v.append([round(at[0] + x, 3), round(at[1] + y * size, 3), round(at[2] + z, 3)])
        out.append({"v": v, "c": q["c"], "e": q["e"]})
    return out


def island(rx=42, rz=22, step=2):
    """A floating island of small cubes (step units each), grass on top, the top at y = 0."""
    rnd = random.Random(7)
    cells = {}
    for ix in range(-rx // step, rx // step + 1):
        for iz in range(-rz // step, rz // step + 1):
            r = math.hypot(ix * step / rx, iz * step / rz)
            if r > 1:
                continue
            depth = int(1 + 7 * (1 - r) ** 0.6 + rnd.random() * 1.2)
            for iy in range(-depth, 0):
                kind = "grass" if iy == -1 else "dirt" if iy > -4 else "stone"
                base = {"grass": (104, 188, 72), "dirt": (134, 96, 67), "stone": (112, 106, 124)}[kind]
                d = rnd.randrange(-9, 10)
                cells[(ix, iy, iz)] = tuple(max(0, min(255, c + d)) / 255 for c in base)
    return cubes({k: (c, False) for k, c in cells.items()}, step)


def cubes(cells, step, at=(0, 0, 0)):
    """Cells (ix, iy, iz) -> (colour, glow) as the outer faces of cubes of step units, in view space."""
    faces = {(0, 0, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)], (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
             (-1, 0, 0): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)], (1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)],
             (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], (0, 1, 0): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)]}
    quads = []
    for (x, y, z), (c, glow) in cells.items():
        for (dx, dy, dz), corners in faces.items():
            if (x + dx, y + dy, z + dz) not in cells:
                # reversed: view space is the mirror of Minecraft's, the corners above are in Minecraft's order
                quads.append({"v": [[at[0] + (x + a) * step, at[1] + (y + b) * step, at[2] + (z + cc) * step] for a, b, cc in corners][::-1],
                              "c": list(c), "e": glow})
    return quads


def egg(at, height=36, radius=15, step=2):
    """The spawn's giant egg as small cubes: the cracked shell's texture wrapped twice round it, and the crack open in a
    ring of light, the top a little lifted."""
    px, n = texture("egg_crack_2").load(), texture("egg_crack_2").width
    rows, cells = height // step, {}
    ring = round(rows * 0.6)
    for iy in range(rows):
        t = (iy + 0.5) / rows                                               # 0 at the bottom, 1 at the top
        r = radius * math.sqrt(4 * t * (1 - t)) * (1.18 - 0.42 * t)        # fatter low down
        if iy == ring:
            r *= 0.8
        for ix in range(-10, 10):
            for iz in range(-10, 10):
                x, z = (ix + 0.5) * step, (iz + 0.5) * step
                if math.hypot(x, z) > r:
                    continue
                u = (math.atan2(x, -z) / math.tau + 0.5) * 2 % 1
                c = px[min(n - 1, int(u * n)), min(n - 1, int((1 - t) * n))][:3]
                glow = iy == ring or glows("egg_crack_2", c)
                cells[(ix, iy + (iy > ring), iz)] = (tuple(v / 255 for v in ((150, 236, 255) if iy == ring else c)), glow)
    return cubes(cells, step, at)


if __name__ == "__main__":
    meta = json.loads(META.read_text(encoding="utf-8"))
    objects = [{"name": "island", "layer": "main", "quads": island()}, {"name": "egg", "layer": "main", "quads": egg(EGG_AT)}]
    for name, layer, at, yaw, size in PETS:
        size = size or meta[name]["scale"] * PET_SIZE
        objects.append({"name": name, "layer": layer, "quads": placed(model_quads(name), at, yaw, size)})
    OUT.write_text(json.dumps({"objects": objects}), encoding="utf-8")
    print(OUT, sum(len(o["quads"]) for o in objects), "quads,", sorted({o["layer"] for o in objects}))
