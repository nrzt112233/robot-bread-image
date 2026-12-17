#!/usr/bin/env python3
"""One Image: A Friendly Robot Trying to Bake Bread.

A tiny, earnest kitchen robot dusted in flour proudly holds a hilariously
lopsided sourdough loaf overhead. Pure standard library: a small scanline
vector renderer draws the scene and a hand-rolled PNG encoder writes it.

Run:  python3 -P -s main.py        (the grader runs exactly this)
Out:  /output/entry.png (falls back to ./entry.png when /output is missing)

The picture is fully deterministic: fixed geometry, a fixed-seed LCG for the
flour speckles, no clock, no randomness, no network, no input files.
Square 1024x1024, well under the 1 MiB gate.
"""

import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
WALL_TOP = (250, 232, 196)
WALL_BOT = (243, 205, 150)
HALO = (252, 240, 210)
SHELF = (150, 104, 62)
JAR_SAGE = (168, 178, 138)
JAR_TERRA = (198, 128, 92)
COUNTER_TOP = (176, 123, 79)
COUNTER_FRONT = (138, 90, 51)
COUNTER_LINE = (118, 76, 42)
SACK = (233, 220, 196)
SACK_SHADE = (208, 190, 158)
BOWL = (63, 167, 160)
BOWL_DARK = (43, 130, 124)
DOUGH = (240, 214, 170)
SPOON = (150, 104, 62)
SHADOW = (90, 55, 30)
ROBOT = (253, 246, 236)
ROBOT_SHADE = (232, 214, 190)
ROBOT_LINE = (196, 168, 132)
TEAL = (63, 167, 160)
TEAL_DARK = (43, 130, 124)
CORAL = (232, 106, 90)
CORAL_DARK = (198, 82, 66)
EYE = (43, 38, 34)
CHEEK = (242, 158, 146)
MOUTH = (107, 58, 42)
TONGUE = (232, 122, 107)
HAT = (255, 253, 248)
HAT_SHADE = (228, 222, 210)
LOAF_LINE = (122, 72, 29)
LOAF = (201, 123, 46)
LOAF_LIGHT = (232, 176, 92)
LOAF_DARK = (154, 90, 29)
FLOUR = (255, 255, 255)
CRUMB = (150, 92, 40)

# ------------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def _off(x, y):
    return (y * W + x) * 3


def put(x, y, c):
    """One opaque pixel (clipped)."""
    if 0 <= x < W and 0 <= y < H:
        o = _off(x, y)
        buf[o] = c[0]
        buf[o + 1] = c[1]
        buf[o + 2] = c[2]


def blend(x, y, c, a):
    """One pixel blended over the canvas; a is 0..255."""
    if 0 <= x < W and 0 <= y < H and a > 0:
        o = _off(x, y)
        if a >= 255:
            buf[o] = c[0]
            buf[o + 1] = c[1]
            buf[o + 2] = c[2]
        else:
            inv = 255 - a
            buf[o] = (c[0] * a + buf[o] * inv) // 255
            buf[o + 1] = (c[1] * a + buf[o + 1] * inv) // 255
            buf[o + 2] = (c[2] * a + buf[o + 2] * inv) // 255


def hline(y, x0, x1, c):
    """Fast opaque horizontal span (clipped)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W, int(x1))
    if x1 <= x0:
        return
    o = y * W * 3 + x0 * 3
    buf[o:o + (x1 - x0) * 3] = bytes(c) * (x1 - x0)


def vgrad(y0, y1, top, bot):
    """Vertical gradient band, one row per colour step."""
    for y in range(max(0, y0), min(H, y1)):
        t = (y - y0) / max(1, y1 - y0 - 1)
        c = (round(top[0] + (bot[0] - top[0]) * t),
             round(top[1] + (bot[1] - top[1]) * t),
             round(top[2] + (bot[2] - top[2]) * t))
        hline(y, 0, W, c)


def ellipse(cx, cy, rx, ry, c, alpha=255):
    """Filled ellipse with soft (coverage) edge pixels."""
    if rx <= 0 or ry <= 0:
        return
    for dy in range(-ry, ry + 1):
        y = cy + dy
        if y < 0 or y >= H:
            continue
        t = dy / ry
        dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
        fx0, fx1 = cx - dx, cx + dx
        ix0, ix1 = math.ceil(fx0), math.floor(fx1)
        if alpha >= 255:
            hline(y, ix0, ix1 + 1, c)
            blend(int(math.floor(fx0)), y, c,
                  int((math.floor(fx0) + 1 - fx0) * 255))
            blend(int(math.floor(fx1)) + 1, y, c,
                  int((fx1 - math.floor(fx1)) * 255))
        else:
            for x in range(max(0, ix0), min(W, ix1 + 1)):
                blend(x, y, c, alpha)


def circle(cx, cy, r, c, alpha=255):
    ellipse(cx, cy, r, r, c, alpha)


def rrect(x0, y0, x1, y1, r, c, alpha=255):
    """Filled rounded rectangle (r = corner radius)."""
    r = max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
    for y in range(y0, y1):
        if y < 0 or y >= H:
            continue
        if y < y0 + r:
            dy = y - (y0 + r)
            dx = r * math.sqrt(max(0.0, 1.0 - (dy / r) ** 2)) if r else 0
            xa, xb = (x0 + r) - dx, (x1 - r) + dx
        elif y >= y1 - r:
            dy = y - (y1 - r)
            dx = r * math.sqrt(max(0.0, 1.0 - (dy / r) ** 2)) if r else 0
            xa, xb = (x0 + r) - dx, (x1 - r) + dx
        else:
            xa, xb = x0, x1
        if alpha >= 255:
            hline(y, math.ceil(xa), math.floor(xb) + 1, c)
        else:
            for x in range(max(0, math.ceil(xa)), min(W, math.floor(xb) + 1)):
                blend(x, y, c, alpha)


def poly(points, c):
    """Filled polygon (scanline, with soft edge pixels)."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y_lo, y_hi = max(0, math.ceil(min(ys))), min(H - 1, math.floor(max(ys)))
    n = len(points)
    for y in range(y_lo, y_hi + 1):
        xs = []
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y + 0.5 - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            fx0, fx1 = xs[k], xs[k + 1]
            hline(y, math.ceil(fx0), math.floor(fx1) + 1, c)
            blend(int(math.floor(fx0)), y, c,
                  int((math.floor(fx0) + 1 - fx0) * 255))
            blend(int(math.floor(fx1)) + 1, y, c,
                  int((fx1 - math.floor(fx1)) * 255))


def thick_line(x0, y0, x1, y1, w, c):
    """A thick line drawn as a quad (rounded ends via circles)."""
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2.0, dx / ln * w / 2.0
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
          (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)
    circle(int(round(x0)), int(round(y0)), int(w / 2), c)
    circle(int(round(x1)), int(round(y1)), int(w / 2), c)


def arc_stroke(cx, cy, rx, ry, a0, a1, w, c, steps=24):
    """Thick arc (angles in radians, 0 = east, positive = clockwise/down)."""
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, c)


def ring_ellipse(cx, cy, rx, ry, t, c):
    """Ellipse outline of thickness t (per-row outer minus inner spans)."""
    for dy in range(-ry, ry + 1):
        y = cy + dy
        if y < 0 or y >= H:
            continue
        tt = dy / ry
        dxo = rx * math.sqrt(max(0.0, 1.0 - tt * tt))
        ix = ry - t
        if abs(dy) < ix:
            ti = dy / ix
            dxi = (rx - t) * math.sqrt(max(0.0, 1.0 - ti * ti))
            hline(y, math.ceil(cx - dxo), math.floor(cx - dxi) + 1, c)
            hline(y, math.ceil(cx + dxi), math.floor(cx + dxo) + 1, c)
        else:
            hline(y, math.ceil(cx - dxo), math.floor(cx + dxo) + 1, c)


# ------------------------------------------------------- deterministic speckles
_seed = 1234567


def rnd():
    global _seed
    _seed = (_seed * 1103515245 + 12345) & 0x7FFFFFFF
    return _seed / 0x7FFFFFFF


def speckles(cx, cy, rx, ry, n, rmin, rmax, c, amin, amax):
    """Flour dust: n deterministic dots inside an ellipse."""
    for _ in range(n):
        a = rnd() * 2 * math.pi
        d = math.sqrt(rnd())
        x = int(cx + math.cos(a) * rx * d)
        y = int(cy + math.sin(a) * ry * d)
        r = rmin + rnd() * (rmax - rmin)
        circle(x, y, max(1, int(round(r))), c,
               int(amin + rnd() * (amax - amin)))


# ------------------------------------------------------------- tiny 5x7 font
# Glyphs are 5 columns x 7 rows, bits left-to-right, top-to-bottom.
FONT = {
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "-": ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
}


def draw_text(text, x, y, scale, c):
    """Draw text with the tiny font; returns the width used."""
    cx = x
    for ch in text:
        g = FONT.get(ch)
        if g is None:
            cx += 6 * scale
            continue
        for row in range(7):
            for col in range(5):
                if g[row][col] == "1":
                    for dy in range(scale):
                        hline(y + row * scale + dy,
                              cx + col * scale, cx + (col + 1) * scale, c)
        cx += 6 * scale
    return cx - x


# --------------------------------------------------------------------- scene
def draw_scene():
    # Warm kitchen wall, lighter at the top.
    vgrad(0, 660, WALL_TOP, WALL_BOT)

    # Soft halo of light behind the robot so it pops.
    for i, a in enumerate((26, 22, 18, 14, 10)):
        ellipse(512, 560, 380 - i * 18, 350 - i * 16, HALO, alpha=a)

    # Shelf with two jars, top left (muted, out of focus feel).
    rrect(88, 168, 336, 184, 6, SHELF)
    rrect(118, 96, 178, 168, 12, JAR_SAGE)
    rrect(118, 96, 178, 112, 12, JAR_SAGE)
    rrect(206, 108, 272, 168, 12, JAR_TERRA)
    rrect(206, 108, 272, 122, 12, JAR_TERRA)
    circle(148, 132, 8, (190, 198, 162))
    circle(239, 140, 7, (214, 148, 114))

    # Wooden counter: top surface, then the front face.
    vgrad(648, 716, COUNTER_TOP, (158, 110, 68))
    vgrad(716, 1024, COUNTER_FRONT, (120, 76, 42))
    hline(648, 0, W, (196, 142, 96))
    hline(716, 0, W, COUNTER_LINE)
    hline(860, 0, W, COUNTER_LINE)

    # Flour sack, left on the counter.
    rrect(112, 540, 262, 660, 26, SACK)
    poly([(112, 580), (262, 580), (238, 540), (136, 540)], SACK)
    rrect(150, 556, 224, 576, 8, SACK_SHADE)
    thick_line(150, 566, 224, 566, 6, (188, 168, 132))
    ellipse(187, 620, 34, 12, SACK_SHADE)
    speckles(187, 600, 60, 40, 14, 2, 4, FLOUR, 150, 220)

    # Mixing bowl with dough, right on the counter.
    ellipse(848, 596, 78, 26, DOUGH)
    poly([(772, 596), (924, 596), (896, 660), (800, 660)], BOWL)
    ellipse(848, 596, 76, 14, BOWL_DARK)
    ellipse(848, 600, 62, 12, DOUGH)
    thick_line(880, 592, 940, 512, 12, SPOON)
    circle(940, 510, 12, SPOON)

    # Rolling pin lying on the counter.
    thick_line(280, 700, 400, 700, 26, (196, 154, 104))
    circle(276, 700, 10, (170, 128, 84))
    circle(404, 700, 10, (170, 128, 84))

    # Soft shadow under the robot.
    ellipse(512, 852, 210, 30, SHADOW, alpha=70)
    ellipse(512, 848, 170, 24, SHADOW, alpha=60)

    # ---------------------------------------------------------- the loaf
    # Lopsided sourdough, held high overhead: one side balloons, the other
    # sags. Drawn as a dark outline blob, then the crust, then a pale top
    # and slashes. It sits clear above the chef hat so the hold reads.
    for (cx, cy, rx, ry) in ((512, 234, 156, 94), (628, 274, 100, 78),
                             (404, 268, 70, 56)):
        ellipse(cx, cy + 6, rx, ry, LOAF_LINE)
    for (cx, cy, rx, ry) in ((512, 228, 148, 88), (628, 268, 98, 72),
                             (404, 262, 68, 52)):
        ellipse(cx, cy, rx, ry, LOAF)
    ellipse(470, 185, 85, 34, LOAF_LIGHT)
    ellipse(646, 240, 44, 28, LOAF_LIGHT)
    # Slashes across the top crust: three short diagonal cuts.
    thick_line(445, 168, 475, 182, 9, LOAF_DARK)
    thick_line(510, 165, 545, 185, 9, LOAF_DARK)
    thick_line(575, 175, 605, 195, 8, LOAF_DARK)
    # A small flour patch on the loaf's left side, plus dust.
    ellipse(448, 202, 38, 15, FLOUR, alpha=180)
    speckles(512, 222, 130, 70, 26, 2, 5, FLOUR, 160, 235)
    circle(668, 360, 7, CRUMB)
    circle(690, 398, 5, CRUMB)
    circle(648, 412, 4, CRUMB)

    # ---------------------------------------------------------- the robot
    # Legs and feet.
    rrect(452, 780, 486, 826, 10, ROBOT_SHADE)
    rrect(538, 780, 572, 826, 10, ROBOT_SHADE)
    ellipse(462, 824, 44, 22, ROBOT)
    ellipse(562, 824, 44, 22, ROBOT)
    ring_ellipse(462, 824, 44, 22, 4, ROBOT_LINE)
    ring_ellipse(562, 824, 44, 22, 4, ROBOT_LINE)

    # Body: rounded, slightly tapered, with a teal apron.
    rrect(420, 588, 604, 806, 42, ROBOT_LINE)
    rrect(426, 594, 598, 800, 38, ROBOT)
    rrect(448, 640, 576, 786, 18, TEAL)
    rrect(448, 640, 576, 664, 18, TEAL_DARK)
    # Apron pocket + tiny heart.
    rrect(486, 700, 538, 742, 8, TEAL_DARK)
    circle(503, 716, 7, CORAL)
    circle(517, 716, 7, CORAL)
    poly([(496, 720), (524, 720), (510, 734)], CORAL)
    # Shading down the body's right side.
    ellipse(585, 700, 26, 90, ROBOT_SHADE, alpha=90)

    # Head.
    rrect(398, 421, 626, 629, 56, ROBOT_LINE)
    rrect(404, 427, 620, 623, 50, ROBOT)
    # Flour dusted across the top of the head.
    speckles(512, 445, 90, 26, 22, 2, 4, FLOUR, 150, 230)

    # Chef hat, puffed and a little tilted.
    circle(452, 397, 46, HAT_SHADE)
    circle(512, 377, 58, HAT_SHADE)
    circle(572, 397, 46, HAT_SHADE)
    circle(452, 391, 44, HAT)
    circle(512, 371, 56, HAT)
    circle(572, 391, 44, HAT)
    rrect(424, 409, 600, 439, 12, HAT_SHADE)
    rrect(424, 405, 600, 433, 12, HAT)
    speckles(512, 375, 70, 30, 12, 2, 4, FLOUR, 140, 210)

    # Eyes: big, round, gazing up adoringly at the loaf.
    for cx in (466, 558):
        circle(cx, 517, 36, ROBOT_LINE)
        circle(cx, 517, 32, (255, 255, 255))
        circle(cx, 503, 16, EYE)
        circle(cx - 6, 497, 6, (255, 255, 255))
    # Raised happy eyebrows, flatter than a worried arch.
    arc_stroke(466, 478, 30, 12, math.pi * 1.2, math.pi * 1.8, 8, EYE)
    arc_stroke(558, 478, 30, 12, math.pi * 1.2, math.pi * 1.8, 8, EYE)

    # Rosy cheeks and a big proud open smile.
    ellipse(436, 573, 26, 18, CHEEK, alpha=200)
    ellipse(588, 573, 26, 18, CHEEK, alpha=200)
    ellipse(512, 581, 44, 24, MOUTH)
    ellipse(512, 591, 28, 13, TONGUE)
    arc_stroke(512, 577, 50, 30, math.pi * 0.15, math.pi * 0.85, 6, MOUTH)

    # Coral bow tie under the chin.
    poly([(512, 631), (478, 615), (478, 647)], CORAL)
    poly([(512, 631), (546, 615), (546, 647)], CORAL)
    circle(512, 631, 10, CORAL_DARK)

    # Arms reaching up past the head to the loaf, elbows out wide so they
    # stay clear of the face; drawn after the head so they read in front.
    thick_line(440, 660, 372, 560, 40, ROBOT_LINE)
    thick_line(372, 560, 398, 316, 40, ROBOT_LINE)
    thick_line(584, 660, 652, 560, 40, ROBOT_LINE)
    thick_line(652, 560, 628, 336, 40, ROBOT_LINE)
    thick_line(440, 660, 372, 560, 30, ROBOT)
    thick_line(372, 560, 398, 316, 30, ROBOT)
    thick_line(584, 660, 652, 560, 30, ROBOT)
    thick_line(652, 560, 628, 336, 30, ROBOT)
    circle(372, 560, 20, ROBOT)
    circle(652, 560, 20, ROBOT)
    # Mitten hands gripping the loaf's underside.
    circle(398, 310, 28, ROBOT_LINE)
    circle(628, 330, 28, ROBOT_LINE)
    circle(398, 310, 23, ROBOT)
    circle(628, 330, 23, ROBOT)
    thick_line(386, 302, 410, 302, 5, ROBOT_LINE)
    thick_line(616, 322, 640, 322, 5, ROBOT_LINE)

    # Flour on the shoulders and apron.
    speckles(470, 665, 60, 18, 10, 2, 4, FLOUR, 140, 210)
    speckles(556, 665, 60, 18, 10, 2, 4, FLOUR, 140, 210)

    # ------------------------------------------------------- speech bubble
    rrect(700, 108, 944, 224, 30, CORAL)
    rrect(706, 114, 938, 218, 26, (255, 253, 248))
    # Tail in coral first (the outline), then the white tail inside it.
    poly([(736, 214), (800, 214), (712, 312)], CORAL)
    poly([(742, 214), (794, 214), (716, 304)], (255, 253, 248))
    draw_text("TA-DA!", 736, 148, 5, CORAL)


# ---------------------------------------------------------------------- png
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw_scene()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path)
    except OSError:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png")
        size = write_png(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))


if __name__ == "__main__":
    main()
