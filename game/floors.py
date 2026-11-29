"""Floors (v0.105.0): buildings with more than one storey, the Academy first (claude/design-academy.md).

A building's ground floor is part of the city map, as every building's inside is. Each floor above it
is a map of its own, data/maps/<building>_<n>.txt (the Academy's second floor: academy_2.txt), loaded
and saved like the sites (game/sites.py): persistent, never procedural. Its id is "<building>:<n>"
("academy:2"), and while you're on it, engine.site is that id.

Stairs join the floors. A map marks each stair with ";stairs=x,y where" (where = a floor id, or "city"
for the ground floor), on a stairs-up "{" or stairs-down "}" cell. Walking onto one takes you to the
stair on the other floor that leads back here. No time passes, and no Pulse.

Two more things for the inside of a big building, usable on any map:
  ;sign=x,y Label|What it says    a sign "t": walking into it reads it; the look command and
                                  travel-to call the room by its label
  ;locked=x,y What it says        a locked door "x": walking into it says why it won't open
A later update can open a locked door by changing the cell (GameMap.set_tile) and dropping its line.
"""
from __future__ import annotations

import re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "maps"
CITY = "city"
FLOOR_ID = re.compile(r"^([a-z_]+):(\d+)$")
ORDINALS = {2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth"}
BUILDINGS = {"academy": "the Academy"}   # building id -> its name in a sentence


def parse(sid: str | None) -> tuple[str, int] | None:
    m = FLOOR_ID.match(sid or "")
    return (m.group(1), int(m.group(2))) if m else None


def path(sid: str) -> Path:
    building, n = parse(sid)
    return DATA / f"{building}_{n}.txt"


def is_floor(sid: str | None) -> bool:
    """A floor of a building that this game has a map for."""
    return parse(sid) is not None and path(sid).exists()


def building_name(sid: str) -> str:
    building, _ = parse(sid)
    return BUILDINGS.get(building, building.replace("_", " "))


def floor_words(where: str) -> str:
    """"the second floor of the Academy", or "the ground floor" for the city's own."""
    if where == CITY:
        return "the ground floor"
    building, n = parse(where)
    return f"the {ORDINALS.get(n, f'{n}th')} floor of {building_name(where)}"


def here(engine) -> str | None:
    """The floor you're on: a floor id, or None (the city counts as a ground floor only by its stairs)."""
    from game import sites
    sid = sites.here(engine)
    return sid if is_floor(sid) else None


def current(engine) -> str | None:
    """Where the stairs you might take start from: a floor id, CITY, or None (anywhere else)."""
    f = here(engine)
    if f:
        return f
    return CITY if engine.game_map is getattr(engine, "city", None) and engine.hunt is None else None


def map_of(engine, where: str):
    from game import sites
    return engine.city if where == CITY else sites.get(engine, where)


def stair_to(gm, where: str) -> tuple[int, int] | None:
    return next((cell for cell, dest in sorted(gm.stairs.items()) if dest == where), None)


def climb(engine, dest: str) -> bool:
    """Take the stairs underfoot to `dest`. False (and a log line) if there's nowhere to arrive."""
    here_ = current(engine)
    if here_ is None or (dest != CITY and not is_floor(dest)):
        engine.log("The stairs lead nowhere you can go yet.")
        return False
    gm = map_of(engine, dest)
    spot = stair_to(gm, here_)
    if spot is None:
        engine.log("The stairs lead nowhere you can go yet.")
        return False
    going_up = dest != CITY and (here_ == CITY or parse(dest)[1] > parse(here_)[1])
    engine.site = None if dest == CITY else dest
    engine.change_map(gm, *spot)
    engine.log(f"You climb the stairs to {floor_words(dest)}." if going_up
               else f"You go down the stairs to {floor_words(dest)}.")
    engine.autosave()
    return True


def on_step(engine) -> bool:
    """Called when the Hunter steps onto a cell: the stairs, if it's one. True if taken."""
    dest = engine.game_map.stairs.get((engine.player.x, engine.player.y))
    if dest is None or engine.hunt is not None:
        return False
    climb(engine, dest)
    return True


# ---- Signs and locked doors ------------------------------------------------------------------
def sign_at(gm, x: int, y: int) -> tuple[str, str] | None:
    """(label, text) of the sign there, if any."""
    raw = getattr(gm, "signs", {}).get((x, y))
    if raw is None:
        return None
    label, _, text = raw.partition("|")
    return label.strip(), (text.strip() or label.strip())


def read_sign(engine, x: int, y: int) -> bool:
    s = sign_at(engine.game_map, x, y)
    if not s:
        return False
    engine.log(f"The sign reads: {s[1]}")
    return True


def locked_line(gm, x: int, y: int) -> str | None:
    return getattr(gm, "locked", {}).get((x, y))


def try_locked(engine, x: int, y: int) -> bool:
    line = locked_line(engine.game_map, x, y)
    if line is None:
        return False
    engine.log(line)
    return True


# ---- Travel-to ---------------------------------------------------------------------------
def stair_label(gm, cell: tuple[int, int], dest: str) -> str:
    up = gm.tile_at(*cell).symbol == "{"
    return f"the stairs {'up' if up else 'down'} to {floor_words(dest)}"


def destinations(engine) -> list[tuple[str, tuple[int, int], bool]]:
    """On a floor: its stairs, its rooms (by their signs) and the people who stay put."""
    gm = engine.game_map
    out = [(stair_label(gm, cell, dest), cell, False) for cell, dest in sorted(gm.stairs.items())]
    seen = set()
    for (x, y), _ in sorted(gm.signs.items()):
        label = sign_at(gm, x, y)[0]
        if label not in seen:
            seen.add(label)
            out.append((label, (x, y), True))
    for n in gm.npcs:
        if n.wander == 0:
            out.append((n.name, (n.x, n.y), True))
    return out
