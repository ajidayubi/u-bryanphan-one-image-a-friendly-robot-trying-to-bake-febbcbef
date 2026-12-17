"""Draw a tiny flour-dusted robot proudly hoisting a lopsided sourdough.

Pure standard library: shapes are rasterised on a 2x supersampled canvas,
box-downsampled to 1024x1024, and written as a PNG to the output folder.
Deterministic: no randomness, no clock, no network, no file reads.
"""

import math
import os
import struct
import zlib
from pathlib import Path

SS = 2
W = 1024 * SS
H = 1024 * SS
PIX = bytearray(W * H * 3)


def rgb(hex_color):
    h = hex_color.lstrip("#")
    return bytes((int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)))


def span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    PIX[start:start + (x1 - x0 + 1) * 3] = color * (x1 - x0 + 1)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, color)


def poly(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], color)


def rect(x, y, w, h, color):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, x * SS, (x + w) * SS - 1, color)


def rrect(x, y, w, h, r, color):
    rect(x + r, y, w - 2 * r, h, color)
    rect(x, y + r, w, h - 2 * r, color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, color)


def line(x0, y0, x1, y1, width, color):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist / max(2.0, width / 3)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                width / 2, width / 2, color)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    steps = 40
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def blob(points, color, outline=None, grow=7):
    if outline:
        cx = sum(p[0] for p in points) / len(points)
        cy = sum(p[1] for p in points) / len(points)
        big = []
        for x, y in points:
            d = math.hypot(x - cx, y - cy) or 1
            big.append((x + (x - cx) / d * grow, y + (y - cy) / d * grow))
        poly(big, outline)
    poly(points, color)


def sparkle(cx, cy, r, color):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], color)


# Stroke letters on a 4x6 grid, for the one speech bubble.
LETTERS = {
    "T": [(0, 0, 4, 0), (2, 0, 2, 6)],
    "A": [(0, 6, 2, 0), (2, 0, 4, 6), (0.8, 4, 3.2, 4)],
    "-": [(0.6, 3, 3.4, 3)],
    "D": [(0, 0, 0, 6), (0, 0, 2.4, 0.6), (2.4, 0.6, 4, 3),
          (4, 3, 2.4, 5.4), (2.4, 5.4, 0, 6)],
    "!": [(2, 0, 2, 4.2)],
}


def text(s, x, y, size, color, width=7):
    for ch in s:
        if ch == "!":
            ellipse(x + 2 * size, y + 5.6 * size, width * 0.55,
                    width * 0.55, color)
        for x0, y0, x1, y1 in LETTERS.get(ch, []):
            line(x + x0 * size, y + y0 * size,
                 x + x1 * size, y + y1 * size, width, color)
        x += 5.2 * size


INK = rgb("#3b2a20")
CREAM = rgb("#fff6e3")
WHITE = rgb("#ffffff")

# --- kitchen backdrop -------------------------------------------------------
for i in range(1024):
    t = i / 1024
    top = (255, 241, 214)
    bottom = (255, 220, 178)
    c = bytes(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
    rect(0, i, 1024, 1, c)
ellipse(512, 470, 430, 430, rgb("#ffe9bd"))          # warm spotlight
rect(0, 838, 1024, 186, rgb("#c97b4a"))              # floor
rect(0, 838, 1024, 10, rgb("#a85f33"))
for x in range(-200, 1200, 150):                     # floor boards
    line(x, 1024, x + 90, 848, 5, rgb("#b96f3f"))
ellipse(512, 930, 360, 62, rgb("#e8a15c"))           # rug
ellipse(512, 930, 300, 46, rgb("#f2b879"))
ellipse(512, 916, 255, 36, rgb("#d98d4e"))           # soft shadow

# arched window, upper right
rrect(812, 84, 150, 230, 70, rgb("#8a5a34"))
rrect(826, 98, 122, 202, 58, rgb("#bfe3ee"))
ellipse(920, 150, 30, 30, rgb("#ffd94d"))
ellipse(862, 190, 34, 16, WHITE)
ellipse(892, 182, 28, 14, WHITE)
line(887, 98, 887, 300, 8, rgb("#8a5a34"))
line(826, 205, 948, 205, 8, rgb("#8a5a34"))
rect(800, 306, 174, 16, rgb("#8a5a34"))
ellipse(850, 296, 20, 14, rgb("#7fb069"))            # little plant
ellipse(880, 288, 18, 16, rgb("#95c47e"))
poly([(838, 306), (892, 306), (882, 336), (848, 336)], rgb("#d1603d"))

# hanging utensils, upper left (kept small and quiet)
line(70, 60, 250, 60, 8, rgb("#8a5a34"))
for x in (105, 165, 225):
    line(x, 60, x, 92, 5, INK)
ellipse(105, 128, 26, 38, rgb("#9db4c0"))
ellipse(105, 128, 17, 28, rgb("#c3d5df"))
rrect(150, 92, 30, 78, 12, rgb("#d9a05b"))           # wooden spoon
ellipse(225, 130, 30, 34, rgb("#9db4c0"))            # ladle
ellipse(225, 124, 21, 24, rgb("#c3d5df"))

# --- the board, tilted under the loaf's weight ------------------------------
poly([(252, 336), (768, 282), (776, 314), (262, 370)], rgb("#8a5a34"))
poly([(252, 336), (768, 282), (772, 300), (258, 356)], rgb("#c98d54"))
ellipse(258, 352, 14, 17, rgb("#a9743f"))
line(320, 344, 720, 302, 5, rgb("#a9743f"))

# --- the hilariously lopsided sourdough -------------------------------------
# Round proud dome on the left; the right side sags in a heavy drooping lobe
# that hangs below the board, as if the loaf is melting with pride.
CRUST = rgb("#e0a458")
CRUST_D = rgb("#8a5426")
for cx, cy, rx, ry in ((482, 232, 218, 142), (336, 272, 74, 84),
                       (688, 356, 64, 114), (612, 262, 96, 96)):
    ellipse(cx, cy, rx, ry, CRUST_D)
for cx, cy, rx, ry in ((482, 232, 208, 132), (336, 272, 64, 74),
                       (688, 356, 54, 104), (612, 262, 86, 86)):
    ellipse(cx, cy, rx, ry, CRUST)
ellipse(482, 300, 200, 62, CRUST)                    # belly over the board
# golden top light
ellipse(452, 176, 150, 66, rgb("#f0bc72"))
ellipse(360, 238, 52, 44, rgb("#f0bc72"))
# sagging lobe shading + fold where it bends over the board
ellipse(700, 392, 40, 76, rgb("#c98a3e"))
arc(648, 330, 34, 58, -60, 110, 9, rgb("#b97c33"))
# scoring slashes, cream and proud
arc(408, 196, 86, 40, 195, 335, 16, rgb("#fff0d0"))
arc(522, 160, 76, 34, 200, 330, 14, rgb("#fff0d0"))
arc(612, 214, 58, 28, 205, 325, 12, rgb("#ffe6bd"))
arc(352, 282, 46, 24, 205, 320, 11, rgb("#ffe6bd"))
# flour dust on the crust
for cx, cy, rx, ry in ((372, 150, 36, 13), (566, 128, 30, 11),
                       (676, 250, 22, 10), (706, 430, 18, 12),
                       (316, 320, 24, 10)):
    ellipse(cx, cy, rx, ry, rgb("#fff8ea"))
# crust bubbles
for cx, cy, r in ((468, 256, 9), (580, 246, 7), (404, 300, 6),
                  (690, 340, 8), (528, 286, 6)):
    ellipse(cx, cy, r, r, rgb("#b97c33"))
sparkle(222, 150, 30, rgb("#ffb703"))
sparkle(764, 150, 24, rgb("#ffb703"))
sparkle(800, 500, 20, rgb("#ffb703"))
sparkle(196, 590, 18, rgb("#ffb703"))

# --- tiny robot, arms up, knees wobbling ------------------------------------
TEAL = rgb("#2a9d8f")
TEAL_D = rgb("#1f7a6e")
# legs and boots (one foot lifted, mid-wobble)
line(462, 806, 448, 884, 34, TEAL_D)
line(562, 806, 596, 862, 34, TEAL_D)
ellipse(438, 898, 52, 24, rgb("#e76f51"))
ellipse(618, 876, 52, 24, rgb("#e76f51"))
arc(392, 830, 34, 52, 120, 250, 7, rgb("#c98d54"))   # wobble lines
arc(652, 812, 34, 52, -70, 60, 7, rgb("#c98d54"))
# arms reaching up to the board
line(420, 640, 338, 392, 36, TEAL)
line(604, 640, 642, 356, 36, TEAL)
ellipse(332, 372, 36, 30, rgb("#f4a261"))            # oven mitts on the board
ellipse(648, 338, 36, 30, rgb("#f4a261"))
ellipse(306, 352, 16, 14, rgb("#f4a261"))
ellipse(674, 318, 16, 14, rgb("#f4a261"))
# body
blob([(408, 612), (616, 612), (644, 726), (628, 824), (396, 824),
      (380, 726)], TEAL, outline=TEAL_D, grow=7)
ellipse(512, 640, 104, 26, rgb("#57b8a9"))
# apron
blob([(448, 648), (576, 648), (596, 812), (428, 812)], CREAM,
     outline=rgb("#e3cf9f"), grow=5)
rrect(472, 736, 80, 58, 12, rgb("#ffe9bd"))
line(472, 758, 552, 758, 5, rgb("#e3cf9f"))
# heart on the apron
ellipse(492, 692, 17, 16, rgb("#e63946"))
ellipse(522, 692, 17, 16, rgb("#e63946"))
poly([(478, 700), (536, 700), (507, 738)], rgb("#e63946"))
# neck + head
rect(488, 576, 48, 44, TEAL_D)
rrect(376, 404, 272, 196, 84, TEAL)
rrect(376, 404, 272, 196, 84, TEAL)                   # (kept flat on purpose)
ellipse(376, 502, 26, 40, rgb("#f4a261"))            # ear knobs
ellipse(648, 502, 26, 40, rgb("#f4a261"))
ellipse(376, 502, 12, 20, rgb("#e76f51"))
ellipse(648, 502, 12, 20, rgb("#e76f51"))
# face screen
rrect(408, 432, 208, 140, 62, rgb("#173f3a"))
# eyes, big and looking up at the loaf
for cx in (466, 558):
    ellipse(cx, 492, 30, 36, WHITE)
    ellipse(cx, 478, 16, 20, INK)
    ellipse(cx - 6, 468, 6, 7, WHITE)
arc(466, 446, 30, 14, 200, 330, 8, WHITE)            # raised brows
arc(558, 446, 30, 14, 210, 340, 8, WHITE)
# open proud grin
blob([(478, 528), (546, 528), (536, 560), (488, 560)], WHITE)
line(482, 532, 542, 532, 6, INK)
ellipse(512, 552, 16, 8, rgb("#ff8fa3"))
ellipse(428, 532, 22, 13, rgb("#ffb4a2"))            # cheeks
ellipse(596, 532, 22, 13, rgb("#ffb4a2"))
# antenna with a cherry, and a too-small chef hat tilted on one side
line(512, 404, 512, 362, 10, TEAL_D)
ellipse(512, 348, 20, 20, rgb("#e63946"))
ellipse(505, 341, 6, 6, WHITE)
# flour dusted all over the robot
for cx, cy, rx, ry in ((430, 424, 34, 13), (590, 420, 26, 11),
                       (410, 650, 26, 12), (622, 700, 22, 11),
                       (350, 500, 18, 26), (676, 500, 18, 24),
                       (470, 820, 30, 10)):
    ellipse(cx, cy, rx, ry, rgb("#fff8ea"))

# speech bubble
ellipse(168, 452, 128, 74, WHITE)
ellipse(168, 452, 128, 74, WHITE)
arc(168, 452, 128, 74, 0, 360, 6, rgb("#e3cf9f"))
poly([(268, 496), (340, 540), (252, 528)], WHITE)
text("TA-DA!", 78, 424, 9.5, INK, width=8)

# --- floor props: tipped flour sack, rolling pin, egg bowl -----------------
blob([(128, 796), (232, 796), (250, 942), (108, 942)], rgb("#e9d8a6"),
     outline=rgb("#c9a959"), grow=6)
rrect(120, 778, 120, 34, 14, rgb("#dcc078"))         # folded sack rim
ellipse(180, 786, 46, 12, WHITE)                     # flour inside
ellipse(180, 880, 38, 34, rgb("#f4e3b2"))
arc(180, 878, 20, 16, 180, 360, 6, rgb("#c9a959"))   # wheat-ish mark
line(180, 862, 180, 900, 6, rgb("#c9a959"))
ellipse(282, 946, 66, 18, WHITE)                     # spilled flour
ellipse(238, 928, 40, 14, WHITE)
for cx, cy, r in ((300, 884, 16), (330, 852, 12), (268, 858, 10)):
    ellipse(cx, cy, r, r, rgb("#fff8ea"))            # dust puffs
line(724, 922, 884, 886, 34, rgb("#d9a05b"))         # rolling pin
line(700, 928, 736, 920, 16, rgb("#b97c33"))
line(872, 889, 908, 881, 16, rgb("#b97c33"))
blob([(792, 796), (916, 796), (892, 862), (816, 862)], rgb("#457b9d"),
     outline=rgb("#2f5d7c"), grow=6)                 # egg bowl
ellipse(854, 796, 62, 16, rgb("#2f5d7c"))
for cx, cy in ((826, 786), (862, 778), (892, 788)):
    ellipse(cx, cy, 23, 28, rgb("#d9c9a3"))
    ellipse(cx, cy, 20, 25, rgb("#fff3d6"))

# falling flour specks
for cx, cy, r in ((250, 600, 7), (770, 600, 6), (700, 700, 5),
                  (320, 720, 6), (820, 420, 5), (180, 640, 5)):
    ellipse(cx, cy, r, r, WHITE)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        row0 = (2 * y) * W * 3
        row1 = (2 * y + 1) * W * 3
        base = y * 1024 * 3
        for x in range(1024):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            o = base + 3 * x
            for k in range(3):
                out[o + k] = (PIX[i0 + k] + PIX[i0 + 3 + k] +
                              PIX[i1 + k] + PIX[i1 + 3 + k]) // 4
    return bytes(out)


def png_bytes(raw_rgb):
    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    scan = b"".join(b"\x00" + raw_rgb[y * 3072:(y + 1) * 3072]
                    for y in range(1024))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(scan, 9))
            + chunk(b"IEND", b""))


def main():
    data = png_bytes(downsample())
    assert len(data) <= 1024 * 1024
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "entry.png").write_bytes(data)


if __name__ == "__main__":
    main()
