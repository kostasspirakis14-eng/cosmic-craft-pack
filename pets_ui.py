"""The Pets screen and the pet trade window (CosmicCraft plugin PetsMenu.java, PetTrade.java): the font cosmic:pets.

Like the Wardrobe (gui.py), the window's title paints the screen: a glyph whose top-left must be at (X, Y) of the
window is written with the pen at X - 8 and has ascent 13 - Y. Items are drawn over title glyphs.

cosmic:pets (keep in step with PetsMenu.java and PetTrade.java):
  everything of cosmic:wardrobe (the slot frames, the spaces), by reference
  U+E002           the Pets screen, 176x222: a card over the three top rows, two shelf rows, a row of buttons
  U+E003           the trade window, 176x222: two offers (4x2 each) either side of a divider, a row of controls,
                   two shelf rows (what you can offer), a row of buttons
  U+E010           a gold star (7x7) on the card's level line, one for each evolve
  U+E020 + k       the portrait's frame (50x50 at 9,19) in rarity k: common, rare, epic, legendary, mythic
  U+E400 + i       pet portraits, 48x48 at (10, 20): rendered here from the pack's own 3D models, so a portrait is
                   always the pet it stands for; which character is which pet is in pets_ui.json (copied into the
                   plugin's jar by its build.sh)
  U+E500 + w - 1   the XP bar filled w px (1..100), 100x5 at (66, 41)
cosmic:pets_l0..l3 Minecraft's own ASCII font sheet (by path, nothing copied) drawn lower: the card's four text
                   lines at y 19, 30, 49 and 60. ASCII only: a pet's own name (any letters) goes in the title line.

Art (Claude Design, claude-design-pets-ui.md) in src/wardrobe: pets_bg.png, trade_bg.png (176x222), xp_fill.png
(100x5), star.png (7x7), portrait_frame_<rarity>.png (50x50). Until it arrives the two screens are made from the
Wardrobe's own background, so they already match it.

python -I pets_ui.py   (self-check, after make_pack.py has built the models)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder out
import gui  # noqa: E402

RARITIES = ["common", "rare", "epic", "legendary", "mythic"]
PORTRAIT, PORTRAIT_AT, FRAME_AT = 48, (10, 20), (9, 19)
BAR_AT, BAR_W, BAR_H = (66, 41), 100, 5
LINES = [19, 30, 49, 60]
VIEW = (25, 145)  # the pets' gui pose (pets.py): tipped 25 degrees, turned 145
ASCII = ["\x00" * 16] * 2 + [" !\"#$%&'()*+,-./", "0123456789:;<=>?", "@ABCDEFGHIJKLMNO", "PQRSTUVWXYZ[\\]^_", "`abcdefghijklmno",
                             "pqrstuvwxyz{|}~\x00"] + ["\x00" * 16] * 8  # Minecraft's ascii.png, 16x16 cells of 8 px

# top-left, top-right and bottom-left of a face as its texture lies on it, seen from outside (x1..z2 = from..to)
FACE = {"north": ((1, 1, 0), (0, 1, 0), (1, 0, 0)), "south": ((0, 1, 1), (1, 1, 1), (0, 0, 1)), "east": ((1, 1, 1), (1, 1, 0), (1, 0, 1)),
        "west": ((0, 1, 0), (0, 1, 1), (0, 0, 0)), "up": ((0, 1, 0), (1, 1, 0), (0, 1, 1)), "down": ((0, 0, 1), (1, 0, 1), (0, 0, 0))}
NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


# ---------------- portraits: a small renderer for box models ----------------

def rot(axis, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def first_frame(path):
    img = Image.open(path).convert("RGBA")
    meta = Path(str(path) + ".mcmeta")
    h = json.loads(meta.read_text(encoding="utf-8")).get("animation", {}).get("height", img.width) if meta.exists() else img.height
    return np.asarray(img.crop((0, 0, img.width, min(h, img.height))), dtype=np.float32)


def portrait(model_path, tex_dir, size=PORTRAIT, ss=4):
    """The model as the game shows it in a slot, but size px big: every face drawn through a depth buffer."""
    m = json.loads(model_path.read_text(encoding="utf-8"))
    view = rot("x", VIEW[0]) @ rot("y", VIEW[1])
    light = np.array([-0.35, 0.8, 0.5]) / np.linalg.norm([-0.35, 0.8, 0.5])
    faces, cache = [], {}
    for e in m["elements"]:
        lo, hi = np.array(e["from"], dtype=float), np.array(e["to"], dtype=float)
        r = e.get("rotation")
        turn = rot(r["axis"], r["angle"]) if r else np.eye(3)
        origin = np.array(r["origin"], dtype=float) if r else np.zeros(3)
        for side, face in e["faces"].items():
            pts = [view @ (turn @ (np.where(np.array(k) == 1, hi, lo) - origin) + origin - 8) for k in FACE[side]]
            ref = face["texture"]
            while ref.startswith("#"):
                ref = m["textures"][ref[1:]]
            name = ref.split("/")[-1]
            if name not in cache:
                cache[name] = first_frame(tex_dir / f"{name}.png")
            shade = 0.62 + 0.38 * max(0.0, float((view @ turn @ np.array(NORMAL[side], dtype=float)) @ light))
            faces.append((pts, cache[name], face.get("uv", [0, 0, 16, 16]), shade))
    corners = np.array([p + s * (q - p) + t * (b - p) for (p, q, b), _, _, _ in faces for s in (0, 1) for t in (0, 1)])
    big = size * ss
    ys, xs = np.mgrid[0:big, 0:big]

    def draw(lo, hi):
        """The picture of the model-space box lo..hi (x right, y up), with one final pixel of air all round."""
        scale, mid = (big - 2 * ss) / max(hi - lo), (lo + hi) / 2
        colour, depth = np.zeros((big, big, 4), dtype=np.float32), np.full((big, big), -1e9, dtype=np.float32)
        px, py = (xs + 0.5 - big / 2) / scale + mid[0], -(ys + 0.5 - big / 2) / scale + mid[1]  # each pixel's middle, in model space
        for (p, q, b), tex, (u0, v0, u1, v1), shade in faces:
            du, dv = q - p, b - p
            det = du[0] * dv[1] - du[1] * dv[0]
            if abs(det) < 1e-9:
                continue  # seen edge-on
            s = ((px - p[0]) * dv[1] - (py - p[1]) * dv[0]) / det
            t = (du[0] * (py - p[1]) - du[1] * (px - p[0])) / det
            h, w = tex.shape[:2]
            i = np.clip(((u0 + s * (u1 - u0)) / 16 * w).astype(int), 0, w - 1)
            j = np.clip(((v0 + t * (v1 - v0)) / 16 * h).astype(int), 0, h - 1)
            texel = tex[j, i]
            z = p[2] + s * du[2] + t * dv[2]
            hit = (s >= 0) & (s < 1) & (t >= 0) & (t < 1) & (texel[..., 3] >= 128) & (z > depth)
            depth[hit] = z[hit]
            colour[hit] = np.concatenate([texel[..., :3] * shade, np.full(texel.shape[:2] + (1,), 255.0, dtype=np.float32)], axis=-1)[hit]
        seen = colour[..., 3] > 0
        return colour, np.array([px[seen].min(), py[seen].min()]), np.array([px[seen].max(), py[seen].max()])

    _, lo, hi = draw(corners[:, :2].min(axis=0), corners[:, :2].max(axis=0))
    colour, _, _ = draw(lo, hi)  # again, fitted to what is seen: a face may be mostly see-through (a ring, a bubble)
    out = Image.fromarray(colour.astype(np.uint8), "RGBA").resize((size, size), Image.BOX)
    a = np.asarray(out).copy()
    a[-1, -1, 3] = max(a[-1, -1, 3], 3)  # a glyph is as wide as its last painted column: this unseen dot keeps every portrait 48 wide
    return Image.fromarray(a, "RGBA")


# ---------------- the two screens, made from the Wardrobe's background until their own art arrives ----------------

def band(bg, row):
    return bg.crop((0, 17 + 18 * row, 176, 35 + 18 * row))


def placeholder_pets(bg):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    d.rectangle((7, 17, 168, 70), fill=(18, 13, 38, 255), outline=(96, 66, 170, 255))  # the card
    d.rectangle((8, 18, 167, 69), outline=(40, 28, 84, 255))
    for r in range(24, 0, -1):  # a soft light behind the portrait
        k = 1 - r / 24
        d.ellipse((34 - r, 44 - r, 34 + r, 44 + r), fill=(round(30 + 50 * k), round(20 + 40 * k), round(60 + 80 * k), 255))
    d.rectangle((BAR_AT[0] - 1, BAR_AT[1] - 1, BAR_AT[0] + BAR_W, BAR_AT[1] + BAR_H), fill=(10, 7, 22, 255), outline=(70, 52, 130, 255))
    return img


def placeholder_trade(bg):
    img = bg.copy()
    img.paste(band(bg, 1), (0, 17))   # the two offer rows: shelves
    img.paste(band(bg, 5), (0, 53))   # the controls: a row of buttons
    d = ImageDraw.Draw(img)
    d.rectangle((79, 17, 96, 70), fill=(18, 13, 38, 255))  # the divider between you and them
    d.line((87, 20, 87, 67), fill=(96, 66, 170, 255))
    d.line((88, 20, 88, 67), fill=(40, 28, 84, 255))
    d.rectangle((6, 16, 79, 53), outline=(34, 211, 238, 255))    # your offer
    d.rectangle((96, 16, 169, 53), outline=(255, 105, 180, 255))  # theirs
    return img


def placeholder_fill():
    img = Image.new("RGBA", (BAR_W, BAR_H))
    for x in range(BAR_W):
        k = x / (BAR_W - 1)
        c = [round(a + (b - a) * k) for a, b in zip((34, 211, 238), (168, 85, 247))]
        for y in range(BAR_H):
            lit = 1.25 if y == 0 else 0.8 if y == BAR_H - 1 else 1
            img.putpixel((x, y), tuple(min(255, round(v * lit)) for v in c) + (255,))
    return img


def placeholder_star():
    img = Image.new("RGBA", (7, 7))
    for y, row in enumerate(["...#...", "..###..", "#######", ".#####.", ".#####.", ".##.##.", "#.....#"]):
        for x, ch in enumerate(row):
            if ch == "#":
                img.putpixel((x, y), (255, 213, 74, 255) if y < 4 else (226, 160, 40, 255))
    return img


def placeholder_frame(rarity):
    img = Image.new("RGBA", (50, 50))
    d = ImageDraw.Draw(img)
    c = gui.COLOURS[rarity]
    d.rectangle((0, 0, 49, 49), outline=c + (255,))
    d.rectangle((1, 1, 48, 48), outline=c + (90,))
    for x, y in ((0, 0), (49, 0), (0, 49), (49, 49)):
        img.putpixel((x, y), (255, 255, 255, 255))
    return img


def pet_ids(build):
    """Every pet that has a model of its own, with its shiny and cosmic ones: the order of their characters."""
    import cosmetics
    import pets
    models = build / "assets/cosmic/models/cosmetic"
    kinds = cosmetics.SHINY + [k for k in pets.PETS if not k.startswith("npc_")]
    return [k + v for k in kinds for v in ("", "_shiny", "_cosmic") if (models / f"{k}{v}.json").exists()]


def write(out, src, json_path):
    tex = out / "assets/cosmic/textures/font/gui"
    art = src / "wardrobe"
    bg = Image.open(tex / "wardrobe_bg.png").convert("RGBA")  # as gui.write left it
    gui.load(art / "pets_bg.png", placeholder_pets(bg), (176, 222)).save(tex / "pets_bg.png")
    gui.load(art / "trade_bg.png", placeholder_trade(bg), (176, 222)).save(tex / "trade_bg.png")
    providers = [{"type": "reference", "id": "cosmic:wardrobe"},
                 {"type": "bitmap", "file": "cosmic:font/gui/pets_bg.png", "ascent": 13, "height": 222, "chars": [""]},
                 {"type": "bitmap", "file": "cosmic:font/gui/trade_bg.png", "ascent": 13, "height": 222, "chars": [""]}]
    gui.load(art / "star.png", placeholder_star(), (7, 7)).save(tex / "pets_star.png")
    providers.append({"type": "bitmap", "file": "cosmic:font/gui/pets_star.png", "ascent": 13 - LINES[1], "height": 7, "chars": [""]})
    for k, rarity in enumerate(RARITIES):
        gui.load(art / f"portrait_frame_{rarity}.png", placeholder_frame(rarity), (50, 50)).save(tex / f"portrait_frame_{rarity}.png")
        providers.append({"type": "bitmap", "file": f"cosmic:font/gui/portrait_frame_{rarity}.png", "ascent": 13 - FRAME_AT[1], "height": 50,
                          "chars": [chr(0xE020 + k)]})

    ids = pet_ids(out)
    sheet = Image.new("RGBA", (PORTRAIT, PORTRAIT * len(ids)))  # one column of portraits: a row each
    for i, pet in enumerate(ids):
        sheet.paste(portrait(out / f"assets/cosmic/models/cosmetic/{pet}.json", out / "assets/cosmic/textures/item/cosmetic"), (0, PORTRAIT * i))
    sheet.save(tex / "pets_portraits.png")
    providers.append({"type": "bitmap", "file": "cosmic:font/gui/pets_portraits.png", "ascent": 13 - PORTRAIT_AT[1], "height": PORTRAIT,
                      "chars": [chr(0xE400 + i) for i in range(len(ids))]})

    fill = gui.load(art / "xp_fill.png", placeholder_fill(), (BAR_W, BAR_H))
    bars = Image.new("RGBA", (BAR_W, BAR_H * BAR_W))  # row w - 1: the bar's first w px, so the glyph is w wide
    for w in range(1, BAR_W + 1):
        bars.paste(fill.crop((0, 0, w, BAR_H)), (0, BAR_H * (w - 1)))
    bars.save(tex / "pets_xp.png")
    providers.append({"type": "bitmap", "file": "cosmic:font/gui/pets_xp.png", "ascent": 13 - BAR_AT[1], "height": BAR_H,
                      "chars": [chr(0xE500 + w) for w in range(BAR_W)]})
    fonts = out / "assets/cosmic/font"
    (fonts / "pets.json").write_text(json.dumps({"providers": providers}, indent=1), encoding="utf-8")
    for n, y in enumerate(LINES):
        (fonts / f"pets_l{n}.json").write_text(json.dumps({"providers": [
            {"type": "space", "advances": {" ": 4}},
            {"type": "bitmap", "file": "minecraft:font/ascii.png", "ascent": 13 - y, "chars": ASCII}]}, indent=1), encoding="utf-8")
    json_path.write_text(json.dumps({"portraits": {pet: 0xE400 + i for i, pet in enumerate(ids)}}, indent=1), encoding="utf-8")
    return ids


if __name__ == "__main__":  # self-check on the last build: every pet has a portrait that fills its box and is 48 wide
    here = Path(__file__).resolve().parent
    build = here / "build"
    ids = write(build, here / "src", here / "pets_ui.json")
    sheet = Image.open(build / "assets/cosmic/textures/font/gui/pets_portraits.png")
    assert sheet.size == (PORTRAIT, PORTRAIT * len(ids)) and len(ids) >= 40, (sheet.size, len(ids))
    for i, pet in enumerate(ids):
        a = np.asarray(sheet.crop((0, PORTRAIT * i, PORTRAIT, PORTRAIT * (i + 1))))
        seen = a[..., 3] > 128
        assert seen.sum() > 300 and max(seen.any(axis=0).sum(), seen.any(axis=1).sum()) >= 44, f"{pet}: an empty or tiny portrait"
        assert a[..., 3][:, -1].any(), f"{pet}: the last column is empty, the glyph would be narrower than 48"
    font = json.loads((build / "assets/cosmic/font/pets.json").read_text(encoding="utf-8"))
    chars = [c for p in font["providers"] if p["type"] == "bitmap" for c in p["chars"]]
    assert len(set(chars)) == len(chars) == 2 + 1 + 5 + len(ids) + BAR_W
    assert all(p["ascent"] <= p.get("height", 8) for p in font["providers"] if p["type"] == "bitmap")
    bars = np.asarray(Image.open(build / "assets/cosmic/textures/font/gui/pets_xp.png"))[..., 3]
    assert all(bars[BAR_H * (w - 1), :].astype(bool).sum() == w for w in (1, 37, 100))
    print(f"pets_ui.py ok: {len(ids)} portraits, {len(font['providers'])} providers")
