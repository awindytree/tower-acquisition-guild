"""Prices that move (v0.111.0; claude/design-livings.md, stage 4).

The user: shop prices fluctuate Pulse to Pulse. The changes from one Pulse to the next are small, but over
a Cycle or a Reckon an item's value can swing wildly, so patient traders can turn real profits. The
user's settings (2026-11-29): from **half to double** an item's value; **everything shops trade** moves;
a price can go from normal to an extreme in about **half a Judgment**; **each shop's prices move on
their own**.

A price's factor is smooth noise over time: a slow wave (one knot every half Judgment) carries the big
swings, a faster one (a Reckon) and a small one (a Cycle) add the wobble. It's worked out from the
world's price seed, the shop, the item and the Pulse, so nothing needs saving but the seed, and a shop's
price tomorrow is the same however you got there. Both what a shop charges and what it pays move with
it. Goods from afar (kind "trade", properties {"from": "afar"} or {"from": "city"}) sell best away from
home: a city shop pays well for the caravans' goods, a caravan for the city's.
"""
from __future__ import annotations

import math
import zlib

LOW, HIGH = 0.5, 2.0          # half to double (user)
SLOW = 486                    # Pulses between the slow wave's knots: half a Judgment (6 Reckons of 81)
OCTAVES = ((SLOW, 1.0), (81, 0.3), (9, 0.08))   # (knot spacing in Pulses, weight): half a Judgment, a Reckon, a Cycle
SPREAD = 1.15                 # stretch, so the extremes are reached now and then (then clamped)
AWAY_RATE = 0.9               # what a shop pays for goods from afar (or a caravan for the city's): of value
TREND_PULSES = 9              # the shop screen's arrow compares with a Cycle ago

_engine = None                # the game whose clock and seed prices follow (bind)


def bind(engine) -> None:
    global _engine
    _engine = engine


def seed() -> int:
    return getattr(_engine, "price_seed", 0) if _engine is not None else 0


def now() -> int:
    return getattr(_engine, "day", 0) if _engine is not None else 0


def _knot(key: str, spacing: int, k: int) -> float:
    """A fixed value in -1..1 for knot k of this item at this shop."""
    h = zlib.crc32(f"{seed()}/{key}/{spacing}/{k}".encode())
    return h / 0xFFFFFFFF * 2 - 1


def _wave(key: str, spacing: int, t: float) -> float:
    k = math.floor(t / spacing)
    f = t / spacing - k
    f = f * f * (3 - 2 * f)                       # smoothstep: no kinks at the knots
    a, b = _knot(key, spacing, k), _knot(key, spacing, k + 1)
    return a + (b - a) * f


def factor(vendor_id: str, item_id: str, day: int | None = None) -> float:
    """This shop's price for this item, as a share of the usual (0.5 to 2.0)."""
    t = now() if day is None else day
    key = f"{vendor_id}/{item_id}"
    n = sum(w * _wave(key, s, t) for s, w in OCTAVES) / sum(w for _, w in OCTAVES) * SPREAD
    n = max(-1.0, min(1.0, n))
    return 2 ** n                                   # -1 -> 0.5, 0 -> 1, +1 -> 2


def trend(vendor_id: str, item_id: str) -> int:
    """+1 rising, -1 falling, 0 steady, against a Cycle ago."""
    a, b = factor(vendor_id, item_id, now() - TREND_PULSES), factor(vendor_id, item_id)
    if b > a * 1.02:
        return 1
    if b < a / 1.02:
        return -1
    return 0


ARROWS = {1: "↑", -1: "↓", 0: ""}


def arrow(vendor_id: str, item_id: str) -> str:
    return ARROWS[trend(vendor_id, item_id)]


def is_caravan(vendor_id: str) -> bool:
    return vendor_id.startswith("caravan:")


def away(vendor_id: str, item_type) -> bool:
    """Goods from afar bought by a city shop, or city goods bought by a caravan: away from home."""
    home = item_type.properties.get("from")
    if not home:
        return False
    return (home == "afar") != is_caravan(vendor_id)
