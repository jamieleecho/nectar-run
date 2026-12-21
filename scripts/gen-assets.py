#!/usr/bin/env python3
"""Generate every asset for Nectar Run.

Nothing under game/ except the .c/.h sources is drawn by hand.  This script
paints the meadow (which *is* the tileset), every sprite sheet and its JSON
descriptor, the level descriptor with its object list, the splash screens,
the sound effects, and game/objects/meadow_data.h -- the geometry the C code
has to agree with the artwork about (where the hive mouth is, where the
wasps live, where the bee may fly).

    scripts/gen-assets.py            # write game assets
    scripts/gen-assets.py --preview  # also write 2x previews into build/
"""

import json
import math
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
TILE_DIR = os.path.join(GAME, "tiles")
LEVEL_DIR = os.path.join(GAME, "levels")
OBJ_DIR = os.path.join(GAME, "objects")
SPRITE_DIR = os.path.join(GAME, "sprites")
IMAGE_DIR = os.path.join(GAME, "images")
SOUND_DIR = os.path.join(GAME, "sounds")
BUILD_DIR = os.path.join(ROOT, "build")

# ---------------------------------------------------------------------------
# Palette.  Two bits a channel is the CoCo 3's whole gamut.  Index 0 is the
# background colour; every sprite sheet uses these same indices, with index
# 16 as the transparent key.
# ---------------------------------------------------------------------------

PALETTE_444 = [
    (0, 0, 0),  # 0  K  black: the HUD, outlines, stripes
    (1, 2, 3),  # 1  S  sky
    (2, 3, 3),  # 2  P  pale sky near the horizon, wing membranes
    (3, 3, 3),  # 3  W  white: clouds, wings, eyes
    (3, 3, 0),  # 4  Y  yellow: bee, sun, flower hearts
    (3, 2, 0),  # 5  O  orange: hive, wasp, honey
    (2, 1, 0),  # 6  B  brown: bark, hive bands
    (1, 0, 0),  # 7  D  dark brown: shadows, hive mouth
    (0, 2, 0),  # 8  G  grass
    (0, 1, 0),  # 9  F  forest green: stems, leaves, canopy
    (1, 3, 1),  # 10 L  light green: buds, highlights
    (3, 0, 0),  # 11 R  red petals, wasp eyes
    (3, 1, 2),  # 12 N  pink petals
    (2, 1, 3),  # 13 V  violet petals
    (1, 2, 1),  # 14 H  hills
    (2, 2, 2),  # 15 E  grey
]
K, S, P, W, Y, O, B, D, G, F, L, R, N, V, H, E = range(16)
TRANSPARENT = 16
CHARS = {
    "k": K, "s": S, "p": P, "w": W, "y": Y, "o": O, "b": B, "d": D,
    "g": G, "f": F, "l": L, "r": R, "n": N, "v": V, "h": H, "e": E,
}


def palette_bytes():
    pal = []
    for r, g, b in PALETTE_444:
        pal += [r * 85, g * 85, b * 85]
    pal += [255, 0, 255]  # index 16: transparent key, sprites only
    pal += [0] * (768 - len(pal))
    return pal


# ---------------------------------------------------------------------------
# Geometry shared with the C code (written out as meadow_data.h)
# ---------------------------------------------------------------------------

SCREEN_W, SCREEN_H = 320, 200
WORLD_W, WORLD_H = 320, 208  # tile maps are whole 16x16 tiles
PAL_ROWS = 16
HUD_H = 16

# The hive hangs from the oak's branch; the bee delivers at its mouth.
HIVE_CX, HIVE_TOP, HIVE_BOT, HIVE_HALF_W = 74, 66, 104, 15
HIVE_MOUTH = (HIVE_CX, 96)
# Wasps will not come into the shade of the oak around the hive.
SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1 = 40, 56, 108, 124
BEE_START = (HIVE_CX, 116)

# Where the bee and the wasps may go (sprite centres).
FIELD_X0, FIELD_X1 = 8, 312
FIELD_Y0, FIELD_Y1 = 24, 200

# The wasps' nests: just off the right-hand edge, where they come in from.
WASP_HOMES = [(312, 40), (312, 186), (200, 24)]

GROUND_Y = 150  # where the hills give way to the meadow

# Flower heads: top-left corner of each 12x12 head, x even (the head sprites
# are byte aligned).  The stem is painted into the background beneath.
FLOWERS = [
    (118, 150, R),
    (140, 104, N),
    (172, 168, V),
    (204, 122, W),
    (232, 172, R),
    (256, 96, V),
    (284, 140, N),
    (150, 132, W),
    (300, 176, Y),
]
FLOWER_COLOURS = [R, N, V, W, Y]  # sprite order of the blooms
HEAD = 12

# HUD layout.  Every HUD sprite is byte aligned, so every x here is even.
HUD_Y = 3
SCORE_X, DIGIT_PITCH = 38, 8
PIP_X, PIP_PITCH = 100, 10
DAY_X = 160
LIFE_X, LIFE_PITCH = 194, 12
HIGH_X = 266
SCORE_DIGITS = 6
LIVES_SHOWN = 5

# ---------------------------------------------------------------------------
# A 5x7 font for the HUD labels and the banners
# ---------------------------------------------------------------------------

FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".###.", "#...#", "#....", ".###.", "....#", "#...#", ".###."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def text_width(s, scale=1, spacing=1):
    return (len(s) * (5 + spacing) - spacing) * scale


def draw_text(px, x, y, s, colour, scale=1, spacing=1):
    """Plot s into a pixel-access object, one 5x7 cell per character."""
    for ch in s.upper():
        for ry, row in enumerate(FONT[ch]):
            for rx, c in enumerate(row):
                if c == "#":
                    for sy in range(scale):
                        for sx in range(scale):
                            px[x + rx * scale + sx, y + ry * scale + sy] = colour
        x += (5 + spacing) * scale
    return x


# ---------------------------------------------------------------------------
# Small drawing helpers on a 'P' image's pixel access object
# ---------------------------------------------------------------------------


def disc(px, cx, cy, r, colour, w=None, h=None, sy=1.0):
    w = w or WORLD_W
    h = h or (WORLD_H + PAL_ROWS)
    for y in range(int(cy - r * sy) - 1, int(cy + r * sy) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if 0 <= x < w and 0 <= y < h:
                if (x - cx) ** 2 + ((y - cy) / sy) ** 2 <= r * r:
                    px[x, y] = colour


def blit(px, x0, y0, rows, mirror=False):
    for y, row in enumerate(rows):
        if mirror:
            row = row[::-1]
        for x, c in enumerate(row):
            if c != ".":
                px[x0 + x, y0 + y] = CHARS[c]


# ---------------------------------------------------------------------------
# The meadow
# ---------------------------------------------------------------------------


def hill_y(x):
    """The rolling line of the far hills."""
    return int(118 + 9 * math.sin(x / 37.0) + 5 * math.sin(x / 13.0 + 1.3))


def draw_meadow(px, oy, w=WORLD_W, h=WORLD_H, hud=True):
    """Paint the world into px with its top edge at row oy."""
    for y in range(h):
        wy = y
        for x in range(w):
            if hud and wy < HUD_H:
                c = K
            elif wy < 84:
                c = S
            elif wy < 100:
                # A single row of dither where the sky pales.  It is periodic
                # in x, so every tile along the band is the same tile.
                c = P if (wy >= 92 or (wy >= 88 and (x + wy) % 2 == 0)) else S
            else:
                c = P
            if wy >= hill_y(x):
                c = H
            if wy >= GROUND_Y + int(3 * math.sin(x / 23.0)):
                c = G
            px[x, oy + y] = c

    # Grass tufts: one pattern on a 32x16 lattice, so it repeats as tiles.
    for ty in range(GROUND_Y + 16 - GROUND_Y % 16, h, 16):
        for tx in range(0, w, 32):
            ox = tx + (8 if (ty // 16) % 2 else 20)
            for dx, dy in ((0, 0), (1, -1), (2, 0), (4, 0), (5, -2), (6, 0)):
                if ox + dx < w and ty + dy + 8 < h:
                    px[ox + dx, oy + ty + dy + 8] = F

    # Sun, with a ring of rays as single pixels.
    sx, sy = 286, 38
    disc(px, sx, oy + sy, 11, Y, w, h + oy)
    for i in range(12):
        a = i * math.pi / 6
        for r in (14, 15):
            px[int(sx + r * math.cos(a)), int(oy + sy + r * math.sin(a))] = Y

    # Clouds: overlapping white discs on a flat base.
    for cx, cy, k in ((170, 42, 1.0), (226, 70, 0.8), (128, 62, 0.6)):
        for dx, dy, r in ((-14, 2, 7), (-5, -3, 9), (6, -1, 8), (14, 3, 6)):
            disc(px, cx + dx * k, oy + cy + dy * k, r * k, W, w, h + oy)
        for x in range(int(cx - 19 * k), int(cx + 19 * k)):
            for y in range(int(cy), int(cy + 7 * k)):
                px[x, oy + y] = W

    draw_oak(px, oy, hud)
    for fx, fy, _ in FLOWERS:
        draw_stem(px, oy, fx, fy, h)
    if hud:
        draw_hud_labels(px, oy)


def draw_oak(px, oy, hud=True):
    """The oak on the left, the branch, and the hive hanging from it."""
    # Trunk, with bark lines.
    for y in range(HUD_H, WORLD_H):
        x0 = 6 + max(0, (y - 170) // 5) * -1
        x1 = 30 + max(0, (y - 170) // 5)
        for x in range(max(0, x0), x1):
            c = B
            if (x * 7 + (y // 6) * 3) % 11 == 0:
                c = D
            if x == x1 - 1:
                c = D
            px[x, oy + y] = c
    # The branch the hive hangs from.
    for x in range(26, 96):
        top = 58 + (x - 26) // 10
        for y in range(top, top + 5 - (x - 26) // 28):
            px[x, oy + y] = D if y == top + 4 - (x - 26) // 28 else B
    # Canopy: a cluster of leafy discs across the top-left corner.
    for cx, cy, r in ((10, 26, 22), (40, 22, 20), (72, 24, 18), (98, 20, 12),
                      (22, 48, 14), (56, 42, 12), (86, 40, 10)):
        disc(px, cx, oy + cy, r, F, WORLD_W, WORLD_H + oy)
    for cx, cy, r in ((14, 20, 6), (44, 16, 7), (74, 18, 5), (30, 38, 4)):
        disc(px, cx, oy + cy, r, G, WORLD_W, WORLD_H + oy)
    for y in range(HUD_H if hud else 0):
        for x in range(WORLD_W):
            px[x, oy + y] = K
    # The hive: a stack of orange bands with brown seams.
    disc(px, HIVE_CX, oy + 64, 2, D)  # where it hangs
    px[HIVE_CX, oy + 62] = D
    band = 0
    for y in range(HIVE_TOP, HIVE_BOT):
        t = (y - HIVE_TOP) / (HIVE_BOT - HIVE_TOP)
        half = HIVE_HALF_W * math.sin(math.pi * min(1.0, 0.18 + t * 0.9)) + 1
        half = max(3, half)
        for x in range(int(HIVE_CX - half), int(HIVE_CX + half) + 1):
            c = O
            if (y - HIVE_TOP) % 7 == 6:
                c = B
            elif x >= HIVE_CX + half - 2:
                c = B
            elif x <= HIVE_CX - half + 2 and (y - HIVE_TOP) % 7 < 3:
                c = Y
            px[x, oy + y] = c
        band += 1
    # The mouth.
    mx, my = HIVE_MOUTH
    disc(px, mx, oy + my, 4, D, sy=0.6)
    disc(px, mx, oy + my, 3, K, sy=0.5)


def draw_stem(px, oy, fx, fy, h):
    """A stem from the bottom of a flower head down into the grass."""
    sx = fx + 5
    ground = max(GROUND_Y + 8, fy + 22)
    for y in range(fy + HEAD - 2, min(h, ground)):
        px[sx, oy + y] = F
        px[sx + 1, oy + y] = F
    # One leaf, on the side away from the nearest neighbour, roughly.
    ly = fy + HEAD + 8
    side = 1 if (fx // 2) % 2 else -1
    for i in range(5):
        x = sx + (2 + i if side > 0 else -1 - i)
        y = ly - i // 2
        if 0 <= x < WORLD_W and y < h:
            px[x, oy + y] = F
            if i < 4:
                px[x, oy + y + 1] = L if i % 2 else F


def draw_hud_labels(px, oy):
    """The fixed words along the top.  The numbers are sprites."""
    draw_text(px, 4, oy + HUD_Y + 1, "SCORE", O)
    draw_text(px, DAY_X - 26, oy + HUD_Y + 1, "DAY", O)
    draw_text(px, HIGH_X - 14, oy + HUD_Y + 1, "HI", O)


def write_tileset(preview=False):
    img = Image.new("P", (WORLD_W, PAL_ROWS + WORLD_H), K)
    img.putpalette(palette_bytes())
    px = img.load()
    # The palette block: sixteen swatches across the top 16 rows.
    sw = WORLD_W // 16
    for i in range(16):
        for y in range(PAL_ROWS):
            for x in range(i * sw, (i + 1) * sw):
                px[x, y] = i
    draw_meadow(px, PAL_ROWS)
    img.save(os.path.join(TILE_DIR, "01-meadow.png"))

    tiles = set()
    for ty in range(PAL_ROWS, PAL_ROWS + WORLD_H, 16):
        for tx in range(0, WORLD_W, 16):
            tiles.add(img.crop((tx, ty, tx + 16, ty + 16)).tobytes())
    if preview:
        os.makedirs(BUILD_DIR, exist_ok=True)
        img.convert("RGB").resize((WORLD_W * 2, (PAL_ROWS + WORLD_H) * 2),
                                  Image.NEAREST).save(
            os.path.join(BUILD_DIR, "meadow-preview.png"))
    return len(tiles)


# ---------------------------------------------------------------------------
# Sprites
# ---------------------------------------------------------------------------


def new_sheet(w, h):
    img = Image.new("P", (w, h), TRANSPARENT)
    img.putpalette(palette_bytes())
    return img


def check_connected(name, img, sprites):
    """Each sprite must be one 4-connected shape: the build finds it by flood
    filling from its anchor and silently drops anything not joined on."""
    p = img.load()
    for item in sprites:
        sname, ax, ay = item[0], item[1], item[2]
        start = None
        for r in range(21):
            for y in range(ay - r, ay + r + 1):
                for x in range(ax - r, ax + r + 1):
                    if (0 <= x < img.width and 0 <= y < img.height
                            and p[x, y] != TRANSPARENT):
                        start = (x, y)
                        break
                if start:
                    break
            if start:
                break
        assert start, f"{name}: no pixels near {sname}"
        seen, stack = {start}, [start]
        while stack:
            x, y = stack.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if (0 <= n[0] < img.width and 0 <= n[1] < img.height
                        and n not in seen and p[n] != TRANSPARENT):
                    seen.add(n)
                    stack.append(n)
        xs = [q[0] for q in seen]
        ys = [q[1] for q in seen]
        stray = [(x, y) for y in range(min(ys), max(ys) + 1)
                 for x in range(min(xs), max(xs) + 1)
                 if p[x, y] != TRANSPARENT and (x, y) not in seen]
        assert not stray, f"{name}: {sname} is in pieces, first stray {stray[0]}"


def write_sprite_group(idx, name, size, draw_fn, chunk=8):
    """draw_fn(px) returns [(name, ax, ay, single_pixel[, save_bg]), ...].

    chunk sets ChunkHint, which caps how many stores the 6309 sprite
    compiler permutes at once.  Without it a large byte-aligned sprite (the
    banners) sends that search exponential and the build never finishes."""
    img = new_sheet(*size)
    sprites = draw_fn(img.load())
    check_connected(name, img, sprites)
    img.save(os.path.join(SPRITE_DIR, f"{idx:02d}-{name}.png"))
    desc = {
        "Main": {
            "Group": idx,
            "Image": f"{idx:02d}-{name}.png",
            "Transparent": [255, 0, 255],
            "Palette": 1,
        },
        "Sprites": [
            {
                "Name": it[0],
                "Location": [it[1], it[2]],
                "SinglePixelPosition": it[3],
                **({} if chunk is None else {"ChunkHint": chunk}),
                **({} if len(it) < 5 else {"SaveBackground": it[4]}),
            }
            for it in sprites
        ],
    }
    with open(os.path.join(SPRITE_DIR, f"{idx:02d}-{name}.json"), "w") as f:
        json.dump(desc, f, indent=2)
        f.write("\n")
    return sprites


# The bee, facing right.  Wings up, then wings down; the legs swap too.
BEE_UP = [
    "...ww.ww....",
    "..wppwppw...",
    "..wppwppw...",
    "...wwwww..k.",
    ".yykyykykkk.",
    "kyykyykykwk.",
    "kyykyykykkk.",
    ".yykyykykk..",
    "...k..k..k..",
]
BEE_DOWN = [
    "............",
    "............",
    ".www.www....",
    "wppwwppw..k.",
    ".yykyykykkk.",
    "kyykyykykwk.",
    "kyykyykykkk.",
    ".yykyykykk..",
    "..k..k...k..",
]
# Stung: the stripes go red and the bee rolls over.
BEE_HURT = [
    "..k..k...k..",
    ".rrkrrkrkk..",
    "krrkrrkrkkk.",
    "krrkrrkrkwk.",
    ".rrkrrkrkkk.",
    "...wwwww..k.",
    "..wppwppw...",
    "...ww.ww....",
]
BEE_W, BEE_H = 12, 9

WASP_UP = [
    ".....ww.ww....",
    "....wppwppw...",
    ".....wwwww..k.",
    "..okkooko.kkk.",
    "kooookkookkrk.",
    "..okkoook.kkk.",
    "....k...k..k..",
]
WASP_DOWN = [
    "..............",
    "..............",
    "...wwwwww...k.",
    "..okkooko.kkk.",
    "kooookkookkrk.",
    "..okkoook.kkk.",
    "...k...k..k...",
]
WASP_W, WASP_H = 14, 7


def draw_bee_sheet(px):
    out = []
    x = 2
    for name, rows, mirror in (
        ("BeeRightUp", BEE_UP, False),
        ("BeeRightDown", BEE_DOWN, False),
        ("BeeLeftUp", BEE_UP, True),
        ("BeeLeftDown", BEE_DOWN, True),
        ("BeeHurt", BEE_HURT + ["." * 12], False),
    ):
        blit(px, x, 2, rows, mirror)
        # The anchor is the bee's centre, so globalX/Y is where it is.
        out.append((name, x + BEE_W // 2, 2 + 4, True))
        x += BEE_W + 4
    return out


def draw_wasp_sheet(px):
    out = []
    x = 2
    for name, rows, mirror in (
        ("WaspRightUp", WASP_UP, False),
        ("WaspRightDown", WASP_DOWN, False),
        ("WaspLeftUp", WASP_UP, True),
        ("WaspLeftDown", WASP_DOWN, True),
    ):
        blit(px, x, 2, rows, mirror)
        out.append((name, x + WASP_W // 2, 2 + 4, True))
        x += WASP_W + 4
    return out


def flower_head(px, x0, y0, colour):
    """A daisy: five rounded petals about a yellow heart, with an outline of
    the petal's own colour darkened -- or of black for the white one."""
    c = HEAD / 2 - 0.5
    for y in range(HEAD):
        for x in range(HEAD):
            dx, dy = x - c, y - c
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            edge = 3.6 + 2.2 * abs(math.cos(2.5 * a))
            if r <= 2.0:
                px[x0 + x, y0 + y] = O if r < 0.9 else Y
            elif r <= edge:
                px[x0 + x, y0 + y] = colour
            elif r <= edge + 0.8 and r < 6.2:
                px[x0 + x, y0 + y] = D if colour in (Y, W) else F


def flower_bud(px, x0, y0):
    """A closed bud sitting on the stem top: green, with a tip of colour."""
    rows = [
        "............",
        "............",
        "............",
        "............",
        ".....ll.....",
        "....llgl....",
        "....lggf....",
        "....fggf....",
        "...f.gf.f...",
        "....fff.....",
        ".....ff.....",
        ".....ff.....",
    ]
    blit(px, x0, y0, rows)


def flower_wilt(px, x0, y0):
    """Spent: the head hangs over and the petals are brown."""
    rows = [
        "............",
        "............",
        "............",
        "......ff....",
        "....fbbbf...",
        "...bdddbb...",
        "..bbdddbbb..",
        "..b.bbbb.b..",
        "..b..bb..b..",
        ".....ff.....",
        ".....ff.....",
        ".....ff.....",
    ]
    blit(px, x0, y0, rows)


def draw_flower_sheet(px):
    out = []
    x = 2
    flower_bud(px, x, 2)
    out.append(("Bud", x, 2, False))
    x += HEAD + 4
    for i, col in enumerate(FLOWER_COLOURS):
        flower_head(px, x, 2, col)
        out.append((f"Bloom{i}", x, 2, False))
        x += HEAD + 4
    flower_wilt(px, x, 2)
    out.append(("Wilt", x, 2, False))
    return out


# HUD sprites: opaque cells on black that never move, so they carry no erase
# code and save no background -- see 04-hud.c for what that costs.
DIGIT_W, DIGIT_H = 6, 9
PIP_W = 8
LIFE_W = 10
HUD_INKS = (Y, W, O)  # score, high score, day

DROP = [
    "...o....",
    "...o....",
    "..ooo...",
    ".ooyoo..",
    ".oyooo..",
    ".ooooo..",
    "..ooo...",
]
DROP_EMPTY = [
    "...e....",
    "...e....",
    "..e.e...",
    ".e...e..",
    ".e...e..",
    ".e...e..",
    "..eee...",
]
LIFE = [
    "..w.w.....",
    ".wpwpw....",
    "..www..k..",
    "yykyykkk..",
    "yykyykwk..",
    "yykyykkk..",
    ".k..k.....",
]


def opaque_cell(px, x0, y0, w, h, rows=None, dx=0, dy=1):
    for y in range(h):
        for x in range(w):
            px[x0 + x, y0 + y] = K
    if rows:
        blit(px, x0 + dx, y0 + dy, rows)


def draw_hud_sheet(px):
    out = []
    y = 2
    for ink in HUD_INKS:
        x = 2
        for d in range(10):
            opaque_cell(px, x, y, DIGIT_W, DIGIT_H)
            draw_text(px, x, y + 1, str(d), ink)
            out.append((f"Digit{ink}_{d}", x, y, False, False))
            x += DIGIT_W + 4
        y += DIGIT_H + 3
    x = 2
    opaque_cell(px, x, y, DIGIT_W, DIGIT_H)
    out.append(("DigitBlank", x, y, False, False))
    x += DIGIT_W + 4
    opaque_cell(px, x, y, PIP_W, DIGIT_H, DROP)
    out.append(("PipFull", x, y, False, False))
    x += PIP_W + 4
    opaque_cell(px, x, y, PIP_W, DIGIT_H, DROP_EMPTY)
    out.append(("PipEmpty", x, y, False, False))
    x += PIP_W + 4
    opaque_cell(px, x, y, LIFE_W, DIGIT_H, LIFE)
    out.append(("Life", x, y, False, False))
    x += LIFE_W + 4
    opaque_cell(px, x, y, LIFE_W, DIGIT_H)
    out.append(("LifeBlank", x, y, False, False))
    return out


BANNERS = [("GAME OVER", 2, Y), ("NEW DAY!", 2, Y), ("PRESS FIRE", 1, W)]


def banner_size(text, scale):
    return text_width(text, scale, 1) + 2, 7 * scale + 2 + 2


def draw_banner(px, x0, y0, text, scale, ink):
    """Text with a black outline and a black rule beneath that ties every
    letter into one shape (the build needs each sprite in one piece)."""
    w, h = banner_size(text, scale)
    tmp = {}

    class Grid(dict):
        def __setitem__(self, k, v):
            dict.__setitem__(self, k, v)

    g = Grid()
    draw_text(g, 1, 1, text, ink, scale)
    for (x, y), v in list(g.items()):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (x + dx, y + dy) not in g:
                    tmp[(x + dx, y + dy)] = K
    for k, v in tmp.items():
        g.setdefault(k, v)
    for x in range(w):
        g[(x, h - 2)] = g.get((x, h - 2), K)
        g[(x, h - 1)] = K
    for (x, y), v in g.items():
        px[x0 + x, y0 + y] = v
    return w, h


def draw_banner_sheet(px):
    out = []
    y = 2
    for i, (text, scale, ink) in enumerate(BANNERS):
        w, h = draw_banner(px, 2, y, text, scale, ink)
        out.append((f"Banner{i}", 2, y, False))
        y += h + 4
    return out


def banner_sheet_size():
    w = max(banner_size(t, s)[0] for t, s, _ in BANNERS) + 4
    h = sum(banner_size(t, s)[1] + 4 for t, s, _ in BANNERS) + 2
    return w, h


def write_sprites():
    n = 0
    n += len(write_sprite_group(1, "bee", (90, 16), draw_bee_sheet))
    n += len(write_sprite_group(2, "wasp", (80, 12), draw_wasp_sheet))
    n += len(write_sprite_group(3, "flower", (120, 16), draw_flower_sheet))
    n += len(write_sprite_group(4, "hud", (110, 56), draw_hud_sheet))
    n += len(write_sprite_group(5, "banner", banner_sheet_size(),
                                draw_banner_sheet))
    return n


# ---------------------------------------------------------------------------
# Level descriptor and the shared header
# ---------------------------------------------------------------------------

BEE_G, WASP_G, FLOWER_G, HUD_G, BANNER_G = 1, 2, 3, 4, 5
HUD_SCORE, HUD_HIGH, HUD_DAY, HUD_PIP, HUD_LIFE = range(5)


def write_level():
    objects = []

    def obj(comment, group, active, x, y, init):
        objects.append({"_comment": comment, "GroupID": group, "ObjectID": 0,
                        "Active": active, "globalX": x, "globalY": y,
                        "InitData": init})

    # HUD first: it never overlaps anything else.
    for c in range(SCORE_DIGITS):
        obj(f"score digit {c}", HUD_G, 3, SCORE_X + c * DIGIT_PITCH, HUD_Y,
            [HUD_SCORE, c])
    for c in range(3):
        obj(f"nectar pip {c}", HUD_G, 3, PIP_X + c * PIP_PITCH, HUD_Y,
            [HUD_PIP, c])
    for c in range(2):
        obj(f"day digit {c}", HUD_G, 3, DAY_X + c * DIGIT_PITCH, HUD_Y,
            [HUD_DAY, c])
    for c in range(LIVES_SHOWN):
        obj(f"life {c}", HUD_G, 3, LIFE_X + c * LIFE_PITCH, HUD_Y,
            [HUD_LIFE, c])
    for c in range(SCORE_DIGITS):
        obj(f"high digit {c}", HUD_G, 3, HIGH_X + c * DIGIT_PITCH, HUD_Y,
            [HUD_HIGH, c])

    # Flowers, then the bee over them, then the wasps over everything.
    for i, (fx, fy, col) in enumerate(FLOWERS):
        assert fx % 2 == 0
        obj(f"flower {i}", FLOWER_G, 3, fx, fy,
            [FLOWER_COLOURS.index(col) + 1, i])
    obj("bee", BEE_G, 3, BEE_START[0], BEE_START[1], [0])
    for i, (hx, hy) in enumerate(WASP_HOMES):
        obj(f"wasp {i}", WASP_G, 1, hx, hy, [i])

    # Banners, centred.  Byte aligned, so x even.
    y = 84
    for i, (text, scale, _) in enumerate(BANNERS):
        w, h = banner_size(text, scale)
        x = (SCREEN_W - w) // 2 & ~1
        obj(f"banner: {text.lower()}", BANNER_G, 1, x,
            y if i < 2 else y + 26, [i])

    level = {
        "Level": {
            "Name": "Nectar Run",
            "Description": "A Meadow in June",
            "ObjectGroups": sorted({o["GroupID"] for o in objects}),
            "MaxObjectTableSize": len(objects) + 2,
            "Tileset": 1,
            "TilemapImage": "../tiles/01-meadow.png",
            "TilemapStart": [0, PAL_ROWS],
            "TilemapSize": [WORLD_W, WORLD_H],
            "BkgrndStartX": 0,
            "BkgrndStartY": 0,
        },
        "Objects": objects,
    }
    with open(os.path.join(LEVEL_DIR, "01-meadow.json"), "w") as f:
        json.dump(level, f, indent=2)
        f.write("\n")
    with open(os.path.join(TILE_DIR, "01-meadow.json"), "w") as f:
        json.dump({"Image": "01-meadow.png", "TileSetStart": [0, PAL_ROWS],
                   "TileSetSize": [WORLD_W, WORLD_H]}, f, indent=2)
        f.write("\n")
    return len(objects)


def write_header():
    defs = [
        ("HIVE_X", HIVE_MOUTH[0]), ("HIVE_Y", HIVE_MOUTH[1]),
        ("SAFE_X0", SAFE_X0), ("SAFE_Y0", SAFE_Y0),
        ("SAFE_X1", SAFE_X1), ("SAFE_Y1", SAFE_Y1),
        ("BEE_START_X", BEE_START[0]), ("BEE_START_Y", BEE_START[1]),
        ("FIELD_X0", FIELD_X0), ("FIELD_X1", FIELD_X1),
        ("FIELD_Y0", FIELD_Y0), ("FIELD_Y1", FIELD_Y1),
        ("FLOWER_HEAD", HEAD), ("NUM_FLOWERS", len(FLOWERS)),
        ("NUM_BLOOM_COLOURS", len(FLOWER_COLOURS)),
        ("NUM_WASPS", len(WASP_HOMES)), ("LIVES_SHOWN", LIVES_SHOWN),
        ("SCORE_DIGITS", SCORE_DIGITS),
        ("HUD_SCORE", HUD_SCORE), ("HUD_HIGH", HUD_HIGH),
        ("HUD_DAY", HUD_DAY), ("HUD_PIP", HUD_PIP), ("HUD_LIFE", HUD_LIFE),
    ]
    lines = ["/* Generated by scripts/gen-assets.py -- do not edit. */",
             "#ifndef _meadow_data_h", "#define _meadow_data_h", ""]
    lines += [f"#define {k} {v}" for k, v in defs]
    lines += ["", "/* Each wasp's nest, by instance. */",
              "static const unsigned waspHomeX[] = {"
              + ", ".join(str(x) for x, _ in WASP_HOMES) + "};",
              "static const unsigned waspHomeY[] = {"
              + ", ".join(str(y) for _, y in WASP_HOMES) + "};",
              "", "#endif", ""]
    with open(os.path.join(OBJ_DIR, "meadow_data.h"), "w") as f:
        f.write("\n".join(lines))


# ---------------------------------------------------------------------------
# Splash screens
# ---------------------------------------------------------------------------

# engine/menu.asm with all four rows: Monitor, Control, Sound, Music.
MENU_ROW0, MENU_ROWS, MENU_ROW_DY = 107, 4, 16
MENU_BOX = (56, MENU_ROW0 - 3, 264, MENU_ROW0 + MENU_ROWS * MENU_ROW_DY)


def splash_base(w, h):
    img = Image.new("P", (w, h), K)
    img.putpalette(palette_bytes())
    return img


def big_sprite(px, x0, y0, rows, scale, mirror=False):
    for y, row in enumerate(rows):
        if mirror:
            row = row[::-1]
        for x, c in enumerate(row):
            if c != ".":
                for sy in range(scale):
                    for sx in range(scale):
                        px[x0 + x * scale + sx, y0 + y * scale + sy] = CHARS[c]


def outlined_text(px, x, y, s, ink, scale, edge=K):
    g = {}
    draw_text(g, 0, 0, s, ink, scale)
    for (gx, gy) in list(g):
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                q = (gx + dx, gy + dy)
                if q not in g:
                    px[x + q[0], y + q[1]] = edge
    for (gx, gy), v in g.items():
        # A two-tone fill: the lower rows of each letter in orange.
        px[x + gx, y + gy] = O if (gy % (7 * scale)) >= 4 * scale else v


def write_images():
    os.makedirs(IMAGE_DIR, exist_ok=True)

    # Menu backdrop: the meadow itself, title over the sky, a black box for
    # the engine's option rows.
    img = splash_base(SCREEN_W, SCREEN_H)
    px = img.load()
    world = Image.new("P", (WORLD_W, WORLD_H), K)
    wpx = world.load()
    draw_meadow(wpx, 0, hud=False)
    for fx, fy, col in FLOWERS:
        flower_head(wpx, fx, fy, col)
    for x in range(SCREEN_W):
        for y in range(SCREEN_H):
            px[x, y] = wpx[x, y + 8]
    title = "NECTAR RUN"
    tw = text_width(title, 4)
    outlined_text(px, (SCREEN_W - tw) // 2, 24, title, Y, 4)
    big_sprite(px, 218, 64, BEE_UP, 3)
    big_sprite(px, 124, 66, WASP_UP, 2, mirror=True)
    x0, y0, x1, y1 = MENU_BOX
    for y in range(y0, y1):
        for x in range(x0, x1):
            px[x, y] = K
    for y in range(180, SCREEN_H):
        for x in range(SCREEN_W):
            px[x, y] = K
    img.save(os.path.join(IMAGE_DIR, "00-mainmenu.png"))

    # Loading screen: a close-up of the hive with the bee coming home.
    img = splash_base(160, 116)
    px = img.load()
    for y in range(116):
        for x in range(160):
            px[x, y] = wpx[x, y + 30]
    big_sprite(px, 104, 70, BEE_UP, 2, mirror=True)
    img.save(os.path.join(IMAGE_DIR, "01-level1.png"))

    inks = {"BackgroundColor": "000000", "ForegroundColor": "ffaa00",
            "ProgressColor": "ffff00"}
    with open(os.path.join(IMAGE_DIR, "images.json"), "w") as f:
        json.dump({"images": [dict(inks), dict(inks)]}, f, indent=2)
        f.write("\n")


# ---------------------------------------------------------------------------
# Sound effects, at 8kHz; the build resamples them to the engine's 2kHz, so
# nothing goes much above 800Hz, and nothing is shorter than about 220ms or
# ffmpeg's resampler hands back an empty file.
# ---------------------------------------------------------------------------

SND_RATE = 8000
SND_MIN_MS = 240


def write_wav(name, samples):
    import wave
    frames = bytes(max(0, min(255, int(128 + v))) for v in samples)
    with wave.open(os.path.join(SOUND_DIR, name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(SND_RATE)
        w.writeframes(frames)


def tone(f0, f1, ms, shape="square", decay=3.0, vol=100):
    n = SND_RATE * ms // 1000
    out, ph = [], 0.0
    for i in range(n):
        t = i / n
        ph += (f0 + (f1 - f0) * t) / SND_RATE
        v = ph - math.floor(ph)
        s = (1.0 if v < 0.5 else -1.0) if shape == "square" else (
            2 * v - 1 if shape == "saw" else math.sin(2 * math.pi * v))
        out.append(s * math.exp(-t * decay) * vol)
    return out


def notes(seq, ms_each, shape="square", decay=4.0):
    out = []
    for f in seq:
        out += tone(f, f, ms_each, shape, decay)
    return out


def write_sounds():
    os.makedirs(SOUND_DIR, exist_ok=True)
    # A sip: a quick rising chirp.
    write_wav("01-sip.wav", tone(420, 760, SND_MIN_MS, "square", decay=7))
    # Honey in the hive: a little rising arpeggio.
    write_wav("02-deposit.wav", notes((392, 494, 587, 784), 80, decay=2.5))
    # Stung: a falling buzz.
    write_wav("03-sting.wav", tone(700, 90, 420, "saw", decay=1.5))
    # A new day: a fanfare.
    write_wav("04-newday.wav", notes((523, 523, 659, 784, 784), 90, decay=1.5))
    # Game over: three slow falling notes.
    write_wav("05-gameover.wav", notes((392, 330, 262), 220, "saw", decay=2))


# ---------------------------------------------------------------------------


def main():
    preview = "--preview" in sys.argv
    for d in (TILE_DIR, LEVEL_DIR, OBJ_DIR, SPRITE_DIR, IMAGE_DIR, SOUND_DIR):
        os.makedirs(d, exist_ok=True)
    tiles = write_tileset(preview)
    nspr = write_sprites()
    nobj = write_level()
    write_header()
    write_images()
    write_sounds()
    print(f"meadow: {tiles} unique tiles; sprites: {nspr}; objects: {nobj}")
    if tiles > 250:
        print("****Error: too many unique tiles")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
