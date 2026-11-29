"""Checks a Claude Design pets folder against the built pack: names, widths, animation frames.
python -I check_pet_art.py <art dir> <pack build dir> <pet> [pet ...]   (exit 1 if a name or a frame list is off)"""
import json
import sys
from pathlib import Path

from PIL import Image

src, tex, pets = Path(sys.argv[1]), Path(sys.argv[2]) / "assets/cosmic/textures/item/cosmetic", sys.argv[3:]
OTHER = ("axolotl_hood", "axolotl_backpack", "axolotl_balloon", "tiger_balloon", "frog_hat", "penguin_hat")  # cosmetics, not pets
new = {p.name for p in src.glob("*.png")} - {"preview.png"}
want = {p.name for p in tex.glob("*.png") if p.name.startswith(tuple(x + "_" for x in pets))
        and not p.stem.endswith(("_gold", "_locked")) and not p.name.startswith(OTHER)}
print("in zip:", len(new), " pack wants:", len(want))
print("in zip, not in pack:", sorted(new - want))
print("in pack, not in zip:", sorted(want - new))
bad = bool(new - want)
for n in sorted(new & want):
    a, b = Image.open(src / n), Image.open(tex / n)
    mm = src / (n + ".mcmeta")
    note = ""
    if a.width != b.width:
        note, bad = f"  <<< width {a.width}, pack {b.width}", True
    if mm.exists():
        anim = json.loads(mm.read_text(encoding="utf-8"))["animation"]
        fh = anim.get("height", a.width)
        count = a.height // fh
        idx = [f["index"] if isinstance(f, dict) else f for f in anim.get("frames", range(count))]
        if a.height % fh or max(idx) >= count:
            note, bad = "  <<< frames do not fit", True
        note = f"  {count} frames" + note
    elif a.height != a.width and a.height != b.height:
        note, bad = "  <<< a strip without .mcmeta", True
    print(f"  {n:30s} {a.size}{note}")
sys.exit(1 if bad else 0)
