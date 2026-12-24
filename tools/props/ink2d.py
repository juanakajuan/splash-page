"""Small cel-and-ink vector layer on cairo, shared by icons.py and words.py."""
from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager

import cairo
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

Pt = tuple[float, float]
Path = list[tuple[str, tuple[float, ...]]]


def rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255)


def mix(a: str, b: str, t: float) -> str:
    return "#" + "".join(f"{round(255 * (p + (q - p) * t)):02x}" for p, q in zip(rgb(a), rgb(b), strict=True))


def shade_of(c: str) -> str:
    """Print-style shadow: multiply towards violet so yellows turn orange rather than grey."""
    r, g, b = rgb(c)
    return "#" + "".join(f"{round(255 * v):02x}" for v in (r * 0.78, g * 0.62, b * 0.76 + 0.04))


# -- path builders ----------------------------------------------------------------
def poly(pts: Sequence[Pt], close: bool = True) -> Path:
    out: Path = [("M", pts[0])] + [("L", p) for p in pts[1:]]
    return out + [("Z", ())] if close else out


def smooth(pts: Sequence[Pt], close: bool = True, k: float = 1.0) -> Path:
    """Catmull-Rom through the points."""
    n = len(pts)
    out: Path = [("M", pts[0])]
    for i in range(n if close else n - 1):
        g = (lambda j: pts[j % n]) if close else (lambda j: pts[min(max(j, 0), n - 1)])
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        out.append(("C", (b[0] + (c[0] - a[0]) * k / 6, b[1] + (c[1] - a[1]) * k / 6, c[0] - (d[0] - b[0]) * k / 6, c[1] - (d[1] - b[1]) * k / 6, *c)))
    return out + [("Z", ())] if close else out


def ell(cx: float, cy: float, rx: float, ry: float | None = None) -> Path:
    ry = rx if ry is None else ry
    k = 0.5523
    return [("M", (cx + rx, cy)), ("C", (cx + rx, cy + k * ry, cx + k * rx, cy + ry, cx, cy + ry)), ("C", (cx - k * rx, cy + ry, cx - rx, cy + k * ry, cx - rx, cy)),
            ("C", (cx - rx, cy - k * ry, cx - k * rx, cy - ry, cx, cy - ry)), ("C", (cx + k * rx, cy - ry, cx + rx, cy - k * ry, cx + rx, cy)), ("Z", ())]


def rr(x: float, y: float, w: float, h: float, r: float = 0) -> Path:
    if r <= 0:
        return poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])
    k = r * 0.45
    return [("M", (x + r, y)), ("L", (x + w - r, y)), ("C", (x + w - k, y, x + w, y + k, x + w, y + r)), ("L", (x + w, y + h - r)),
            ("C", (x + w, y + h - k, x + w - k, y + h, x + w - r, y + h)), ("L", (x + r, y + h)), ("C", (x + k, y + h, x, y + h - k, x, y + h - r)),
            ("L", (x, y + r)), ("C", (x, y + k, x + k, y, x + r, y)), ("Z", ())]


def star(cx: float, cy: float, n: int, r: float, r2: float, rot: float = 0, jitter: Sequence[float] = (0,)) -> Path:
    pts = []
    for i in range(2 * n):
        a = math.pi * i / n + math.radians(rot)
        q = (r if i % 2 == 0 else r2) * (1 + jitter[i % len(jitter)])
        pts.append((cx + q * math.sin(a), cy - q * math.cos(a)))
    return poly(pts)


def svg(d: str) -> Path:
    """Absolute M L C Q Z only."""
    out: Path = []
    last: Pt = (0, 0)
    for cmd, body in re.findall(r"([MLCQZ])([^MLCQZ]*)", d):
        v = [float(t) for t in re.findall(r"-?\d*\.?\d+", body)]
        step = {"M": 2, "L": 2, "C": 6, "Q": 4, "Z": 1}[cmd]
        if cmd == "Z":
            out.append(("Z", ()))
            continue
        for i in range(0, len(v), step):
            a = v[i : i + step]
            if cmd == "Q":
                qx, qy, x, y = a
                a = [last[0] + 2 / 3 * (qx - last[0]), last[1] + 2 / 3 * (qy - last[1]), x + 2 / 3 * (qx - x), y + 2 / 3 * (qy - y), x, y]
            out.append(("C" if cmd == "Q" else cmd, tuple(a)))
            last = (a[-2], a[-1])
    return out


class Canvas:
    """Draws in units of the final pixel grid at `ss` times supersampling."""

    def __init__(self, w: int, h: int, ss: int = 8, ink: str = "#14121f") -> None:
        self.w, self.h, self.ss, self.ink = w, h, ss, ink
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w * ss, h * ss)
        self.c = cairo.Context(self.surf)
        self.c.scale(ss, ss)
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)

    def trace(self, p: Path) -> None:
        self.c.new_path()
        for cmd, a in p:
            if cmd == "M":
                self.c.move_to(*a)
            elif cmd == "L":
                self.c.line_to(*a)
            elif cmd == "C":
                self.c.curve_to(*a)
            else:
                self.c.close_path()

    @contextmanager
    def at(self, x: float = 0, y: float = 0, rot: float = 0, s: float = 1, sx: float = 1) -> Iterator[None]:
        self.c.save()
        self.c.translate(x, y)
        self.c.rotate(math.radians(rot))
        self.c.scale(s * sx, s)
        try:
            yield
        finally:
            self.c.restore()

    @contextmanager
    def clip(self, p: Path) -> Iterator[None]:
        self.c.save()
        self.trace(p)
        self.c.clip()
        try:
            yield
        finally:
            self.c.restore()

    def fill(self, p: Path, col: str, alpha: float = 1) -> None:
        self.trace(p)
        self.c.set_source_rgba(*rgb(col), alpha)
        self.c.fill()

    def line(self, p: Path, col: str | None = None, w: float = 3.6) -> None:
        """Stroke whose width is measured on the final grid, whatever the current scale."""
        self.trace(p)
        self.c.save()
        m = self.c.get_matrix()
        self.c.identity_matrix()
        self.c.scale(self.ss, self.ss)
        self.c.set_line_width(w)
        self.c.set_source_rgb(*rgb(col or self.ink))
        self.c.stroke()
        self.c.restore()
        self.c.set_matrix(m)

    def shape(self, p: Path, col: str, sh: str | None = None, w: float = 3.6, d: Pt = (3.4, 3.8), hi: str | None = None) -> None:
        """Cel fill: base, one hard shadow on the lower right, optional hard highlight on the upper left, ink outline."""
        def shifted(k: float) -> None:
            ux, uy = self.c.device_to_user_distance(-d[0] * self.ss * k, -d[1] * self.ss * k)
            self.c.translate(ux, uy)

        with self.clip(p):
            self.fill(p, sh or shade_of(col))
            self.c.save()
            shifted(1)
            self.fill(p, col)
            self.c.restore()
            self._screen(p, sh or shade_of(col), shifted, abs(d[0]) + abs(d[1]))
            if hi:
                self.c.push_group()
                self.fill(p, hi)
                self.c.save()
                shifted(-0.7)
                self.c.set_operator(cairo.OPERATOR_DEST_OUT)
                self.fill(p, "#000000")
                self.c.restore()
                self.c.pop_group_to_source()
                self.c.paint()
        if w > 0:
            self.line(p, None, w)

    def _screen(self, p: Path, col: str, shifted: Callable[[float], None], reach: float) -> None:
        """Ben-Day dots that carry the shadow of a large shape into its lit side, shrinking as they go."""
        self.trace(p)
        x0, y0, x1, y1 = self.c.path_extents()
        ux, uy = self.c.user_to_device_distance(x1 - x0, y1 - y0)
        if reach <= 0 or min(abs(ux), abs(uy)) < 26 * self.ss:
            return
        pitch = 3.4 * self.ss / math.sqrt(abs(self.c.get_matrix().xx * self.c.get_matrix().yy - self.c.get_matrix().xy * self.c.get_matrix().yx))
        for far, r in ((3.0, 0.24), (2.1, 0.36)):
            self.c.push_group()
            self.dots(p, col, pitch, pitch * r, pitch * r)
            self.c.save()
            shifted(far)
            self.c.set_operator(cairo.OPERATOR_DEST_OUT)
            self.fill(p, "#000000")
            self.c.restore()
            self.c.pop_group_to_source()
            self.c.paint()

    def dots(self, p: Path, col: str, pitch: float, r0: float, r1: float, ang: float = 45, axis: float = 90, alpha: float = 1) -> None:
        """Ben-Day dots clipped to p; the radius runs from r0 to r1 along `axis` degrees."""
        self.trace(p)
        x0, y0, x1, y1 = self.c.path_extents()
        cx, cy, half = (x0 + x1) / 2, (y0 + y1) / 2, math.hypot(x1 - x0, y1 - y0) / 2
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        ax, ay = math.cos(math.radians(axis)), math.sin(math.radians(axis))
        n = int(half / pitch) + 2
        with self.clip(p):
            self.c.set_source_rgba(*rgb(col), alpha)
            for i in range(-n, n + 1):
                for j in range(-n, n + 1):
                    x, y = cx + (i * ca - j * sa) * pitch, cy + (i * sa + j * ca) * pitch
                    t = min(max((((x - cx) * ax + (y - cy) * ay) / half + 1) / 2, 0), 1)
                    r = r0 + (r1 - r0) * t
                    if r > 0.05:
                        self.c.arc(x, y, r, 0, 2 * math.pi)
                        self.c.fill()

    def pixels(self) -> np.ndarray:
        """Premultiplied float RGBA at the supersampled size."""
        a = np.ndarray((self.h * self.ss, self.w * self.ss, 4), np.uint8, self.surf.get_data(), 0, (self.surf.get_stride()) and (self.surf.get_stride(), 4, 1))
        self.surf.flush()
        return a[..., [2, 1, 0, 3]].astype(np.float32) / 255


def sticker(cv: Canvas, ink: float, white: float, scale: int = 1) -> Image.Image:
    """Grow an ink rim and a white border around everything drawn, then box-filter down to `scale` pixels per canvas unit."""
    src = cv.pixels()
    a = src[..., 3]
    dist = distance_transform_edt(a < 0.5) / cv.ss
    out = np.zeros_like(src)
    for rim, col in ((ink + white, (1.0, 1.0, 1.0)), (ink, rgb(cv.ink))):
        if rim > 0:
            m = np.clip((rim - dist) * cv.ss + 0.5, 0, 1)[..., None] if rim else a[..., None]
            out = out * (1 - m) + np.array([*col, 1.0], np.float32) * m
    out = out * (1 - a[..., None]) + src
    return shrink(out, cv.ss // scale)


def shrink(premul: np.ndarray, ss: int) -> Image.Image:
    h, w = premul.shape[0] // ss, premul.shape[1] // ss
    s = premul.reshape(h, ss, w, ss, 4).mean((1, 3))
    al = s[..., 3:]
    col = np.where(al > 1e-3, s[..., :3] / np.maximum(al, 1e-3), 1.0)  # white under clear pixels: no fringe when mipmapped
    return Image.fromarray((np.clip(np.concatenate([col, al], -1), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
