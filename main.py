"""The Cat Is Innocent - one flat-shape picture, drawn with PIL.

A prim orange tabby sits bolt upright, paws together, eyes rolled
heavenward, beside a toppled houseplant. A trail of muddy pawprints
runs from the spilled soil straight to the cat, whose one front paw
is still caked in mud and who wears a single leaf on its head.
No caption: the pawprint trail is the whole joke.

Drawn at 2x and downscaled to 1024x1024. Deterministic: the only
randomness is a seeded generator for soil speckle and paper grain.
"""

import math
import os
import random

from PIL import Image, ImageChops, ImageDraw

S = 2                      # supersample factor
W = 1024 * S
H = 1024 * S
INK = (58, 38, 32)         # warm near-black outline
FLOOR_Y = 690 * S

WALL_TOP = (38, 110, 116)
WALL_BOT = (84, 158, 152)
FLOOR = (238, 205, 158)
FLOOR_DARK = (222, 182, 128)
RUG = (196, 74, 66)
RUG_RING = (232, 164, 92)
SOIL = (74, 48, 34)
SOIL_LIGHT = (112, 78, 52)
POT = (196, 96, 58)
POT_DARK = (158, 70, 42)
LEAF = (52, 138, 76)
LEAF_DARK = (34, 104, 58)
CAT = (244, 150, 62)
CAT_DARK = (206, 106, 38)
CAT_CREAM = (255, 232, 196)
PINK = (244, 138, 148)


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def layer(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def paste_rot(base, sprite, cx, cy, angle):
    """Paste sprite centred at (cx, cy), rotated by angle degrees."""
    rot = sprite.rotate(angle, resample=Image.BICUBIC, expand=True)
    base.alpha_composite(rot, (round(cx - rot.width / 2),
                               round(cy - rot.height / 2)))


def pawprint(base, cx, cy, size, angle, colour):
    """One muddy pawprint: a pad ellipse plus four toe beans."""
    sp = layer(size * 2, size * 2)
    d = ImageDraw.Draw(sp)
    c = size
    # pad wide and low, toes tucked close against it, so the print
    # reads as one flattened paw mark, not a cluster of round pellets
    d.ellipse([c - size * 0.48, c - size * 0.02,
               c + size * 0.48, c + size * 0.48], fill=colour + (255,))
    for dx, dy, r in ((-0.48, -0.20, 0.17), (-0.17, -0.32, 0.19),
                      (0.17, -0.32, 0.19), (0.48, -0.20, 0.17)):
        x, y = c + dx * size, c + dy * size
        d.ellipse([x - r * size, y - r * size * 1.1,
                   x + r * size, y + r * size * 1.1],
                  fill=colour + (255,))
    paste_rot(base, sp, cx, cy, angle)


def leaf_sprite(length, width, colour):
    """A pointed leaf with a centre vein, pointing up."""
    sp = layer(width * 2, length * 2)
    d = ImageDraw.Draw(sp)
    cx, top, bot = width, length - length, length * 2 - 4
    pts = []
    for i in range(25):
        t = i / 24
        x = cx - math.sin(math.pi * t) * width * (1 - 0.25 * t)
        pts.append((x, top + t * (bot - top)))
    for i in range(24, -1, -1):
        t = i / 24
        x = cx + math.sin(math.pi * t) * width * (1 - 0.25 * t)
        pts.append((x, top + t * (bot - top)))
    d.polygon(pts, fill=colour + (255,), outline=INK + (255,), width=7)
    d.line([cx, top + 14, cx, bot - 10], fill=LEAF_DARK + (255,), width=8)
    return sp


def draw_room(img):
    d = ImageDraw.Draw(img)
    for y in range(FLOOR_Y):
        d.line([0, y, W, y], fill=lerp(WALL_TOP, WALL_BOT, y / FLOOR_Y))
    d.rectangle([0, FLOOR_Y, W, H], fill=FLOOR)
    # floor boards
    for i in range(1, 6):
        y = FLOOR_Y + i * (H - FLOOR_Y) // 6
        d.line([0, y, W, y], fill=FLOOR_DARK, width=5)
    for x in range(140 * S, W, 260 * S):
        d.line([x, FLOOR_Y, x - 90 * S, H], fill=FLOOR_DARK, width=5)
    # skirting board + a soft pool of light behind the cat
    d.rectangle([0, FLOOR_Y - 26 * S, W, FLOOR_Y], fill=(246, 238, 220))
    d.line([0, FLOOR_Y - 26 * S, W, FLOOR_Y - 26 * S], fill=INK, width=6)
    glow = layer(W, H)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([520 * S, 60 * S, 1010 * S, 720 * S], fill=(255, 240, 190, 70))
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img)
    # wall left blank on purpose: the toppled plant is the one clue,
    # and nothing else up there may compete with it
    # rug the cat has chosen for its alibi, clear of the soil spill
    d.ellipse([545 * S, 742 * S, 1005 * S, 992 * S], fill=RUG,
              outline=INK, width=8)
    d.ellipse([585 * S, 772 * S, 965 * S, 964 * S], outline=RUG_RING, width=14)


def soil_clump(d, cx, cy, r, seed_pts):
    """One irregular clod of soil: a jagged, lopsided polygon with a
    paler crumb or two, never a neat round pellet."""
    pts = [(cx + dx * r, cy + dy * r) for dx, dy in seed_pts]
    d.polygon([(x * S, y * S) for x, y in pts], fill=SOIL,
              outline=INK, width=5)
    # a broken-off crumb beside the main lump, same jagged language
    crumb = [(cx + r * 1.15 + dx * r * 0.38, cy + r * 0.45 + dy * r * 0.38)
             for dx, dy in seed_pts[::2]]
    d.polygon([(x * S, y * S) for x, y in crumb], fill=SOIL_LIGHT,
              outline=INK, width=4)
    for fx, fy in seed_pts[1::3]:
        x, y = (cx + fx * r * 0.55) * S, (cy + fy * r * 0.55) * S
        d.ellipse([x - 3 * S, y - 2 * S, x + 3 * S, y + 2 * S],
                  fill=(140, 104, 70))


def draw_plant(img, rng):
    d = ImageDraw.Draw(img)
    # spilled soil pooled under the pot, stopping short of the rug so
    # the pawprint trail has open floor to cross
    d.ellipse([40 * S, 770 * S, 500 * S, 950 * S], fill=SOIL)
    d.ellipse([280 * S, 810 * S, 545 * S, 925 * S], fill=SOIL)
    for _ in range(900):
        x = rng.gauss(270 * S, 135 * S)
        y = rng.gauss(860 * S, 46 * S)
        r = rng.uniform(2, 7) * S / 2
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=rng.choice([SOIL_LIGHT, (52, 34, 24), (140, 104, 70)]))
    # broad leaves splayed out of the pot mouth, centres pushed clear
    # of the rim so the whole leaf shows against wall and floor
    for cx, cy, ang, ln, wd, col in (
            (150, 545, 28, 360, 78, LEAF),
            (98, 668, 72, 340, 84, LEAF_DARK),
            (118, 852, 118, 310, 74, LEAF),
            (238, 520, -6, 300, 64, LEAF_DARK),
            (300, 612, 44, 280, 58, LEAF)):
        paste_rot(img, leaf_sprite(ln * S // 2, wd * S // 2, col),
                  cx * S, cy * S, ang)
    d = ImageDraw.Draw(img)
    # the pot on its side: body tapering right, fat rim at the mouth
    d.polygon([(150 * S, 640 * S), (430 * S, 700 * S),
               (430 * S, 880 * S), (150 * S, 940 * S)],
              fill=POT, outline=INK, width=9)
    d.polygon([(150 * S, 640 * S), (250 * S, 662 * S),
               (250 * S, 918 * S), (150 * S, 940 * S)], fill=POT_DARK)
    d.ellipse([96 * S, 612 * S, 212 * S, 968 * S], fill=POT_DARK,
              outline=INK, width=9)
    d.ellipse([118 * S, 648 * S, 196 * S, 932 * S], fill=SOIL)
    # a painted stripe so the pot reads as a pot, not a bucket
    d.line([330 * S, 686 * S, 330 * S, 894 * S], fill=(246, 214, 160), width=16)
    # stray soil clods flung clear of the spill onto open floor:
    # jagged, uneven lumps, each a different lopsided shape
    soil_clump(d, 474, 766, 15,
               [(-1.0, -0.25), (-0.55, -0.75), (0.05, -0.55),
                (0.55, -0.85), (1.0, -0.2), (0.75, 0.45),
                (0.2, 0.7), (-0.45, 0.55), (-0.9, 0.35)])
    soil_clump(d, 358, 970, 17,
               [(-0.9, 0.1), (-0.4, -0.7), (0.35, -0.45),
                (0.95, -0.65), (0.8, 0.3), (0.25, 0.75),
                (-0.5, 0.6)])
    soil_clump(d, 262, 976, 13,
               [(-1.0, -0.45), (-0.3, -0.8), (0.45, -0.6),
                (1.0, 0.05), (0.55, 0.65), (-0.15, 0.5),
                (-0.7, 0.7)])


def draw_trail(img):
    # the smoking gun: big prints stepping out of the soil, across
    # the foreground floor and onto the rug, ending under the muddy
    # paw. Drawn after the cat so no haunch or tail swallows them.
    steps = [(452, 946, -58), (540, 968, -34), (628, 950, -56)]
    for x, y, ang in steps:
        pawprint(img, x * S, y * S, 40 * S, ang, (52, 34, 24))


def draw_cat(img):
    d = ImageDraw.Draw(img)
    cx = 770 * S
    # tail curled primly around the base, striped tip at the front
    d.arc([cx - 235 * S, 800 * S, cx + 235 * S, 985 * S],
          start=15, end=195, fill=CAT_DARK, width=52 * S // 2)
    d.arc([cx - 235 * S, 800 * S, cx + 235 * S, 985 * S],
          start=15, end=195, fill=CAT, width=40 * S // 2)
    for a in (38, 66, 94):
        x = cx + 235 * S * math.cos(math.radians(a + 90))
        y = 892 * S + 92 * S * math.sin(math.radians(a + 90))
        d.ellipse([x - 13 * S, y - 13 * S, x + 13 * S, y + 13 * S],
                  fill=CAT_DARK)
    # sitting body: a neat pear, chest cream
    d.ellipse([cx - 185 * S, 470 * S, cx + 185 * S, 940 * S],
              fill=CAT, outline=INK, width=10)
    d.ellipse([cx - 105 * S, 560 * S, cx + 105 * S, 905 * S], fill=CAT_CREAM)
    # haunches
    for side in (-1, 1):
        d.ellipse([cx + side * 185 * S - 78 * S, 740 * S,
                   cx + side * 185 * S + 78 * S, 935 * S],
                  fill=CAT, outline=INK, width=9)
        for i in range(3):
            y = (790 + i * 42) * S
            d.arc([cx + side * 185 * S - 62 * S, y - 26 * S,
                   cx + side * 185 * S + 62 * S, y + 26 * S],
                  start=20, end=160, fill=CAT_DARK, width=11)
    # front legs pressed together, statue-straight
    for side in (-1, 1):
        x0 = cx + (side * 62 - 34) * S
        d.rounded_rectangle([x0, 640 * S, x0 + 68 * S, 920 * S],
                            radius=30 * S, fill=CAT, outline=INK, width=9)
    # paws side by side: the left one is a dirty ORANGE paw (orange
    # fur still showing between brown mud patches), the right spotless
    d.ellipse([cx - 112 * S, 892 * S, cx - 6 * S, 952 * S],
              fill=CAT, outline=INK, width=9)
    # mud patches smeared over the orange, kept inside the paw shape:
    # a heavy smear across the toes, lighter dabs behind it
    mud = layer(120 * S, 72 * S)
    md = ImageDraw.Draw(mud)
    for pts, col in (
            # orange stays the paw's main colour: mud is separate
            # patches with orange showing between them, heaviest
            # around the toes where it stepped in the soil
            ([(14, 52), (24, 42), (38, 46), (36, 60), (20, 63)],
             SOIL),
            ([(48, 50), (58, 41), (70, 47), (66, 61), (52, 62)],
             SOIL_LIGHT),
            ([(80, 51), (92, 43), (103, 50), (98, 62), (84, 62)],
             SOIL),
            ([(17, 27), (28, 19), (37, 26), (31, 35), (20, 34)],
             SOIL_LIGHT),
            ([(81, 21), (93, 16), (100, 25), (91, 32), (82, 29)],
             SOIL),
            ([(54, 28), (63, 25), (66, 33), (57, 36)],
             SOIL_LIGHT)):
        md.polygon([(x * S, y * S) for x, y in pts], fill=col + (255,))
    # clip the mud to the paw ellipse so nothing spills onto the rug
    mask = layer(120 * S, 72 * S)
    ImageDraw.Draw(mask).ellipse([6 * S, 6 * S, 112 * S, 66 * S],
                                 fill=(255, 255, 255, 255))
    # multiply, not replace: replacing would make the transparent
    # parts of the mud layer opaque black inside the paw
    mud.putalpha(ImageChops.multiply(mud.split()[3], mask.split()[3]))
    img.alpha_composite(mud, (cx - 118 * S, 886 * S))
    d = ImageDraw.Draw(img)
    # paw outline redrawn over the mud, then the clean paw
    d.ellipse([cx - 112 * S, 892 * S, cx - 6 * S, 952 * S],
              outline=INK, width=9)
    d.ellipse([cx + 6 * S, 892 * S, cx + 112 * S, 952 * S],
              fill=CAT_CREAM, outline=INK, width=9)
    # toe lines on BOTH paws, drawn last so the muddy toes stay legible
    for side in (-1, 1):
        for i in (-1, 0, 1):
            x = cx + side * 59 * S + i * 26 * S
            d.line([x, 900 * S, x, 930 * S], fill=INK, width=7)
    # mud spatter up the guilty leg: irregular smears, not dots
    for pts in (((-86, 868), (-70, 850), (-54, 858), (-58, 874),
                 (-76, 878)),
                ((-52, 842), (-40, 830), (-30, 840), (-38, 850),
                 (-50, 850)),
                ((-92, 824), (-82, 814), (-72, 822), (-78, 832),
                 (-90, 832))):
        d.polygon([((cx // S + x) * S, y * S) for x, y in pts], fill=SOIL)

    # ears, pricked and blameless
    for side in (-1, 1):
        tip = (cx + side * 150 * S, 118 * S)
        base_a = (cx + side * 62 * S, 268 * S)
        base_b = (cx + side * 196 * S, 300 * S)
        d.polygon([tip, base_a, base_b], fill=CAT, outline=INK, width=10)
        inner = [(cx + side * 140 * S, 168 * S),
                 (cx + side * 96 * S, 262 * S),
                 (cx + side * 168 * S, 282 * S)]
        d.polygon(inner, fill=PINK)
    # head
    d.ellipse([cx - 205 * S, 205 * S, cx + 205 * S, 545 * S],
              fill=CAT, outline=INK, width=10)
    d.ellipse([cx - 118 * S, 380 * S, cx + 118 * S, 540 * S], fill=CAT_CREAM)
    # forehead stripes
    for dx in (-64, 0, 64):
        d.line([cx + dx * S, 232 * S, cx + dx * S, 292 * S],
               fill=CAT_DARK, width=15)
    # cheek stripes
    for side in (-1, 1):
        for i, dy in enumerate((360, 402)):
            d.line([cx + side * 196 * S, dy * S,
                    cx + side * (150 - i * 12) * S, (dy + 14) * S],
                   fill=CAT_DARK, width=12)
    # the leaf it does not know it is wearing
    paste_rot(img, leaf_sprite(105 * S // 2, 40 * S // 2, LEAF),
              cx + 26 * S, 168 * S, -32)
    d = ImageDraw.Draw(img)
    # wide innocent eyes, pupils rolled up and away from the evidence
    for side in (-1, 1):
        ex = cx + side * 88 * S
        d.ellipse([ex - 52 * S, 318 * S, ex + 52 * S, 428 * S],
                  fill=(255, 255, 255), outline=INK, width=8)
        d.ellipse([ex - 30 * S, 322 * S, ex + 30 * S, 382 * S],
                  fill=(46, 130, 84), outline=INK, width=6)
        d.ellipse([ex - 15 * S, 326 * S, ex + 15 * S, 366 * S], fill=INK)
        d.ellipse([ex - 20 * S, 330 * S, ex - 2 * S, 348 * S],
                  fill=(255, 255, 255))
        # raised brows: who, me?
        d.arc([ex - 58 * S, 272 * S, ex + 58 * S, 332 * S],
              start=195, end=345, fill=INK, width=10)
    # tiny nose and a small, composed mouth
    d.polygon([(cx - 22 * S, 442 * S), (cx + 22 * S, 442 * S),
               (cx, 466 * S)], fill=PINK, outline=INK, width=6)
    d.arc([cx - 44 * S, 452 * S, cx, 496 * S], start=15, end=150,
          fill=INK, width=8)
    d.arc([cx, 452 * S, cx + 44 * S, 496 * S], start=30, end=165,
          fill=INK, width=8)
    # blush and whiskers
    for side in (-1, 1):
        bx = cx + side * 148 * S
        d.ellipse([bx - 34 * S, 440 * S, bx + 34 * S, 478 * S],
                  fill=(250, 170, 150))
        for i, dy in enumerate((-16, 4, 24)):
            d.line([cx + side * 70 * S, (452 + dy) * S,
                    cx + side * 215 * S, (438 + dy * 2) * S],
                   fill=(255, 250, 240), width=7)


def grain(img, rng):
    """Deterministic paper grain so flat shapes keep some tooth."""
    noise = Image.new("L", (W // 4, H // 4))
    noise.putdata([rng.randrange(256) for _ in range(noise.width * noise.height)])
    noise = noise.resize((W, H), Image.BILINEAR)
    shade = Image.merge("RGBA", (noise, noise, noise,
                                 Image.new("L", (W, H), 4)))
    img.alpha_composite(shade)


def main():
    rng = random.Random(12088)
    img = Image.new("RGBA", (W, H), WALL_TOP + (255,))
    draw_room(img)
    draw_plant(img, rng)
    draw_cat(img)
    draw_trail(img)
    grain(img, rng)
    out = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    dest_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(dest_dir, exist_ok=True)
    out.save(os.path.join(dest_dir, "entry.png"), optimize=True)


if __name__ == "__main__":
    main()
