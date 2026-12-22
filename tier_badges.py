"""Placeholder pills for the playtime ranks (Explorer, Veteran, Legend) in the style of the Claude Design rank badges:
11 px tall, dark outline, a top highlight, a vertical gradient, a 7x7 icon and 5 px letters with a 1 px drop shadow.
Writes src/badges/<tier>.png; make_pack.py puts them at U+E106..E108. Replace with the Claude Design art
(claude-design-tier-badges.md) when it arrives.   python -I tier_badges.py
"""
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parent / "src" / "badges"
OUTLINE, SHADOW_A = (30, 27, 46), 0.55

FONT = {  # 5 rows each; '#' = letter pixel
    "E": ["###", "#..", "##.", "#..", "###"],
    "X": ["#.#", "#.#", ".#.", "#.#", "#.#"],
    "P": ["##.", "#.#", "##.", "#..", "#.."],
    "L": ["#..", "#..", "#..", "#..", "###"],
    "O": [".#.", "#.#", "#.#", "#.#", ".#."],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "N": ["#..#", "##.#", "#.##", "#..#", "#..#"],
    "G": [".##", "#..", "#.#", "#.#", ".##"],
    "D": ["##.", "#.#", "#.#", "#.#", "##."],
}
ICONS = {  # 7x7; 'w' white, 'l' light, 'd' dark accent
    "compass": ["..ddd..", ".dlwld.", "dllwlld", "dlldlld", "dllllld", ".dllld.", "..ddd.."],
    "diamond": ["..www..", ".wllll.", "wlllllw", ".lllll.", "..lll..", "...l...", "......."],
    "star":    ["...w...", "...w...", ".wwlww.", "wwllllw", ".wwlww.", "...w...", "...w..."],
}
# tier: (text, icon, gradient top -> bottom (9 rows), letter colour, icon light, icon dark)
TIERS = {
    "explorer": ("EXPLORER", "compass", ((134, 239, 172), (74, 222, 128), (34, 197, 94), (22, 163, 74), (21, 128, 61)), (240, 253, 244), (187, 247, 208), (20, 83, 45)),
    "veteran":  ("VETERAN", "diamond", ((147, 197, 253), (96, 165, 250), (59, 130, 246), (37, 99, 235), (29, 78, 216)), (239, 246, 255), (191, 219, 254), (30, 58, 138)),
    "legend":   ("LEGEND", "star", ((253, 230, 138), (252, 211, 77), (245, 158, 11), (217, 119, 6), (180, 83, 9)), (255, 251, 235), (254, 243, 199), (120, 53, 15)),
}


def lerp(stops, t):
    t = max(0.0, min(1.0, t)) * (len(stops) - 1)
    i = min(int(t), len(stops) - 2)
    f = t - i
    return tuple(round(a + (b - a) * f) for a, b in zip(stops[i], stops[i + 1]))


def badge(text, icon, stops, letter, light, dark):
    widths = [len(FONT[c][0]) for c in text]
    w = 2 + 1 + 7 + 2 + sum(widths) + len(widths) - 1 + 2 + 1  # outline, pad, icon, gap, letters, pad, outline
    im = Image.new("RGBA", (w, 11), (0, 0, 0, 0))
    px = im.load()
    for y in range(1, 10):  # fill rows 1..9 inside the rounded outline
        x0, x1 = {1: (3, w - 4), 2: (2, w - 3), 8: (2, w - 3), 9: (3, w - 4)}.get(y, (1, w - 2))
        col = lerp(stops, (y - 1) / 8)
        if y == 1: col = tuple(min(255, c + 30) for c in col)  # top highlight
        for x in range(x0, x1 + 1): px[x, y] = col + (255,)
    for x in range(3, w - 3): px[x, 0] = px[x, 10] = OUTLINE + (255,)
    for y, (a, b) in {1: (1, 2), 9: (1, 2), 2: (1, 1), 8: (1, 1)}.items():
        for x in range(a, b + 1): px[x, y] = px[w - 1 - x, y] = OUTLINE + (255,)
    for y in range(3, 8): px[0, y] = px[w - 1, y] = OUTLINE + (255,)
    shade = lambda x, y: tuple(round(c * SHADOW_A) for c in px[x, y][:3]) + (255,)
    for r, row in enumerate(ICONS[icon]):  # icon at x 3..9, y 2..8
        for c, ch in enumerate(row):
            if ch != ".": px[3 + c, 2 + r] = ({"w": (255, 255, 255), "l": light, "d": dark}[ch]) + (255,)
    x = 12
    lit = set()
    for ch in text:
        for r, row in enumerate(FONT[ch]):
            for c, on in enumerate(row):
                if on == "#": lit.add((x + c, 3 + r))
        x += len(FONT[ch][0]) + 1
    for (lx, ly) in lit:  # drop shadow 1 px down, under the letters only
        if (lx, ly + 1) not in lit: px[lx, ly + 1] = shade(lx, ly + 1)
    for (lx, ly) in lit: px[lx, ly] = letter + (255,)
    return im


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, spec in TIERS.items():
        im = badge(*spec)
        assert im.size[1] == 11 and im.size[0] < 64, im.size
        im.save(OUT / f"{name}.png")
        print(name, im.size)
