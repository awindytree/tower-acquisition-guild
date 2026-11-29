"""Floors (v0.105.0): stairs between a building's storeys, signs, locked doors, saving upstairs.

Uses a tiny test building ("testhall", two floors above the ground) in a temporary folder, with its
stairs put into the real city map, so nothing in data/ is touched.
"""
import tempfile
from pathlib import Path

import _setup  # noqa: F401  (sets up the path and tcod)
from _setup import make_engine

from game import floors, look, sound, travel
from game.actions import MoveAction
from game.saves import SaveSystem
from game.items import FloorItem, Item

FLOOR2 = """;title=The Test Hall, second floor
;safe=yes
;stairs=2,2 city
;stairs=12,1 testhall:3
;sign=6,0 Reading room|The reading room. Quiet, please.
;locked=15,3 The archive is locked. A note says it's for the Judges only.
;npc=8,4 porter
######t#########
#...........{..#
#.}............#
#..............x
################
"""
FLOOR3 = """;title=The Test Hall, third floor
;safe=yes
;stairs=12,2 testhall:2
#################
#...............#
#...........}...#
#################
"""


def check(cond, what):
    if not cond:
        raise AssertionError(what)
    print("  ok:", what)


def setup(e, folder: Path):
    floors.DATA = folder
    floors.BUILDINGS["testhall"] = "the Test Hall"
    (folder / "testhall_2.txt").write_text(FLOOR2, encoding="utf-8")
    (folder / "testhall_3.txt").write_text(FLOOR3, encoding="utf-8")
    city = e.city
    p = e.player
    for n in city.npcs:
        n.wander = 0
    # stairs up just east of the Hunter, on a walkable street or floor cell
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        x, y = p.x + dx, p.y + dy
        if city.is_walkable(x, y) and not city.npc_at(x, y):
            city.set_tile(x, y, "{")
            city.stairs[(x, y)] = "testhall:2"
            return (x, y), (dx, dy)
    raise AssertionError("no room beside the start for test stairs")


def step(e, dx, dy):
    e.handle_action(MoveAction(dx, dy))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        saves = SaveSystem(tmp / "saves")
        e = make_engine(5, saves)
        stair, (dx, dy) = setup(e, tmp)
        start = (e.player.x, e.player.y)

        print("Up from the city")
        day = e.day
        step(e, dx, dy)
        check(floors.here(e) == "testhall:2", "walking onto the city's stairs climbs to the second floor")
        check((e.player.x, e.player.y) == (2, 2), "you arrive on the stairs that lead back down")
        check(e.day == day, "no Pulse passes on the stairs")
        check(any("second floor of the Test Hall" in m for m in e.messages[-3:]), "the log says where you climbed to")
        check(e.game_map.title == "The Test Hall, second floor", "the floor's title shows in the panel")
        check(any(n.folk_id == "porter" for n in e.game_map.npcs), "people on a floor are placed from its ;npc lines")
        check(sound.place_key(e) == "interior", "upstairs sounds like an interior")

        print("Travel-to and look")
        for n in e.game_map.npcs:
            n.wander = 0                   # (a porter wanders; travel-to lists only those who stay put)
        dests = travel.destinations(e)
        labels = [d[0] for d in dests]
        check("the stairs down to the ground floor" in labels, "travel-to lists the stairs down")
        check("the stairs up to the third floor of the Test Hall" in labels, "and the stairs up")
        check("Reading room" in labels, "and the rooms by their signs")
        check(any("Porter" in l for l in labels), "and the people who stay put")
        heading, _ = look.describe(e, 6, 0)
        check(heading == "Reading room", "the look command names a sign by its label")
        heading, lines = look.describe(e, 15, 3)
        check(any("locked" in t for t, _ in lines), "and says a locked door is locked")

        print("Signs and locked doors")
        e.player.x, e.player.y = 6, 1
        step(e, 0, -1)
        check((e.player.x, e.player.y) == (6, 1), "walking into a sign doesn't move you")
        check("Quiet, please" in e.messages[-1], "it reads the sign")
        e.player.x, e.player.y = 14, 3
        step(e, 1, 0)
        check((e.player.x, e.player.y) == (14, 3), "a locked door won't let you through")
        check("Judges only" in e.messages[-1], "and says why")

        print("Up again, an item left behind, and saving upstairs")
        e.game_map.items.append(FloorItem(4, 3, Item(e.catalogue["torch"], 1)))
        e.player.x, e.player.y = 11, 1
        step(e, 1, 0)
        check(floors.here(e) == "testhall:3", "stairs up from the second floor reach the third")
        check((e.player.x, e.player.y) == (12, 2), "on the stairs back down")
        step(e, -1, 0)                     # off the stairs
        step(e, 1, 0)                      # and back on: down to the second floor
        check(floors.here(e) == "testhall:2", "and the same stairs lead back down")
        check(any(f.item.type.id == "torch" for f in e.game_map.items_at(4, 3)),
              "what you left on a floor is still there")
        e.player.x, e.player.y = 5, 3
        saves.write("slot1", e)

        e2 = make_engine(6, saves)
        setup(e2, tmp)
        saves.load("slot1", e2)
        check(floors.here(e2) == "testhall:2", "loading a save made upstairs puts you back upstairs")
        check((e2.player.x, e2.player.y) == (5, 3), "where you stood")
        check(any(f.item.type.id == "torch" for f in e2.game_map.items_at(4, 3)),
              "with what you left there")

        print("Down to the city")
        e2.player.x, e2.player.y = 2, 3
        step(e2, 0, -1)
        check(e2.game_map is e2.city, "the stairs down return you to the city")
        check((e2.player.x, e2.player.y) == stair, "onto the stairs you came up")
        check(floors.here(e2) is None and e2.site is None, "and you're no longer on a floor")
        e2.player.x, e2.player.y = start         # (travel-to leaves out the cell you stand on)
        inside = travel.in_guild_hall           # (the test's stairs stand in the guild hall, which travel-to
        travel.in_guild_hall = lambda gm, c: False   # folds into one entry; the Academy's won't)
        check(any(l.startswith("the stairs up to the second floor") for l, _, _ in travel.destinations(e2)),
              "the city's travel-to lists the stairs up")
        travel.in_guild_hall = inside
        e2.new_game()
        check(not e2.sites, "a new game forgets the floors")
    print("test_floors: all passed")


if __name__ == "__main__":
    main()
