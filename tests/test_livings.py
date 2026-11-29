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
    stage2(e)
    print("test_livings: all passed")


def bargain_only(p, shop, t):
    from game import bargaining
    return bargaining.paid(p, shop.buy_price(t))


def fresh(p):
    p.ledger.clear()
    p.living = "hunting"


def stage2(e):
    """v0.109.0: the Outrider, the Butcher and the Scholar."""
    from game import caravans, library
    from game.items import Item
    p = e.player
    d = livings.data()
    check(d["escorting"]["name"] == "Outrider" and d["butchery"]["name"] == "Butcher"
          and d["scholarship"]["name"] == "Scholar", "the three new callings are in livings.json")

    print("The Butcher: selling materials")
    fresh(p)
    mat = max((t for t in e.catalogue.types.values() if livings.creature_part(t)), key=lambda t: t.value)
    shop = e.shops["supplier"]
    p.inventory.add(Item(mat))
    idx = len(p.inventory.items) - 1
    base = shops.offer(p, shop, p.inventory.items[idx])
    ok, _ = shops.sell(p, shop, idx)
    check(ok and livings.shares_of(p).get("butchery") == base, f"selling a {mat.name} counts as butchery")
    p.earn(600, "butchery")
    check(livings.calling(p) == "Butcher", "most shards from creature parts: a Butcher")
    p.inventory.add(Item(mat))
    more = shops.offer(p, shop, p.inventory.items[-1])
    check(more == max(1, round(base * 1.1)), f"a Butcher's materials sell for 10% more ({base} -> {more})")
    p.inventory.items.pop()
    iron = e.catalogue["iron_scrap"]
    check(not livings.creature_part(iron) and shops.source_of(Item(iron)) == "hunting",
          "iron scrap isn't a creature part: it counts as hunting")
    p.inventory.add(Item(iron))
    check(shops.offer(p, shop, p.inventory.items[-1]) == bargain_only(p, shop, iron), "and gets no Butcher's perk")
    p.inventory.items.pop()

    print("The Scholar: the library's pay")
    fresh(p)
    w = max((t for t in e.catalogue.types.values() if getattr(t, "writing", None)), key=lambda t: t.writing["difficulty"])
    base = library.payment(e, w)
    p.inventory.add(Item(w))
    e.library = [x for x in e.library if x != w.id]
    library.hand_in(e)
    check(livings.shares_of(p).get("scholarship") == base, f"handing in {w.name} counts as scholarship")
    p.earn(600, "scholarship")
    check(livings.calling(p) == "Scholar", "most shards from the library: a Scholar")
    more = library.payment(e, w)
    check(more == round(base * 1.1), f"a Scholar is paid 10% more ({base} -> {more})")
    check("library pays you 10% more" in livings.sheet_line(p), "the sheet names the perk")

    print("The Outrider: escort pay")
    fresh(p)
    st = caravans.state(e)
    c = st["list"][0]
    base = caravans.pay_for(e, c)
    st["escort"] = {"id": c["id"], "pay": base, "with": 10, "steps": 10, "crate": False}
    caravans.arrive(e, c, "Bytorsskug")
    check(livings.shares_of(p).get("escorting") == base, "a caravan's pay counts as escorting")
    p.earn(600, "escorting")
    check(livings.calling(p) == "Outrider", "most shards from escorts: an Outrider")
    more = caravans.pay_for(e, c)
    check(abs(more - base * 1.1) <= 1, f"an Outrider is offered 10% more ({base} -> {more})")
    fresh(p)


if __name__ == "__main__":
    main()
