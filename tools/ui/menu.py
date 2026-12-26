"""Draws the pixel fonts, the title and the buttons of the main menu.   python tools/ui/menu.py

The font has only capitals: small letters show the same pictures. Every glyph is a small bitmap,
doubled with its corners rounded off; the small font for remarks keeps it as it is. A new language needs only the glyphs that are missing.
"""

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PIXEL = 3  # screen pixels per art pixel

OUT = ROOT / "assets/ui/menu"
GLYPHS = {
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#", "B": "####./#...#/#...#/####./#...#/#...#/####.",
    "C": ".####/#..../#..../#..../#..../#..../.####", "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#####", "F": "#####/#..../#..../####./#..../#..../#....",
    "G": ".####/#..../#..../#..##/#...#/#...#/.####", "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": "###/.#./.#./.#./.#./.#./###", "J": "..###/...#./...#./...#./...#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#", "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#.....#/##...##/#.#.#.#/#..#..#/#.....#/#.....#/#.....#", "N": "#...#/##..#/#.#.#/#.#.#/#..##/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.", "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#", "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.", "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.", "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#.....#/#.....#/#.....#/#..#..#/#.#.#.#/##...##/#.....#", "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..", "Z": "#####/....#/...#./..#../.#.../#..../#####",
    "Б": "#####/#..../#..../####./#...#/#...#/####.", "Г": "#####/#..../#..../#..../#..../#..../#....",
    "Д": "..###./..#.#./..#.#./.#..#./.#..#./######/#....#",
    "Ж": "#..#..#/#..#..#/.#.#.#./..###../.#.#.#./#..#..#/#..#..#", "З": "####./....#/....#/.###./....#/....#/####.",
    "И": "#...#/#...#/#..##/#.#.#/##..#/#...#/#...#",
    "Л": "..###/.#..#/.#..#/.#..#/.#..#/.#..#/#...#", "П": "#####/#...#/#...#/#...#/#...#/#...#/#...#",
    "У": "#...#/#...#/#...#/.####/....#/....#/.###.", "Ф": "..#../.###./#.#.#/#.#.#/#.#.#/.###./..#..",
    "Ц": "#...#./#...#./#...#./#...#./#...#./######/.....#", "Ч": "#...#/#...#/#...#/.####/....#/....#/....#",
    "Ш": "#..#..#/#..#..#/#..#..#/#..#..#/#..#..#/#..#..#/#######", "Щ": "#..#..#./#..#..#./#..#..#./#..#..#./#..#..#./########/.......#",
    "Ъ": "##..../.#..../.#..../.####./.#...#/.#...#/.####.", "Ы": "#.....#/#.....#/#.....#/###...#/#..#..#/#..#..#/###...#",
    "Ь": "#..../#..../#..../####./#...#/#...#/####.", "Э": "####./....#/....#/.####/....#/....#/####.",
    "Ю": "#..###./#.#...#/#.#...#/###...#/#.#...#/#.#...#/#..###.", "Я": ".####/#...#/#...#/.####/..#.#/.#..#/#...#",
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###.", "1": ".#./##./.#./.#./.#./.#./###",
    "2": ".###./#...#/....#/...#./..#../.#.../#####", "3": "####./....#/....#/.###./....#/....#/####.",
    "4": "#...#/#...#/#...#/#####/....#/....#/....#", "5": "#####/#..../####./....#/....#/#...#/.###.",
    "6": ".###./#..../#..../####./#...#/#...#/.###.", "7": "#####/....#/...#./..#../..#../..#../..#..",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.", "9": ".###./#...#/#...#/.####/....#/....#/.###.",
    " ": ".../.../.../.../.../.../...", ".": "././././././#", ",": "../../../../../.#/#.", ":": "././#/././#/.",
    "!": "#/#/#/#/#/./#", "?": ".###./#...#/....#/...#./..#../...../..#..", "-": ".../.../.../###/.../.../...",
    "+": "...../..#../..#../#####/..#../..#../.....", "%": "##..#/##..#/...#./..#../.#.../#..##/#..##",
    "'": "#/#/./././././", "/": "....#/....#/...#./..#../.#.../#..../#....", "<": "...#/..#./.#../#.../.#../..#./...#",
    ">": "#.../.#../..#./...#/..#./.#../#...", "(": ".#/#./#./#./#./#./.#", ")": "#./.#/.#/.#/.#/.#/#.",
}  # fmt: skip
GLYPHS |= {cyrillic: GLYPHS[latin] for cyrillic, latin in zip("АВЕКМНОРСТХ", "ABEKMHOPCTX")}
ACCENTED = {"Й": ("И", "#...#/.###./....."), "Ё": ("Е", ".#.#./.#.#./.....")}  # the mark stands above the line
INK = np.array((10, 24, 52))


def glyph(letter):
    if letter in ACCENTED:
        base, mark = ACCENTED[letter]
        return np.vstack([bitmap(mark), glyph(base)])
    return bitmap(GLYPHS[letter])


def bitmap(drawing):
    rows = drawing.split("/")
    width = max(map(len, rows))
    return np.array([[cell == "#" for cell in row.ljust(width, ".")] for row in rows])


def doubled(m):
    """Twice as large, with diagonal steps smoothed."""
    p = np.pad(m, 1)
    up, down, left, right = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    out = m.repeat(2, axis=0).repeat(2, axis=1)
    for dy, dx, v, h, v2, h2 in ((0, 0, up, left, down, right), (0, 1, up, right, down, left), (1, 0, down, left, up, right), (1, 1, down, right, up, left)):
        corner = (v == h) & (v != h2) & (h != v2)
        out[dy::2, dx::2][corner] = v[corner]
    return out


def grown(m, down=0):
    out = m.copy()
    for dy in range(-1, 2 + down):
        for dx in (-1, 0, 1):
            out |= np.roll(m, (dy, dx), (0, 1))
    return out


def save(a, name):
    image = Image.fromarray(a.astype(np.uint8))
    image.resize((image.width * PIXEL, image.height * PIXEL), Image.Resampling.NEAREST).save(OUT / f"{name}.png", optimize=True)


def font(name, times):
    """A bitmap font: white letters, so that a button can tint them, with a dark outline."""
    height, line_height, below = 10 * times + 4, 7 * times + 4, 3 if times == 2 else 2
    cells, entries, x = [], [], 0
    for letter in [*GLYPHS, *ACCENTED]:
        small = glyph(letter)
        face = np.pad(doubled(small) if times == 2 else small, ((1, below), (1, 1)))
        cell = np.zeros((*face.shape, 4))
        cell[grown(face, 1)] = (*INK, 255)
        cell[face] = (255, 255, 255, 255)
        w, h = face.shape[1], face.shape[0]
        cells.append(np.pad(cell, ((0, height - h), (0, 1), (0, 0))))
        for code in {ord(letter), ord(letter.lower())}:
            entries.append(f"char id={code} x={x * PIXEL} y=0 width={w * PIXEL} height={h * PIXEL} xoffset=0 yoffset={(line_height - h) * PIXEL} xadvance={w * PIXEL} page=0 chnl=15")
        x += w + 1
    save(np.concatenate(cells, axis=1), name)
    head = (
        f'info face="Menu" size={7 * times * PIXEL} bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=1 padding=0,0,0,0 spacing=0,0\n'
        f"common lineHeight={line_height * PIXEL} base={(line_height - below) * PIXEL} scaleW={x * PIXEL} scaleH={height * PIXEL} pages=1 packed=0\n"
        f'page id=0 file="{name}.png"\nchars count={len(entries)}\n'
    )
    (OUT / f"{name}.fnt").write_text(head + "\n".join(entries) + "\n", encoding="utf8", newline="\n")


def line(text, times, gap):
    """A line of text as a mask, every letter doubled `times` times."""
    parts = []
    for letter in text:
        m = glyph(letter)
        for _ in range(times):
            m = doubled(m)
        parts += [m, np.zeros((m.shape[0], gap), bool)]
    return np.concatenate(parts[:-1], axis=1)


def paint(target, mask, x, y, faces, side, depth):
    """Letters with a color gradient, a lit upper edge, a thick lower side and a dark outline."""
    full = np.zeros(target.shape[:2], bool)
    full[y : y + mask.shape[0], x : x + mask.shape[1]] = mask
    block = full.copy()
    for i in range(1, depth + 1):
        block |= np.roll(full, i, 0)
    target[grown(grown(block))] = (*INK, 255)
    target[block] = (*side, 255)
    rows = np.clip((np.arange(target.shape[0]) - y) * len(faces) // mask.shape[0], 0, len(faces) - 1)
    colors = np.array(faces)[rows][:, None].repeat(target.shape[1], 1)
    target[full, :3] = colors[full]
    lit = full & ~np.roll(full, 1, 0)
    target[lit, :3] = (255, 252, 232)


def title():
    """The working title of the game."""
    first, second = line("UNDERWATER", 2, 4), line("PIXEL ADVENTURE", 1, 3)
    a = np.zeros((66, first.shape[1] + 12, 4))
    warm = ((255, 239, 158), (255, 226, 112), (255, 209, 81), (253, 190, 58), (251, 170, 45), (240, 146, 36))
    cool = ((226, 255, 246), (168, 246, 236), (112, 228, 226))
    paint(a, first, 6, 4, warm, (150, 58, 40), 4)
    paint(a, second, (a.shape[1] - second.shape[1]) // 2, 45, cool, (28, 110, 140), 2)
    save(a, "title")


def pill(name, fill, rim, shine):
    """A long air bubble. Its middle is even, so it stretches to any width."""
    h, w = 26, 44
    y, x = np.mgrid[:h, :w] + 0.5
    r = h / 2
    d = np.hypot(np.maximum(np.maximum(r - x, x - (w - r)), 0), y - r)
    a = np.zeros((h, w, 4))
    a[d < r] = (*INK, 235)
    a[d < r - 1] = rim
    a[d < r - 2] = fill
    a[(d < r - 2) & (y > h * 0.62)] = np.array(fill) * (0.86, 0.86, 0.86, 1)
    a[(d < r - 3) & (d > r - 5) & (y < h * 0.3)] = shine
    save(a, name)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    font("font", 2)
    font("font_small", 1)
    title()
    pill("button", (18, 74, 112, 200), (96, 196, 214, 255), (140, 222, 232, 220))
    pill("button_active", (30, 126, 156, 235), (255, 226, 112, 255), (214, 250, 246, 255))
