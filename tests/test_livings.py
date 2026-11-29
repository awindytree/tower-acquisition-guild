"""The livings framework (v0.108.0; claude/design-livings.md, stage 1).

The livings come from data/livings.json; the middle name follows more than half of the last 1,000
shards, as before; a gated living waits for its gate, and the sheet says why; a perk holds only while
it's your living (an Angler's fish sell for 10% more, in the shop screen and the sale alike); a saved
Hunter keeps their living.
"""
import _setup  # noqa: F401
from _setup import make_engine

from game import livings, names, shops
from game.player import Player


def check(cond, what):
    if not cond:
        raise AssertionError(what)
    print("  ok:", what)


def main():
    e = make_engine(5)
    p = e.player
    print("The data")
    d = livings.data()
    check({"hunting", "fishing"} <= set(d), "hunting and fishing are in livings.json")
    check(livings.entry("fishing")["name"] == "Angler", "fishing's middle name is Angler")
    check(all("word" in v and "perk" in v for v in d.values()), "every living has a word and a perk")

    print("The middle name follows the majority")
    check(p.living == "hunting" and livings.calling(p) is None, "a new Hunter hunts (the weapon names them)")
    p.earn(400, "fishing")
    check(p.living == "hunting", "400 of 1,000 from fishing isn't enough")
    p.earn(200, "fishing")
    check(p.living == "fishing" and livings.calling(p) == "Angler", "600 is: an Angler")
    check("Angler" in names.full_name(p), "the full name says so")
    p.earn(700, "hunting")
    check(p.living == "hunting", "back to hunting once hunting holds the majority")

    print("Gates")
    livings._data["tinkering"] = {"name": "Tinker", "word": "tinkering", "perk": {},
                                  "gate": ["flag:hunter:test_registered"],
                                  "why": "Most of your shards come from tinkering, but you aren't registered."}
    try:
        p.earn(900, "tinkering")
        check(p.living == "hunting", "a gated living waits while its gate is shut")
        check("aren't registered" in livings.sheet_line(p), "the sheet says why")
        p.flags.add("test_registered")
        livings.review(p)
        check(p.living == "tinkering", "once the gate opens, the living follows")
    finally:
        del livings._data["tinkering"]
        p.flags.discard("test_registered")
        p.ledger.clear()
        p.living = "hunting"

    print("Perks")
    shop = e.shops["fishmonger"]
    fish = max((i for i in e.catalogue.types.values() if i.kind == "fish"), key=lambda t: t.value, default=None)
    check(fish is not None, "there is a fish to sell")
    from game.items import Item
    p.inventory.add(Item(fish, catch={"kg": 8.0, "quirk": None, "water": "river", "day": 0}))
    idx = len(p.inventory.items) - 1
    base = shops.offer(p, shop, p.inventory.items[idx])
    p.earn(600, "fishing")
    more = shops.offer(p, shop, p.inventory.items[idx])
    check(more == max(1, round(base * 1.1)), f"an Angler's fish sell for 10% more ({base} -> {more})")
    check("10% more" in livings.sheet_line(p), "the sheet names the perk")
    before = p.shards
    ok, _ = shops.sell(p, shop, idx)
    check(ok and p.shards - before == more, "the sale pays what the shop screen shows")

    print("Saving")
    q = Player.from_dict(p.to_dict(), e.catalogue)
    check(q.living == "fishing" and q.ledger == p.ledger, "a saved Hunter keeps their living and ledger")
    print("test_livings: all passed")


if __name__ == "__main__":
    main()
