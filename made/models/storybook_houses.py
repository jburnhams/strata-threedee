"""Fuller versions of `house`, `cottage` and `cabin`, for a game that shows them close: the same shapes, sizes and
colours, with lapped roofs, framed windows and the rest of what a house has."""

import math
import random

from kc_nature import BROWN, DBROWN, DGREEN, LBROWN, LWATER, RED, STONE, WHITE, YELLOW, gable, window
from kit import ball, box, cyl, mesh, model, torus
from mathutils import Vector
from place_1 import GLASS, block
from place_1 import gable as front_gable


def lapped(eave, ridge, along, length, colours, rows, lift, thick):
    """Rows of tiles up one slope, each overlapping the one below: from the middle of the `eave` to the middle of the
    `ridge`, `length` wide along the unit vector `along`."""
    eave, ridge, along = Vector(eave), Vector(ridge), Vector(along)
    up = ridge - eave
    out = along.cross(up).normalized()
    if out.z < 0:
        out = -out
    half = along * (length / 2)
    for i in range(rows):
        low = eave + up * (i / rows) + out * lift
        high = eave + up * ((i + 1.25) / rows if i < rows - 1 else 1.0) + out * (lift * 0.3)
        v = [low - half, low + half, high + half, high - half]
        v += [p - out * thick for p in v]
        faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        mesh([tuple(p) for p in v], faces, colours[i % len(colours)])


def stones(x0, x1, y0, y1, height, step, colours=("#9aa0a6", "#8a9096", "#b0b5ba"), z=0.0):
    """A footing of stones round the walls."""
    r = random.Random(7)
    for y in (y0, y1):
        n = max(1, round((x1 - x0) / step))
        for i in range(n):
            box(((x1 - x0) / n * 0.96, step * 0.45, height * r.uniform(0.8, 1.1)),
                (x0 + (i + 0.5) * (x1 - x0) / n, y, z + height / 2), r.choice(colours), bevel=height * 0.18)
    for x in (x0, x1):
        n = max(1, round((y1 - y0) / step))
        for i in range(n):
            box((step * 0.45, (y1 - y0) / n * 0.96, height * r.uniform(0.8, 1.1)),
                (x, y0 + (i + 0.5) * (y1 - y0) / n, z + height / 2), r.choice(colours), bevel=height * 0.18)


def flower_box(x, y, z, w, seed):
    box((w, w * 0.2, w * 0.16), (x, y, z), "#8d5a3b", bevel=w * 0.03)
    r = random.Random(seed)
    for i in range(6):
        px = x + w * (i / 5 - 0.5) * 0.86
        ball(w * 0.09, (px, y, z + w * 0.1), DGREEN, sides=8)
        ball(w * 0.065, (px, y - w * 0.05, z + w * 0.17), r.choice([RED, YELLOW, "#f06292", "#ffffff"]), sides=8)


@model("house", "storybook")
def house():
    wall, roof, roof2, trim = "#f7ecd9", "#e8622c", "#d4541f", "#fffaf0"
    block(-3, 3, -2.5, 2.5, 0, 3.4, wall)
    front_gable(6, 5, 2.7, (0, 0, 3.4), roof, wall)
    stones(-3, 3, -2.5, 2.5, 0.45, 0.85)
    slope = math.atan2(2.7, 3)
    half = math.hypot(3, 2.7) * 0.55
    for s in (-1, 1):
        centre = Vector((s * 1.572, 0, 3.4 + 2.7 * 0.476 + 0.108))
        down = Vector((s * math.cos(slope), 0, -math.sin(slope)))
        lapped(centre + down * half, centre - down * half, (0, 1, 0), 5.66, (roof, roof2), 9, 0.2, 0.14)
        for y in (-2.86, 2.86):  # barge boards along the gables
            box((half * 2, 0.12, 0.2), (centre.x, y, centre.z), trim, rot=(0, s * math.degrees(slope), 0))
    cyl(0.17, 5.75, (0, 0, 6.3), "#c4481a", axis="y", sides=12)  # the ridge
    # Chimney, with its cap and pots.
    block(-2.2, -1.4, 0.4, 1.2, 3.4, 6.0, "#a85a32")
    for i in range(6):
        block(-2.23, -1.37, 0.37, 1.23, 4.3 + i * 0.3, 4.34 + i * 0.3, "#8a4626")
    block(-2.32, -1.28, 0.28, 1.32, 6.0, 6.2, "#9aa0a6")
    for x in (-2.0, -1.6):
        cyl(0.14, 0.4, (x, 0.8, 6.35), "#c46a35", r2=0.11, sides=12)
    # The door, in its frame, with panels, a knob and a little roof.
    box((1.46, 0.14, 2.46), (0, -2.52, 1.23), trim, bevel=0.04)
    box((1.2, 0.16, 2.3), (0, -2.56, 1.15), "#c46a35")
    for x in (-0.28, 0.28):
        for z, h in ((0.55, 0.65), (1.45, 0.8)):
            box((0.4, 0.06, h), (x, -2.65, z), "#a9561f", bevel=0.04)
    ball(0.085, (0.38, -2.7, 1.1), "#e8b931", sides=10)
    front_gable(1.9, 0.8, 0.55, (0, -2.9, 2.55), roof, wall)
    block(-1.0, 1.0, -3.3, -2.4, 0, 0.2, "#9aa0a6")
    block(-0.8, 0.8, -3.65, -3.25, 0, 0.1, "#b0b5ba")
    for dx in (-1.9, 1.9):
        box((1.42, 0.14, 1.42), (dx, -2.5, 1.9), trim, bevel=0.04)
        for px in (-0.29, 0.29):
            box((0.45, 0.14, 1.0), (dx + px, -2.57, 1.9), GLASS)
            box((0.45, 0.04, 0.07), (dx + px, -2.65, 1.9), trim)
        box((1.56, 0.3, 0.12), (dx, -2.6, 1.17), trim, bevel=0.03)
        flower_box(dx, -2.75, 0.98, 1.3, int(dx * 10) + 30)
    cyl(0.45, 0.14, (0, -2.5, 4.4), GLASS, axis="y", sides=24)
    torus(0.47, 0.09, (0, -2.58, 4.4), trim, axis="y")
    box((0.9, 0.05, 0.06), (0, -2.6, 4.4), trim)
    box((0.06, 0.05, 0.9), (0, -2.6, 4.4), trim)
    for side in (-3, 3):
        box((0.12, 1.34, 1.34), (side, 0, 1.9), trim, bevel=0.03)
        box((0.16, 1.14, 1.14), (side, 0, 1.9), GLASS)
        box((0.2, 0.07, 1.14), (side, 0, 1.9), trim)
        box((0.2, 1.14, 0.07), (side, 0, 1.9), trim)


@model("cottage", "storybook")
def cottage():
    thatch, thatch2 = "#c9a14a", "#b8903c"
    box((2.4, 1.6, 1.0), (0, 0, 0.5), WHITE)
    gable(2.4, 1.6, 1.15, 0.98, thatch, over=0.22)
    for s in (-1, 1):
        lapped((0, s * 1.02, 0.98), (0, 0, 2.13), (1, 0, 0), 2.9, (thatch, thatch2), 8, 0.065, 0.05)
    cyl(0.11, 2.94, (0, 0, 2.15), "#a9822f", axis="x", sides=10)
    for i in range(12):  # the thatcher's ties along the ridge
        torus(0.11, 0.014, (-1.32 + i * 0.24, 0, 2.15), "#7d5f22", axis="x", sides=10)
    stones(-1.2, 1.2, -0.8, 0.8, 0.14, 0.3)
    for x in (-1.2, 1.2):  # corner posts and a beam under the eaves
        for y in (-0.8, 0.8):
            box((0.09, 0.09, 1.0), (x, y, 0.5), DBROWN)
    for y in (-0.81, 0.81):
        box((2.44, 0.05, 0.08), (0, y, 0.93), DBROWN)
    box((0.3, 0.3, 1.0), (0.85, 0.2, 1.95), "#a5482f")
    for i in range(4):
        box((0.32, 0.32, 0.025), (0.85, 0.2, 1.85 + i * 0.15), "#86381f")
    box((0.4, 0.4, 0.09), (0.85, 0.2, 2.48), STONE, bevel=0.02)
    cyl(0.07, 0.16, (0.85, 0.2, 2.6), "#c46a35", r2=0.055, sides=12)
    box((0.54, 0.06, 0.8), (0, -0.8, 0.4), DBROWN, bevel=0.015)
    box((0.42, 0.08, 0.72), (0, -0.82, 0.36), "#2e7d32")
    for x in (-0.14, 0.0, 0.14):
        box((0.012, 0.02, 0.68), (x + 0.07, -0.865, 0.36), "#1f5c23")
    ball(0.03, (0.12, -0.87, 0.36), YELLOW)
    box((0.62, 0.28, 0.06), (0, -0.94, 0.03), STONE, bevel=0.015)
    for x in (-0.72, 0.72):
        window(x, -0.8, 0.55, 0.48, 0.42)
        box((0.58, 0.1, 0.05), (x, -0.83, 0.32), LBROWN, bevel=0.01)
        for s in (-1, 1):
            box((0.13, 0.05, 0.44), (x + s * 0.33, -0.82, 0.55), "#2e7d32", bevel=0.012)
        flower_box(x, -0.9, 0.25, 0.5, int(x * 100) + 90)
    for x in (-1.21, 1.21):
        box((0.05, 0.46, 0.42), (x, 0, 0.55), WHITE)
        box((0.07, 0.36, 0.32), (x, 0, 0.55), LWATER)
        box((0.09, 0.03, 0.32), (x, 0, 0.55), WHITE)
    r = random.Random(2)
    for x in (-0.33, 0.33):
        for k in range(12):
            z = 0.06 + k * 0.075
            for j in range(2):
                ball(0.05, (x + r.uniform(-0.07, 0.07), -0.83, z + j * 0.03), r.choice([DGREEN, "#3f9a43"]), sides=6)
            if k > 6:
                ball(0.038, (x + r.uniform(-0.05, 0.05), -0.89, z), "#f06292", sides=10)
    for x in (-1.05, -0.85, -0.62, 0.62, 0.85, 1.05):
        cyl(0.012, 0.25, (x, -1.0, 0.12), DGREEN)
        ball(0.055, (x, -1.0, 0.27), r.choice([RED, YELLOW, "#f06292"]), sides=10)
        ball(0.11, (x, -0.96, 0.05), "#5cab3c", sides=10)


@model("cabin", "storybook")
def cabin():
    w, d = 3.0, 2.2
    for i in range(7):
        z = 0.12 + i * 0.22
        log = [BROWN, "#9c6b42"][i % 2]
        for y in (-d / 2, d / 2):
            cyl(0.125, w + 0.35, (0, y, z), log, axis="x", sides=12)
            for x in (-1, 1):  # the sawn ends
                cyl(0.085, 0.02, (x * (w + 0.35) / 2, y, z), LBROWN, axis="x", sides=10)
                cyl(0.035, 0.03, (x * (w + 0.35) / 2, y, z), BROWN, axis="x", sides=10)
        for x in (-w / 2, w / 2):
            cyl(0.125, d + 0.35, (x, 0, z + 0.05), log, axis="y", sides=12)
            for y in (-1, 1):
                cyl(0.085, 0.02, (x, y * (d + 0.35) / 2, z + 0.05), LBROWN, axis="y", sides=14)
    for x in (-w / 2, w / 2):
        mesh([(x, -d / 2, 1.55), (x, d / 2, 1.55), (x, 0, 2.45)], [(0, 1, 2)], LBROWN)
        for k in range(-3, 4):  # boards in the gable
            top = 2.45 - abs(k) * 0.26
            box((0.04, 0.02, top - 1.58), (x * 1.01, k * 0.28, (top + 1.55) / 2), BROWN)
    a = math.atan2(0.95, d / 2 + 0.25)
    for s in (-1, 1):
        box((w + 0.5, math.hypot(0.95, d / 2 + 0.25) + 0.05, 0.1), (0, s * (d / 2 + 0.25) / 2, 1.55 + 0.95 / 2),
            "#3e5a3a", rot=(-s * math.degrees(a), 0, 0))
        lapped((0, s * (d / 2 + 0.27), 1.55), (0, 0, 2.5), (1, 0, 0), w + 0.54, ("#3e5a3a", "#355032"), 8, 0.1, 0.05)
    cyl(0.085, w + 0.6, (0, 0, 2.58), DBROWN, axis="x", sides=10)
    box((0.74, 0.08, 1.2), (-0.5, -d / 2 - 0.1, 0.6), LBROWN, bevel=0.02)
    box((0.6, 0.1, 1.1), (-0.5, -d / 2 - 0.13, 0.55), DBROWN)
    for x in (-0.68, -0.5, -0.32):
        box((0.012, 0.02, 1.05), (x + 0.09, -d / 2 - 0.19, 0.55), "#3f2816")
    for z in (0.28, 0.85):
        box((0.56, 0.03, 0.06), (-0.5, -d / 2 - 0.19, z), "#2f2f2f")
    ball(0.045, (-0.3, -d / 2 - 0.22, 0.55), YELLOW)
    box((0.9, 0.34, 0.1), (-0.5, -d / 2 - 0.28, 0.05), STONE, bevel=0.025)
    window(0.65, -d / 2 - 0.14, 0.85, 0.7, 0.6)
    box((0.82, 0.14, 0.07), (0.65, -d / 2 - 0.17, 0.51), LBROWN, bevel=0.015)
    for s in (-1, 1):
        box((0.18, 0.06, 0.62), (0.65 + s * 0.47, -d / 2 - 0.15, 0.85), "#3e5a3a", bevel=0.015)
    flower_box(0.65, -d / 2 - 0.25, 0.42, 0.72, 5)
    box((0.3, 0.3, 1.0), (0.9, 0.45, 2.2), STONE)
    r = random.Random(3)
    for i in range(14):
        z = 2.0 + (i % 7) * 0.1
        box((0.13, 0.03, 0.08), (0.9 + r.uniform(-0.07, 0.07), 0.29 if i < 7 else 0.61, z),
            r.choice(["#8a8a82", "#b4b2a8"]), bevel=0.012)
    box((0.4, 0.4, 0.08), (0.9, 0.45, 2.73), "#6f6f6a", bevel=0.02)
