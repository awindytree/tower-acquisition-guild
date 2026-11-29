"""The Academy's floors (v0.106.0): the real city and data/maps/academy_*.txt.

Every floor's stairs lead both ways and line up; every room is reachable from the stairs (but the
locked ones); every sign and locked door can be walked into from a floor cell; the librarian stands in
the library and can be reached from the plaza.
"""
from collections import deque

import _setup  # noqa: F401
from _setup import make_engine

from game import floors, travel
from game.actions import MoveAction

STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def check(cond, what):
    if not cond:
        raise AssertionError(what)
    print("  ok:", what)


def reach(gm, start):
    seen, q = {start}, deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in STEPS:
            n = (x + dx, y + dy)
            if n not in seen and gm.in_bounds(*n) and gm.is_walkable(*n):
                seen.add(n)
                q.append(n)
    return seen


def touchable(gm, cell, seen):
    return any((cell[0] + dx, cell[1] + dy) in seen for dx, dy in STEPS)


def main():
    e = make_engine(9)
    city = e.city
    print("The ground floor, in the city")
    up = [c for c, d in city.stairs.items() if d == "academy:2"]
    check(len(up) == 1 and city.tile_at(*up[0]).symbol == "{", "the city has one stair up to the Academy's second floor")
    seen = reach(city, (e.player.x, e.player.y))
    check(up[0] in seen, "it can be walked to from the guild hall")
    lib = next(n for n in city.npcs if n.folk_id == "librarian")
    check(touchable(city, (lib.x, lib.y), seen), "the librarian can be reached")
    for cell, raw in city.signs.items():
        check(city.tile_at(*cell).symbol == "t" and touchable(city, cell, seen), f"the sign '{raw.split('|')[0]}' can be read")

    for n in range(2, 5):
        sid = f"academy:{n}"
        print(f"Floor {n}")
        check(floors.is_floor(sid), f"{sid} has a map")
        gm = floors.map_of(e, sid)
        check(gm.safe, "you can save there")
        for cell, dest in gm.stairs.items():
            check(gm.tile_at(*cell).symbol in "{}", f"the stairs at {cell} are stairs")
            back = floors.stair_to(floors.map_of(e, dest), sid)
            check(back is not None, f"the stairs to {dest} have stairs back")
        down = next(c for c, d in gm.stairs.items() if d == ("city" if n == 2 else f"academy:{n - 1}"))
        seen = reach(gm, down)
        floor_cells = {(x, y) for x in range(gm.width) for y in range(gm.height) if gm.is_walkable(x, y)}
        shut = set()
        for cell in gm.locked:
            check(gm.tile_at(*cell).symbol == "x" and touchable(gm, cell, seen), f"the locked door at {cell} can be tried")
            shut |= reach_room(gm, cell, seen)
        missing = floor_cells - seen - shut
        check(not missing, "every room is reachable from the stairs, but the locked ones" + (f" {sorted(missing)[:5]}" if missing else ""))
        for cell, raw in gm.signs.items():
            check(gm.tile_at(*cell).symbol == "t" and touchable(gm, cell, seen), f"the sign '{raw.split('|')[0]}' can be read")

    print("Up and down the stairs, on foot")
    e.player.x, e.player.y = up[0][0], up[0][1] + 1
    e.handle_action(MoveAction(0, -1))
    check(floors.here(e) == "academy:2", "the city's stairs reach the second floor")
    e.handle_action(MoveAction(1, 0))
    check(floors.here(e) == "academy:3", "a step east onto the stairs up reaches the third")
    e.handle_action(MoveAction(-1, 0))           # off the stairs we arrived on, west
    e.handle_action(MoveAction(1, 0))            # and back: down to the second (we arrive on its stairs up)
    check(floors.here(e) == "academy:2", "the third floor's stairs down lead back to the second")
    e.handle_action(MoveAction(-1, 0))           # onto the second floor's stairs down
    check(e.game_map is e.city and (e.player.x, e.player.y) == up[0], "and the second's stairs down to the city")
    floors.climb(e, "academy:2")
    floors.climb(e, "academy:3")
    floors.climb(e, "academy:4")
    labels = [d[0] for d in travel.destinations(e)]
    check("The full bench" in labels and "the stairs down to the third floor of the Academy" in labels,
          "travel-to on the fourth floor lists its rooms and stairs")
    check("The north windows" in labels, "and the north windows")

    print("A save from before the rebuild")
    import tempfile
    from pathlib import Path
    from game.saves import SaveSystem
    with tempfile.TemporaryDirectory() as tmp:
        saves = SaveSystem(Path(tmp))
        e3 = make_engine(10, saves)
        shelf = next((x, y) for (x, y) in ((x, y) for x in range(e3.city.width) for y in range(e3.city.height))
                     if e3.city.tile_at(x, y).symbol == "b")
        e3.player.x, e3.player.y = shelf        # where the old Academy had floor, say
        saves.write("slot1", e3)
        e4 = make_engine(11, saves)
        saves.load("slot1", e4)
        check(e4.city.is_walkable(e4.player.x, e4.player.y), "a Hunter saved where there's now a shelf is moved to the floor")
        check(abs(e4.player.x - shelf[0]) + abs(e4.player.y - shelf[1]) <= 2, "close by")
    print("test_academy: all passed")


def reach_room(gm, door, seen):
    """The cells behind a locked door (not reachable from the stairs)."""
    out = set()
    for dx, dy in STEPS:
        c = (door[0] + dx, door[1] + dy)
        if gm.in_bounds(*c) and gm.is_walkable(*c) and c not in seen:
            out |= reach(gm, c)
    return out


if __name__ == "__main__":
    main()
