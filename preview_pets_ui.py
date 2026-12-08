"""A picture of the Pets screen and the trade window as the game lays them out, to check the art before a release:
the same positions PetsMenu.java and PetTrade.java use (window pixels), the built pack's own textures, and the
game's letters read from the client jar (for this picture only; nothing of it goes into the pack).

python -I preview_pets_ui.py <out.png>      (after make_pack.py)
"""
import json
import os
import sys
import zipfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python -I leaves the script's folder out
import pets_ui  # noqa: E402

BUILD = HERE / "build"
GUI = BUILD / "assets/cosmic/textures/font/gui"
ICON = BUILD / "assets/cosmic/textures/item/icon"
JAR = zipfile.ZipFile(os.environ.get("MC_CLIENT_JAR", Path.home() / ".gradle/caches/fabric-loom/26.3/minecraft-client.jar"))
WIDTHS = json.loads((HERE / "book_font.json").read_text(encoding="utf-8"))["widths"]
ASCII = Image.open(JAR.open("assets/minecraft/textures/font/ascii.png")).convert("RGBA")
PORTRAITS = json.loads((HERE / "pets_ui.json").read_text(encoding="utf-8"))["portraits"]
SHEET = Image.open(GUI / "pets_portraits.png")
GOLD, CYAN, PINK, SOFT, GREEN, GREY = (255, 213, 74), (34, 211, 238), (255, 143, 199), (185, 180, 208), (85, 255, 85), (64, 64, 64)
RARITY = {"common": (255, 255, 255), "rare": (85, 255, 255), "epic": (255, 85, 255), "legendary": (255, 170, 0), "mythic": (255, 85, 85)}


def width(s):
    return sum(WIDTHS.get(c, 6) for c in s)


def text(img, x, y, s, colour):
    for ch in s:
        cell = ASCII.crop((ord(ch) % 16 * 8, ord(ch) // 16 * 8, ord(ch) % 16 * 8 + 8, ord(ch) // 16 * 8 + 8))
        img.paste(Image.new("RGBA", (8, 8), colour + (255,)), (x, y), cell.getchannel("A"))
        x += WIDTHS.get(ch, 6)
    return x


def slot(n):
    return 8 + n % 9 * 18, 18 + n // 9 * 18


def frame(img, n, style):
    f = Image.open(GUI / f"frame_{style}.png").convert("RGBA")
    img.alpha_composite(f, (7 + n % 9 * 18, 17 + n // 9 * 18))


def icon(img, n, name):
    i = Image.open(ICON / f"{name}.png").convert("RGBA")
    img.alpha_composite(i.crop((0, 0, 16, 16)), slot(n))


def pet(img, n, pet_id, dark=False):
    """Stands in for the pet's 3D icon: its portrait, slot-sized."""
    i = PORTRAITS[pet_id] - 0xE400
    p = SHEET.crop((0, 48 * i, 48, 48 * i + 48)).resize((16, 16), Image.LANCZOS)
    if dark:
        p = Image.merge("RGBA", (*[c.point(lambda v: v // 6) for c in p.split()[:3]], p.getchannel("A")))
    img.alpha_composite(p, slot(n))


def vanilla(img, n, item):
    img.alpha_composite(Image.open(JAR.open(f"assets/minecraft/textures/item/{item}.png")).convert("RGBA"), slot(n))


def pets_screen(pet_id, name, rarity, level, stars, progress, fill, job, copies, shelf, selected):
    img = Image.open(GUI / "pets_bg.png").convert("RGBA")
    for n, (p, r, mine) in enumerate(shelf):
        frame(img, 27 + n, "tab" if n == selected else r)
        pet(img, 27 + n, p, not mine)
    img.alpha_composite(Image.open(GUI / f"portrait_frame_{rarity}.png").convert("RGBA"), pets_ui.FRAME_AT)
    i = PORTRAITS[pet_id] - 0xE400
    img.alpha_composite(SHEET.crop((0, 48 * i, 48, 48 * i + 48)), pets_ui.PORTRAIT_AT)
    y = pets_ui.LINES
    text(img, 66, y[0], name, RARITY[rarity])
    x = text(img, 66, y[1], f"Lv {level}", GOLD) + 3
    star = Image.open(GUI / "pets_star.png").convert("RGBA")
    for _ in range(stars):
        img.alpha_composite(star, (x, y[1]))
        x += 8
    text(img, 166 - width(progress), y[1], progress, SOFT)
    img.alpha_composite(Image.open(GUI / "pets_xp.png").convert("RGBA").crop((0, 5 * (fill - 1), fill, 5 * fill)), pets_ui.BAR_AT)
    text(img, 66, y[2], f"x2 {job}", CYAN)
    text(img, 66, y[3], f"Copies {copies}/3", GREEN if copies >= 3 else SOFT)
    text(img, 150 - width("Eats"), y[3], "Eats", PINK)
    vanilla(img, 26, "tropical_fish")
    for n, name_ in ((45, "btn_prev"), (46, "btn_store"), (47, "btn_pat"), (48, "btn_name"), (49, "btn_evolve"), (50, "btn_trade"),
                     (51, "btn_filter"), (52, "tab_hats"), (53, "btn_next")):
        icon(img, n, name_)
    text(img, 8, 6, "Bubbles", GOLD)       # the pet's own name is the window's title
    text(img, 8, 128, "Inventory", GREY)   # the game writes this itself
    return img


def trade_screen():
    img = Image.open(GUI / "trade_bg.png").convert("RGBA")
    for n, p in ((0, "axolotl"), (1, "capybara_shiny")):
        pet(img, n, p)
    for n, p in ((5, "space_whale"),):
        pet(img, n, p)
    for n, name in ((4, "btn_trade"), (18, "btn_coins"), (19, "btn_plus"), (20, "btn_plus"), (21, "btn_ready"), (22, "btn_takeoff"),
                    (23, "btn_wait"), (26, "btn_coins"), (49, "btn_info"), (53, "btn_next")):
        icon(img, n, name)
    for n, p in enumerate(["axolotl", "penguin", "frog", "fox_kit", "star_buddy", "tiger_cub_shiny", "red_panda", "ufo", "satellite"]):
        pet(img, 27 + n, p)
    text(img, 8, 6, "Trade - DramaticFlash", GOLD)
    text(img, 8, 128, "Inventory", GREY)
    return img


if __name__ == "__main__":
    shelf = [("space_whale_cosmic", "mythic", True), ("axolotl_shiny", "legendary", True), ("space_whale", "legendary", True),
             ("axolotl", "epic", True), ("tiger_cub", "epic", True), ("astro_kitten", "epic", True), ("star_jelly", "epic", True),
             ("penguin", "rare", True), ("capybara", "rare", True), ("fox_kit", "rare", True), ("frog", "rare", True),
             ("star_buddy", "rare", False), ("red_panda", "rare", False), ("satellite", "rare", False), ("ufo", "epic", False),
             ("mini_saturn", "epic", False), ("baby_trex", "epic", False), ("baby_dragon", "legendary", False)]
    a = pets_screen("axolotl_shiny", "Shiny Axolotl", "legendary", 12, 1, "340/1150", 30, "Fishing", 2, shelf, 1)
    b = pets_screen("space_whale_cosmic", "Cosmic Space Whale", "mythic", 25, 2, "MAX", 100, "Woodcutting", 3, shelf, 0)
    c = trade_screen()
    out = Image.new("RGBA", (176 * 3 + 16, 222), (12, 10, 24, 255))
    for i, screen in enumerate((a, b, c)):
        out.alpha_composite(screen, (i * 184, 0))
    out = out.resize((out.width * 3, out.height * 3), Image.NEAREST)
    out.save(sys.argv[1])
    print(sys.argv[1], out.size)
