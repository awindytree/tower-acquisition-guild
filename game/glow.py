"""Things that give off light of their own (v0.112.0): the user's Clover, glowing green plants all
through a place. In a dark place a glowing cell lights itself and the cells around it (brightest on
the plant, fading two cells out), and you can see lit cells from as far as your line of sight goes,
not only as far as your torch reaches. Tiles opt in with `TileType.glow`.
"""
from __future__ import annotations

import numpy as np

REACH = 2                                # cells of glow around a plant
LEVELS = (1.0, 0.75, 0.5)                # on the plant, one cell out, two cells out
SEE_FAR = 40                             # how far a glow can be seen in the dark (line of sight)


def _glows():
    from game.tiles import TILE_TYPES
    return np.array([t.glow for t in TILE_TYPES])


def light(gm) -> np.ndarray | None:
    """How lit each cell of this map is by glowing things (0 = not at all), or None if nothing glows."""
    key = (id(gm.kinds), int(gm.kinds.sum()))
    cached = getattr(gm, "_glow_cache", None)
    if cached is not None and cached[0] == key:
        return cached[1]
    src = _glows()[gm.kinds]
    out = None
    if src.any():
        out = np.zeros(src.shape, dtype=float)
        ring = src.copy()
        for level in LEVELS:
            out = np.maximum(out, ring * level)
            grown = ring.copy()                 # one cell further out (8 neighbours)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    grown |= np.roll(np.roll(ring, dx, 0), dy, 1)
            ring = grown
    gm._glow_cache = (key, out)
    return out


def view(gm, map_x: int, map_y: int, w: int, h: int) -> np.ndarray | None:
    """The glow for a window of the map (map cells off the edge are 0)."""
    lit = light(gm)
    if lit is None:
        return None
    out = np.zeros((w, h), dtype=float)
    x0, y0 = max(0, map_x), max(0, map_y)
    x1, y1 = min(gm.width, map_x + w), min(gm.height, map_y + h)
    if x1 > x0 and y1 > y0:
        out[x0 - map_x:x1 - map_x, y0 - map_y:y1 - map_y] = lit[x0:x1, y0:y1]
    return out
