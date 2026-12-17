#!/usr/bin/env python3
"""A tiny earnest robot proudly presenting a hilariously lopsided sourdough.
Pure Python standard library only: own rasterizer + hand-written PNG encoder.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024 * S
OUT_W = OUT_H = 1024
canvas = bytearray(W * H * 3)


def blend(px, py, col, a):
    if px < 0 or py < 0 or px >= W or py >= H or a <= 0:
        return
    i = (py * W + px) * 3
    if a >= 1.0:
        canvas[i] = col[0]
        canvas[i + 1] = col[1]
        canvas[i + 2] = col[2]
    else:
        ia = 1.0 - a
        canvas[i] = int(canvas[i] * ia + col[0] * a)
        canvas[i + 1] = int(canvas[i + 1] * ia + col[1] * a)
        canvas[i + 2] = int(canvas[i + 2] * ia + col[2] * a)


def rect(x0, y0, x1, y1, col, a=1.0):
    xa, xb = max(0, int(x0 * S)), min(W, int(x1 * S))
    if a >= 1.0:
        seg = bytes(col) * (xb - xa)
        for py in range(max(0, int(y0 * S)), min(H, int(y1 * S))):
            i = (py * W + xa) * 3
            canvas[i:i + len(seg)] = seg
    else:
        for py in range(int(y0 * S), int(y1 * S)):
            for px in range(int(x0 * S), int(x1 * S)):
                blend(px, py, col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0, rot=0.0):
    if rot == 0.0:
        cv = canvas
        r, g, b = col
        ia = 1.0 - a
        seg_cache = {}
        for py in range(max(0, int((cy - ry) * S)), min(H, int((cy + ry) * S) + 1)):
            dy = (py / S - cy) / ry
            if dy * dy >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            xa = max(0, int((cx - dx) * S))
            xb = min(W, int((cx + dx) * S) + 1)
            base = py * W * 3
            if a >= 1.0:
                n = xb - xa
                seg = seg_cache.get(n)
                if seg is None:
                    seg = bytes(col) * n
                    seg_cache[n] = seg
                cv[base + xa * 3:base + xb * 3] = seg
            else:
                for px in range(xa, xb):
                    i = base + px * 3
                    cv[i] = int(cv[i] * ia + r * a)
                    cv[i + 1] = int(cv[i + 1] * ia + g * a)
                    cv[i + 2] = int(cv[i + 2] * ia + b * a)
        return
    th = math.radians(rot)
    ct, st = math.cos(th), math.sin(th)
    ext = math.sqrt((rx * ct) ** 2 + (ry * st) ** 2)
    eyt = math.sqrt((rx * st) ** 2 + (ry * ct) ** 2)
    irx2, iry2 = 1.0 / (rx * rx), 1.0 / (ry * ry)
    cv = canvas
    r, g, b = col
    ia = 1.0 - a
    for py in range(max(0, int((cy - eyt) * S)), min(H, int((cy + eyt) * S) + 1)):
        dy = py / S - cy
        base = py * W * 3
        for px in range(max(0, int((cx - ext) * S)), min(W, int((cx + ext) * S) + 1)):
            dx = px / S - cx
            u = dx * ct + dy * st
            v = -dx * st + dy * ct
            if u * u * irx2 + v * v * iry2 <= 1.0:
                i = base + px * 3
                if a >= 1.0:
                    cv[i] = r
                    cv[i + 1] = g
                    cv[i + 2] = b
                else:
                    cv[i] = int(cv[i] * ia + r * a)
                    cv[i + 1] = int(cv[i + 1] * ia + g * a)
                    cv[i + 2] = int(cv[i + 2] * ia + b * a)


def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)


def capsule(x1, y1, x2, y2, r, col, a=1.0):
    vx, vy = x2 - x1, y2 - y1
    length2 = vx * vx + vy * vy or 1.0
    cv = canvas
    cr, cg, cb = col
    ia = 1.0 - a
    r2 = r * r
    for py in range(max(0, int((min(y1, y2) - r) * S)),
                    min(H, int((max(y1, y2) + r) * S) + 1)):
        y = py / S
        base = py * W * 3
        for px in range(max(0, int((min(x1, x2) - r) * S)),
                        min(W, int((max(x1, x2) + r) * S) + 1)):
            x = px / S
            t = max(0.0, min(1.0, ((x - x1) * vx + (y - y1) * vy) / length2))
            dx = x - (x1 + t * vx)
            dy = y - (y1 + t * vy)
            if dx * dx + dy * dy <= r2:
                i = base + px * 3
                if a >= 1.0:
                    cv[i] = cr
                    cv[i + 1] = cg
                    cv[i + 2] = cb
                else:
                    cv[i] = int(cv[i] * ia + cr * a)
                    cv[i + 1] = int(cv[i + 1] * ia + cg * a)
                    cv[i + 2] = int(cv[i + 2] * ia + cb * a)


def polygon(pts, col, a=1.0):
    ys = [p[1] for p in pts]
    for py in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = py / S
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) / (y2 - y1) * (x2 - x1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for px in range(int(nodes[i] * S), int(nodes[i + 1] * S) + 1):
                blend(px, py, col, a)


def rounded_rect(cx, cy, w, h, r, col, a=1.0):
    for py in range(int((cy - h / 2) * S), int((cy + h / 2) * S) + 1):
        y = abs(py / S - cy) - (h / 2 - r)
        for px in range(int((cx - w / 2) * S), int((cx + w / 2) * S) + 1):
            x = abs(px / S - cx) - (w / 2 - r)
            if max(x, y) <= 0 or (x > 0 and y > 0 and x * x + y * y <= r * r):
                blend(px, py, col, a)


def arc(cx, cy, rx, ry, start, end, width, col, a=1.0):
    steps = max(12, int(abs(end - start) * 2))
    for i in range(steps + 1):
        t = math.radians(start + (end - start) * i / steps)
        circle(cx + rx * math.cos(t), cy + ry * math.sin(t), width / 2, col, a)


def curve(p0, p1, p2, r0, r1, col, a=1.0):
    for i in range(61):
        t = i / 60
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        circle(x, y, r0 + (r1 - r0) * t, col, a)


def rot_pt(x, y, cx, cy, deg):
    th = math.radians(deg)
    dx, dy = x - cx, y - cy
    return (cx + dx * math.cos(th) - dy * math.sin(th),
            cy + dx * math.sin(th) + dy * math.cos(th))


# palette
INK = (107, 74, 53)
CREAM = (255, 246, 232)
TEAL = (87, 184, 178)
TEAL_D = (46, 128, 128)
TEAL_XD = (33, 94, 98)
PEACH_T = (255, 226, 188)
PEACH_B = (255, 199, 156)
WINDOW = (255, 244, 214)
WOOD = (176, 116, 72)
WOOD_D = (146, 90, 54)
CRUST = (217, 142, 59)
CRUST_L = (240, 178, 92)
CRUST_D = (168, 90, 31)
CRUST_XD = (128, 64, 24)
PALE = (255, 233, 190)
WHITE = (255, 255, 255)
PINK = (255, 150, 150)
DARK = (43, 33, 28)
ORANGE = (244, 140, 60)


def background():
    for py in range(H):
        t = py / H
        col = bytes(int(PEACH_T[i] + (PEACH_B[i] - PEACH_T[i]) * t) for i in range(3))
        row = py * W * 3
        canvas[row:row + W * 3] = col * W
    # arched window behind the hero, kept very quiet
    ellipse(512, 352, 330, 216, (244, 206, 164))
    rect(182, 352, 842, 720, (244, 206, 164))
    ellipse(512, 352, 312, 200, WINDOW)
    rect(200, 352, 824, 712, WINDOW)
    circle(676, 300, 54, (255, 220, 140), 0.5)
    capsule(512, 160, 512, 712, 6, (244, 206, 164), 0.55)
    capsule(205, 430, 820, 430, 6, (244, 206, 164), 0.55)
    # hanging utensils, barely-there silhouettes at the edges
    for x, flip in ((96, 1), (928, -1)):
        capsule(x, 150, x, 300, 9, (206, 158, 116), 0.42)
        ellipse(x, 348, 34, 52, (206, 158, 116), 0.42)
        ellipse(x, 348, 22, 38, (230, 188, 144), 0.42)
    # counter
    rect(0, 812, 1024, 1024, WOOD)
    rect(0, 812, 1024, 838, (198, 138, 88))
    for i, y in enumerate((880, 930, 982)):
        capsule(0, y, 1024, y + (8 if i % 2 else -6), 4, WOOD_D, 0.45)
    # wooden board under the robot
    ellipse(512, 902, 345, 58, (150, 94, 56))
    ellipse(512, 892, 345, 58, (222, 170, 112))
    arc(512, 892, 270, 40, 15, 165, 5, (190, 132, 80), 0.7)
    arc(512, 892, 190, 27, 15, 165, 5, (190, 132, 80), 0.6)


def props():
    # huge mixing bowl, left, muted so the hero pops
    ellipse(148, 872, 150, 30, (120, 72, 44), 0.28)
    ellipse(148, 790, 158, 104, (82, 132, 132))
    ellipse(148, 782, 158, 104, (104, 156, 152))
    ellipse(148, 724, 158, 44, (82, 132, 132))
    ellipse(148, 720, 142, 37, CREAM)
    ellipse(120, 712, 86, 26, WHITE)
    ellipse(185, 718, 60, 20, (246, 238, 226))
    capsule(215, 700, 300, 585, 13, (178, 134, 96), 0.85)
    ellipse(308, 572, 26, 38, (198, 152, 108), 0.85, -35)
    # flour sack, right: bulging body, folded cuff, wheat patch, all softened
    ellipse(888, 892, 118, 26, (120, 72, 44), 0.28)
    ellipse(888, 802, 98, 92, (198, 162, 120))
    ellipse(888, 796, 92, 88, (224, 190, 144))
    polygon([(818, 724), (958, 724), (940, 656), (836, 656)], (208, 172, 128))
    polygon([(830, 716), (946, 716), (936, 668), (840, 668)], (234, 204, 160))
    ellipse(888, 660, 60, 27, WHITE)
    ellipse(862, 648, 38, 21, WHITE)
    ellipse(916, 652, 32, 17, (246, 238, 226))
    rounded_rect(888, 812, 84, 76, 14, (240, 216, 180))
    capsule(888, 846, 888, 786, 5, (198, 162, 120))
    for dy in (0, 16, 32):
        capsule(888, 800 + dy, 866, 786 + dy, 5, (216, 182, 138))
        capsule(888, 800 + dy, 910, 786 + dy, 5, (216, 182, 138))


def robot():
    # legs and shoes
    capsule(462, 790, 452, 862, 26, TEAL_D)
    capsule(562, 790, 574, 862, 26, TEAL_D)
    ellipse(438, 876, 52, 24, TEAL_XD)
    ellipse(588, 876, 52, 24, TEAL_XD)
    ellipse(438, 868, 52, 22, (58, 74, 84))
    ellipse(588, 868, 52, 22, (58, 74, 84))
    # arms angled up to grip the loaf's underside, behind the loaf:
    # left arm reaches high, right arm sags under the drooping end
    for sx, hx, hy in ((392, 288, 220), (632, 712, 320)):
        capsule(sx, 612, hx, hy, 34, INK)
        capsule(sx, 612, hx, hy, 27, TEAL)
        capsule(sx, 612, (sx + hx) / 2, (612 + hy) / 2, 27, TEAL_D, 0.35)
    # body, chest puffed
    ellipse(512, 668, 162, 158, INK)
    ellipse(512, 664, 154, 150, TEAL)
    ellipse(462, 600, 92, 96, (122, 205, 198), 0.45)
    # neck ring
    rounded_rect(512, 540, 150, 42, 20, TEAL_D)
    # apron
    ellipse(512, 706, 118, 112, (238, 222, 198))
    ellipse(512, 700, 112, 106, CREAM)
    capsule(438, 612, 478, 560, 9, CREAM)
    capsule(586, 612, 546, 560, 9, CREAM)
    capsule(404, 700, 620, 700, 6, (238, 222, 198))
    # apron pocket + heart button
    circle(492, 742, 13, PINK)
    circle(512, 742, 13, PINK)
    polygon([(479, 748), (525, 748), (502, 778)], PINK)
    # big flour handprint slapped on the apron, plus a smear
    ellipse(450, 675, 33, 39, (230, 212, 186), 0.85, -18)
    ellipse(446, 670, 33, 39, WHITE, 0.9, -18)
    for dx, dy in ((-36, -48), (-13, -58), (12, -58), (34, -44)):
        capsule(446 + dx * 0.5, 646, 446 + dx, 670 + dy, 11, WHITE, 0.9)
    ellipse(528, 648, 34, 12, WHITE, 0.35, 24)
    ellipse(566, 716, 24, 10, WHITE, 0.35, -30)
    # flour dusted over both shoulders, in scruffy little clusters
    for x, y, r in ((400, 582, 14), (420, 594, 10), (388, 598, 9),
                    (626, 582, 14), (606, 594, 10), (638, 598, 9)):
        circle(x, y, r, WHITE, 0.55)
    # head
    ellipse(512, 428, 178, 158, INK)
    ellipse(512, 424, 170, 150, CREAM)
    ellipse(452, 368, 96, 78, WHITE, 0.75)
    # ear discs
    for x in (338, 686):
        circle(x, 442, 40, TEAL_D)
        circle(x, 442, 30, TEAL)
        circle(x, 442, 13, ORANGE)
    # tiny tilted chef hat, peeking out on the left
    hx, hy = 392, 300
    for dx, dy, r in ((-52, 6, 40), (0, -26, 50), (52, 4, 40), (-24, -34, 38), (28, -36, 38)):
        px, py = rot_pt(hx + dx, hy + dy, hx, hy, -18)
        circle(px, py, r + 5, (232, 220, 202))
        circle(px, py, r, WHITE)
    band = [rot_pt(hx + dx, hy + dy, hx, hy, -18)
            for dx, dy in ((-78, 26), (78, 26), (70, 62), (-70, 62))]
    polygon(band, (238, 228, 210))
    band2 = [rot_pt(hx + dx, hy + dy, hx, hy, -18)
             for dx, dy in ((-78, 26), (78, 26), (74, 48), (-74, 48))]
    polygon(band2, WHITE)
    # a scruff of flour caught on top of the head
    for x, y, r in ((592, 306, 16), (618, 318, 12), (570, 318, 10)):
        circle(x, y, r, WHITE, 0.7)
    # cheeks, one with a flour smudge
    ellipse(402, 492, 40, 26, PINK, 0.75)
    ellipse(622, 492, 40, 26, PINK, 0.75)
    ellipse(628, 478, 30, 16, WHITE, 0.8, -24)
    # earnest eyes looking up at the loaf
    for x in (448, 576):
        ellipse(x, 442, 37, 48, DARK)
        circle(x - 4, 420, 13, WHITE)
        circle(x + 13, 448, 6, WHITE)
    arc(448, 398, 42, 30, 195, 330, 10, INK)
    arc(576, 398, 42, 30, 210, 345, 10, INK)
    # proud little smile
    arc(512, 492, 42, 34, 25, 155, 11, INK)
    ellipse(512, 512, 20, 10, (244, 140, 140), 0.9)


def loaf():
    # A thick boule hoisted like a trophy but listing drunkenly: the
    # whole loaf tilts hard, its left dome ballooned high while the
    # right end is squashed flat and droops in a flap beside the ear.
    # Still deep and rounded, so it reads as bread, not a pancake.
    cx, cy, tilt = 498, 164, 14
    parts = [  # local dx, dy, rx, ry, extra rot
        (-151, -20, 170, 106, 0),     # ballooned left dome, riding high
        (35, -6, 161, 90, 0),         # tall middle
        (191, 42, 114, 58, 8),        # right shoulder squashed flat
        (276, 92, 72, 42, 38),        # drooping flap hanging low
        (-241, 22, 96, 62, -8),       # left cheek bulge
        (-40, 46, 141, 56, 0),        # belly sagging toward centre
    ]
    # soft shadow the loaf casts on the forehead below
    ellipse(520, 298, 205, 28, (150, 100, 70), 0.16)
    for layer, col, dy, grow in ((0, CRUST_XD, 6, 5), (1, CRUST, 0, 0)):
        for dx, dyy, rx, ry, extra in parts:
            px, py = rot_pt(cx + dx, cy + dyy + dy, cx, cy, tilt)
            ellipse(px, py, rx + grow, ry + grow, col, 1.0, tilt + extra)
    # darker baked underside, giving the loaf its thickness
    for dx, dyy, rx, ry, extra in parts:
        px, py = rot_pt(cx + dx, cy + dyy + 44, cx, cy, tilt)
        ellipse(px, py, rx * 0.9, ry * 0.6, CRUST_D, 0.5, tilt + extra)
    # shadowed slump on the right, bright dome on the left
    px, py = rot_pt(cx + 196, cy + 62, cx, cy, tilt)
    ellipse(px, py, 78, 52, CRUST_D, 0.45, tilt + 18)
    for dx, dyy, rx, ry, extra in parts[:2]:
        px, py = rot_pt(cx + dx - 16, cy + dyy - 34, cx, cy, tilt)
        ellipse(px, py, rx * 0.6, ry * 0.48, CRUST_L, 0.55, tilt + extra)
    px, py = rot_pt(cx - 168, cy - 80, cx, cy, tilt)
    ellipse(px, py, 74, 34, (248, 196, 116), 0.7, tilt - 14)
    # the great uneven score slash: dark cut, pale crumb, crisp raised ear
    pts = [rot_pt(cx + x, cy + y, cx, cy, tilt)
           for x, y in ((-184, -28), (-58, -100), (76, -72))]
    curve(pts[0], pts[1], pts[2], 13, 6, CRUST_D, 0.9)
    pts = [rot_pt(cx + x, cy + y, cx, cy, tilt)
           for x, y in ((-180, -20), (-56, -90), (72, -64))]
    curve(pts[0], pts[1], pts[2], 8, 4, (248, 220, 168))
    pts = [rot_pt(cx + x, cy + y, cx, cy, tilt)
           for x, y in ((-186, -44), (-62, -114), (70, -86))]
    curve(pts[0], pts[1], pts[2], 7, 3, CRUST_XD, 0.85)
    pts = [rot_pt(cx + x, cy + y, cx, cy, tilt)
           for x, y in ((-188, -52), (-66, -122), (64, -94))]
    curve(pts[0], pts[1], pts[2], 4, 2, (252, 214, 150), 0.9)
    # a few toasted spots and air holes low on the front
    for dx, dy, rx, ry in ((-176, 58, 24, 13), (-38, 72, 19, 10),
                           (96, 66, 21, 11)):
        px, py = rot_pt(cx + dx, cy + dy, cx, cy, tilt)
        ellipse(px, py, rx, ry, CRUST_XD, 0.5, tilt)
        px, py = rot_pt(cx + dx, cy + dy + 3, cx, cy, tilt)
        ellipse(px, py, rx * 0.7, ry * 0.58, CRUST_D, 0.6, tilt)
        px, py = rot_pt(cx + dx - 2, cy + dy - ry + 3, cx, cy, tilt)
        ellipse(px, py, rx * 0.68, 5, (248, 206, 148), 0.8, tilt)
    # flour dusting settled on top: soft wash, then a sparse speckle
    for dx, dy, rx, ry in ((-172, -88, 60, 17), (-44, -104, 68, 17),
                           (74, -74, 50, 14), (168, -30, 36, 11)):
        px, py = rot_pt(cx + dx, cy + dy, cx, cy, tilt)
        ellipse(px, py, rx, ry, (255, 248, 234), 0.2, tilt - 6)
    seed = 987654
    for _ in range(64):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        dx = -248 + seed % 460
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        dy = -122 + seed % 52 + abs(dx + 40) // 7
        px, py = rot_pt(cx + dx, cy + dy, cx, cy, tilt)
        circle(px, py, 2 + seed % 5, WHITE, 0.65)


def flour_and_hands():
    # flour ON the robot: forehead, cheek, ear discs, both arms
    for x, y, r in ((606, 326, 15), (632, 338, 11), (584, 338, 9)):
        circle(x, y, r, WHITE, 0.65)
    ellipse(632, 480, 34, 17, WHITE, 0.85, -22)
    ellipse(392, 472, 30, 15, WHITE, 0.7, 20)
    ellipse(512, 300, 52, 18, WHITE, 0.55, -6)
    ellipse(452, 322, 34, 13, WHITE, 0.5, 14)
    circle(338, 424, 14, WHITE, 0.5)
    circle(686, 424, 14, WHITE, 0.5)
    for x, y, r in ((326, 272, 12), (334, 298, 10), (338, 352, 9),
                    (686, 372, 12), (678, 396, 10), (690, 352, 8),
                    (358, 420, 9), (670, 420, 9)):
        circle(x, y, r, WHITE, 0.55)
    # hands visibly gripping the loaf's underside, fingers curled up
    # over the front crust, floury palms: left hand high under the
    # ballooned dome, right hand low, straining under the droop
    for x, y, lean in ((288, 222, -1), (712, 322, 1)):
        circle(x, y, 37, INK)
        circle(x, y, 31, CREAM)
        for dx in (-18, 0, 18):
            capsule(x + dx, y - 8, x + dx * 1.15 + lean * 3, y - 33, 11, INK)
            capsule(x + dx, y - 8, x + dx * 1.15 + lean * 3, y - 33, 8, CREAM)
        capsule(x - lean * 26, y + 14, x - lean * 44, y - 12, 10, INK)
        capsule(x - lean * 26, y + 14, x - lean * 44, y - 12, 7, CREAM)
        ellipse(x - 6, y + 8, 22, 15, WHITE, 0.95)
        ellipse(x + 12, y - 14, 13, 9, WHITE, 0.8)
        # one small flour puff escaping at each grip
        for dx, dy, r in ((-52, -18, 15), (-70, 6, 11), (50, -26, 12)):
            circle(x + lean * dx, y + dy, r, WHITE, 0.32)
    # tiny chef hat clear below the loaf, tilted with effort
    hx, hy = 386, 340
    for dx, dy, r in ((-40, 4, 32), (0, -20, 40), (40, 2, 32), (-18, -26, 30), (22, -28, 30)):
        px, py = rot_pt(hx + dx, hy + dy, hx, hy, -20)
        circle(px, py, r + 4, (206, 192, 172))
        circle(px, py, r, WHITE)
    band = [rot_pt(hx + dx, hy + dy, hx, hy, -20)
            for dx, dy in ((-62, 20), (62, 20), (56, 50), (-56, 50))]
    polygon(band, (238, 228, 210))
    band2 = [rot_pt(hx + dx, hy + dy, hx, hy, -20)
             for dx, dy in ((-62, 20), (62, 20), (59, 38), (-59, 38))]
    polygon(band2, WHITE)
    ellipse(hx - 18, hy - 30, 30, 14, (246, 238, 226), 0.9, -20)
    # flour puffs at the feet and dusting on the shoes
    ellipse(512, 892, 235, 30, WHITE, 0.55)
    for x, y, r in ((376, 894, 46), (452, 906, 38), (586, 906, 40),
                    (662, 892, 36)):
        ellipse(x, y, r, r * 0.42, WHITE, 0.9)
    ellipse(432, 862, 34, 12, WHITE, 0.75, -8)
    ellipse(592, 862, 34, 12, WHITE, 0.75, 8)
    # flour everywhere: a proper baking disaster, still hanging in
    # the air. Specks cluster thickest around the loaf and the grips,
    # then thin out down past the robot toward the counter.
    seed = 1234567

    def rnd(n):
        nonlocal seed
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        return seed % n

    for _ in range(110):  # dense cloud around the loaf
        x = 150 + rnd(730)
        y = 14 + rnd(360)
        # keep the face itself readable through the cloud
        if 360 < x < 664 and 300 < y < 560:
            continue
        circle(x, y, 2 + rnd(5), WHITE, 0.55 + rnd(40) / 100)
    for _ in range(56):  # sparser fallout around the body and props
        x = 60 + rnd(904)
        y = 380 + rnd(430)
        if 380 < x < 644 and y < 580:
            continue
        circle(x, y, 2 + rnd(4), WHITE, 0.4 + rnd(35) / 100)
    # little puffs bursting off both grips and the droop's tip
    for x, y, r in ((258, 176, 17), (238, 208, 12), (288, 148, 11),
                    (748, 272, 16), (770, 306, 12), (726, 238, 10),
                    (712, 362, 13), (736, 388, 9)):
        circle(x, y, r, WHITE, 0.35)


def downsample():
    out = bytearray(OUT_W * OUT_H * 3)
    for y in range(OUT_H):
        for x in range(OUT_W):
            i = (y * OUT_W + x) * 3
            for c in range(3):
                total = 0
                for dy in range(S):
                    base = ((y * S + dy) * W + x * S) * 3 + c
                    for dx in range(S):
                        total += canvas[base + dx * 3]
                out[i + c] = total // (S * S)
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * OUT_W * 3:(y + 1) * OUT_W * 3]
                   for y in range(OUT_H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", OUT_W, OUT_H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    background()
    props()
    robot()
    loaf()
    flour_and_hands()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
