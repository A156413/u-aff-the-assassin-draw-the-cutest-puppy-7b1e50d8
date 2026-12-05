#!/usr/bin/env python3
"""Draw the Cutest Puppy - a program that draws ONE cute puppy image
entirely with code (shapes, gradients and pixels only; no photos, no
copied artwork, no network) and writes it to /output/entry.png.

Pure standard library: zlib + struct hand-roll the PNG encoder.
Canvas is 1024x1024, the size the bounty requires.
"""

import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"

# ---------------------------------------------------------------- palette
CREAM = (249, 226, 184)      # puppy fur, head and paws
CREAM_DARK = (238, 205, 150) # fur shading
BROWN = (176, 123, 79)       # floppy ears
BROWN_DARK = (138, 90, 51)   # ear inner / outline
BROWN_DEEP = (58, 42, 30)    # eyes, nose outline
PATCH = (201, 143, 90)       # forehead patch
PINK = (242, 125, 141)       # nose
PINK_SOFT = (247, 168, 184)  # tongue
BLUSH = (244, 150, 160)      # cheeks
BOW_RED = (232, 93, 106)     # bow on the ear
WHITE = (255, 255, 255)
BG_TOP = (255, 233, 214)     # warm peach sky
BG_BOT = (255, 217, 194)
GLOW = (255, 246, 232)


# ---------------------------------------------------------------- canvas
class Canvas:
    """An RGB pixel buffer with alpha-blended shape drawing."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, color, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h and alpha > 0:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i], self.px[i + 1], self.px[i + 2] = color
            else:
                for c in range(3):
                    self.px[i + c] = int(
                        self.px[i + c] * (1.0 - alpha) + color[c] * alpha)

    def fill_circle(self, cx, cy, r, color, alpha=1.0):
        """Filled circle with 1px analytic anti-aliasing."""
        x0 = max(0, int(cx - r - 1))
        x1 = min(self.w - 1, int(cx + r + 1))
        y0 = max(0, int(cy - r - 1))
        y1 = min(self.h - 1, int(cy + r + 1))
        r2 = r * r
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                d = math.sqrt(dx * dx + dy * dy)
                cov = max(0.0, min(1.0, r + 0.5 - d))
                if cov > 0:
                    self.set(x, y, color, alpha * cov)

    def fill_ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        x0 = max(0, int(cx - rx - 1))
        x1 = min(self.w - 1, int(cx + rx + 1))
        y0 = max(0, int(cy - ry - 1))
        y1 = min(self.h - 1, int(cy + ry + 1))
        for y in range(y0, y1 + 1):
            ny = (y - cy) / ry
            for x in range(x0, x1 + 1):
                nx = (x - cx) / rx
                d = math.sqrt(nx * nx + ny * ny)
                # 1px anti-aliased edge: solid inside, fading over one pixel.
                cov = max(0.0, min(1.0, 1.0 - (d - 1.0) * min(rx, ry)))
                if cov > 0:
                    self.set(x, y, color, alpha * cov)

    def fill_rot_ellipse(self, cx, cy, rx, ry, deg, color, alpha=1.0):
        """Filled ellipse rotated by deg degrees (for the floppy ears)."""
        th = math.radians(deg)
        co, si = math.cos(th), math.sin(th)
        rad = max(rx, ry)
        x0 = max(0, int(cx - rad - 1))
        x1 = min(self.w - 1, int(cx + rad + 1))
        y0 = max(0, int(cy - rad - 1))
        y1 = min(self.h - 1, int(cy + rad + 1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx, dy = x - cx, y - cy
                nx = (dx * co + dy * si) / rx
                ny = (-dx * si + dy * co) / ry
                d = math.sqrt(nx * nx + ny * ny)
                cov = max(0.0, min(1.0, 1.0 - (d - 1.0) * min(rx, ry)))
                if cov > 0:
                    self.set(x, y, color, alpha * cov)

    def fill_polygon(self, pts, color, alpha=1.0):
        """Even-odd scanline polygon fill."""
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= y < y2p) or (y2p <= y < y1p):
                    xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(max(0, int(xs[k])), min(self.w - 1, int(xs[k + 1])) + 1):
                    self.set(x, y, color, alpha)

    def thick_line(self, x1, y1, x2, y2, width, color, alpha=1.0):
        """A line drawn as a chain of circles (round caps)."""
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / (width * 0.4)))
        for i in range(steps + 1):
            t = i / steps
            self.fill_circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                             width / 2.0, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        """Arc stroke from angle a0 to a1 (degrees, 0 = east, clockwise)."""
        steps = max(4, int(abs(a1 - a0) * r / 12))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p


# ---------------------------------------------------------------- PNG
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(canvas, path):
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


# ---------------------------------------------------------------- background
def draw_background(cv):
    # Warm peach vertical gradient.
    for y in range(H):
        t = y / (H - 1)
        row = tuple(int(BG_TOP[c] * (1 - t) + BG_BOT[c] * t) for c in range(3))
        i = y * W * 3
        cv.px[i:i + W * 3] = bytes(row) * W
    # Soft glow behind the puppy's head.
    cv.fill_circle(512, 470, 430, GLOW, 0.55)
    cv.fill_circle(512, 470, 340, GLOW, 0.45)
    # Gentle polka dots, fixed seed so the image is deterministic.
    rng = random.Random(20261206)
    dots = [(255, 255, 255), (255, 205, 190), (255, 225, 170)]
    for _ in range(46):
        x = rng.randint(40, W - 40)
        y = rng.randint(40, H - 40)
        r = rng.randint(6, 16)
        if math.hypot(x - 512, y - 470) < 430:
            continue  # keep the face area clean
        cv.fill_circle(x, y, r, dots[rng.randrange(len(dots))], 0.35)



# ---------------------------------------------------------------- the puppy
def draw_puppy(cv):
    # Ground shadow.
    cv.fill_ellipse(512, 905, 330, 42, (210, 150, 110), 0.35)

    # Floppy ears, hanging down both sides of the head.
    cv.fill_rot_ellipse(198, 505, 100, 225, 26, BROWN)
    cv.fill_rot_ellipse(826, 505, 100, 225, -26, BROWN)
    cv.fill_rot_ellipse(214, 525, 58, 170, 26, BROWN_DARK, 0.55)
    cv.fill_rot_ellipse(810, 525, 58, 170, -26, BROWN_DARK, 0.55)

    # Head: one big soft cream circle with a warm outline.
    cv.fill_circle(512, 480, 306, (217, 168, 108))
    cv.fill_circle(512, 480, 298, CREAM)
    # Fur shading at the bottom of the face.
    cv.fill_ellipse(512, 700, 260, 110, CREAM_DARK, 0.35)

    # Forehead patch over the left eye, like a little beauty spot.
    cv.fill_ellipse(398, 330, 118, 92, PATCH, 0.9)

    # Little paws peeking out at the bottom, with a warm outline so they
    # read against the background.
    for px in (392, 632):
        cv.fill_ellipse(px, 872, 98, 68, (217, 168, 108))
        cv.fill_ellipse(px, 870, 90, 60, CREAM)
        for dx in (-34, 0, 34):
            cv.thick_line(px + dx, 850, px + dx, 882, 5, (217, 168, 108), 0.7)

    # ---- face ----
    # Big round eyes with sparkle highlights.
    for ex in (398, 626):
        cv.fill_circle(ex, 500, 66, BROWN_DEEP)
        cv.fill_circle(ex, 500, 58, (46, 32, 22))
        cv.fill_circle(ex - 20, 478, 20, WHITE)
        cv.fill_circle(ex + 16, 522, 9, WHITE, 0.9)
    # Tiny happy eyebrows.
    cv.arc(398, 418, 52, 200, 340, 9, BROWN_DARK, 0.8)
    cv.arc(626, 418, 52, 200, 340, 9, BROWN_DARK, 0.8)

    # Pink nose: a soft rounded triangle with a shine.
    cv.fill_polygon([(470, 606), (554, 606), (536, 646), (488, 646)], PINK)
    cv.fill_ellipse(512, 614, 42, 26, PINK)
    cv.fill_circle(496, 610, 10, WHITE, 0.75)
    # Nostrils.
    cv.fill_circle(484, 628, 6, BROWN_DEEP, 0.85)
    cv.fill_circle(540, 628, 6, BROWN_DEEP, 0.85)

    # Mouth: a little "w" smile, then a tongue peeking out.
    cv.arc(482, 648, 34, 15, 165, 8, BROWN_DEEP, 0.9)
    cv.arc(542, 648, 34, 15, 165, 8, BROWN_DEEP, 0.9)
    cv.fill_ellipse(512, 716, 42, 34, PINK_SOFT)
    cv.fill_ellipse(512, 700, 42, 22, PINK_SOFT)
    cv.thick_line(512, 690, 512, 726, 5, (214, 110, 125), 0.6)

    # Rosy blush cheeks.
    cv.fill_circle(318, 622, 46, BLUSH, 0.55)
    cv.fill_circle(706, 622, 46, BLUSH, 0.55)

    # A tiny red bow on the right ear.
    bx, by = 800, 300
    cv.fill_polygon([(bx, by), (bx - 52, by - 30), (bx - 52, by + 30)], BOW_RED)
    cv.fill_polygon([(bx, by), (bx + 52, by - 30), (bx + 52, by + 30)], BOW_RED)
    cv.fill_circle(bx, by, 16, (200, 70, 85))
    cv.fill_circle(bx - 3, by - 3, 6, WHITE, 0.6)

    # Two little floating hearts, because puppies deserve hearts.
    for hx, hy, s in ((150, 170, 26), (880, 130, 20)):
        cv.fill_circle(hx - s // 2, hy, s // 2 + 4, PINK, 0.85)
        cv.fill_circle(hx + s // 2, hy, s // 2 + 4, PINK, 0.85)
        cv.fill_polygon([(hx - s, hy + 4), (hx + s, hy + 4), (hx, hy + s + 12)], PINK, 0.85)


def main():
    cv = Canvas(W, H)
    draw_background(cv)
    draw_puppy(cv)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    size = write_png(cv, OUT)
    print(f"wrote {OUT} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
