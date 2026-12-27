"""Brings any picture of a location to the one pixel standard of the game.

python tools/locations/to_grid.py picture.png name [960]

Writes `reference/<name>.png`, 640x360 or with the last word 960x540, one pixel per art pixel, and says whether the picture
is as detailed as the approved ones. Whatever program drew it, the size of the pixels is the same afterwards:
- drawn on the grid of 640: taken over pixel by pixel;
- drawn on a coarser grid: taken over and enlarged with clean edges;
- painted without a grid, or with finer pixels: reduced to the typical color of each place, single stray pixels removed.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

WIDTH, HEIGHT = 640, 360
COARSEST = 460  # art pixels across; below that the enlarged picture looks crude
FINE = 4  # samples across one art pixel, for pictures without a grid
# mean step of brightness between neighbours: the cleft has 5.7, the reef 9.2
CALM, BUSY = 5.0, 10.0


def luma(a):
    return a.astype(float) @ np.array([3, 6, 1]) / 10


def crop_wide(image):
    """The middle of the picture in the proportions of the screen."""
    w, h = image.size
    wide, high = min(w, round(h * 16 / 9)), min(h, round(w * 9 / 16))
    x, y = (w - wide) // 2, (h - high) // 2
    return image.crop((x, y, x + wide, y + high))


def pixels_across(a):
    """How many art pixels the picture has across, or None if it was not drawn on a grid."""
    found = []
    for axis in (1, 0):
        steps = np.abs(np.diff(luma(a), axis=axis)).sum(axis=1 - axis)
        steps -= np.convolve(steps, np.ones(31) / 31, "same")
        size = 1 << 18
        power = np.abs(np.fft.rfft(steps * np.hanning(len(steps)), size))
        likely = np.arange(int(size / 14), size // 2)  # art pixels of 2 to 14 pixels
        best = likely[np.argmax(power[likely])]
        if power[best] < 40 * np.median(power[likely]):
            return None
        found.append(size / best)
    if abs(found[0] - found[1]) > 0.02 * found[0]:
        return None
    return round(a.shape[1] / np.mean(found))


def sample(a, across):
    """The middle of every art pixel; the median drops what compression has left there."""
    high = round(across * 9 / 16)
    size = a.shape[1] / across
    reach = 1 if size >= 4 else 0
    rows, columns = (((np.arange(n) + 0.5) * size).astype(int) for n in (high, across))
    spots = [a[np.clip(rows + dy, 0, a.shape[0] - 1)][:, np.clip(columns + dx, 0, a.shape[1] - 1)] for dy in range(-reach, reach + 1) for dx in range(-reach, reach + 1)]
    return np.median(spots, axis=0).astype(np.uint8)


def without_strays(a):
    """A pixel unlike all of its neighbours takes the middle color around it."""
    p = np.pad(a.astype(int), ((1, 1), (1, 1), (0, 0)), "edge")
    near = np.stack([p[1 + dy : p.shape[0] - 1 + dy, 1 + dx : p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    bright = luma(near)
    alone = (np.abs(np.delete(bright, 4, axis=0) - bright[4]) > 8).all(axis=0)
    out = a.copy()
    out[alone] = np.median(near, axis=0)[alone]
    return out


def typical(fine):
    """Every art pixel takes the most typical color of its FINE x FINE samples, not the average:
    outlines stay dark, colors stay pure."""
    h, w = fine.shape[0] // FINE, fine.shape[1] // FINE
    cells = fine.astype(np.int32).reshape(h, FINE, w, FINE, 3).swapaxes(1, 2).reshape(h, w, FINE * FINE, 3)
    unlike = sum(np.abs(cells - cells[:, :, k : k + 1]).sum(axis=3) for k in range(FINE * FINE))
    return np.take_along_axis(cells, unlike.argmin(axis=2)[..., None, None], axis=2)[:, :, 0]


def redraw(image, width=WIDTH):
    size = width * FINE, width * 9 // 16 * FINE
    fine = np.array(image.resize(size, Image.Resampling.BOX if image.width > size[0] else Image.Resampling.BICUBIC))
    return without_strays(typical(fine).astype(np.uint8))


def detail(a):
    return np.abs(np.diff(luma(a), axis=1)).mean()


def to_grid(image, width=WIDTH):
    """Returns the picture on our grid and what was done to it."""
    image = crop_wide(image.convert("RGB"))
    a = np.array(image)
    across = pixels_across(a)
    if across is None or across > width * 1.02:
        return redraw(image, width), "no grid or a finer one: reduced"
    if across < COARSEST:
        raise SystemExit(f"Too coarse: {across} art pixels across, at least {COARSEST} are needed. Generate it again.")
    if abs(across - width) <= width * 0.02:
        return sample(a, width), f"{across} art pixels across: taken over"
    from menu_reference import enlarge  # not above: it needs the reef, which needs this file

    return enlarge(sample(a, across), width)[: width * 9 // 16], f"{across} art pixels across, coarser than ours: enlarged"


if __name__ == "__main__":
    if sys.argv[3:] not in ([], ["960"]) or len(sys.argv) < 3:
        raise SystemExit(__doc__)
    picture = Image.open(sys.argv[1])
    target = Path(__file__).parent / "reference" / f"{sys.argv[2]}.png"
    if target.exists():
        raise SystemExit(f"{target} exists already. Choose another name or remove it first.")
    if min(picture.width / WIDTH, picture.height / HEIGHT) < 1:
        raise SystemExit(f"Too small: {picture.size}")
    result, done = to_grid(picture, 960 if sys.argv[3:] else WIDTH)
    Image.fromarray(result).save(target, optimize=True)
    amount = detail(result)
    verdict = "too plain" if amount < CALM else "too busy" if amount > BUSY else "in balance"
    print(f"{done}\ndetail {amount:.1f}, {verdict} (allowed {CALM:g} to {BUSY:g})\n{target}")
