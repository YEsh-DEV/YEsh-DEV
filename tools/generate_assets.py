#!/usr/bin/env python3
"""
Pixel-art asset generator for the profile README.

    pip install pillow
    python tools/generate_assets.py

Everything drawn here is decorative and contains no personal data or numbers,
so nothing goes stale. All real text lives in README.md.

To change the look:   edit PALETTE below.
To add a tech tile:   add a glyph function to GLYPHS and a line to STACK.
"""
import math
import random
import struct
import zlib
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------
PALETTE = {
    "m": "#5fc9bd",  # main (teal)
    "l": "#a6efe6",  # light
    "d": "#2f8c84",  # dark
    "a": "#e9b872",  # accent (amber)
    "w": "#dbe4ff",  # near white
    "k": "#121829",  # panel colour, used for cut-outs
}
PANEL, BORDER, LABEL = "#121829", "#2a3558", "#9fb0d8"
ROWS_KEY = {"#": "m", "+": "l", "d": "d", "a": "a", "w": "w", "k": "k"}


def col(k):
    return PALETTE.get(k, k)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# --------------------------------------------------------------------------
# 3x5 pixel font (labels and a few letter glyphs)
# --------------------------------------------------------------------------
_F = {
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011",
    "D": "110101101101110", "E": "111100110100111", "F": "111100110100100",
    "G": "011100101101011", "H": "101101111101101", "I": "111010010010111",
    "J": "001001001101010", "K": "101101110101101", "L": "100100100100111",
    "M": "101111111101101", "N": "110101101101101", "O": "010101101101010",
    "P": "110101110100100", "Q": "010101101110011", "R": "110101110101101",
    "S": "011100010001110", "T": "111010010010010", "U": "101101101101111",
    "V": "101101101101010", "W": "101101111111101", "X": "101101010101101",
    "Y": "101101010010010", "Z": "111001010100111",
    "0": "111101101101111", "1": "010110010010111", "2": "110001010100111",
    "3": "110001010001110", "4": "101101111001001", "5": "111100110001110",
    "6": "011100111101111", "7": "111001010010010", "8": "111101111101111",
    "9": "111101111001110", "+": "000010111010000", "-": "000000111000000",
    " ": "000000000000000",
}


def draw_text(cells, text, x, y, colour):
    for ch in text:
        bits = _F[ch]
        for i, b in enumerate(bits):
            if b == "1":
                cells[(x + i % 3, y + i // 3)] = colour
        x += 4


def text_width(text):
    return len(text) * 4 - 1


# --------------------------------------------------------------------------
# Small drawing grid used for glyphs
# --------------------------------------------------------------------------
class G:
    def __init__(self, n=12):
        self.n, self.c = n, {}

    def set(self, x, y, k):
        x, y = int(x), int(y)
        if 0 <= x < self.n and 0 <= y < self.n:
            self.c[(x, y)] = col(k)

    def rect(self, x0, y0, x1, y1, k):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.set(x, y, k)

    def line(self, x0, y0, x1, y1, k):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.set(x0, y0, k)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, k):
        for y in range(self.n):
            for x in range(self.n):
                if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r:
                    self.set(x, y, k)

    def ring(self, cx, cy, r, k, t=1.0):
        for y in range(self.n):
            for x in range(self.n):
                d = math.hypot(x + .5 - cx, y + .5 - cy)
                if r - t < d <= r:
                    self.set(x, y, k)

    def ellipse(self, cx, cy, a, b, deg, k, fill=False):
        th = math.radians(deg)
        for y in range(self.n):
            for x in range(self.n):
                dx, dy = x + .5 - cx, y + .5 - cy
                u = dx * math.cos(th) + dy * math.sin(th)
                v = -dx * math.sin(th) + dy * math.cos(th)
                q = (u / a) ** 2 + (v / b) ** 2
                if (fill and q <= 1) or (not fill and 0.55 <= q <= 1.15):
                    self.set(x, y, k)

    def text(self, t, x, y, k):
        cells = {}
        draw_text(cells, t, x, y, col(k))
        for (px, py), c in cells.items():
            self.set(px, py, c)

    def rows(self, rows):
        assert len(rows) == self.n, f"need {self.n} rows, got {len(rows)}"
        for y, r in enumerate(rows):
            assert len(r) == self.n, f"row {y} is {len(r)} wide: {r!r}"
            for x, ch in enumerate(r):
                if ch != ".":
                    self.set(x, y, ROWS_KEY[ch])
        return self


def rows_glyph(rows):
    return G().rows(rows)


def cylinder(g, x0, x1, y0, y1, bands=(), letter=None):
    w = x1 - x0
    g.rect(x0 + 2, y0, x1 - 2, y0 + 1, "m")
    g.rect(x0 + 1, y0 + 1, x1 - 1, y0 + 2, "l")
    g.rect(x0, y0 + 2, x1, y1 - 2, "m")
    g.rect(x0 + 1, y1 - 2, x1 - 1, y1 - 1, "m")
    g.rect(x0 + 2, y1 - 1, x1 - 2, y1, "m")
    for b in bands:
        g.rect(x0 + 1, b, x1 - 1, b + 1, "d")
    if letter:
        g.text(letter, x0 + (w - 3) // 2, y0 + 3, "k")


# --------------------------------------------------------------------------
# Glyphs (12 x 12)
# --------------------------------------------------------------------------
def g_java():
    return rows_glyph([
        "...+..+.....", "....+..+....", "...+..+.....", "............",
        ".########...", ".########.##", ".########..#", ".########.##",
        "..######....", "...####.....", "............", ".##########.",
    ])


def g_python():
    g = G()
    g.rect(1, 1, 8, 7, "m")
    g.rect(4, 5, 11, 11, "a")
    g.rect(4, 5, 8, 7, "a")
    g.set(3, 2, "k"); g.set(8, 9, "k")
    g.rect(8, 1, 10, 3, "d")
    g.rect(2, 9, 4, 11, "d")
    return g


def g_cpp():
    g = G()
    g.text("C++", 0, 3, "m")
    return g


def g_square(letters):
    g = G()
    g.rect(0, 0, 12, 12, "m")
    g.text(letters, 4, 6, "k")
    return g


def g_sql():
    g = G()
    cylinder(g, 1, 11, 0, 12, bands=(4, 7))
    return g


def g_spring():
    g = G()
    g.ring(6, 6, 5.8, "m", 1.3)
    g.ellipse(6.4, 5.6, 3.6, 1.9, -45, "a", fill=True)
    g.line(3, 9, 5, 7, "a")
    return g


def g_fastapi():
    return rows_glyph([
        ".......###..", "......###...", ".....###....", "....###.....",
        "...#######..", "..#######...", ".....###....", "....###.....",
        "...###......", "..###.......", "..##........", "............",
    ])


def g_kafka():
    g = G()
    g.line(2, 6, 9, 2, "d"); g.line(2, 6, 9, 10, "d")
    g.rect(1, 5, 4, 8, "m")
    g.rect(8, 1, 11, 4, "m")
    g.rect(8, 8, 11, 11, "a")
    return g


def g_redis():
    g = G()
    for i, k in enumerate(("l", "m", "d")):
        y = 1 + 3 * i
        g.rect(4, y, 8, y + 1, k)
        g.rect(1, y + 1, 11, y + 2, k)
        g.rect(4, y + 2, 8, y + 3, k)
    g.set(6, 0, "a")
    return g


def g_postgres():
    g = G()
    cylinder(g, 1, 11, 0, 12, letter="P")
    return g


def g_sqlite():
    g = G()
    g.ellipse(6, 6, 6.5, 2.6, -50, "m", fill=True)
    g.line(0, 11, 11, 0, "l")
    g.line(1, 11, 5, 7, "a")
    return g


def g_neo4j():
    g = G()
    g.line(3, 3, 9, 3, "d"); g.line(3, 3, 6, 9, "d"); g.line(9, 3, 6, 9, "d")
    g.rect(1, 1, 5, 5, "m")
    g.rect(7, 1, 11, 5, "m")
    g.rect(4, 7, 8, 11, "a")
    return g


def g_chroma():
    g = G()
    g.ring(4.2, 6, 3.8, "m", 1.3)
    g.ring(7.8, 6, 3.8, "a", 1.3)
    return g


def g_pytorch():
    return rows_glyph([
        ".......+....", "......##....", ".....###..a.", "....####....",
        "...#####.#..", "..######.##.", ".########.#.", ".#########..",
        ".#########..", ".########...", "..######....", "...####.....",
    ])


def g_onnx():
    g = G()
    g.rect(0, 0, 12, 1, "m"); g.rect(0, 11, 12, 12, "m")
    g.rect(0, 0, 1, 12, "m"); g.rect(11, 0, 12, 12, "m")
    g.line(2, 2, 9, 9, "a"); g.line(3, 2, 9, 8, "a")
    g.line(9, 2, 2, 9, "l"); g.line(9, 3, 3, 9, "l")
    return g


def g_sklearn():
    g = G()
    g.ring(6, 6, 5.2, "m", 1.2)
    g.rect(1, 2, 3, 4, "a")
    g.rect(8, 1, 10, 3, "a")
    g.rect(6, 9, 8, 11, "a")
    g.disc(6, 6, 1.4, "l")
    return g


def g_rag():
    g = G()
    g.rect(1, 0, 8, 1, "m"); g.rect(1, 10, 8, 11, "m")
    g.rect(1, 0, 2, 11, "m"); g.rect(7, 0, 8, 11, "m")
    for y in (2, 4, 6):
        g.rect(3, y, 6, y + 1, "d")
    g.disc(8, 8, 3.0, "k")
    g.ring(8, 8, 2.9, "a", 1.1)
    g.line(10, 10, 11, 11, "a")
    return g


def g_graphrag():
    g = G()
    for x, y in ((2, 2), (9, 2), (2, 9), (9, 9)):
        g.line(x, y, 6, 6, "d")
    for x, y in ((1, 1), (8, 1), (1, 8), (8, 8)):
        g.rect(x, y, x + 3, y + 3, "m")
    g.rect(4, 4, 8, 8, "a")
    return g


def g_aws():
    g = G()
    g.disc(3.2, 7.4, 2.7, "m"); g.disc(6.6, 4.9, 3.4, "m"); g.disc(9.4, 7.3, 2.6, "m")
    g.rect(1, 7, 11, 10, "m")
    g.rect(2, 11, 9, 12, "a"); g.set(9, 10, "a"); g.set(10, 11, "a")
    return g


def g_docker():
    return rows_glyph([
        "............", "....+++.....", "....+++.....", ".+++.+++.+++",
        ".+++.+++.+++", "............", "############", "############",
        ".##########.", "..########..", "............", "............",
    ])


def g_git():
    g = G()
    g.rect(2, 1, 4, 11, "d")
    g.line(3, 8, 8, 4, "d"); g.line(4, 8, 9, 4, "d")
    g.rect(1, 0, 5, 3, "m"); g.rect(1, 9, 5, 12, "m")
    g.rect(7, 2, 11, 6, "a")
    return g


def g_actions():
    g = G()
    g.ring(6, 6, 5.8, "m", 1.3)
    for i, w in enumerate((1, 2, 3, 3, 2, 1)):
        g.rect(4, 3 + i, 4 + w + (1 if w >= 2 else 0), 4 + i, "a")
    return g


def g_react():
    g = G()
    for deg in (0, 60, 120):
        g.ellipse(6, 6, 5.6, 2.2, deg, "m")
    g.disc(6, 6, 1.3, "a")
    return g


def g_webrtc():
    g = G()
    g.rect(0, 4, 4, 8, "m"); g.rect(8, 4, 12, 8, "m")
    g.rect(4, 5, 8, 6, "a"); g.rect(4, 7, 8, 8, "l")
    g.set(7, 4, "a"); g.set(4, 8, "l")
    return g


def g_livekit():
    g = G()
    heights = (4, 8, 11, 7, 5)
    for i, h in enumerate(heights):
        top = 6 - h // 2
        g.rect(1 + 2 * i + (i // 5), top, 2 + 2 * i + (i // 5), top + h, "m")
    g.rect(5, 1, 6, 2, "l")
    return g


GLYPHS = {
    "java": g_java, "python": g_python, "cpp": g_cpp,
    "sql": g_sql, "javascript": lambda: g_square("JS"), "typescript": lambda: g_square("TS"),
    "spring": g_spring, "fastapi": g_fastapi, "kafka": g_kafka, "redis": g_redis,
    "postgresql": g_postgres, "sqlite": g_sqlite, "neo4j": g_neo4j, "chromadb": g_chroma,
    "pytorch": g_pytorch, "onnx": g_onnx, "scikit-learn": g_sklearn, "rag": g_rag, "graphrag": g_graphrag,
    "aws": g_aws, "docker": g_docker, "git": g_git, "github-actions": g_actions,
    "react": g_react, "webrtc": g_webrtc, "livekit": g_livekit,
}

# file name -> label drawn under the glyph (max 10 characters)
STACK = {
    "java": "JAVA", "python": "PYTHON", "cpp": "C++", "sql": "SQL",
    "javascript": "JAVASCRIPT", "typescript": "TYPESCRIPT",
    "spring": "SPRING", "fastapi": "FASTAPI", "kafka": "KAFKA", "redis": "REDIS",
    "postgresql": "POSTGRES", "sqlite": "SQLITE", "neo4j": "NEO4J", "chromadb": "CHROMADB",
    "pytorch": "PYTORCH", "onnx": "ONNX", "scikit-learn": "SKLEARN", "rag": "RAG", "graphrag": "GRAPHRAG",
    "aws": "AWS", "docker": "DOCKER", "git": "GIT", "github-actions": "GH ACTIONS",
    "react": "REACT", "webrtc": "WEBRTC", "livekit": "LIVEKIT",
}
ALT = {"spring": "Spring Boot", "scikit-learn": "scikit-learn", "github-actions": "GitHub Actions",
       "cpp": "C++", "postgresql": "PostgreSQL", "chromadb": "ChromaDB", "javascript": "JavaScript",
       "typescript": "TypeScript", "fastapi": "FastAPI", "pytorch": "PyTorch", "onnx": "ONNX",
       "neo4j": "Neo4j", "sqlite": "SQLite", "graphrag": "GraphRAG", "aws": "AWS", "webrtc": "WebRTC",
       "livekit": "LiveKit", "rag": "RAG", "sql": "SQL"}


# --------------------------------------------------------------------------
# Project icons (12 x 12 glyph on a 16 x 16 tile)
# --------------------------------------------------------------------------
def p_voice():
    g = G()
    g.rect(4, 0, 8, 7, "m"); g.rect(5, 1, 6, 4, "l")
    g.rect(2, 4, 3, 8, "a"); g.rect(9, 4, 10, 8, "a"); g.rect(3, 8, 9, 9, "a")
    g.rect(5, 9, 7, 11, "a"); g.rect(3, 11, 9, 12, "a")
    return g


def p_shield():
    g = G()
    for y, (a, b) in enumerate([(2, 10), (1, 11), (1, 11), (1, 11), (1, 11), (1, 11),
                                (2, 10), (2, 10), (3, 9), (4, 8), (5, 7)]):
        g.rect(a, y, b, y + 1, "m")
    g.line(3, 7, 5, 5, "a"); g.line(5, 5, 7, 6, "a"); g.line(7, 6, 9, 3, "a")
    g.set(9, 3, "w")
    return g


def p_ledger():
    g = G()
    for i, k in enumerate(("m", "m", "a")):
        y = 8 - 3 * i
        g.rect(3, y, 9, y + 1, "l" if k == "a" else "l")
        g.rect(1, y + 1, 11, y + 3, k)
        g.rect(1, y + 2, 11, y + 3, "d" if k == "m" else "a")
    return g


def p_palm():
    g = G()
    for x0 in (1, 4, 7, 10):
        top = {1: 3, 4: 0, 7: 1, 10: 3}[x0]
        g.rect(x0, top, x0 + 2 if x0 < 10 else 12, 7, "m")
    g.rect(1, 6, 12, 12, "m")
    g.line(6, 11, 6, 8, "a"); g.line(6, 8, 4, 6, "a"); g.line(6, 8, 8, 6, "a")
    g.line(3, 10, 5, 9, "d"); g.line(9, 10, 7, 9, "d")
    return g


def p_lens():
    g = G()
    g.ring(4.8, 4.8, 4.0, "m", 1.3)
    g.disc(4.8, 4.8, 1.5, "a")
    g.line(8, 8, 11, 11, "a")
    g.line(7, 8, 10, 11, "l")
    return g


def p_recovery():
    g = G()
    g.ring(6.0, 6.0, 5.2, "m", 1.3)
    g.rect(7, 0, 11, 4, "k")
    g.line(6, 2, 10, 2, "a"); g.line(10, 2, 10, 5, "a")
    g.line(5, 6, 7, 4, "l"); g.line(7, 4, 6, 8, "l"); g.line(6, 8, 8, 6, "a")
    return g


PROJECTS = {
    "voice": p_voice,
    "shield": p_shield,
    "ledger": p_ledger,
    "palm": p_palm,
    "lens": p_lens,
    "recovery": p_recovery,
}


# --------------------------------------------------------------------------
# SVG output
# --------------------------------------------------------------------------
def to_svg(cells, w, h, scale, title):
    by = {}
    for (x, y), c in cells.items():
        by.setdefault(c, []).append((x, y))
    parts = []
    for c, pts in by.items():
        rows = {}
        for x, y in pts:
            rows.setdefault(y, []).append(x)
        d = []
        for y, xs in sorted(rows.items()):
            xs.sort()
            start = prev = xs[0]
            for x in xs[1:] + [None]:
                if x is not None and x == prev + 1:
                    prev = x
                    continue
                n = prev - start + 1
                d.append(f"M{start} {y}h{n}v1h-{n}z")
                if x is not None:
                    start = prev = x
        parts.append(f'<path fill="{c}" d="{"".join(d)}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * scale}" height="{h * scale}" '
            f'viewBox="0 0 {w} {h}" shape-rendering="crispEdges" role="img" aria-label="{title}">'
            f'<title>{title}</title>{"".join(parts)}</svg>')


def panel(w, h):
    cells = {}
    for y in range(h):
        for x in range(w):
            if x in (0, w - 1) and y in (0, h - 1):
                continue
            edge = x in (0, w - 1) or y in (0, h - 1)
            cells[(x, y)] = BORDER if edge else PANEL
    return cells


TILE_W, TILE_H = 44, 30


def stack_tile(slug):
    cells = panel(TILE_W, TILE_H)
    for (x, y), c in GLYPHS[slug]().c.items():
        cells[(x + (TILE_W - 12) // 2, y + 4)] = c
    label = STACK[slug]
    draw_text(cells, label, (TILE_W - text_width(label)) // 2, 20, LABEL)
    return to_svg(cells, TILE_W, TILE_H, 3, ALT.get(slug, slug.title())), cells


def project_tile(slug):
    cells = panel(16, 16)
    for (x, y), c in PROJECTS[slug]().c.items():
        cells[(x + 2, y + 2)] = c
    return to_svg(cells, 16, 16, 4, slug), cells


def divider():
    cells = {}
    mid = 110
    for i in range(0, 92, 2):
        shade = "#5b6b94" if i < 60 else "#3a4670" if i < 80 else "#2a3558"
        cells[(mid - 10 - i, 2)] = shade
        cells[(mid + 10 + i, 2)] = shade
    for dx, dy in [(0, 0), (-1, 1), (0, 1), (1, 1), (-2, 2), (-1, 2), (0, 2), (1, 2), (2, 2),
                   (-1, 3), (0, 3), (1, 3), (0, 4)]:
        cells[(mid + dx, dy)] = PALETTE["m"]
    cells[(mid, 2)] = PALETTE["a"]
    return to_svg(cells, 220, 5, 4, "divider")


# --------------------------------------------------------------------------
# Scene (banner GIF + footer PNG)
# --------------------------------------------------------------------------
SKY = ["#070b18", "#0a1022", "#0d152b", "#111c38", "#172546", "#1e2f56"]


class Px:
    def __init__(self, w, h):
        self.im = Image.new("RGB", (w, h), rgb(SKY[0]))
        self.p = self.im.load()
        self.w, self.h = w, h

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[x, y] = rgb(c) if isinstance(c, str) else c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.set(x, y, c)

    def blend(self, x, y, c, t):
        if 0 <= x < self.w and 0 <= y < self.h:
            a, b = self.p[x, y], rgb(c)
            self.p[x, y] = tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def copy(self):
        o = Px(self.w, self.h)
        o.im = self.im.copy()
        o.p = o.im.load()
        return o


def paint_sky(px, y_end):
    n, bayer = len(SKY) - 1, [[0, 2], [3, 1]]
    for y in range(y_end):
        t = y / max(y_end - 1, 1) * n
        i = min(int(t), n - 1)
        f = t - i
        for x in range(px.w):
            thr = (bayer[y % 2][x % 2] + .5) / 4
            px.set(x, y, SKY[i + 1] if f > thr else SKY[i])


def paint_skyline(px, base, rng, hs=1.0):
    """Two building layers. Returns lit-window positions and the tallest tower."""
    tallest = (0, 0, 0)
    layers = [("#111a35", (9, 17), (10, 26), 0), ("#0b1226", (12, 22), (5, 17), .2)]
    windows = []
    for colour, (w0, w1), (h0, h1), lit in layers:
        x = -rng.randint(0, 6)
        while x < px.w:
            w, h = rng.randint(w0, w1), int(rng.randint(h0, h1) * hs)
            px.rect(x, base - h, x + w, base, colour)
            if lit == 0 and h > tallest[2]:
                tallest = (x + w // 2, base - h, h)
            if lit:
                for wy in range(base - h + 2, base - 2, 3):
                    for wx in range(x + 2, x + w - 2, 3):
                        if rng.random() < lit:
                            windows.append((wx, wy))
            x += w + rng.randint(0, 2)
    return windows, tallest


def paint_moon(px, cx, cy):
    for y in range(cy - 8, cy + 9):
        for x in range(cx - 8, cx + 9):
            d = math.hypot(x - cx, y - cy)
            if d <= 5.2:
                px.set(x, y, "#e6ebf7")
            elif d <= 8 and (x + y) % 2 == 0:
                px.blend(x, y, "#2c3d70", .55)
    for x, y in ((cx - 2, cy - 2), (cx + 2, cy + 1), (cx - 1, cy + 3)):
        px.set(x, y, "#c5cde3")


STAR_DIM, STAR_MID, STAR_HI = "#4a5a86", "#8b9bc4", "#dbe4ff"


def render_banner():
    W, H, BASE = 220, 70, 58
    rng = random.Random(11)
    base = Px(W, H)
    paint_sky(base, BASE)

    stars, twinkle = [], []
    for _ in range(46):
        x, y = rng.randint(1, W - 2), rng.randint(1, 34)
        if math.hypot(x - 192, y - 11) < 11:
            continue
        stars.append((x, y, rng.choice((STAR_DIM, STAR_DIM, STAR_MID))))
    for i in range(0, 46, 6):
        if i < len(stars):
            twinkle.append((stars[i][0], stars[i][1], i))
    for x, y, c in stars:
        base.set(x, y, c)
    paint_moon(base, 192, 11)

    windows, tower = paint_skyline(base, BASE, rng)
    blinkers = []
    for i, (wx, wy) in enumerate(windows):
        if i % 7 == 3:
            blinkers.append((wx, wy, i))
        else:
            base.set(wx, wy, "#e9b872" if i % 3 else "#8a7040")

    # desk
    base.rect(0, BASE, W, BASE + 1, "#2a3558")
    base.rect(0, BASE + 1, W, 64, "#151c36")
    base.rect(0, 64, W, 65, "#0e1428")
    base.rect(0, 65, W, H, "#080c18")

    # main monitor
    base.rect(78, 18, 140, 49, "#1d2540"); base.rect(78, 18, 140, 19, "#2b3558")
    base.rect(80, 20, 138, 47, "#0a1124")
    base.rect(106, 49, 112, 55, "#1d2540")
    base.rect(98, 55, 120, 58, "#252e4e"); base.rect(98, 55, 120, 56, "#323d63")
    lines = [
        (0, [(0, 5, "a"), (6, 9, "w")]),
        (3, [(0, 7, "m"), (8, 4, "#5b6b94"), (13, 10, "w")]),
        (3, [(0, 4, "a"), (5, 13, "#5b6b94")]),
        (6, [(0, 9, "w"), (10, 6, "m")]),
        (6, [(0, 12, "#5b6b94")]),
        (3, [(0, 6, "m"), (7, 8, "w")]),
        (0, [(0, 5, "a")]),
    ]
    for i, (indent, segs) in enumerate(lines):
        y = 23 + i * 3
        for dx, ln, c in segs:
            base.rect(83 + indent + dx, y, 83 + indent + dx + ln, y + 1, col(c))
    base.rect(84, 59, 134, 60, "#183347")

    # side monitor
    base.rect(146, 27, 174, 50, "#1d2540"); base.rect(146, 27, 174, 28, "#2b3558")
    base.rect(148, 29, 172, 48, "#0a1124")
    base.rect(158, 50, 162, 55, "#1d2540")
    base.rect(154, 55, 166, 58, "#252e4e"); base.rect(154, 55, 166, 56, "#323d63")

    # keyboard + mouse
    base.rect(90, 60, 128, 63, "#2b3558")
    for x in range(91, 127, 2):
        base.set(x, 61, "#3b4770")
    base.rect(133, 60, 136, 63, "#2b3558")

    # books
    base.rect(10, 55, 30, 58, "#2b3558"); base.rect(10, 55, 30, 56, "#3b4770")
    base.rect(12, 52, 28, 55, "#3a4670"); base.rect(12, 52, 28, 53, "#4a5a86")
    base.rect(13, 53, 15, 55, col("d"))
    base.rect(15, 49, 26, 52, "#252e4e"); base.rect(15, 49, 26, 50, "#323d63")
    base.rect(16, 50, 18, 52, col("a"))

    # lamp
    base.rect(36, 56, 50, 58, "#252e4e")
    base.rect(42, 44, 44, 56, "#3a4670")
    base.line(43, 44, 53, 38, "#3a4670"); base.line(43, 45, 53, 39, "#3a4670")
    base.rect(52, 36, 62, 40, "#3a4670")
    base.rect(53, 40, 61, 41, "#f6d9a0")

    # mug
    base.rect(182, 52, 189, 58, "#8a97b8"); base.rect(182, 52, 183, 58, "#a9b4d0")
    base.rect(183, 52, 188, 53, "#5a3f34")
    base.rect(189, 53, 191, 54, "#8a97b8"); base.rect(190, 54, 192, 56, "#8a97b8")
    base.rect(189, 56, 191, 57, "#8a97b8")

    # plant
    leaves = [
        "......#......", "..#...#...#..", ".###..#..###.", ".####.#.####.",
        "..###.#.###..", "...####.##...", "....#####....", ".....###.....",
    ]
    for y, r in enumerate(leaves):
        for x, ch in enumerate(r):
            if ch == "#":
                base.set(196 + x, 43 + y, col("d") if (x + y) % 3 else col("m"))
    base.rect(197, 51, 208, 52, "#8d5d52"); base.rect(198, 52, 207, 58, "#7a4f46")

    # antenna on the tallest tower
    ax, ay, _ = tower
    base.rect(ax, ay - 5, ax + 1, ay, "#252e4e")

    frames = []
    bars = [(1, 0.0), (2, 0.8), (1, 1.6), (3, 2.4), (2, 3.2), (1, 4.0), (2, 4.8), (3, 5.6), (1, 0.4), (2, 1.2)]
    N = 16
    for f in range(N):
        fr = base.copy()
        # stars
        for x, y, i in twinkle:
            fr.set(x, y, (STAR_DIM, STAR_MID, STAR_HI, STAR_MID)[((f // 2) + i) % 4])
        # windows + antenna
        for wx, wy, i in blinkers:
            on = ((f // 4) + i) % 3 != 0
            fr.set(wx, wy, "#e9b872" if on else "#0b1226")
        if (f // 4) % 2 == 0:
            fr.set(ax, ay - 6, "#e9b872")
        # typing line
        y = 23 + 7 * 3
        typed = min(2 * f, 18)
        for dx in range(typed):
            fr.set(86 + dx, y, col("m") if dx < 7 else col("w"))
        if (f // 2) % 2 == 0 or f >= 10:
            if (f // 2) % 2 == 0:
                fr.rect(86 + typed, y - 1, 88 + typed, y + 2, col("l"))
        # waveform
        for i, (k, ph) in enumerate(bars):
            v = 0.5 + 0.5 * math.sin(2 * math.pi * f * k / N + ph)
            h = 1 + int(round(v * 4.2))
            x = 150 + 2 * i
            fr.rect(x, 38 - h, x + 1, 39 + h, col("m"))
            fr.set(x, 38 - h, col("l"))
        # steam
        for j, off in enumerate((0, 3, 6)):
            step = (f // 2 + off) % 8
            y2 = 50 - step
            x2 = 185 + (1 if (step + j) % 2 else 0)
            fr.set(x2, y2, "#8a97b8" if step < 4 else "#4a5a86")
        frames.append(fr.im)
    return frames


def render_footer():
    W, H = 220, 30
    rng = random.Random(5)
    px = Px(W, H)
    paint_sky(px, H)
    for _ in range(16):
        px.set(rng.randint(1, W - 2), rng.randint(1, 14), rng.choice((STAR_DIM, STAR_DIM, STAR_MID)))
    paint_moon(px, 24, 9)
    windows, _ = paint_skyline(px, H, rng, hs=0.55)
    for i, (wx, wy) in enumerate(windows):
        px.set(wx, wy, "#e9b872" if i % 3 else "#8a7040")
    return px.im


def save_gif(frames, path, scale=4, duration=130):
    big = [f.resize((f.width * scale, f.height * scale), Image.NEAREST) for f in frames]
    colours = set()
    for f in big:
        colours.update(c for _, c in f.getcolors(1 << 20))
    flat = []
    for c in sorted(colours):
        flat += list(c)
    assert len(colours) <= 256, f"too many colours: {len(colours)}"
    flat += [0] * (768 - len(flat))
    pal = Image.new("P", (1, 1))
    pal.putpalette(flat)
    pf = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in big]
    pf[0].save(path, save_all=True, append_images=pf[1:], duration=duration, loop=0,
               optimize=False, disposal=1)


def main():
    (ASSETS / "stack").mkdir(parents=True, exist_ok=True)
    (ASSETS / "projects").mkdir(parents=True, exist_ok=True)

    if Image is not None:
        frames = render_banner()
        save_gif(frames, ASSETS / "banner.gif")
        foot = render_footer()
        foot.resize((foot.width * 4, foot.height * 4), Image.NEAREST).save(ASSETS / "footer.png", optimize=True)
    else:
        print("Pillow not installed; skipping banner.gif and footer.png rasterization")

    (ASSETS / "divider.svg").write_text(divider(), encoding="utf-8")
    for slug in PROJECTS:
        svg, _ = project_tile(slug)
        (ASSETS / "projects" / f"{slug}.svg").write_text(svg, encoding="utf-8")
    print("assets written to", ASSETS)


if __name__ == "__main__":
    main()
