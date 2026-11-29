"""Pets for the Cosmic Wardrobe as Minecraft-mob-style rigs: every pet is a handful of box parts (body, head, legs,
tail...) that the CosmicCraft plugin moves, each as its own item display turning round its joint.

make_pack.py calls write(OUT, SRC, pet_meta.json).

PET SPACE: model units (1/16 block at scale 1), origin on the ground under the pet's middle (floaters: under their lowest
point), +y up, the face looks north (-z). Parts whose name ends in l have x < 0, r have x > 0: the pet's own left and right.
  cosmic:cosmetic/<pet>/<part>         one part, moved so that its joint (pivot) is the model's centre 8,8,8
  cosmic:cosmetic/<pet>/<part>_sleep   the part with its <texture>_sleep twins (closed eyes): head, or body if the face is on it
  cosmic:cosmetic/<pet>_shiny/<part>   the same with the gold textures
  cosmic:cosmetic/<pet>, <pet>_shiny, <pet>_locked   every part in its rest pose, centred on 8,8,8 (menus and displays)
A part's rest pose is the one in its model (a raised tail or wing is already turned): the plugin's rotations add to it.

pet_meta.json: {pet: {walk, scale, feet, top, neck, neck_pet, poses, biped, height, parts: [{name, role, parent, pivot}],
sleep_head}}; feet, top and neck are in the combined centred model, height, neck_pet and the pivots in pet space.

Textures: <pet>_<what>, stretched whole onto every face they cover. Side faces always show a texture with the pet's
front at its left edge, top and bottom faces with the front at the top (B() flips east and down), so one painting is
right on both sides. Art from src/cosmetics/<name>.png replaces a placeholder (claude-design-pets-1/2/3.md).
"""
import copy
import json
import math
import re

from PIL import Image

from cos_art import (CYAN, BLINK, GOLD, INK, WHITE, bounds, centre, cheeks, disc, face, moved, pulse, put, rect, shift,
                     silhouette, speckle, star_shape, tex, tiger_stripes, to_gold, twinkle, tx)
from cos_art import write_cosmic
from cosmetics import FACES, PARTS, blank, box, cosmic, glint, gui_pose, locked, model, part, save_parts, shade, shiny

ROLE = re.compile(r"body|head|tail|leg_[fb]?[lr]|(arm|ear|wing|fin|gill)_[lr]|tent_[1-6]")
SIDED = re.compile(r"(leg_[fb]?|arm_|ear_|wing_|fin_|gill_)([lr])")
GLOW = {"frametime": 3, "interpolate": True}
PETS = {}   # id -> (function returning the parts, options)
MINE = []   # the texture names registered here


# ---------------- boxes and parts ----------------

def B(x0, y0, z0, x1, y1, z1, t, faces=FACES, rot=None, light=0, turn=False):
    """A box in pet space. turn: the texture a quarter turn on the top and bottom (rings round a tail)."""
    e = box((x0, y0, z0), (x1, y1, z1), t, faces, rot, light)
    for f, uv in (("east", [16, 0, 0, 16]), ("down", [0, 16, 16, 0])):
        if f in e["faces"]:
            e["faces"][f]["uv"] = uv
    if turn:
        for f in ("up", "down"):
            e["faces"][f]["rotation"] = 90
    return e


def mirror(e):
    """The mirror image across x = 0, textures mirrored too."""
    m = copy.deepcopy(e)
    m["from"][0], m["to"][0] = 0.0 - e["to"][0], 0.0 - e["from"][0]
    m["faces"] = {{"east": "west", "west": "east"}.get(f, f): {**v, "uv": [v["uv"][2], v["uv"][1], v["uv"][0], v["uv"][3]]}
                  for f, v in e["faces"].items()}
    if "rotation" in m:
        r = m["rotation"]
        r["origin"][0] = 0.0 - r["origin"][0]
        r["angle"] = r["angle"] if r["axis"] == "x" else -r["angle"]
    return m


def P(name, parent, pivot, *els):
    return {"name": name, "role": name if ROLE.fullmatch(name) else "extra", "parent": parent, "pivot": list(pivot), "els": list(els)}


def LR(name, parent, pivot, *els):
    """A pair: drawn on the pet's right (+x), the left one is its mirror image."""
    return [P(name + "l", parent, (-pivot[0], *pivot[1:]), *map(mirror, els)), P(name + "r", parent, pivot, *els)]


def turned(axis, angle, *origin):
    return {"origin": list(origin), "axis": axis, "angle": angle}


def pet(name, walk, size, neck, biped=False):
    """size: how long the pet is in blocks (its longest side); neck: where a bow sits (under the chin, in front of the
    chest), in the coordinates the parts are written in."""
    def wrap(fn):
        PETS[name] = (fn, {"walk": walk, "size": size, "neck": neck, "biped": biped})
        return fn
    return wrap


# ---------------- the pets ----------------

@pet("axolotl", walk=True, size=0.78, neck=(0, 1.75, -2.75))
def axolotl():
    def frond(y, a):
        return B(3.5, y - 0.5, -3.5, 5.75, y + 0.5, -2.5, "gill", rot=a and turned("z", a, 3.5, y, -3), light=4)
    return [P("body", None, (0, 1.5, 4), B(-2.5, 1.5, -2, 2.5, 5.5, 4, tx("skin", down="belly")), B(-0.5, 5.5, -1, 0.5, 6.5, 4, "tail")),
            P("head", "body", (0, 2, -1.5), B(-3.5, 2, -6.5, 3.5, 7, -1.5, tx("skin", north="face", down="belly"))),
            LR("gill_", "head", (3.5, 4.5, -3), frond(6, 22.5), frond(4.5, 0), frond(3, -22.5)),
            LR("leg_f", "body", (2.5, 2, -0.75), B(1.75, 0, -1.5, 3.25, 2, 0, "skin")),
            LR("leg_b", "body", (2.5, 2, 2.75), B(1.75, 0, 2, 3.25, 2, 3.5, "skin")),
            P("tail", "body", (0, 3.5, 4), B(-0.5, 1.75, 4, 0.5, 6, 7.5, "tail"), B(-0.5, 2.75, 7.5, 0.5, 5, 8.5, "tail"))]


@pet("tiger_cub", walk=True, size=0.72, neck=(0, 4.25, -2.75))
def tiger_cub():
    up = turned("x", -45, 0, 5.5, 4.5)
    return [P("body", None, (0, 2.5, 4.5), B(-3, 2.5, -2, 3, 6.5, 4.5, tx("fur", up="back", down="belly"))),
            P("head", "body", (0, 4.5, -1.5), B(-4, 4.5, -6.5, 4, 11, -1.5, tx("fur", north="face")),
              B(-1.5, 4.75, -7.5, 1.5, 6.75, -6.5, tx("belly", north="nose"))),
            LR("ear_", "head", (3, 11, -4), B(1.75, 10.5, -4.5, 4.25, 13, -3.5, "ear")),
            LR("leg_f", "body", (1.75, 3, -0.75), B(0.75, 0, -1.75, 2.75, 3, 0.25, "leg")),
            LR("leg_b", "body", (1.75, 3, 3.25), B(0.75, 0, 2.25, 2.75, 3, 4.25, "leg")),
            P("tail", "body", (0, 5.5, 4.5), B(-0.75, 4.75, 4.25, 0.75, 6.25, 7.5, "tail", rot=up, turn=True),
              B(-0.75, 4.75, 7.5, 0.75, 6.25, 8.5, "belly", rot=up))]


@pet("fox_kit", walk=True, size=0.72, neck=(0, 3.75, -2.75))
def fox_kit():
    up = turned("x", -45, 0, 5, 4)
    return [P("body", None, (0, 2.5, 4), B(-2.5, 2.5, -2, 2.5, 6.5, 4, tx("fur", down="belly"))),
            P("head", "body", (0, 4, -1.5), B(-4, 4, -6.5, 4, 10, -1.5, tx("fur", north="face")),
              B(-1.25, 4.25, -8, 1.25, 6.25, -6.5, tx("belly", north="nose", up="fur"))),
            LR("ear_", "head", (2.5, 10, -4), B(1.25, 9.5, -4.5, 3.75, 11.5, -3.5, "ear"), B(2, 11.5, -4.5, 3.25, 13, -3.5, "leg")),
            LR("leg_f", "body", (1.5, 3, -0.75), B(0.75, 0, -1.5, 2.25, 3, 0, "leg")),
            LR("leg_b", "body", (1.5, 3, 2.75), B(0.75, 0, 2, 2.25, 3, 3.5, "leg")),
            P("tail", "body", (0, 5, 4), B(-1.5, 3.5, 3.75, 1.5, 6.5, 7.25, "tail", rot=up), B(-1.25, 3.75, 7.25, 1.25, 6.25, 8.5, "belly", rot=up))]


@pet("red_panda", walk=True, size=0.72, neck=(0, 4.25, -2.75))
def red_panda():
    up = turned("x", -22.5, 0, 5.25, 4.5)
    return [P("body", None, (0, 2.5, 4.5), B(-3, 2.5, -2, 3, 7, 4.5, tx("fur", down="dark"))),
            P("head", "body", (0, 4.5, -1.5), B(-4, 4.5, -6.5, 4, 11, -1.5, tx("fur", north="face")),
              B(-1.5, 4.75, -7.5, 1.5, 6.75, -6.5, tx("white", north="nose"))),
            LR("ear_", "head", (3.375, 11, -4), B(2, 10.25, -4.5, 4.75, 13, -3.5, "ear")),
            LR("leg_f", "body", (1.75, 3, -0.75), B(0.75, 0, -1.75, 2.75, 3, 0.25, "dark")),
            LR("leg_b", "body", (1.75, 3, 3.25), B(0.75, 0, 2.25, 2.75, 3, 4.25, "dark")),
            P("tail", "body", (0, 5.25, 4.5), B(-1.5, 3.75, 4.25, 1.5, 6.75, 8, "tail", rot=up, turn=True), B(-1.25, 4, 8, 1.25, 6.5, 9, "dark", rot=up))]


@pet("capybara", walk=True, size=0.74, neck=(0, 3.25, -2.75))
def capybara():
    return [P("body", None, (0, 2, 5.5), B(-3.5, 2, -2, 3.5, 7.5, 5.5, "fur")),
            P("head", "body", (0, 3.5, -1.5), B(-3.25, 3.5, -8, 3.25, 9.5, -1.5, tx("fur", north="face"))),
            LR("ear_", "head", (2.25, 9.5, -3), B(1.5, 9, -3.5, 3, 10.75, -2.5, "ear")),
            P("orange", "head", (0, 9.5, -5), B(-1.5, 9.5, -6.5, 1.5, 11.75, -3.5, "orange"), B(-0.25, 11.75, -5.5, 1.25, 12.25, -4.5, "leaf")),
            LR("leg_f", "body", (2.25, 2.5, -0.5), B(1.25, 0, -1.5, 3.25, 2.5, 0.5, "leg")),
            LR("leg_b", "body", (2.25, 2.5, 4), B(1.25, 0, 3, 3.25, 2.5, 5, "leg"))]


@pet("penguin", walk=True, biped=True, size=0.66, neck=(0, 5.75, -2.75))
def penguin():
    return [P("body", None, (0, 3.75, 0), B(-3, 1, -2.5, 3, 6.5, 2.5, tx("fluff", north="belly", down="belly"))),
            P("head", "body", (0, 6, 0), B(-3.5, 6, -3.25, 3.5, 12, 2.75, tx("cap", north="face")), B(-1, 7.75, -4.5, 1, 8.75, -3.25, "beak")),
            LR("arm_", "body", (3, 6, 0), B(3, 2.5, -1.25, 4, 6, 1.25, "flipper", rot=turned("z", 22.5, 3, 6, 0))),
            LR("leg_", "body", (1.625, 1.25, -1.5), B(0.5, 0, -3.5, 2.75, 1.25, 0.5, "foot")),
            P("tail", "body", (0, 2, 2.5), B(-1, 1.25, 2.25, 1, 2.75, 3.5, "fluff", rot=turned("x", -22.5, 0, 2, 2.5)))]


@pet("frog", walk=True, size=0.66, neck=(0, 1.75, -1.75))
def frog():
    bump = B(1, 6.5, -5.75, 3.75, 9, -3.25, tx("skin", north="eye"))
    return [P("body", None, (0, 1, 4.5), B(-3.5, 1, -1, 3.5, 5, 4.5, tx("skin", down="belly"))),
            P("head", "body", (0, 2, -0.5), B(-4, 2, -5.5, 4, 7, -0.5, tx("skin", north="face", down="belly")), mirror(bump), bump),
            P("cap", "head", (0, 7, -2), B(-1, 7, -3, 1, 9.25, -1, "stem"), B(-3, 9.25, -5, 3, 11, 1, tx("cap", down="stem")), B(-2, 11, -4, 2, 12, 0, "cap")),
            LR("leg_f", "body", (2.75, 2.5, -1.75), B(2, 0, -2.5, 3.5, 2.5, -1, "leg")),
            LR("leg_b", "body", (4, 3, 3.25), B(3, 0, 1.5, 5, 3, 5, "leg"), B(3, 0, 0, 5, 1, 1.5, "leg"))]


@pet("baby_trex", walk=True, biped=True, size=0.75, neck=(0, 6.25, -2.25))
def baby_trex():
    return [P("body", None, (0, 5.5, 0.5), B(-2.5, 3, -2, 2.5, 8, 3, tx("skin", north="belly", down="belly")),
              B(-0.5, 8, 0.25, 0.5, 9, 1.25, "spike"), B(-0.5, 8, 1.75, 0.5, 8.75, 2.75, "spike")),
            P("head", "body", (0, 6.5, -0.5), B(-3.5, 6.5, -6, 3.5, 12, -0.5, tx("skin", north="face")),
              B(-2.75, 6.5, -8, 2.75, 9.5, -6, tx("skin", north="snout", down="belly"))),
            LR("arm_", "body", (3, 5.75, -1.5), B(2.5, 5.25, -3.5, 3.5, 6.25, -1.5, "skin", rot=turned("x", -22.5, 3, 5.75, -1.5))),
            LR("leg_", "body", (1.75, 3.5, 0.5), B(0.75, 0, -0.75, 2.75, 3.5, 1.75, "leg"), B(0.75, 0, -1.75, 2.75, 1, -0.75, "leg")),
            P("tail", "body", (0, 4.5, 3), B(-1.5, 3.25, 2.75, 1.5, 6, 5.5, "skin"), B(-1, 3.5, 5.5, 1, 5.25, 7.5, "skin"))]


@pet("astro_kitten", walk=False, biped=True, size=0.72, neck=(0, 5, -2.25))
def astro_kitten():
    return [P("body", None, (0, 3.75, 0), B(-2.5, 1.5, -2, 2.5, 6, 2, "suit")),
            P("head", "body", (0, 6, 0), B(-3.5, 6, -3, 3.5, 11.5, 3, tx("fur", north="face"))),
            LR("ear_", "head", (2.375, 11.5, -1), B(1.5, 11, -1.5, 3.25, 12.75, -0.5, "ear")),
            LR("arm_", "body", (3.25, 5.5, 0), B(2.5, 2.25, -0.75, 4, 5.5, 0.75, "limb", rot=turned("z", 22.5, 3.25, 5.5, 0))),
            LR("leg_", "body", (1.375, 2.5, 0), B(0.5, 0, -0.875, 2.25, 2.5, 0.875, "limb")),
            P("pack", "body", (0, 4.25, 2), B(-2, 2.5, 2, 2, 5.75, 4, "pack")),
            P("tail", "body", (0, 2.25, 2), B(-0.5, 1.75, 1.75, 0.5, 2.75, 5, "fur"), B(-0.5, 2.75, 4.25, 0.5, 4.5, 5.25, "fur")),
            # last: the glass must be drawn after what is inside it
            P("bubble", "head", (0, 6, 0), B(-3.75, 5.5, -3.25, 3.75, 6.5, 3.25, "collar"), B(-4.5, 6.25, -4.25, 4.5, 13.5, 4.25, "glass"))]


@pet("space_whale", walk=False, size=1.0, neck=(0, 0.75, -6.75))
def space_whale():
    return [P("body", None, (0, 3, -1.5), B(-4, 0, -6.5, 4, 6.5, 0, tx("skin", north="face", down="belly")),
              B(-3, 0.5, 0, 3, 5.5, 3.5, tx("skin", down="belly"))),
            LR("fin_", "body", (4, 1.5, -2.5), B(4, 1, -3.75, 6.75, 2, -1.25, "fin", rot=turned("z", -22.5, 4, 1.5, -2.5))),
            P("tail", "body", (0, 3, 3.5), B(-1.5, 1.75, 3.25, 1.5, 4.25, 6, "skin"), B(-4, 2.5, 5.5, 4, 3.5, 8, "fin")),
            P("spout", "body", (0, 6.5, -3.5), B(-0.5, 6.5, -4, 0.5, 8, -3, "spout", light=10),
              B(-1.5, 8, -3.5, 1.5, 11, -3.5, "star", ("north", "south"), light=12), B(0, 8, -5, 0, 11, -2, "star", ("east", "west"), light=12))]


@pet("star_jelly", walk=False, size=0.7, neck=(0, 4.25, -4.75))
def star_jelly():
    spots = [(-2, -3, 4), (2, -3, 3.25), (-3.25, 0, 3.25), (3.25, 0, 4), (-2, 3, 4), (2, 3, 3.25)]  # x, z, length: front pair, sides, back pair
    return [P("body", None, (0, 7, 0), B(-4, 4, -4, 4, 10, 4, tx("bell", north="face"), light=5), B(-3.25, 10, -3.25, 3.25, 11.25, 3.25, "bell", light=5),
              B(-4.5, 3.5, -4.5, 4.5, 4.75, 4.5, "rim", light=5))] + \
           [P(f"tent_{i + 1}", "body", (x, 4, z), B(x - 0.5, 4 - n, z - 0.5, x + 0.5, 4, z + 0.5, "tentacle", light=8)) for i, (x, z, n) in enumerate(spots)]


@pet("star_buddy", walk=False, biped=True, size=0.62, neck=(0, 3.5, -1.75))
def star_buddy():
    arm, leg = turned("z", 22.5, 3, 6.5, 0), turned("z", 22.5, 1.75, 3.25, 0)
    return [P("body", None, (0, 6, 0), B(-3, 3, -1.5, 3, 9, 1.5, tx("skin", north="face"), light=6),
              B(-1.75, 9, -1.25, 1.75, 10.75, 1.25, "skin", light=6), B(-0.75, 10.75, -1, 0.75, 12.25, 1, "skin", light=6)),
            LR("arm_", "body", (3, 6.5, 0), B(3, 5.25, -1.25, 5, 7.75, 1.25, "skin", rot=arm, light=6), B(5, 5.75, -1, 6.5, 7.25, 1, "skin", rot=arm, light=6)),
            LR("leg_", "body", (1.75, 3.25, 0), B(0.5, 1, -1.25, 3, 3.25, 1.25, "skin", rot=leg, light=6), B(1, -0.5, -1, 2.5, 1, 1, "skin", rot=leg, light=6))]


@pet("baby_dragon", walk=False, size=1.2, neck=(0, 6.5, -4.25))
def baby_dragon():
    """A dragon's outline, not a cat with horns (the user: "it does not even look like a dragon"): the head up on a neck
    with a long muzzle, horns swept back and cheek spikes, wide wings on an arm bone, plates down the spine, clawed feet
    and a long tapering tail with an arrow tip. The same seven textures as before."""
    up = turned("x", -22.5, 0, 4, 4)          # the tail rises
    back = turned("x", 22.5, 1.75, 12.5, -3)  # the horns lean back
    wing = turned("z", 22.5, 2.5, 6, -0.5)    # the wings lifted (the plugin flaps them from here)
    horn = B(1.25, 12.5, -3.5, 2.25, 15.25, -2.5, "horn", rot=back)
    cheek = B(3, 9.5, -3, 4, 10.75, -2, "horn")
    return [P("body", None, (0, 2, 4), B(-2.5, 2, -2.5, 2.5, 6, 4, tx("scale", north="belly", down="belly")),
              B(-1.5, 5, -4, 1.5, 8.25, -1.75, tx("scale", north="belly")),                                        # the neck
              B(-0.5, 6, -0.75, 0.5, 7, 0.25, "horn"), B(-0.5, 6, 1, 0.5, 7.25, 2, "horn"), B(-0.5, 6, 2.75, 0.5, 7, 3.75, "horn")),  # spine plates
            P("head", "body", (0, 8.5, -2.75), B(-3, 8, -6.5, 3, 12.5, -1.5, tx("scale", north="face")),
              B(-1.75, 7.75, -10, 1.75, 9.75, -6.5, tx("scale", north="snout", down="belly")),                  # the muzzle, under the eyes
              mirror(horn), horn, mirror(cheek), cheek, B(-0.5, 12.5, -5, 0.5, 13.25, -4, "horn")),
            LR("wing_", "body", (2.5, 6, -0.5), B(2.5, 5.75, -1.5, 7, 6.5, -0.5, "scale", rot=wing),            # the arm bone
               B(2.5, 6.125, -1, 11, 6.125, 5.5, "wing", ("up", "down"), rot=wing)),
            LR("leg_f", "body", (1.5, 2.5, -1.5), B(0.75, 0, -2.25, 2.25, 2.5, -0.75, "scale"), B(0.75, 0, -2.75, 2.25, 0.75, -2.25, "horn")),
            LR("leg_b", "body", (1.5, 2.5, 2.75), B(0.75, 0, 2, 2.25, 2.5, 3.5, "scale"), B(0.75, 0, 1.5, 2.25, 0.75, 2, "horn")),
            P("tail", "body", (0, 4, 4), B(-1.25, 2.75, 3.75, 1.25, 5.25, 7, "scale", rot=up), B(-1, 3, 7, 1, 5, 10, "scale", rot=up),
              B(-0.75, 3.25, 10, 0.75, 4.75, 12.5, "scale", rot=up), B(-1.5, 3.5, 12.5, 1.5, 4.5, 14.25, "horn", rot=up),
              B(-0.5, 5.25, 4.75, 0.5, 6, 5.75, "horn", rot=up))]


# ---------------- the NPCs of the spawn (the plugin's Npcs.java stands them up; never shiny, never cosmic) ----------------

@pet("npc_wizard", walk=True, biped=True, size=1.45, neck=(0, 9, -2.5))
def npc_wizard():
    """The Enchanter: a robe that widens to the ground, a white beard, a tall pointed hat, a staff with a glowing crystal."""
    return [P("body", None, (0, 7, 0), B(-3, 4.5, -2, 3, 10.5, 2, tx("robe", north="robe_front")), B(-3.5, 1.5, -2.5, 3.5, 4.5, 2.5, "robe")),
            P("head", "body", (0, 10.5, 0), B(-3.5, 10.5, -3.5, 3.5, 17, 3.5, tx("skin", north="face")),
              B(-2, 9, -4, 2, 12, -3.5, "beard"),
              B(-5.5, 16.5, -5.5, 5.5, 17.5, 5.5, "hat"), B(-3, 17.5, -3, 3, 20, 3, "hat"), B(-2, 20, -2, 2, 22.5, 2, "hat"),
              B(-1, 22.5, -0.5, 1, 24.5, 1.5, "hat")),
            LR("arm_", "body", (3.75, 10, 0), B(3, 5.5, -1, 4.5, 10, 1, "robe")),
            LR("leg_", "body", (1.5, 1.5, 0), B(0.5, 0, -1.25, 2.5, 1.5, 1.25, "boot")),
            P("staff", "arm_r", (4.5, 6, -1.5), B(4.25, 1, -2, 5, 14, -1.25, "staff"), B(3.75, 14, -2.5, 5.5, 15.75, -0.75, "crystal", light=12))]


@pet("npc_robot", walk=True, biped=True, size=1.4, neck=(0, 9, -3))
def npc_robot():
    """The Banker: a boxy body with a screen on its chest, a wide head with a visor, an antenna with a light, clamp hands."""
    return [P("body", None, (0, 6.5, 0), B(-3.5, 3, -2.5, 3.5, 10, 2.5, tx("metal", north="chest")), B(-2.5, 1.5, -2, 2.5, 3, 2, "dark")),
            P("head", "body", (0, 10.5, 0), B(-1, 10, -1, 1, 10.5, 1, "dark"),
              B(-4, 10.5, -3.5, 4, 16.5, 3.5, tx("metal", north="face")),
              B(-0.5, 16.5, -0.5, 0.5, 18.5, 0.5, "dark"), B(-1, 18.5, -1, 1, 20, 1, "light", light=14),
              B(-4.75, 12.5, -1, -4, 14.5, 1, "dark"), B(4, 12.5, -1, 4.75, 14.5, 1, "dark")),
            LR("arm_", "body", (4.25, 9.5, 0), B(3.5, 5, -1, 5, 9.5, 1, "metal"), B(3.75, 3.5, -1.25, 4.75, 5, 1.25, "dark")),
            LR("leg_", "body", (1.5, 1.5, 0), B(0.5, 0, -1.5, 2.5, 1.5, 1.5, "metal"))]


@pet("npc_alien", walk=True, biped=True, size=1.3, neck=(0, 8, -2.5))
def npc_alien():
    """The egg keeper: a small body in a suit, a big green head with huge dark eyes, two antennae with glowing tips."""
    stalk, tip = B(1.75, 17, -0.25, 2.25, 19.5, 0.25, "skin"), B(1.5, 19.5, -0.5, 2.5, 20.5, 0.5, "tip", light=14)
    return [P("body", None, (0, 6, 0), B(-2.5, 3, -1.75, 2.5, 9, 1.75, tx("suit", north="suit_front"))),
            P("head", "body", (0, 9, 0), B(-4, 9, -3.5, 4, 17, 3.5, tx("skin", north="face")), mirror(stalk), stalk, mirror(tip), tip),
            LR("arm_", "body", (3.25, 8.5, 0), B(2.5, 4.5, -0.75, 4, 8.5, 0.75, "skin")),
            LR("leg_", "body", (1.25, 3, 0), B(0.5, 0, -1, 2, 3, 1, "suit"))]


@pet("npc_fisher", walk=True, biped=True, size=1.45, neck=(0, 9, -2.5))
def npc_fisher():
    """The fisher: a yellow raincoat, a wide straw hat, rubber boots, a rod held out in front with a bobber on its line."""
    up = turned("x", 22.5, 4.75, 5, -1.5)
    return [P("body", None, (0, 6.5, 0), B(-3, 3.5, -2, 3, 10, 2, tx("coat", north="coat_front"))),
            P("head", "body", (0, 10, 0), B(-3.5, 10, -3.5, 3.5, 16.5, 3.5, tx("skin", north="face")),
              B(-5.5, 16, -5.5, 5.5, 16.75, 5.5, "hat"), B(-3, 16.75, -3, 3, 18.75, 3, "hat")),
            LR("arm_", "body", (3.75, 9.5, 0), B(3, 5, -1, 4.5, 9.5, 1, "coat")),
            LR("leg_", "body", (1.5, 3.5, 0), B(0.5, 0, -1.25, 2.5, 3.5, 1.25, "boot")),
            P("rod", "arm_r", (4.75, 5, -1.5), B(4.5, 4.75, -10, 5, 5.25, -1.5, "rod", rot=up),
              B(4.625, 2, -9.5, 4.875, 8.25, -9.25, "line"), B(4.375, 1, -9.75, 5.125, 2, -9, "bobber"))]


# ---------------- placeholder textures ----------------

def T(pet_id, what, frames, time=2):
    name = f"{pet_id}_{what}"
    assert name not in PARTS, name
    part(name, frames, time)
    MINE.append(name)


def faces(pet_id, frames):
    """[open, shut]: the face that blinks, and the sleeping one."""
    T(pet_id, "face", frames, BLINK)
    T(pet_id, "face_sleep", frames[1])


def breathe(img, k=0.12, n=8):
    return [pulse(img, 1 + k * math.sin(i / n * 2 * math.pi)) for i in range(n)]


def snout(base, nose, seed):
    """The front of a muzzle: a nose and a little w mouth."""
    n = tex(base, seed, 0.04)
    rect(n, 5, 2, 10, 5, nose)
    put(n, [(6, 6), (7, 6), (8, 6), (9, 6)], nose)
    put(n, [(6, 2), (7, 2)], shade(nose, 1.6) if sum(nose) < 200 else WHITE)
    return put(n, [(7, 7), (8, 7), (7, 8), (8, 8), (4, 9), (5, 10), (6, 10), (7, 9), (8, 9), (9, 10), (10, 10), (11, 9)], (80, 30, 50))


def rings(base, band, seed, w=2, gap=3):
    r = tex(base, seed)
    for x in range(gap, 16, w + gap):
        rect(r, x, 0, x + w - 1, 15, band)
    return r


def ear_inner(base, inner, seed):
    """A pointed ear from the front: the inside a triangle."""
    e = tex(base, seed)
    for y in range(3, 16):
        rect(e, 8 - (y - 1) // 3, y, 7 + (y - 1) // 3, y, inner)
    return e


def spots(img, c, where):
    for cx, cy, r in where:
        disc(img, cx, cy, r, c)
    return img


def lines(img, c, ys=(), xs=()):
    for y in ys:
        rect(img, 0, y, 15, y, c)
    for x in xs:
        rect(img, x, 0, x, 15, c)
    return img


def textures():
    # axolotl: pink, a wide smile, glowing gill fronds
    skin, pale, rose = (246, 166, 201), (252, 213, 229), (229, 139, 176)
    faces("axolotl", face(skin, "axf", lambda f: rect(f, 0, 13, 15, 15, pale), xs=(2, 11), eye_y=5, mouth_kind="wide", mouth_y=10))
    T("axolotl", "skin", rect(speckle(tex(skin, "axs"), shade(skin, 0.92), 9, "axs"), 0, 14, 15, 15, pale))
    T("axolotl", "belly", tex(pale, "axb", 0.04))
    g = tex((226, 69, 126), "axg", 0.05)
    put(g, [(x, y) for y in range(16) for x in range(16) if (x + 2 * (y % 2)) % 4 == 0], (255, 120, 180))
    T("axolotl", "gill", breathe(g), GLOW)
    t = lines(tex((255, 201, 223), "axt", 0.04), shade((255, 201, 223), 0.93), xs=(3, 7, 11))
    T("axolotl", "tail", lines(t, rose, ys=(0, 1, 14, 15)))

    # tiger cub
    fur, cream, ink = (242, 138, 46), (255, 244, 226), (42, 27, 20)

    def tiger_face(f):
        rect(f, 0, 11, 3, 15, cream)
        rect(f, 12, 11, 15, 15, cream)
        put(f, [(7, 0), (7, 1), (7, 2), (8, 0), (8, 1), (8, 2), (4, 0), (4, 1), (11, 0), (11, 1), (0, 6), (1, 6), (0, 8), (15, 6), (14, 6), (15, 8)], ink)
    faces("tiger_cub", face(fur, "tgf", tiger_face, eye_y=5, mouth_kind=None, iris=(110, 200, 90)))
    T("tiger_cub", "nose", snout(cream, (242, 124, 155), "tgn"))
    T("tiger_cub", "fur", tiger_stripes(tex(fur, "tgs"), ink))
    b = tex(fur, "tgk")
    for y in (1, 6, 11):
        rect(b, 1, y, 14, y, ink)
        rect(b, 4, y + 1, 11, y + 1, ink)
    T("tiger_cub", "back", b)
    T("tiger_cub", "belly", tex(cream, "tgb", 0.04))
    T("tiger_cub", "ear", rect(rect(tex(fur, "tge"), 4, 4, 11, 13, (247, 168, 184)), 0, 0, 15, 1, ink))
    leg = rect(rect(tex(fur, "tgl"), 0, 4, 9, 4, ink), 6, 8, 15, 8, ink)
    T("tiger_cub", "leg", rect(leg, 0, 12, 15, 15, (255, 233, 204)))
    T("tiger_cub", "tail", rings(fur, ink, "tgt"))

    # fox kit
    fur, white, sock = (240, 138, 60), (255, 246, 236), (74, 46, 34)

    def fox_face(f):
        for y in range(8, 16):  # white cheeks widening downwards
            rect(f, 0, y, min(6, y - 7), y, white)
            rect(f, 15 - min(6, y - 7), y, 15, y, white)
    faces("fox_kit", face(fur, "fxf", fox_face, eye_y=5, mouth_kind=None, iris=(170, 100, 40)))
    T("fox_kit", "nose", snout(white, (34, 22, 26), "fxn"))
    T("fox_kit", "fur", speckle(tex(fur, "fxs"), shade(fur, 1.1), 10, "fxs"))
    T("fox_kit", "belly", tex(white, "fxb", 0.04))
    T("fox_kit", "ear", ear_inner(fur, (255, 215, 196), "fxe"))
    T("fox_kit", "leg", tex(sock, "fxl"))
    T("fox_kit", "tail", speckle(tex(fur, "fxt"), shade(fur, 1.14), 16, "fxt"))

    # red panda
    fur, dark, white = (196, 83, 43), (59, 34, 25), (255, 244, 234)

    def panda_face(f):
        rect(f, 3, 3, 5, 3, white)       # brows
        rect(f, 10, 3, 12, 3, white)
        rect(f, 0, 9, 2, 15, white)      # cheeks
        rect(f, 13, 9, 15, 15, white)
        rect(f, 3, 9, 4, 13, (142, 58, 32))   # the tear marks under the eyes
        rect(f, 11, 9, 12, 13, (142, 58, 32))
    faces("red_panda", face(fur, "rpf", panda_face, eye_y=5, mouth_kind=None, blush=False))
    T("red_panda", "nose", snout(white, (34, 22, 26), "rpn"))
    T("red_panda", "white", tex(white, "rpw", 0.04))
    T("red_panda", "fur", speckle(tex(fur, "rps"), shade(fur, 1.12), 10, "rps"))
    T("red_panda", "dark", tex(dark, "rpd"))
    T("red_panda", "ear", rect(tex(white, "rpe", 0.04), 3, 4, 12, 15, shade(fur, 0.8)))
    T("red_panda", "tail", rings(fur, (236, 160, 104), "rpt", w=3))

    # capybara: calm, an orange on its head
    fur, dark, mud, black, orange, leaf = (156, 107, 67), (116, 80, 47), (94, 63, 39), (30, 20, 14), (255, 154, 31), (76, 191, 74)

    def capy_face(f):
        rect(f, 4, 9, 11, 15, mud)       # the big blunt nose
        put(f, [(5, 10), (5, 11), (10, 10), (10, 11), (6, 13), (9, 13), (7, 14), (8, 14)], black)
        rect(f, 1, 4, 3, 4, dark)        # heavy eyelids
        rect(f, 12, 4, 14, 4, dark)
    faces("capybara", face(fur, "cpf", over=capy_face, eye_y=5, xs=(1, 12), eh=3, mouth_kind=None))
    T("capybara", "fur", speckle(tex(fur, "cps"), shade(fur, 0.88), 14, "cps"))
    T("capybara", "ear", rect(tex(dark, "cpe"), 4, 5, 11, 15, (200, 140, 120)))
    T("capybara", "leg", rect(tex(dark, "cpl"), 0, 13, 15, 15, shade(dark, 0.7)))
    T("capybara", "orange", rect(speckle(tex(orange, "cpo", 0.05), shade(orange, 0.88), 12, "cpo"), 2, 2, 4, 3, (255, 205, 120)))
    T("capybara", "leaf", lines(tex(leaf, "cpv"), shade(leaf, 0.75), xs=(7, 8)))

    # penguin chick
    fluff, cap, beak, foot = (169, 178, 195), (43, 47, 58), (245, 166, 35), (245, 154, 35)

    def peng_face(f):
        rect(f, 0, 0, 15, 2, cap)
        put(f, [(0, 3), (1, 3), (14, 3), (15, 3), (0, 4), (15, 4), (7, 3), (8, 3)], cap)
    faces("penguin", face((250, 250, 252), "pgf", peng_face, eye_y=5, mouth_kind=None))
    T("penguin", "cap", tex(cap, "pgc", 0.05))
    T("penguin", "fluff", speckle(tex(fluff, "pgs", 0.05), shade(fluff, 1.1), 16, "pgs"))
    T("penguin", "belly", lines(tex((250, 250, 252), "pgb", 0.03), fluff, xs=(0, 1, 14, 15)))
    T("penguin", "beak", lines(tex(beak, "pgk", 0.04), shade(beak, 0.7), ys=(9,)))
    T("penguin", "foot", rect(rect(tex(foot, "pgt", 0.04), 5, 0, 5, 7, shade(foot, 0.72)), 10, 0, 10, 7, shade(foot, 0.72)))
    T("penguin", "flipper", rect(tex(cap, "pgl", 0.05), 0, 13, 15, 15, shade(cap, 1.6)))

    # frog with a toadstool hat
    green, deep, pale, lip = (123, 199, 77), (95, 160, 58), (214, 242, 168), (62, 107, 37)
    f = rect(rect(tex(green, "frf"), 0, 12, 15, 15, pale), 3, 9, 12, 9, lip)
    cheeks(put(put(f, [(2, 8), (13, 8)], lip), [(6, 4), (9, 4)], deep), 10)
    T("frog", "face", f)
    T("frog", "face_sleep", f.copy())

    def frog_eye(shut):
        e = tex(green, "fre")
        if shut:
            return put(e, [(3, 8), (12, 8)] + [(x, 9) for x in range(4, 12)], lip)
        disc(e, 8, 8.5, 6.2, WHITE)
        disc(e, 8, 9, 3.9, INK)
        return put(e, [(6, 6), (7, 6), (6, 7)], WHITE)
    T("frog", "eye", [frog_eye(False), frog_eye(True)], BLINK)
    T("frog", "eye_sleep", frog_eye(True))
    T("frog", "skin", spots(tex(green, "frs"), deep, ((4, 4, 1.6), (11, 7, 2), (6, 12, 1.4))))
    T("frog", "belly", tex(pale, "frb", 0.04))
    T("frog", "leg", rect(tex(deep, "frl"), 0, 13, 15, 15, shade(green, 1.12)))
    T("frog", "cap", spots(tex((229, 56, 59), "frc"), (255, 244, 234), ((4, 4, 2), (11, 6, 2.4), (6, 11, 1.6), (13, 13, 1.4))))
    T("frog", "stem", lines(tex((243, 230, 208), "frm", 0.03), (214, 196, 168), xs=(3, 7, 11, 15)))

    # baby T-rex
    green, pale, spot = (108, 194, 74), (216, 245, 162), (78, 154, 53)
    faces("baby_trex", face(green, "rxf", eye_y=2, mouth_kind=None))
    sn = rect(rect(tex(green, "rxn"), 0, 11, 15, 15, pale), 1, 9, 14, 9, (122, 44, 44))
    T("baby_trex", "snout", put(put(sn, [(4, 2), (4, 3), (11, 2), (11, 3)], spot), [(3, 10), (3, 11), (12, 10), (12, 11)], WHITE))
    T("baby_trex", "skin", spots(tex(green, "rxs"), spot, ((3, 3, 1.5), (10, 5, 1.9), (6, 11, 1.5), (13, 12, 1.2))))
    T("baby_trex", "belly", lines(tex(pale, "rxb", 0.04), shade(pale, 0.87), ys=(3, 7, 11, 15)))
    leg = tex(green, "rxl")
    for x in (1, 6, 11):
        rect(leg, x, 13, x + 3, 15, (243, 230, 208))
    T("baby_trex", "leg", leg)
    T("baby_trex", "spike", tex(spot, "rxk"))

    # astro kitten
    cat, white, suit, purple, grey, cyan = (242, 166, 90), (255, 246, 236), (238, 241, 248), (168, 85, 247), (154, 163, 181), (34, 211, 238)

    def kit_under(f):
        rect(f, 5, 9, 10, 13, white)
        put(f, [(7, 0), (7, 1), (8, 0), (8, 1), (4, 0), (11, 0)], shade(cat, 0.7))
    faces("astro_kitten", face(cat, "akf", kit_under, lambda f: put(f, [(7, 9), (8, 9)], (242, 124, 155)), eye_y=5, mouth_y=10, iris=(60, 160, 200)))
    T("astro_kitten", "fur", tiger_stripes(tex(cat, "aks"), shade(cat, 0.78)))
    T("astro_kitten", "ear", ear_inner(cat, (247, 168, 184), "ake"))
    T("astro_kitten", "suit", lines(lines(tex(suit, "aku", 0.03), purple, ys=(7, 8)), shade(suit, 0.85), ys=(15,)))
    T("astro_kitten", "limb", rect(lines(tex(suit, "akl", 0.03), purple, ys=(3,)), 0, 11, 15, 15, (125, 133, 151)))
    pk = rect(rect(tex(grey, "akp", 0.04), 2, 2, 13, 13, shade(grey, 0.85)), 3, 3, 12, 12, grey)
    T("astro_kitten", "pack", [rect(pk.copy(), 6, 6, 9, 9, tuple(round(c + (255 - c) * (0.5 + 0.5 * math.sin(i / 8 * 2 * math.pi)) * 0.7) for c in cyan))
                               for i in range(8)], GLOW)
    gl = blank()  # glass: clear in the middle (see-through pixels never hide what is behind), a rim and two glints
    put(gl, [(x, y) for x in range(16) for y in range(16) if x in (0, 15) or y in (0, 15)], (200, 240, 255, 150))
    put(gl, [(3, 5), (4, 4), (5, 3), (3, 7), (4, 6), (11, 12), (12, 11)], (255, 255, 255, 190))
    T("astro_kitten", "glass", gl)
    T("astro_kitten", "collar", rect(tex((125, 133, 151), "akc", 0.04), 0, 6, 15, 8, (190, 198, 214)))

    # space whale
    blue, deep, pale, gold = (79, 127, 217), (58, 95, 176), (195, 218, 255), (255, 243, 176)

    def whale_face(f):
        rect(f, 0, 12, 15, 15, pale)
        for x in (2, 5, 8, 11, 14):
            rect(f, x, 13, x, 15, shade(pale, 0.85))
    faces("space_whale", face(blue, "swf", whale_face, eye_y=6, xs=(1, 12), mouth_kind="smile", mouth_y=10))
    T("space_whale", "skin", twinkle(blue, "sws", dots=5, bright=gold), 4)
    T("space_whale", "belly", lines(tex(pale, "swb", 0.03), shade(pale, 0.86), xs=range(1, 16, 3)))
    T("space_whale", "fin", rect(tex(deep, "swn"), 0, 14, 15, 15, shade(deep, 1.3)))
    sp = tex((127, 240, 255), "swp", 0.05)
    for x, y in ((3, 2), (9, 7), (13, 12), (6, 13)):
        rect(sp, x, y, x, y + 2, WHITE)
    T("space_whale", "spout", [shift(sp, 0, -2 * i) for i in range(8)], 2)
    st = blank()
    for x, y, d in star_shape():
        st.putpixel((x, y), shade((255, 226, 110), 1.15 - 0.35 * d) + (255,))
    T("space_whale", "star", breathe(st, 0.15), GLOW)

    # star jelly
    bell, rim, lilac = (180, 140, 255), (142, 98, 224), (201, 168, 255)
    faces("star_jelly", face(bell, "sjf", eye_y=6, mouth_kind="smile", mouth_y=11))
    T("star_jelly", "bell", twinkle(bell, "sjb", dots=5), 4)
    r = tex(rim, "sjr")
    for x in range(1, 16, 4):
        rect(r, x, 10, x + 1, 15, lilac)
    T("star_jelly", "rim", r)
    tent = rect(tex(lilac, "sjt", 0.04), 0, 13, 15, 15, GOLD)
    T("star_jelly", "tentacle", [rect(tent.copy(), 0, 2 * i, 15, 2 * i + 1, (255, 250, 235)) for i in range(8)], GLOW)  # a light running down

    # star buddy
    gold, edge = (255, 213, 74), (245, 166, 35)
    faces("star_buddy", face(gold, "sbf", eye_y=5, mouth_kind="smile", mouth_y=11, iris=(150, 90, 40)))
    g = lines(tex(gold, "sbg", 0.05), edge, ys=(15,), xs=(15,))
    T("star_buddy", "skin", [g] * 10 + [glint(g, i / 5) for i in range(6)], 2)

    # baby dragon: night purple, glowing eyes
    scale, plate, violet, glow = (43, 34, 56), (91, 74, 117), (122, 63, 184), (210, 123, 255)

    def dragon_face(shut):
        f = tex(scale, "bdf")
        for x in (3, 10):
            if shut:
                put(f, [(x, 4), (x + 2, 4), (x + 1, 5)], glow)
            else:
                rect(f, x, 2, x + 2, 5, glow)
                put(f, [(x, 2), (x + 1, 2)], WHITE)
                put(f, [(x + 2, 5)], (255, 200, 255))
        return cheeks(f, 6, c=(150, 80, 190))
    faces("baby_dragon", [dragon_face(False), dragon_face(True)])
    sn = rect(rect(tex(scale, "bdn"), 0, 13, 15, 15, plate), 2, 10, 13, 10, (18, 12, 28))
    T("baby_dragon", "snout", put(put(sn, [(4, 3), (11, 3)], glow), [(4, 11), (11, 11)], WHITE))
    sc = tex(scale, "bds")
    for y in range(1, 16, 4):
        put(sc, [(x + d, y) for x in range((y // 4) % 2 * 2, 16, 4) for d in (0, 1)], shade(scale, 1.5))
    T("baby_dragon", "scale", sc)
    T("baby_dragon", "belly", lines(tex(plate, "bdb", 0.04), shade(plate, 0.8), ys=(3, 7, 11, 15)))
    w = blank()  # a wing from above: the shoulder top-left, the front edge on top, the back edge scalloped between three fingers
    for x in range(16):
        for y in range(16 - round(3 * math.sin(math.pi * (x % 5) / 5))):
            finger = any(abs(x - tip * y / 15) < 0.6 for tip in (5, 10, 15))
            w.putpixel((x, y), shade((62, 47, 85) if y < 2 or x == 0 or finger else violet, 1.15 - y / 40) + (255,))
    T("baby_dragon", "wing", w)
    T("baby_dragon", "horn", rect(tex((216, 210, 232), "bdh", 0.04), 0, 12, 15, 15, (150, 140, 175)))


    # ---- the NPCs
    robe, skin = (104, 58, 190), (244, 204, 170)
    faces("npc_wizard", face(skin, "nwf", mouth_kind="smile", blush=False))
    T("npc_wizard", "skin", tex(skin, "nws", 0.03))
    T("npc_wizard", "robe", twinkle(robe, "nwr", 8, 5, bright=(255, 240, 160)), 3)
    T("npc_wizard", "robe_front", rect(rect(tex(robe, "nwq", 0.05), 0, 9, 15, 10, GOLD), 7, 8, 8, 11, (255, 246, 184)))
    T("npc_wizard", "beard", tex((240, 240, 248), "nwb", 0.04))
    T("npc_wizard", "hat", twinkle(shade(robe, 0.85), "nwh", 8, 4, bright=(255, 240, 160)), 3)
    T("npc_wizard", "boot", tex((60, 40, 70), "nwo", 0.05))
    T("npc_wizard", "staff", tex((122, 84, 50), "nwt", 0.06))
    T("npc_wizard", "crystal", breathe(tex(CYAN, "nwc", 0.05), 0.25), GLOW)

    metal, screen = (176, 184, 208), (16, 18, 30)

    def led(shut):
        f = rect(tex((28, 30, 46), "nrf", 0.03), 1, 3, 14, 12, screen)
        for x in (3, 9):
            if shut:
                rect(f, x, 8, x + 3, 8, CYAN)
            else:
                put(rect(f, x, 6, x + 3, 9, CYAN), [(x, 6)], WHITE)
        return rect(f, 6, 11, 9, 11, CYAN)
    faces("npc_robot", [led(False), led(True)])
    T("npc_robot", "metal", put(tex(metal, "nrm", 0.04), [(1, 1), (14, 1), (1, 14), (14, 14)], shade(metal, 0.6)))
    chest = rect(tex(metal, "nrc", 0.04), 3, 3, 12, 11, screen)
    coin = [(7, 5), (8, 5), (6, 6), (9, 6), (6, 7), (9, 7), (7, 8), (8, 8)]
    T("npc_robot", "chest", [put(chest.copy(), coin, shade(GOLD, 0.7 + 0.3 * math.sin(i / 8 * 2 * math.pi))) for i in range(8)], 3)
    T("npc_robot", "light", breathe(tex(GOLD, "nrl", 0.04), 0.3), GLOW)
    T("npc_robot", "dark", tex((58, 60, 80), "nrd", 0.05))

    green, suit = (120, 220, 110), (150, 140, 200)

    def alien_face(shut):
        f = tex(green, "naf", 0.04)
        for x in (2, 9):
            if shut:
                rect(f, x, 8, x + 4, 8, INK)
            else:
                put(rect(f, x, 5, x + 4, 10, INK), [(x + 1, 6), (x + 2, 6), (x + 1, 7)], WHITE)
        return put(f, [(6, 12), (7, 13), (8, 13), (9, 12)], shade(green, 0.5))
    faces("npc_alien", [alien_face(False), alien_face(True)])
    T("npc_alien", "skin", tex(green, "nas", 0.05))
    T("npc_alien", "suit", tex(suit, "nau", 0.04))
    T("npc_alien", "suit_front", spots(rect(tex(suit, "nav", 0.04), 0, 7, 15, 8, shade(suit, 0.7)), GOLD, [(8, 4, 2)]))
    T("npc_alien", "tip", breathe(tex(CYAN, "nat", 0.05), 0.3), GLOW)

    tan, coat = (238, 190, 150), (250, 200, 60)
    faces("npc_fisher", face(tan, "nff", mouth_kind="smile"))
    T("npc_fisher", "skin", tex(tan, "nfs", 0.03))
    T("npc_fisher", "coat", tex(coat, "nfc", 0.05))
    T("npc_fisher", "coat_front", put(rect(tex(coat, "nfd", 0.05), 7, 0, 8, 15, shade(coat, 0.75)), [(5, 3), (5, 8), (5, 13)], (90, 70, 40)))
    T("npc_fisher", "hat", lines(tex((226, 196, 120), "nfh", 0.05), (190, 150, 80), ys=(3, 7, 11, 15)))
    T("npc_fisher", "boot", tex((50, 70, 120), "nfb", 0.05))
    T("npc_fisher", "rod", tex((120, 82, 46), "nfr", 0.06))
    T("npc_fisher", "line", tex((240, 240, 240), "nfl", 0.02))
    T("npc_fisher", "bobber", rect(tex((230, 60, 60), "nfo", 0.04), 0, 8, 15, 15, WHITE))


# ---------------- building and checking ----------------

def rig(name):
    """The pet's parts in pet space (their boxes and pivots moved there) and its neck point."""
    fn, opt = PETS[name]
    parts = []
    for p in fn():
        parts += p if isinstance(p, list) else [p]
    lo, hi = bounds([e for p in parts for e in p["els"]])
    assert abs(lo[0] + hi[0]) < 1e-6, (name, "not symmetric")
    d = [0, 0.0 - round(lo[1] * 4) / 4, 0.0 - round((lo[2] + hi[2]) * 2) / 4]  # on the quarter-unit grid, so numbers stay clean
    for p in parts:
        moved(p["els"], d)
        p["pivot"] = [round(v + d[i], 3) for i, v in enumerate(p["pivot"])]
    return parts, [round(v + d[i], 3) for i, v in enumerate(opt["neck"])]


def flicker(els):
    """Pairs of faces looking the same way in one plane and overlapping: they would z-fight."""
    out = []
    for i, a in enumerate(els):
        for b in els[i + 1:]:
            if a.get("rotation") != b.get("rotation"):
                continue
            for ax in range(3):
                rest = [k for k in range(3) if k != ax]
                for end, f in (("from", ("west", "down", "north")[ax]), ("to", ("east", "up", "south")[ax])):
                    if f in a["faces"] and f in b["faces"] and a[end][ax] == b[end][ax] and \
                            all(min(a["to"][k], b["to"][k]) - max(a["from"][k], b["from"][k]) > 1e-6 for k in rest):
                        out.append((f, a["from"], a["to"], b["from"], b["to"]))
    return out


def check(name, parts):
    seen = set()
    for p in parts:
        assert (p["parent"] is None and p["role"] == "body") or p["parent"] in seen, (name, p["name"], "parent missing or later")
        assert p["name"] not in seen, (name, p["name"])
        seen.add(p["name"])
        side = SIDED.fullmatch(p["name"])
        if side:
            lo, hi = bounds(p["els"])
            sign = -1 if side.group(2) == "l" else 1
            assert p["pivot"][0] * sign > 0 and (lo[0] + hi[0]) * sign > 0, (name, p["name"], "on the wrong side")
    assert sum(p["role"] == "body" for p in parts) == 1, name
    bad = flicker([e for p in parts for e in p["els"]])
    assert not bad, (name, bad)


def write(out, src, meta_path):
    tex_dir = out / "assets/cosmic/textures/item/cosmetic"
    tex_dir.mkdir(parents=True, exist_ok=True)
    if not MINE:
        textures()
    save_parts(tex_dir, src, {n: PARTS[n] for n in MINE})
    cutouts = set()
    for n in MINE:  # gold copies for the shiny pets; dark copies of the see-through ones for the locked models
        img = Image.open(tex_dir / f"{n}.png").convert("RGBA")
        made = {}
        if not n.startswith("npc_"):  # a pet: its shiny and its cosmic look
            made["gold"] = to_gold(img)
            write_cosmic(tex_dir, n, src)
        if img.getextrema()[3][0] == 0:
            cutouts.add(n)
            made["locked"] = silhouette(img)
        for kind, im in made.items():
            im.save(tex_dir / f"{n}_{kind}.png")
            if (tex_dir / f"{n}.png.mcmeta").exists():
                (tex_dir / f"{n}_{kind}.png.mcmeta").write_text((tex_dir / f"{n}.png.mcmeta").read_text(encoding="utf-8"), encoding="utf-8")

    written = set()

    def emit(ident, m):
        for e in m["elements"]:
            assert all(-16 <= v <= 32 for v in e["from"] + e["to"]), (ident, e["from"], e["to"])
            assert e.get("rotation", {}).get("angle", 0) % 22.5 == 0, ident
        for kind, data in (("models", m), ("items", {"model": {"type": "minecraft:model", "model": f"cosmic:cosmetic/{ident}"}})):
            path = out / f"assets/cosmic/{kind}/cosmetic/{ident}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data), encoding="utf-8")
        written.add(ident)

    def built(name, els):
        keys = sorted({f["texture"][1:] for e in els for f in e["faces"].values()})
        for k in keys:
            assert f"{name}_{k}" in MINE, (name, k, "no such texture")
        return model(els, {k: f"{name}_{k}" for k in keys})

    meta = {}
    for name, (_, opt) in PETS.items():
        parts, neck = rig(name)
        check(name, parts)
        for p in parts:
            els = moved(copy.deepcopy(p["els"]), [8 - v for v in p["pivot"]])
            variants = {p["name"]: els}
            twins = {k for e in els for f in e["faces"].values() for k in [f["texture"][1:]] if f"{name}_{k}_sleep" in MINE}
            if twins:
                variants[p["name"] + "_sleep"] = [{**e, "faces": {d: {**f, "texture": f["texture"] + "_sleep" * (f["texture"][1:] in twins)}
                                                                 for d, f in e["faces"].items()}} for e in els]
            for ident, v in variants.items():
                m = built(name, v)
                emit(f"{name}/{ident}", m)
                if not name.startswith("npc_"):
                    emit(f"{name}_shiny/{ident}", shiny(m))
                    emit(f"{name}_cosmic/{ident}", cosmic(m))
        whole = copy.deepcopy([e for p in parts for e in p["els"]])
        lo, hi = bounds(whole)
        (neck_c,) = centre(whole, neck)
        m = built(name, whole)
        m["display"]["gui"] = gui_pose(whole, (25, 145, 0))
        emit(name, m)
        if not name.startswith("npc_"):
            emit(name + "_shiny", shiny(m))
            emit(name + "_cosmic", cosmic(m))
        emit(name + "_locked", locked(m, cutouts))
        clo, chi = bounds(whole)
        meta[name] = {"walk": opt["walk"], "scale": round(opt["size"] * 16 / max(h - l for l, h in zip(lo, hi)), 3),
                      "feet": round(clo[1], 2), "top": round(chi[1], 2), "neck": neck_c, "neck_pet": neck, "poses": [],
                      "biped": opt["biped"], "height": round(hi[1], 2),
                      "parts": [{k: p[k] for k in ("name", "role", "parent", "pivot")} for p in parts],
                      "sleep_head": f"{name}/head_sleep" in written}
        for p in parts:  # every part of every pet, plain and shiny
            for ident in (f"{name}/{p['name']}",) if name.startswith("npc_") else (f"{name}/{p['name']}", f"{name}_shiny/{p['name']}", f"{name}_cosmic/{p['name']}"):
                for kind in ("models", "items"):
                    assert (out / f"assets/cosmic/{kind}/cosmetic/{ident}.json").exists(), ident
    old = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    old.update(meta)
    meta_path.write_text(json.dumps(old, indent=1), encoding="utf-8")
    return len(written)
