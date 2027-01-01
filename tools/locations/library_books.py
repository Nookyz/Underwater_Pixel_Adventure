"""Draws the lost books of the library and the cards in their empty places.   python tools/locations/library_books.py

On a card the last reader has left a trace instead of a name. Small things are on the fine grid of the library,
the large cards and the inventory icon on the grid of the UI.
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parents[2] / "assets"
INK, LINE = (74, 48, 72), (34, 22, 42)
PAPER, PAPER_LIGHT, PAPER_DARK = (238, 218, 178), (250, 236, 204), (206, 176, 140)
FADED = (196, 170, 146)
SOUP, SOUP_LIGHT = (206, 96, 48), (244, 160, 92)
SAND = (214, 164, 92), (184, 128, 72), (240, 204, 140)
WET = (126, 158, 178)
GOLD, GOLD_LIGHT = (222, 160, 62), (255, 222, 130)
SMALL_BOAT = (
    "......#......",
    "......##.....",
    "....#.###....",
    "...##.####...",
    "..###.#####..",
    ".####.######.",
    ".............",
    "#############",
    ".###########.",
    "..#########..",
)
COVER = (70, 88, 44), (128, 148, 54), (190, 196, 74)  # yellow turning into green


def sheet(w, h):
    image = Image.new("RGBA", (w, h))
    return image, ImageDraw.Draw(image)


def save(image, path, scale):
    path = ASSETS / f"{path}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST).save(path, optimize=True)


# ---------------------------------------------------------------- emblems
def sailboat(draw, x, y, s, color):
    """The sign of the expeditions; `s` is half its size."""
    draw.polygon([(x - s, y + s * 0.45), (x + s, y + s * 0.45), (x + s * 0.55, y + s), (x - s * 0.55, y + s)], fill=color)
    draw.line([(x, y - s), (x, y + s * 0.45)], fill=color)
    draw.polygon([(x + 2, y - s), (x + s * 0.9, y + s * 0.2), (x + 2, y + s * 0.2)], fill=color)
    draw.polygon([(x - 2, y - s * 0.5), (x - s * 0.7, y + s * 0.2), (x - 2, y + s * 0.2)], fill=color)


def pot(draw, x, y, s, color):
    draw.rounded_rectangle([x - s * 0.75, y - s * 0.1, x + s * 0.75, y + s], round(s * 0.35), fill=color)
    draw.line([(x - s, y + s * 0.2), (x + s, y + s * 0.2)], fill=color, width=max(1, round(s * 0.2)))
    draw.line([(x - s * 0.8, y - s * 0.4), (x + s * 0.8, y - s * 0.4)], fill=color, width=max(1, round(s * 0.15)))
    draw.rectangle([x - 1, y - s * 0.75, x + 1, y - s * 0.4], fill=color)


def globe(draw, x, y, s, color):
    draw.ellipse([x - s, y - s, x + s, y + s], outline=color)
    draw.ellipse([x - s * 0.45, y - s, x + s * 0.45, y + s], outline=color)
    draw.line([(x - s, y), (x + s, y)], fill=color)
    for side in (-0.55, 0.55):
        draw.line([(x - s * 0.8, y + s * side), (x + s * 0.8, y + s * side)], fill=color)


# ------------------------------------------------------------- the book itself
def bitten(image, size):
    """The square bite in the upper right corner."""
    w = image.width
    draw = ImageDraw.Draw(image)
    draw.rectangle([w - size, 0, w, size - 1], fill=(0, 0, 0, 0))
    draw.line([(w - size - 1, 0), (w - size - 1, size)], fill=LINE)
    draw.line([(w - size - 1, size), (w - 1, size)], fill=LINE)


def spine():
    """Seen behind the ladder, among the other backs."""
    image, draw = sheet(12, 34)
    draw.rectangle([0, 0, 11, 33], fill=COVER[1], outline=LINE)
    draw.line([(1, 1), (1, 32)], fill=COVER[2])
    draw.line([(2, 1), (2, 32)], fill=COVER[2])
    draw.line([(9, 1), (9, 32)], fill=COVER[0])
    draw.line([(10, 1), (10, 32)], fill=COVER[0])
    for y in (7, 9, 25, 27):
        draw.line([(1, y), (10, y)], fill=GOLD)
        draw.point((3, y), fill=GOLD_LIGHT)
    draw.polygon([(3, 18), (9, 18), (8, 20), (4, 20)], fill=GOLD_LIGHT)
    draw.polygon([(6, 12), (8, 16), (6, 16)], fill=GOLD_LIGHT)
    draw.line([(5, 13), (5, 17)], fill=GOLD_LIGHT)
    bitten(image, 4)
    return image


def cover(w, h):
    """The front of the book: back on the left, pages below."""
    image, draw = sheet(w, h)
    draw.rectangle([0, 0, w - 1, h - 1], fill=LINE)
    draw.rectangle([1, h - 4, w - 2, h - 2], fill=PAPER_DARK)
    draw.line([(1, h - 3), (w - 2, h - 3)], fill=PAPER_LIGHT)
    draw.rectangle([1, 1, w - 2, h - 5], fill=COVER[1])
    draw.line([(1, h - 5), (w - 2, h - 5)], fill=COVER[0])
    draw.line([(4, 1), (w - 2, 1)], fill=COVER[2])
    draw.rectangle([1, 1, 3, h - 5], fill=COVER[0])
    draw.line([(2, 1), (2, h - 5)], fill=COVER[1])
    for y, row in enumerate(SMALL_BOAT):
        draw.point([(6 + x, 7 + y) for x, dot in enumerate(row) if dot == "#"], fill=GOLD_LIGHT)
    for x, y in ((5, 2), (5, h - 7), (w - 4, h - 7)):
        draw.rectangle([x, y, x + 1, y + 1], fill=GOLD)
    bitten(image, max(5, w // 5))
    return image


def icon():
    image, _ = sheet(27, 27)
    image.alpha_composite(cover(22, 25), (2, 1))
    return image


# ---------------------------------------------------------------- the cards
def drop(draw, x, y, r, color, light):
    draw.ellipse([x - r, y - r, x + r, y + r], fill=color)
    draw.ellipse([x - r * 0.5, y - r * 0.6, x, y - r * 0.1], fill=light)


def soup(draw, x, y, s):
    """The ring of a plate and a drop of soup."""
    for r, color in ((s, SOUP_LIGHT), (s * 0.9, SOUP), (s * 0.8, None)):
        box = [x - r, y - r * 0.9, x + r, y + r * 0.9]
        draw.ellipse(box, fill=color or PAPER)
    draw.pieslice([x - s, y - s, x + s, y + s], 205, 245, fill=PAPER)  # the plate stood askew
    drop(draw, x + s * 1.35, y + s * 0.5, s * 0.22, SOUP, SOUP_LIGHT)
    drop(draw, x + s * 1.1, y + s * 0.95, s * 0.1, SOUP, SOUP_LIGHT)


def sand(draw, x, y, s):
    """A wave of a wet fin, and grains of sand."""
    dots = random.Random(4)
    for row, shift in ((0, 0), (1, 7), (2, 2)):
        line = [(x - s * 1.5 + i, y - s * 0.6 + row * s * 0.5 + math.sin((i + shift) / s * 2.6) * s * 0.2) for i in range(round(s * 2.6))]
        draw.line(line, fill=WET, width=max(1, round(s * 0.13)))
    for _ in range(34):
        px, py = x + dots.gauss(s * 0.5, s * 0.75), y + dots.gauss(s * 0.55, s * 0.28)
        draw.rectangle([px, py, px + dots.randint(1, 2), py + dots.randint(0, 2)], fill=dots.choice(SAND))


def card(emblem, trace):
    """Large, as the viewer shows it: the sign of the book, the lines of the readers, the trace of the last one."""
    w, h = 176, 124
    image, draw = sheet(w, h)
    draw.rounded_rectangle([0, 0, w - 1, h - 1], 4, fill=LINE)
    draw.rounded_rectangle([1, 1, w - 2, h - 2], 3, fill=PAPER_DARK)
    draw.rounded_rectangle([1, 1, w - 3, h - 4], 3, fill=PAPER)
    draw.line([(3, 1), (w - 6, 1)], fill=PAPER_LIGHT)
    draw.rectangle([6, 6, w - 8, h - 9], outline=FADED)
    draw.rectangle([12, 12, 43, 43], fill=PAPER_LIGHT, outline=INK)
    emblem(draw, 27.5, 27, 11, INK)
    for row, words in enumerate(((16, 9, 22), (12, 26), (20, 14, 8))):  # what was written here long ago
        x = 52
        for long in words:
            for i in range(0, long, 3):
                draw.line([(x + i, 18 + row * 9), (x + i + 1, 16 + row * 9 + i % 2)], fill=FADED)
            x += long + 5
        draw.line([(52, 21 + row * 9), (w - 18, 21 + row * 9)], fill=PAPER_DARK)
    draw.line([(12, 50), (w - 14, 50)], fill=INK)
    for y in (68, 86, 104):
        draw.line([(12, y), (w - 14, y)], fill=PAPER_DARK)
    if trace:
        trace(draw, 82, 82, 24)
    else:  # a square bite; its crumbs lie beside it
        draw.rectangle([w - 46, h - 42, w, h], fill=(0, 0, 0, 0))
        for points in ([(w - 47, h - 1), (w - 47, h - 43)], [(w - 47, h - 43), (w - 1, h - 43)]):
            draw.line(points, fill=LINE)
        for i in range(3):  # the marks of the teeth
            draw.rectangle([w - 47, h - 36 + i * 12, w - 44, h - 31 + i * 12], fill=PAPER, outline=LINE)
            draw.line([(w - 47, h - 35 + i * 12), (w - 47, h - 32 + i * 12)], fill=PAPER)
        for x, y in ((w - 34, h - 26), (w - 22, h - 14), (w - 12, h - 29)):
            draw.rectangle([x, y, x + 4, y + 4], fill=PAPER, outline=LINE)
    return image


def small_card(kind):
    """Leans in the empty place on the shelf."""
    image, draw = sheet(17, 13)
    draw.rectangle([0, 0, 16, 12], fill=PAPER, outline=LINE)
    draw.line([(1, 1), (15, 1)], fill=PAPER_LIGHT)
    draw.rectangle([2, 3, 5, 6], fill=INK)
    for y in (3, 5):
        draw.line([(8, y), (13, y)], fill=FADED)
    if kind == "soup":
        draw.ellipse([5, 6, 10, 10], outline=SOUP)
        draw.rectangle([12, 9, 13, 10], fill=SOUP)
    elif kind == "sand":
        draw.line([(3, 9), (5, 8), (7, 9), (9, 8)], fill=WET)
        for i, x in enumerate((8, 10, 11, 13, 14)):
            draw.point((x, 10 - i % 2), fill=SAND[1])
    else:
        draw.rectangle([12, 8, 16, 12], fill=(0, 0, 0, 0))
        draw.line([(11, 8), (11, 12)], fill=LINE)
        draw.line([(11, 8), (16, 8)], fill=LINE)
    return image


if __name__ == "__main__":
    books = "locations/library/lost_books"
    save(spine(), f"{books}/expeditions_spine", 2)
    save(cover(22, 25), f"{books}/expeditions_cover", 2)
    save(icon(), "items/book_expeditions", 3)
    for name, emblem, trace in (("soup", pot, soup), ("sand", globe, sand), ("bite", sailboat, None)):
        save(small_card(name), f"{books}/card_{name}", 2)
        save(card(emblem, trace), f"ui/cards/card_{name}", 3)
