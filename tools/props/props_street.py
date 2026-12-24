"""Vehicles, street furniture, pick-ups and projectiles."""
from __future__ import annotations

import math

from kit import V2, V3, Model, star
from palette import *


# -- vehicles ---------------------------------------------------------------------
def _wheels(m: Model, hw: float, zs: tuple[float, float], r: float = 0.37) -> None:
    for z in zs:
        for sx in (-1, 1):
            with m.at(sx * (hw - 0.16), r, z, rz=-90 * sx):
                m.cyl(sx * -0.1, 0, 0, r + 0.07, 0.17, INK, 10, hide="b")
                m.lathe(0, 0, 0, [(r, 0), (r, 0.24), (r * 0.68, 0.25), (r * 0.4, 0.25), (r * 0.3, 0.31)], [TYRE, TYRE, WHITE, CHROME], 10, hide="b")


def _bumpers(m: Model) -> None:
    for z, k in ((2.3, 1), (-2.42, -1)):  # wrap-round bumpers with overriders
        m.solid([(x, y, z + k * dz) for y in (0.28, 0.47) for x, dz in ((-1.0, -0.3), (-0.78, 0.04), (0.78, 0.04), (1.0, -0.3), (0.78, -0.12), (-0.78, -0.12))],
                [(0, 1, 2, 3, 4, 5), (6, 11, 10, 9, 8, 7), *((i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6))], CHROME)
        for sx in (-1, 1):
            m.box(sx * 0.42, 0.26, z + k * 0.04, 0.13, 0.32, 0.14, CHROME, hide="bk" if k > 0 else "bf")


def _sedan(m: Model, paint: str, roof: str, fins: bool, stripe: str) -> None:
    """Rounded 1950s saloon, 4.8 m long, nose towards +Z: pontoon fenders, sunken bonnet, domed cabin, fat chrome."""
    m.loft([(-2.28, 0.6, 0.36, 0.78, 0.1), (-2.0, 0.72, 0.3, 0.98, 0.14), (-1.0, 0.8, 0.28, 1.02, 0.1), (0.8, 0.8, 0.28, 1.0, 0.1),
            (1.7, 0.7, 0.3, 0.96, 0.22), (2.16, 0.6, 0.36, 0.78, 0.18)], paint)
    for sx in (-1, 1):
        with m.at(sx * 0.77):  # front fender flows into the door line, rear haunch rises behind it
            m.loft([(-0.55, 0.17, 0.3, 0.94, 0.08), (0.55, 0.19, 0.3, 0.96, 0.1), (1.3, 0.24, 0.32, 1.08, 0.17), (2.0, 0.22, 0.36, 1.0, 0.18), (2.2, 0.17, 0.44, 0.9, 0.14)], paint)
            m.loft([(-2.36, 0.15, 0.42, 0.9, 0.12), (-2.1, 0.22, 0.34, 1.04, 0.17), (-1.4, 0.25, 0.32, 1.1, 0.18), (-0.5, 0.18, 0.3, 0.95, 0.08)], paint)
            with m.at(0, 0.72, 2.12, rx=90):
                m.cyl(0, 0, 0, 0.21, 0.16, CHROME, 8, hide="b")
                m.lathe(0, 0.15, 0, [(0.17, 0), (0.12, 0.08)], LIT, 8, glow=True, hide="b")
            if fins:
                m.solid([(-0.07, 1.0, -0.9), (0.07, 1.0, -0.9), (-0.1, 0.85, -2.38), (0.1, 0.85, -2.38), (0, 1.36, -2.5)],
                        [(0, 1, 3, 2), (0, 4, 1), (2, 3, 4), (1, 4, 3), (0, 2, 4)], paint)
                m.lathe(0, 0.72, -2.38, [(0.11, 0), (0.11, 0.26), (0, 0.4)], "#ff4a3a", 6, glow=True, hide="b")
            else:
                m.box(0, 0.62, -2.38, 0.2, 0.24, 0.1, "#ff4a3a", glow=True, hide="f")
        m.box(sx * 1.005, 0.62, -0.05, 0.05, 0.1, 3.5, stripe, hide="r" if sx < 0 else "l")
    m.loft([(-1.5, 0.66, 0.95, 1.05, 0.04), (-0.95, 0.7, 0.95, 1.42, 0.14), (0.3, 0.7, 0.95, 1.42, 0.14), (0.92, 0.66, 0.95, 1.04, 0.03)], GLASS)
    m.loft([(-1.2, 0.5, 1.3, 1.38, 0.03), (-0.9, 0.7, 1.36, 1.55, 0.08), (-0.35, 0.76, 1.4, 1.64, 0.13), (0.15, 0.72, 1.38, 1.58, 0.09), (0.44, 0.54, 1.33, 1.41, 0.03)], roof)
    for sx in (-1, 1):
        m.box(sx * 0.68, 0.96, -0.32, 0.08, 0.5, 0.12, roof)
        m.quad([(sx * 0.34, 1.07, 0.9), (sx * 0.14, 1.07, 0.9), (sx * 0.02, 1.38, 0.42), (sx * 0.22, 1.38, 0.42)], (0, 0.5, 1), GLINT)
    m.loft([(0.95, 0.07, 0.98, 1.05, 0.02), (1.9, 0.05, 0.86, 1.0, 0.02), (2.2, 0.03, 0.78, 0.94, 0.01)], CHROME)  # bonnet spear
    m.box(0, 0.44, 2.13, 1.0, 0.32, 0.1, DARK, hide="k")
    for i in range(5):
        m.box(-0.36 + i * 0.18, 0.44, 2.18, 0.07, 0.32, 0.08, CHROME, hide="kb")
    _bumpers(m)
    m.box(0, 0.24, 0, 1.6, 0.1, 3.9, INK, hide="b")
    _wheels(m, 1.0, (-1.42, 1.38))


def car(m: Model) -> None:
    _sedan(m, RED, WHITE, True, WHITE)


def taxi(m: Model) -> None:
    _sedan(m, YELLOW, YELLOW, False, INK)
    for sx in (-1, 1):  # chequer band on the doors
        for i in range(6):
            z = -0.5 + i * 0.17
            y = 0.73 + (i % 2) * 0.09
            m.quad([(sx * 1.0, y, z), (sx * 1.0, y, z + 0.17), (sx * 1.0, y + 0.09, z + 0.17), (sx * 1.0, y + 0.09, z)], (sx, 0, 0), INK)
    m.box(0, 1.6, -0.3, 0.74, 0.28, 0.28, WHITE, glow=True, hide="b", top=(0.9, 0.7))
    m.box(0, 1.6, -0.3, 0.84, 0.07, 0.38, INK, hide="b")
    for k, y in ((-1, 0.0), (1, 0.0)):  # chequered band across bonnet and boot reads from above
        for i in range(4):
            for j in range(2):
                x = -0.42 + i * 0.24 + (0.12 if j else 0)
                z0, z1 = (1.02 + j * 0.12, 1.14 + j * 0.12) if k > 0 else (-1.72 + j * 0.12, -1.6 + j * 0.12)
                h0, h1 = (1.0 - (z0 - 0.8) * 0.044, 1.0 - (z1 - 0.8) * 0.044) if k > 0 else (0.985 + (z0 + 2) * 0.04, 0.985 + (z1 + 2) * 0.04)
                m.quad([(x, h0 + 0.012, z0), (x + 0.12, h0 + 0.012, z0), (x + 0.12, h1 + 0.012, z1), (x, h1 + 0.012, z1)], (0, 1, 0), INK)


def police(m: Model) -> None:
    _sedan(m, "#2b3f8f", WHITE, False, WHITE)
    for sx in (-1, 1):
        m.box(sx * 0.955, 0.36, 0.02, 0.09, 0.56, 1.05, WHITE, hide="b" + ("l" if sx > 0 else "r"))
        with m.at(sx * 1.0, 0.66, 0.02, ry=90 * sx):
            m.quad([(x, y, 0.03) for x, y in star(5, 0.23, 0.11)], (0, 0, 1), GOLD)
    m.box(0, 1.6, -0.3, 1.1, 0.07, 0.26, CHROME, hide="b")
    for sx, c in ((-1, "#ff3b30"), (1, "#3b8cff")):
        m.lathe(sx * 0.36, 1.66, -0.3, [(0.17, 0), (0.17, 0.13), (0.1, 0.22), (0, 0.25)], c, 7, glow=True, hide="b")
    m.box(0, 1.66, -0.3, 0.2, 0.18, 0.2, CHROME, hide="b", top=(1.3, 1.3))
    with m.at(0, 1.0, 1.32, rx=-87):
        m.prism(star(5, 0.34, 0.16), 0, 0.09, GOLD, hide="k")
    with m.at(0, 0.98, -1.72, rx=-92):
        m.rect(0, -0.16, 0.03, 0.8, 0.3, WHITE)


def van(m: Model) -> None:
    """Bakery-style step van: two-tone, round nose, roof rack of parcels."""
    top, low = "#fff3d6", "#1c9aa8"
    m.loft([(-2.35, 1.0, 0.34, 1.16, 0.1), (1.0, 1.02, 0.32, 1.16, 0.1), (1.9, 0.98, 0.34, 1.12, 0.2), (2.28, 0.82, 0.42, 1.0, 0.18)], low)
    m.loft([(-2.33, 0.96, 1.1, 2.26, 0.18), (-2.2, 1.0, 1.1, 2.36, 0.2), (0.9, 1.0, 1.1, 2.36, 0.2), (1.25, 0.96, 1.1, 2.26, 0.2), (1.85, 0.9, 1.05, 1.16, 0.03)],
           [top, top, top, GLASS])
    m.box(0, 1.1, 0, 2.06, 0.1, 4.0, RED)
    for sx in (-1, 1):
        m.quad([(sx * 1.012, 1.32, 0.2), (sx * 1.012, 1.32, 0.95), (sx * 1.012, 2.02, 0.88), (sx * 1.012, 2.02, 0.2)], (sx, 0, 0), GLASS)
        with m.at(sx * 1.0, 1.66, -1.0, ry=90 * sx):  # loaf badge on the flank
            m.disc(0, 0, 0.02, 0.46, RED, 16)
            m.disc(0, 0, 0.035, 0.37, YELLOW, 16)
            m.prism(star(4, 0.32, 0.12), 0.03, 0.06, WHITE, hide="k")
        m.quad([(sx * 0.62, 1.24, 1.83), (sx * 0.36, 1.24, 1.83), (sx * 0.26, 2.1, 1.36), (sx * 0.52, 2.1, 1.36)], (0, 0.4, 1), GLINT)
        with m.at(sx * 0.68, 0.74, 2.12, rx=90):
            m.cyl(0, 0, 0, 0.21, 0.14, CHROME, 10, hide="b")
            m.lathe(0, 0.13, 0, [(0.15, 0), (0.1, 0.05), (0, 0.07)], LIT, 10, glow=True, hide="b")
        m.box(sx * 0.8, 0.7, -2.36, 0.2, 0.24, 0.08, "#ff4a3a", 0.02, glow=True)
        with m.at(0, 0, 0, ry=180):
            m.rect(sx * 0.42, 1.3, 2.345, 0.6, 0.62, GLASS)
    m.box(0, 0.5, 2.24, 0.8, 0.3, 0.08, CHROME)
    for i in range(3):
        m.box(0, 0.54 + i * 0.09, 2.27, 0.7, 0.04, 0.06, DARK)
    _bumpers(m)
    for x, z, w, h, d, c in ((-0.3, -1.4, 0.8, 0.24, 0.7, TAN), (0.45, -0.9, 0.5, 0.2, 0.8, CYAN), (-0.25, -0.5, 0.7, 0.17, 0.6, YELLOW)):
        m.box(x, 2.35, z, w, h, d, c, 0.03, hide="b")
        m.box(x, 2.355, z, 0.1, h, d + 0.02, WHITE, hide="b")
    m.box(0, 0.26, 0, 1.7, 0.1, 3.9, INK, hide="b")
    _wheels(m, 1.02, (-1.45, 1.4), 0.38)


# -- street furniture -------------------------------------------------------------
def hydrant(m: Model) -> None:
    with m.at(s=1.16):  # a touch over life size so it reads from 27 m
        _hydrant(m)


def _hydrant(m: Model) -> None:
    m.lathe(0, 0, 0, [(0.27, 0), (0.27, 0.07), (0.17, 0.1), (0.17, 0.52), (0.24, 0.55), (0.24, 0.62), (0.2, 0.66), (0.17, 0.78), (0.08, 0.86), (0.07, 0.94)],
            [DRED, DRED, RED, RED, YELLOW, YELLOW, RED, RED, YELLOW], 10)
    for ry in (90, -90, 0):
        with m.at(0, 0.4, 0, ry=ry):
            with m.at(rx=90):
                m.cyl(0, 0.14, 0, 0.09 if ry else 0.12, 0.13, RED, 8, hide="b")
                m.cyl(0, 0.26, 0, 0.12 if ry else 0.15, 0.08, YELLOW, 8, hide="b")


def bench(m: Model) -> None:
    for sx in (-1, 1):
        m.box(sx * 0.75, 0, -0.02, 0.1, 0.42, 0.56, DARK, 0.03)
        m.box(sx * 0.75, 0.6, 0.02, 0.12, 0.07, 0.56, DARK, 0.02)
        m.box(sx * 0.75, 0.4, 0.24, 0.1, 0.22, 0.08, DARK)
        with m.at(sx * 0.75, 0.4, -0.24, rx=-12):
            m.box(0, 0, 0, 0.1, 0.58, 0.08, DARK)
    for i in range(3):
        m.box(0, 0.42, 0.18 - i * 0.18, 1.86, 0.07, 0.15, WOOD, 0.02)
    with m.at(0, 0.4, -0.2, rx=-12):
        for i in range(3):
            m.box(0, 0.12 + i * 0.18, 0, 1.86, 0.14, 0.07, "#d3863f" if i == 2 else WOOD, 0.02)


def lamp(m: Model) -> None:
    iron, trim = "#22665f", GOLD
    m.lathe(0, 0, 0, [(0.3, 0), (0.3, 0.16), (0.2, 0.24), (0.2, 0.55), (0.12, 0.7), (0.085, 0.8), (0.07, 3.5), (0.16, 3.6), (0.16, 3.68)],
            [iron, iron, iron, trim, iron, iron, trim, trim], 8)
    for sx in (-1, 1):
        m.tube([(0, 3.3, 0), (sx * 0.3, 3.22, 0), (sx * 0.55, 3.36, 0), (sx * 0.58, 3.6, 0)], 0.05, iron, 6)
        m.lathe(sx * 0.58, 3.58, 0, [(0.07, 0), (0.15, 0.08)], trim, 8)
        m.ball(sx * 0.58, 3.84, 0, 0.21, LIT, 10, 6, glow=True)
        m.lathe(sx * 0.58, 4.0, 0, [(0.17, 0), (0.05, 0.1), (0, 0.16)], iron, 8)
    m.ball(0, 3.98, 0, 0.3, LIT, 10, 6, glow=True)
    m.lathe(0, 4.2, 0, [(0.25, 0), (0.08, 0.13), (0.04, 0.2), (0, 0.32)], iron, 8)


def trash(m: Model) -> None:
    with m.at(s=1.12):  # a touch over life size so it reads from 27 m
        _trash(m)


def _trash(m: Model) -> None:
    m.lathe(0, 0, 0, [(0.27, 0), (0.3, 0.3), (0.34, 0.34), (0.32, 0.38), (0.34, 0.64), (0.37, 0.68), (0.35, 0.73), (0.36, 0.86)],
            [STEEL, CHROME, STEEL, STEEL, CHROME, STEEL, STEEL], 12)
    m.disc(0, 0.865, 0, 0.32, INK, 12, facing=(0, 1, 0), phase=0.5)
    for sx in (-1, 1):
        m.tube([(sx * 0.33, 0.62, -0.12), (sx * 0.43, 0.6, -0.1), (sx * 0.43, 0.6, 0.1), (sx * 0.33, 0.62, 0.12)], 0.025, DARK, 5)
    with m.at(0.12, 0.93, -0.02, rz=-20, rx=-8):
        m.lathe(0, 0, 0, [(0.4, 0), (0.4, 0.06), (0.28, 0.13), (0, 0.17)], [STEEL, CHROME, CHROME], 12)
        m.tube([(-0.09, 0.14, 0), (-0.08, 0.23, 0), (0.08, 0.23, 0), (0.09, 0.14, 0)], 0.028, DARK, 5)
    with m.at(-0.22, 0.8, 0.14, rz=24, rx=14):
        m.box(0, 0, 0, 0.2, 0.32, 0.03, PAPER)
        m.box(0, 0.06, 0.018, 0.14, 0.12, 0.01, MAGENTA, hide="k")
    m.lathe(-0.24, 0.76, -0.12, [(0.05, 0), (0.09, 0.24)], RED, 7)


def mailbox(m: Model) -> None:
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box(sx * 0.27, 0, sz * 0.22, 0.09, 0.24, 0.09, DBLUE)
    pts: list[V2] = [(-0.3, 0.2), (0.3, 0.2)] + [(0.3 * math.cos(a), 0.92 + 0.36 * math.sin(a)) for a in (math.pi * i / 8 for i in range(9))]
    with m.at(ry=90):
        m.prism([(x, y) for x, y in pts], -0.34, 0.34, BLUE)
        for z in (-0.355, 0.325):
            m.prism([(x * 1.06, 0.92 + (y - 0.92) * 1.04) for x, y in pts], z, z + 0.03, DBLUE)
    m.box(0, 0.5, 0.3, 0.68, 0.16, 0.02, WHITE, hide="k")
    m.box(0, 0.42, 0.3, 0.68, 0.08, 0.02, RED, hide="k")
    with m.at(0, 1.02, 0.29, rx=-22):
        m.box(0, 0, 0, 0.5, 0.18, 0.05, CHROME, 0.02)
        m.box(0, 0.11, 0.04, 0.36, 0.045, 0.05, INK)
    with m.at(0, 0.78, 0.305):
        m.prism(star(5, 0.11, 0.05), 0, 0.02, YELLOW, hide="k")


def phonebooth(m: Model) -> None:
    f, glass = RED, "#bfe9f5"
    m.box(0, 0, 0, 1.14, 0.12, 1.14, DSTONE, 0.03)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box(sx * 0.48, 0.1, sz * 0.48, 0.11, 2.15, 0.11, f)
    m.box(0, 0.12, -0.48, 0.9, 2.1, 0.05, glass, hide="b")
    for sx in (-1, 1):
        m.box(sx * 0.48, 0.12, 0, 0.05, 2.1, 0.86, glass, hide="b")
        for y in (0.12, 0.85, 1.55):
            m.box(sx * 0.49, y, 0, 0.09, 0.09, 0.86, f)
        m.quad([(sx * 0.512, 1.0, -0.2), (sx * 0.512, 1.0, 0.0), (sx * 0.512, 1.5, 0.25), (sx * 0.512, 1.5, 0.05)], (sx, 0, 0), WHITE)
    # folded-open door on the left
    with m.at(-0.42, 0.12, 0.52, ry=-62):
        m.box(0.2, 0, 0, 0.4, 2.0, 0.05, glass)
        for y in (0, 0.7, 1.9):
            m.box(0.2, y, 0, 0.42, 0.1, 0.08, f)
    m.box(0, 2.06, 0.5, 0.98, 0.09, 0.08, f)
    m.box(0, 2.22, 0, 1.2, 0.28, 1.2, WHITE, 0.03, glow=True)
    m.box(0, 2.2, 0, 1.26, 0.06, 1.26, f)
    m.box(0, 2.46, 0, 1.3, 0.12, 1.3, f, 0.04)
    m.box(0, 2.58, 0, 0.9, 0.1, 0.9, DRED, 0.04, hide="b")
    with m.at(0, 2.76, 0, rz=-14, ry=-18):  # giant handset on the roof
        m.tube([(-0.44, 0.0, 0), (-0.3, 0.2, 0), (0.3, 0.2, 0), (0.44, 0.0, 0)], [0.1, 0.11, 0.11, 0.1], INK, 6)
        for sx in (-1, 1):
            with m.at(sx * 0.46, 0.02, 0, rz=sx * 16):
                m.lathe(0, -0.13, 0, [(0.2, 0), (0.2, 0.1), (0.13, 0.2)], [YELLOW, INK], 8)
    # telephone
    m.box(0, 1.1, -0.38, 0.4, 0.55, 0.18, DARK, 0.03)
    with m.at(0.04, 1.42, -0.28, rx=90):
        m.cyl(0, 0, 0, 0.11, 0.03, CHROME, 8, hide="b")
    m.box(-0.14, 1.2, -0.27, 0.07, 0.36, 0.08, INK, 0.02)
    m.box(0, 0.98, -0.32, 0.6, 0.05, 0.28, CHROME)
    m.box(0.02, 1.03, -0.3, 0.34, 0.07, 0.22, YELLOW)


def newsstand(m: Model) -> None:
    g, dg = "#1f8a70", "#14604f"
    m.box(0, 0, 0.05, 2.9, 0.12, 2.2, dg, hide="b")
    m.box(0, 0.12, -0.92, 2.7, 2.1, 0.1, g)
    for sx in (-1, 1):
        m.box(sx * 1.3, 0.12, -0.45, 0.1, 2.1, 0.9, g)
        m.box(sx * 1.28, 0.12, 0.02, 0.13, 2.1, 0.13, dg)
    m.box(0, 0.12, 0.2, 2.6, 0.76, 0.5, g)
    m.box(0, 0.88, 0.1, 2.75, 0.08, 0.7, WOOD, 0.02)
    # sloped rack of comics in front, laid out for a camera above
    covers = [RED, CYAN, YELLOW, MAGENTA, BLUE, "#7fcf4a", GOLD, WHITE]
    with m.at(0, 0.14, 1.06, rx=-52):
        m.box(0, -0.02, -0.12, 2.75, 1.02, 0.1, WOOD)
        for row in range(2):
            m.box(0, row * 0.49, -0.01, 2.75, 0.05, 0.08, dg, hide="k")
            for i in range(6):
                c = covers[(i * 3 + row * 4) % 8]
                x = -1.1 + i * 0.44
                y = 0.06 + row * 0.49
                m.box(x, y, 0.0, 0.36, 0.41, 0.025, c, hide="k")
                m.rect(x, y + 0.29, 0.032, 0.32, 0.09, INK if c in (YELLOW, WHITE, CYAN) else YELLOW)
                if (i + row) % 3 == 0:
                    m.disc(x, y + 0.15, 0.032, 0.11, covers[(i * 3 + row * 4 + 7) % 8], 8)
                elif (i + row) % 3 == 1:
                    m.quad([(x - 0.13, y + 0.04, 0.032), (x + 0.13, y + 0.04, 0.032), (x, y + 0.26, 0.032)], (0, 0, 1), covers[(i * 3 + row * 4 + 5) % 8])
                else:
                    m.quad([(px * 0.9 + x, py * 0.9 + y + 0.15, 0.032) for px, py in star(4, 0.15, 0.06)], (0, 0, 1), covers[(i * 3 + row * 4 + 3) % 8])
    for x, c, n in ((-1.0, WHITE, 3), (-0.45, YELLOW, 2), (0.95, CYAN, 3)):  # stacks on the counter
        for j in range(n):
            with m.at(x, 0.96 + j * 0.07, 0.2, ry=j * 9 - 8):
                m.box(0, 0, 0, 0.38, 0.065, 0.42, c if j == n - 1 else PAPER, hide="b")
    m.box(0.3, 0.96, 0.2, 0.34, 0.26, 0.3, RED, 0.03, hide="b")  # till
    m.box(0, 2.2, -0.42, 2.9, 0.12, 1.1, dg)
    n = 9  # striped awning, kept short so the rack stays visible
    for i in range(n):
        w = 3.0 / n
        x = -1.5 + w * (i + 0.5)
        c = RED if i % 2 == 0 else WHITE
        m.solid([(x + sx * w / 2, y, z) for y, z in ((2.3, 0.05), (2.4, 0.05), (2.06, 0.55), (2.14, 0.55)) for sx in (-1, 1)],
                [(0, 1, 3, 2), (4, 5, 7, 6), (2, 3, 7, 6), (0, 1, 5, 4), (0, 2, 6, 4), (1, 3, 7, 5)], c)
        m.prism([(x - w / 2, 2.14), (x + w / 2, 2.14), (x + w / 2, 1.98), (x, 1.9), (x - w / 2, 1.98)], 0.53, 0.57, c)
        m.box(x, 2.3, -0.47, w, 0.1, 1.06, c, hide="b")
    with m.at(0, 2.4, -0.4, rx=-28):  # sign: a giant folded paper
        m.box(0, 0, 0, 1.9, 0.62, 0.1, PAPER, 0.02)
        m.rect(0, 0.4, 0.06, 1.7, 0.14, INK)
        m.rect(-0.45, 0.07, 0.06, 0.78, 0.27, MAGENTA)
        for k in range(3):
            m.rect(0.42, 0.08 + k * 0.1, 0.06, 0.8, 0.05, STEEL)


def hotdog(m: Model) -> None:
    m.box(0, 0.42, 0, 1.7, 0.62, 0.86, RED, 0.05)
    m.box(0, 1.02, 0, 1.82, 0.08, 0.98, CHROME, 0.02)
    m.box(0, 0.62, 0.42, 1.5, 0.2, 0.05, YELLOW)
    for i in range(4):
        m.disc(-0.54 + i * 0.36, 0.72, 0.45, 0.075, WHITE if i % 2 else RED, 8)
    for sx in (-1, 1):
        with m.at(sx * 0.5, 0.33, 0.4, rx=90):
            m.cyl(0, 0, 0, 0.33, 0.1, TYRE, 12)
            m.cyl(0, 0.09, 0, 0.22, 0.03, YELLOW, 8, hide="b")
            m.cyl(0, 0.11, 0, 0.07, 0.04, RED, 6, hide="b")
        with m.at(sx * 0.5, 0.33, -0.5, rx=90):
            m.cyl(0, 0, 0, 0.33, 0.1, TYRE, 12)
    m.tube([(0.84, 0.9, 0.3), (1.05, 0.96, 0.3), (1.14, 0.98, 0.2), (1.14, 0.98, -0.2), (1.05, 0.96, -0.3), (0.84, 0.9, -0.3)], 0.035, DARK, 5)
    # giant hot dog lying along the front edge
    with m.at(-0.12, 1.36, 0.2, rz=4, ry=5):
        m.box(0, -0.32, 0, 0.7, 0.3, 0.2, CHROME, hide="b")
        for sz in (-1, 1):
            m.tube([(-0.66, 0, sz * 0.15), (-0.54, 0, sz * 0.17), (0.54, 0, sz * 0.17), (0.66, 0, sz * 0.15)], [0.09, 0.2, 0.2, 0.09], "#f2ae58", 8)
        m.tube([(-0.92, 0.16, 0), (-0.84, 0.14, 0), (-0.4, 0.12, 0), (0.4, 0.12, 0), (0.84, 0.14, 0), (0.92, 0.16, 0)],
               [0.05, 0.14, 0.155, 0.155, 0.14, 0.05], "#d8432c", 8)
        m.tube([(-0.7 + i * 0.2, 0.29, 0.075 * (-1) ** i) for i in range(8)], 0.04, YELLOW, 4)
    # umbrella on the far corner
    ux, uz, ur = 0.5, -0.42, 0.86
    m.cyl(ux, 1.05, uz, 0.035, 1.5, CHROME, 6)
    n = 8
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = [(r * math.sin(t), h, r * math.cos(t)) for r, h in ((ur, 0), (ur * 0.62, 0.25)) for t in (a, b)]
        c = YELLOW if i % 2 else RED
        with m.at(ux, 2.3, uz):
            mid = (a + b) / 2
            up: V3 = (math.sin(mid), 1.4, math.cos(mid))
            m.quad([p[0], p[1], p[3], p[2]], up, c)
            m.quad([p[2], p[3], (0, 0.4, 0)], up, c)
            m.quad([p[0], p[1], (0, 0.1, 0)], (0, -1, 0), DRED)
            q: list[V3] = [p[0], p[1], (p[1][0], -0.12, p[1][2]), (p[0][0], -0.12, p[0][2])]
            m.quad(q, (math.sin(mid), 0, math.cos(mid)), WHITE)
            m.quad(q, (-math.sin(mid), 0, -math.cos(mid)), WHITE)
    m.ball(ux, 2.73, uz, 0.06, WHITE, 6, 4)


def barrier(m: Model) -> None:
    for sx in (-1, 1):
        for rx in (-16, 16):
            with m.at(sx * 0.72, -0.068, 0, rx=rx):
                m.box(0, 0, 0.29 if rx < 0 else -0.29, 0.12, 1.02, 0.08, YELLOW)
    for y in (0.72, 0.3):
        n = 6
        w = 2.0 / n
        for i in range(n):  # slanted stripes made of parallelogram blocks
            x = -1 + i * w
            sk = 0.1
            l0, l1 = (x if i == 0 else x - sk), (x if i == 0 else x + sk)
            r0, r1 = (x + w if i == n - 1 else x + w - sk), (x + w if i == n - 1 else x + w + sk)
            m.prism([(l0, y), (r0, y), (r1, y + 0.26), (l1, y + 0.26)], -0.06 + (0.0 if y > 0.5 else 0), 0.06, RED if i % 2 == 0 else WHITE)
    for sx in (-1, 1):
        m.box(sx * 0.72, 0.98, 0, 0.16, 0.08, 0.16, DARK)
        m.lathe(sx * 0.72, 1.06, 0, [(0.1, 0), (0.12, 0.1), (0.08, 0.2), (0, 0.23)], "#ffb020", 8, glow=True, hide="b")


def dumpster(m: Model) -> None:
    g, dg = "#2f8f6a", "#1e6650"
    pts: list[V2] = [(-0.62, 0.16), (0.55, 0.16), (0.74, 1.0), (0.74, 1.12), (-0.62, 1.32)]
    with m.at(ry=-90):
        m.prism(pts, -1.08, 1.08, g)
    for x in (-0.9, -0.3, 0.3, 0.9):
        with m.at(x, 0.16, 0.555, rx=12.7):
            m.box(0, 0, 0.03, 0.1, 0.84, 0.09, dg)
    m.box(0, 0.98, 0.76, 2.24, 0.14, 0.1, dg, 0.02)
    m.quad([(0.06, 1.325, -0.55), (1.0, 1.325, -0.55), (1.0, 1.135, 0.66), (0.06, 1.135, 0.66)], (0, 1, 0), INK)
    for sx in (-1, 1):
        m.box(sx * 1.12, 0.6, 0.05, 0.12, 0.16, 0.9, dg, 0.02)
        for z in (-0.45, 0.4):
            with m.at(sx * 0.9, 0.09, z, rz=90):
                m.cyl(0, -0.05, 0, 0.1, 0.1, INK, 8)
    with m.at(-0.54, 1.33, -0.62, rx=8.4):  # left lid shut
        m.box(0, 0, 0.7, 1.04, 0.07, 1.42, DARK, 0.02)
        for x in (-0.25, 0.25):
            m.box(x, 0.06, 0.7, 0.08, 0.05, 1.3, STEEL, hide="b")
    with m.at(0.54, 1.33, -0.66, rx=-98):  # right lid thrown open
        m.box(0, 0, 0.3, 1.04, 0.06, 0.62, DARK, 0.02)
    m.blob(0.35, 1.2, 0.05, 0.36, ("#5b5f86", DARK), (1, 0.8, 1), 3, 3, 9, 0.08)
    m.blob(0.78, 1.16, -0.2, 0.28, (WHITE, STONE), (1, 0.9, 1), 3, 5, 8, 0.08)
    with m.at(0.7, 1.12, 0.36, rx=-20, rz=-14):
        m.box(0, 0, 0, 0.36, 0.22, 0.24, TAN, 0.01)


def trafficlight(m: Model) -> None:
    pole = "#2f7a5a"
    m.lathe(0, 0, 0, [(0.26, 0), (0.26, 0.14), (0.14, 0.3), (0.085, 0.5), (0.075, 4.3), (0.12, 4.32), (0, 4.5)],
            [DARK, DARK, pole, pole, GOLD, GOLD], 8)
    m.box(0.13, 1.1, 0.1, 0.22, 0.32, 0.14, YELLOW, 0.03)

    def head() -> None:
        m.box(0, 0, 0, 0.46, 1.24, 0.34, YELLOW, 0.06)
        for j, c in enumerate(("#38d66b", "#ffc62e", "#ff3b30")):
            y = 0.23 + j * 0.37
            with m.at(0, y, 0.17, rx=78):
                m.cyl(0, -0.03, 0, 0.175, 0.06, INK, 10, hide="b")
                m.lathe(0, 0.02, 0, [(0.15, 0), (0.13, 0.08), (0.07, 0.13), (0, 0.15)], c, 10, glow=True, hide="b")
            m.box(0, y + 0.17, 0.25, 0.32, 0.035, 0.16, INK)

    m.tube([(0, 4.1, 0), (0.5, 4.3, 0.0), (1.5, 4.34, 0.0), (2.0, 4.34, 0.0)], 0.06, pole, 6)
    with m.at(1.75, 3.1, 0.05):
        head()
    m.box(1.75, 4.26, 0.02, 0.12, 0.14, 0.12, DARK)
    with m.at(0, 2.35, 0.2):
        head()


def planter(m: Model) -> None:
    m.box(0, 0, 0, 1.74, 0.12, 0.92, DSTONE, 0.03)
    m.box(0, 0.1, 0, 1.5, 0.42, 0.7, STONE, 0.03, top=(1.12, 1.2))
    m.box(0, 0.5, 0, 1.84, 0.12, 1.0, "#efe8d8", 0.04)
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        m.blob(x, 0.72, 0.02, 0.36, ("#74bf4a", LEAF), (1, 0.75, 1), 4, 11 + i, 16, 0.12)
    for i in range(9):
        x = -0.7 + i * 0.175
        z = (0.24, -0.1, 0.08)[i % 3]
        y = 0.94 + (0.04, 0.1, 0.13)[i % 3] - abs(x) * 0.1
        c = (RED, YELLOW, MAGENTA)[i % 3]
        with m.at(x, y, z, rx=24, rz=-x * 25):
            m.lathe(0, 0, 0, [(0.03, -0.1), (0.13, 0.02), (0.05, 0.05)], c, 6)
            m.lathe(0, 0.045, 0, [(0.05, 0), (0, 0.04)], WHITE if c == YELLOW else YELLOW, 5, hide="b")


def tree_a(m: Model) -> None:
    """Round street oak in an iron-collared bed."""
    m.box(0, 0, 0, 1.0, 0.1, 1.0, BROWN, 0.03, hide="b")
    m.tube([(0, 0, 0), (0.02, 0.35, 0), (-0.04, 1.0, 0.02), (0.04, 1.9, 0)], [0.3, 0.19, 0.15, 0.13], WOOD, 7)
    m.tube([(-0.02, 1.0, 0), (0.45, 1.5, 0.2)], [0.1, 0.07], WOOD, 5)
    m.tube([(-0.02, 1.1, 0), (-0.45, 1.6, -0.1)], [0.1, 0.07], WOOD, 5)
    greens = (("#7cc64b", LEAF), ("#68b84a", LEAF))
    for i, (x, y, z, r) in enumerate(((0, 2.7, 0, 1.05), (0.82, 2.05, 0.3, 0.7), (-0.8, 2.15, 0.22, 0.72), (0.15, 2.0, 0.75, 0.62),
                                      (0.1, 2.15, -0.78, 0.68), (-0.35, 3.15, 0.25, 0.62))):
        m.blob(x, y, z, r, greens[i % 2], (1, 0.86, 1), 5 if r > 1 else 4, i, 34 if r > 1 else 22)


def tree_b(m: Model) -> None:
    """Tiered cartoon fir, each skirt a chunky star so it reads from above."""
    m.cyl(0, 0, 0, 0.22, 0.8, WOOD, 7, 0.16)
    m.lathe(0, 0, 0, [(0.55, 0), (0.48, 0.12)], BROWN, 9, hide="b")
    n = 9
    for k, (y, r, h) in enumerate(((0.62, 1.32, 1.25), (1.4, 1.05, 1.15), (2.12, 0.78, 1.05), (2.8, 0.48, 1.0))):
        vs: list[V3] = []
        for i in range(n * 2):
            a = math.pi * (i + k * 0.7) / n
            rr = r if i % 2 == 0 else r * 0.74
            vs.append((rr * math.sin(a), y - (0.1 if i % 2 == 0 else -0.06), rr * math.cos(a)))
        vs += [(0, y + h, 0), (0, y + 0.18, 0)]
        fs = [(i, (i + 1) % (2 * n), 2 * n) for i in range(2 * n)] + [((i + 1) % (2 * n), i, 2 * n + 1) for i in range(2 * n)]
        cols = [("#3f9a55" if i % 2 else "#63bb55") for i in range(2 * n)] + ["#256246"] * (2 * n)
        m.solid(vs, [tuple(f) for f in fs], cols)


# -- centrepiece ------------------------------------------------------------------
def statue(m: Model) -> None:
    """Fountain with a caped hero in green copper holding up a star."""
    stone, lit = STONE, "#efe8d8"
    m.lathe(0, 0, 0, [(2.75, 0), (2.75, 0.2), (2.5, 0.22), (2.45, 0.52), (2.68, 0.58), (2.68, 0.74), (2.2, 0.74), (2.15, 0.5), (0, 0.5)],
            [DSTONE, DSTONE, stone, stone, lit, lit, stone, CYAN], 14, hide="b")
    for i in range(7):  # ripple dashes
        a, b = math.pi * 2 * (i + 0.12) / 7, math.pi * 2 * (i + 0.68) / 7
        m.quad([(r * math.sin(t), 0.53, r * math.cos(t)) for r, t in ((1.93, a), (2.05, a), (2.05, b), (1.93, b))], (0, 1, 0), "#b9ecf7")
    for i in range(4):  # spouts
        with m.at(ry=45 + i * 90):
            m.ball(0, 0.98, 0.86, 0.17, GOLD, 6, 4)
            m.tube([(0, 1.0, 0.95), (0, 1.3, 1.15), (0, 1.22, 1.42), (0, 0.5, 1.68)], [0.05, 0.08, 0.09, 0.14], "#c9f3fb", 4)
            m.lathe(0, 0.5, 1.68, [(0.3, 0), (0.14, 0.1), (0, 0.12)], WHITE, 6, hide="b")
    m.lathe(0, 0.4, 0, [(1.0, 0), (1.0, 0.25), (0.78, 0.32), (0.74, 0.8), (0.95, 0.88), (0.95, 1.05)], [stone, lit, stone, lit, lit], 8, hide="b")
    with m.at(0, 1.0, 0.72):
        m.prism(star(5, 0.22, 0.1), 0, 0.06, GOLD, hide="k")
    b, d, hl = "#8cecc6", "#3fae9a", "#d6ffe6"
    with m.at(0, 1.43, 0, ry=10, s=(1.22, 1.13, 1.22)):
        for sx, zz in ((-1, 0.12), (1, -0.08)):
            m.tube([(sx * 0.32, 0.28, zz), (sx * 0.3, 0.55, zz), (sx * 0.17, 0.95, 0)], [0.17, 0.18, 0.21], b, 6)
            m.box(sx * 0.34, -0.02, zz + 0.07, 0.29, 0.17, 0.52, d, 0.05, hide="b")
            m.lathe(sx * 0.33, 0.08, zz, [(0.16, 0), (0.24, 0.34)], d, 6, hide="b")
        m.lathe(0, 0.86, 0, [(0.29, 0), (0.29, 0.12), (0.28, 0.22), (0.5, 0.62), (0.5, 0.8), (0.32, 0.93), (0.13, 0.98)],
                [d, hl, b, b, b, b], 8, squash=0.68, hide="bt")
        with m.at(0, 1.52, 0.33, rx=-6):
            m.prism(star(5, 0.2, 0.09), 0, 0.05, YELLOW, hide="k")
        m.lathe(0, 1.8, 0.03, [(0.17, 0), (0.23, 0.12), (0.25, 0.3), (0.2, 0.46), (0.08, 0.52)], hl, 8, hide="b")
        m.box(0, 1.84, 0.16, 0.26, 0.15, 0.17, hl, 0.04)
        m.box(0, 1.98, -0.1, 0.5, 0.38, 0.3, d, 0.09)  # hair: back, crown and a swept quiff
        with m.at(0.03, 2.27, 0.05, rx=-12, rz=-8):
            m.loft([(-0.2, 0.16, -0.04, 0.12, 0.04), (0.08, 0.23, -0.02, 0.17, 0.06), (0.25, 0.17, 0.04, 0.22, 0.07)], d)
        for sx in (-1, 1):
            m.quad([(sx * 0.05, 2.08, 0.262), (sx * 0.14, 2.08, 0.235), (sx * 0.15, 2.14, 0.24), (sx * 0.05, 2.12, 0.268)], (0, 0, 1), "#246a64")
        m.ball(0.48, 1.6, 0, 0.22, b, 6, 4)  # raised arm with star, other fist on hip
        m.tube([(0.5, 1.6, 0), (0.68, 1.95, 0.02), (0.66, 2.3, 0.06)], [0.17, 0.15, 0.13], b, 6)
        m.lathe(0.66, 2.2, 0.05, [(0.15, 0), (0.21, 0.14)], d, 6)
        m.ball(0.66, 2.46, 0.06, 0.19, d, 6, 4)
        with m.at(0.66, 2.84, 0.06, rx=-30):
            m.prism(star(5, 0.45, 0.2), -0.01, 0.1, YELLOW, shrink=0.8, hide="k")
            m.prism(star(5, 0.45, 0.2), -0.01, -0.12, YELLOW, shrink=0.8, hide="k")
        m.ball(-0.48, 1.6, 0, 0.22, b, 6, 4)
        m.tube([(-0.5, 1.58, 0), (-0.84, 1.28, -0.02), (-0.44, 1.0, 0.14)], [0.17, 0.15, 0.13], b, 6)
        m.ball(-0.4, 1.0, 0.16, 0.17, d, 6, 4)
        rows: list[list[V3]] = [[(-0.46, 1.74, -0.12), (0, 1.8, -0.24), (0.46, 1.74, -0.12)], [(-0.85, 1.12, -0.42), (-0.15, 1.12, -0.6), (0.5, 1.12, -0.42)],
                                [(-1.35, 0.55, -0.55), (-0.55, 0.45, -0.85), (0.42, 0.45, -0.6)], [(-1.85, 0.42, -0.45), (-1.0, 0.1, -0.9), (0.15, 0.06, -0.75)]]
        for r0, r1 in zip(rows, rows[1:]):  # cape streaming to one side
            for k in range(2):
                qs = [r0[k], r0[k + 1], r1[k + 1], r1[k]]
                for tri in ([qs[0], qs[1], qs[2]], [qs[0], qs[2], qs[3]]):
                    m.quad(tri, (0, 0.3, -1), d if k else "#3a9a86")
                    m.quad(tri, (0, -0.3, 1), "#246a64")


# -- pick-up and projectiles ------------------------------------------------------
def longbox(m: Model) -> None:
    w, h, d, t = 1.4, 0.62, 0.74, 0.05
    card, inner = "#fbf7ec", "#cfc4ad"
    m.box(0, 0, 0, w, t, d, inner)
    for sz in (-1, 1):
        m.box(0, 0, sz * (d / 2 - t / 2), w, h, t, card)
    for sx in (-1, 1):
        m.box(sx * (w / 2 - t / 2), 0, 0, t, h, d - 2 * t, card)
        with m.at(sx * (w / 2), 0.34, 0, ry=90 * sx):
            m.prism([(-0.13, 0), (0.13, 0), (0.16, 0.05), (0.13, 0.1), (-0.13, 0.1), (-0.16, 0.05)], 0, 0.012, INK, hide="k")
            m.rect(0, 0.08, 0.008, 0.5, 0.12, CYAN)
    # printed front: colour band plus a burst
    zf = d / 2
    m.rect(0, 0.06, zf + 0.008, w - 0.02, 0.17, RED)
    m.rect(0, 0.25, zf + 0.008, w - 0.02, 0.045, YELLOW)
    with m.at(0, 0.28, zf + 0.01, rz=8):
        m.prism(star(11, 0.25, 0.17), 0, 0.015, INK, hide="k")
        m.prism(star(11, 0.215, 0.145), 0.01, 0.026, YELLOW, hide="k")
        m.prism(star(5, 0.13, 0.058), 0.02, 0.04, RED, hide="k")
    cols = [RED, YELLOW, CYAN, WHITE, MAGENTA, BLUE, GOLD, "#7fcf4a", WHITE, RED, CYAN, YELLOW, MAGENTA, WHITE, BLUE, GOLD, RED, CYAN]
    for i, c in enumerate(cols):
        x = -0.58 + i * 0.066
        with m.at(x, 0.05, 0, rz=-9 if i % 5 != 3 else -3):
            m.box(0, 0, 0, 0.045, 0.5 + (0.05 if i % 4 == 1 else 0) + (0.07 if i == 9 else 0), 0.56, c)
    lid = Model("lid")
    ly, lh = h - 0.12, 0.16
    lid.box(0, h, 0, w + 0.08, 0.045, d + 0.08, card, 0.015)
    for sz in (-1, 1):
        lid.box(0, ly, sz * (d / 2 + 0.022), w + 0.08, lh - 0.03, 0.035, "#efe6d2")
    for sx in (-1, 1):
        lid.box(sx * (w / 2 + 0.022), ly, 0, 0.035, lh - 0.03, d + 0.01, "#efe6d2")
    with lid.at(0, h + 0.045, 0.0, rx=-90):
        lid.prism(star(12, 0.33, 0.23, 0.04), 0, 0.012, RED, hide="k")
        lid.prism(star(5, 0.2, 0.09), 0.008, 0.028, YELLOW, hide="k")
    for sx in (-1, 1):
        lid.box(sx * 0.56, h + 0.045, 0, 0.1, 0.008, d + 0.06, CYAN, hide="b")
    m.children.append((lid, (0, h, -d / 2 - 0.04)))


def disc(m: Model) -> None:
    """Moth silhouette: broad rounded forewings, small hindwings, eyespots, feathered antennae."""
    half: list[V2] = [(0.0, 0.12), (0.1, 0.17), (0.24, 0.23), (0.34, 0.2), (0.355, 0.1), (0.31, 0.0), (0.22, -0.05), (0.27, -0.1), (0.27, -0.19), (0.19, -0.26),
                      (0.11, -0.23), (0.05, -0.12), (0.0, -0.12)]
    outline = half + [(-x, y) for x, y in reversed(half[1:-1])]
    with m.at(rx=-90):  # outline Y becomes -Z (forward)
        m.prism(outline, -0.02, 0.02, "#b4542b")
        for sz in (1, -1):
            inner = [(x * 0.84, y * 0.82) for x, y in half]
            for sx in (-1, 1):
                pts = [(sx * (x * 0.92 + 0.025), y + 0.004) for x, y in inner]
                m.prism(pts, sz * 0.018, sz * 0.03, CREAM, hide="k")
                for r, c, e in ((0.062, INK, 0.034), (0.046, CYAN, 0.038), (0.02, WHITE, 0.042)):
                    pp: list[V3] = [(sx * 0.225 + r * math.cos(k * math.pi / 5), 0.095 + r * math.sin(k * math.pi / 5), sz * e) for k in range(10)]
                    m.quad(pp, (0, 0, sz), c)
                q: list[V3] = [(sx * 0.2 + 0.035 * math.cos(k * math.pi / 3), -0.15 + 0.035 * math.sin(k * math.pi / 3), sz * 0.034) for k in range(6)]
                m.quad(q, (0, 0, sz), "#b4542b")
        m.tube([(0, -0.2, 0), (0, -0.08, 0), (0, 0.06, 0), (0, 0.17, 0), (0, 0.21, 0)], [0.02, 0.05, 0.055, 0.045, 0.02], DGOLD, 6)
        for sx in (-1, 1):
            m.tube([(sx * 0.02, 0.18, 0), (sx * 0.07, 0.27, 0), (sx * 0.14, 0.31, 0)], [0.012, 0.018, 0.006], DGOLD, 4)


def shield(m: Model) -> None:
    n = 12
    rim, hub = 0.5, 0.15

    def dome(r: float) -> float:
        return 0.12 * (1 - (r / rim) ** 2)

    for i in range(n * 2):  # sun rays: broad gold wedges between white ones
        a, b = math.pi * (i - 0.5) / n, math.pi * (i + 0.5) / n
        c = GOLD if i % 2 == 0 else "#fff6cf"
        for r0, r1 in ((hub, 0.3), (0.3, 0.43)):
            z0, z1 = dome(r0), dome(r1)
            p: list[V3] = [(r0 * math.sin(a), r0 * math.cos(a), z0), (r1 * math.sin(a), r1 * math.cos(a), z1),
                           (r1 * math.sin(b), r1 * math.cos(b), z1), (r0 * math.sin(b), r0 * math.cos(b), z0)]
            m.quad(p, (0, 0, 1), c, glow=True)
            m.quad([(x, y, -0.02) for x, y, _ in p], (0, 0, -1), DGOLD if i % 2 == 0 else GOLD)
    with m.at(rx=90):
        m.lathe(0, 0, 0, [(0.42, -0.03), (0.5, -0.02), (0.5, 0.05), (0.42, 0.075)], CYAN, 24, glow=True, hide="bt")
        m.lathe(0, 0.1, 0, [(hub + 0.02, -0.03), (hub, 0.04), (0.08, 0.09), (0, 0.1)], [CYAN, YELLOW, YELLOW], 12, glow=True, hide="b")
        m.lathe(0, 0, 0, [(0, -0.06), (hub, -0.02)], DGOLD, 12, hide="t")


def inkbomb(m: Model) -> None:
    with m.at(0, -0.055, 0):
        _flask(m)


def _flask(m: Model) -> None:
    m.lathe(0, -0.03, 0, [(0.1, -0.25), (0.2, -0.2), (0.26, -0.07), (0.26, 0.07), (0.2, 0.19), (0.1, 0.24), (0.09, 0.3)],
            ["#221d3d", "#2b2550", "#2b2550", "#2b2550", "#5bc7ea", "#9fe3f5"], 12)
    m.lathe(0, 0.27, 0, [(0.12, -0.02), (0.12, 0.03)], "#9fe3f5", 10)
    m.lathe(0, 0.29, 0, [(0.075, 0), (0.09, 0.09), (0.06, 0.1)], WOOD, 8)
    for a, y, r in ((-38, 0.05, 0.06), (-20, 0.12, 0.03)):  # glass shine
        with m.at(ry=a):
            with m.at(0, y, 0.262 if y < 0.1 else 0.235, rx=-10 if y < 0.1 else -40):
                m.disc(0, 0, 0, r, WHITE, 8)
    with m.at(0, 0, 0, ry=22):  # drop label tilted up the shoulder of the bottle
        with m.at(0, 0.02, 0.235, rx=-8):
            m.disc(0, -0.01, 0.024, 0.115, PAPER, 10)
            m.quad([(x, y, 0.034) for x, y in ((0, 0.085), (0.022, 0.035), (0.05, -0.012), (0.05, -0.045), (0.025, -0.07), (-0.025, -0.07), (-0.05, -0.045), (-0.05, -0.012), (-0.022, 0.035))],
                   (0, 0, 1), MAGENTA)


def star_prop(m: Model) -> None:
    pts = star(5, 0.21, 0.095)
    with m.at(0, 0, 0, rx=-90):
        for sz in (1, -1):
            vs: list[V3] = [(x, y, 0) for x, y in pts] + [(0, 0, sz * 0.055)]
            for i in range(10):
                m.quad([vs[i], vs[(i + 1) % 10], vs[10]], (0, 0, sz), YELLOW if i % 2 == 0 else GOLD)


def fist(m: Model) -> None:
    """Cartoon glove, back of the hand up, knuckles leading towards -Z."""
    g = GOLD
    m.loft([(0.2, 0.27, -0.22, 0.22, 0.12), (0.05, 0.4, -0.3, 0.33, 0.17), (-0.22, 0.46, -0.3, 0.37, 0.17), (-0.34, 0.44, -0.26, 0.32, 0.16)], g)
    for i in range(4):
        x = -0.36 + i * 0.24
        k = (0.05, 0.0, 0.0, 0.05)[i]
        with m.at(x, 0.0, k):  # knuckle rolls over into the curled finger
            m.loft([(-0.56, 0.085, -0.12, 0.2, 0.05), (-0.49, 0.115, -0.2, 0.31, 0.08), (-0.34, 0.12, -0.2, 0.38, 0.09), (-0.2, 0.09, 0.0, 0.36, 0.06)], g)
            m.loft([(-0.53, 0.08, -0.38, -0.16, 0.05), (-0.45, 0.11, -0.44, -0.14, 0.08), (-0.2, 0.1, -0.42, -0.16, 0.07)], g)
    with m.at(0.44, -0.12, -0.16, ry=20):  # thumb
        m.loft([(-0.34, 0.08, -0.12, 0.08, 0.05), (-0.24, 0.12, -0.16, 0.12, 0.08), (0.1, 0.13, -0.14, 0.14, 0.09), (0.26, 0.07, -0.08, 0.1, 0.04)], g)
    with m.at(0, 0, 0.14, rx=90):
        m.lathe(0, 0, 0, [(0.26, 0), (0.32, 0.12), (0.43, 0.32), (0.49, 0.34), (0.49, 0.46), (0.38, 0.46), (0.26, 0.3)],
                [RED, RED, WHITE, WHITE, WHITE, DRED], 12)
    for sx in (-1, 0, 1):
        m.box(sx * 0.17, 0.33, -0.06, 0.05, 0.06, 0.22, DGOLD)


STREET = {f.__name__: f for f in (car, taxi, police, van, hydrant, bench, lamp, trash, mailbox, phonebooth, newsstand, hotdog, barrier, dumpster,
                                  trafficlight, planter, tree_a, tree_b, statue, longbox, disc, shield, inkbomb, fist)}
STREET["star"] = star_prop
