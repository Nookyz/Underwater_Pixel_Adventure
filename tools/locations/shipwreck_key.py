"""Draws the key that lies in the rope of the sunken ship.

python tools/locations/shipwreck_key.py

The ship itself comes from the user's picture, see `shipwreck_reference.py`.
"""

import sys

import reef_parts as P
from canvas import Canvas, save_parts


def rope_key():
    """The key to the reef chest, half sunk into the coil of rope."""
    c = Canvas(34, 22)
    gold = P.YELLOW[1:]
    c.new()
    c.limb((11, 8.5), (28, 15.5), 1.6, 1.6, 0, gold)
    c.limb((23, 13.5), (21.6, 17.6), 1.4, 1.1, 0, gold)
    c.limb((27.4, 15.3), (26.0, 19.4), 1.4, 1.1, 0, gold)
    c.new()
    for x, y in ((4.2, 10.0), (3.6, 5.2), (7.6, 2.8)):
        c.limb((10.5, 8.2), (x, y), 1.4, 2.5, 4, gold)
    c.new()
    c.ball(10.5, 8.2, 9, 2.6, 2.6, P.TEAL[1:])
    c.outline()
    return c.image()


FOLDERS = {"locations/shipwreck/key": {"key": rope_key}}


if __name__ == "__main__":
    save_parts(FOLDERS, sys.argv[1:])
