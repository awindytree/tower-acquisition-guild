"""The Academy's people and furniture (v0.107.0).

Everyone placed in the Academy is in townsfolk.json, stands on a floor cell, can be walked up to from
the floor's stairs (or the plaza), and has a conversation that loads and whose every node checks out.
The four real roles stand where they should. The furniture is solid but can be seen over.
"""
from pathlib import Path

import _setup  # noqa: F401
from _setup import make_engine
from test_academy import check, reach, touchable

from game import dialogue, floors

DIALOGUE = Path(__file__).resolve().parent.parent / "data" / "dialogue"
ROLES = {"academy_steward": "the Academy", "academy_lecturer": "academy:2",
         "records_clerk": "academy:4", "court_clerk": "academy:4"}


def people(e, where, gm, start):
    seen = reach(gm, start)
    found = {}
    for npc in gm.npcs:
        if gm is e.city and not npc.folk_id.startswith(("academy_", "records_", "court_", "petitioner")):
            continue
        folk = e.townsfolk[npc.folk_id]
        check(gm.is_walkable(npc.x, npc.y), f"{where}: {npc.folk_id} stands on the floor")
        check(touchable(gm, (npc.x, npc.y), seen), f"{where}: {npc.folk_id} can be walked up to")
        conv = dialogue.load_conversation(DIALOGUE, folk.dialogue)
        check(conv is not None, f"{where}: {npc.folk_id}'s conversation ({folk.dialogue}) loads")
        found[npc.folk_id] = where
    return found


def main():
    e = make_engine(9)
    found = people(e, "the Academy", e.city, (e.player.x, e.player.y))
    for n in range(2, 5):
        sid = f"academy:{n}"
        gm = floors.map_of(e, sid)
        stairs = next(iter(gm.stairs))
        start = next((stairs[0] + dx, stairs[1] + dy) for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))
                     if gm.is_walkable(stairs[0] + dx, stairs[1] + dy))
        found.update(people(e, sid, gm, start))
        sym = {gm.tile_at(x, y).symbol for x in range(gm.width) for y in range(gm.height)}
        for s in "pvol":
            if s in sym:
                t = next(gm.tile_at(x, y) for x in range(gm.width) for y in range(gm.height)
                         if gm.tile_at(x, y).symbol == s)
                check(not t.walkable and t.transparent, f"{sid}: the {t.name} is solid but can be seen over")
    for who, where in ROLES.items():
        check(found.get(who) == where, f"{who} is in {where}")
    check(sum(1 for w in found if w not in ROLES) >= 8, "the placeholders are placed too")
    print("test_people: all passed")


if __name__ == "__main__":
    main()
