"""Prices that move, and goods from afar (v0.111.0; claude/design-livings.md, stage 4).

The user: prices fluctuate Pulse to Pulse, a little at a time, but swing wildly over a Reckon or more;
half to double; everything shops trade; far in about half a Judgment; each shop on its own. Goods from
afar sell best away from home. With both, a patient Trader can make a profit.
"""
import _setup  # noqa: F401
from _setup import make_engine

from game import livings, prices, shops
from game.items import Item


def check(cond, what):
    if not cond:
        raise AssertionError(what)
    print("  ok:", what)


def main():
    e = make_engine(4)
    p = e.player
    items = [t.id for t in e.catalogue.types.values() if t.kind in ("consumable", "material", "trade", "misc")][:30]

    print("How prices move")
    span = range(e.day, e.day + 486 * 12)
    fs = [prices.factor("supplier", i, t) for i in items for t in span[::3]]
    check(min(fs) >= prices.LOW - 1e-9 and max(fs) <= prices.HIGH + 1e-9, "always between half and double")
    check(min(fs) < 0.6 and max(fs) > 1.7, "and near both ends now and then")
    steps = [abs(prices.factor("supplier", i, t + 1) / prices.factor("supplier", i, t) - 1) for i in items for t in span[:500]]
    check(max(steps) < 0.03, f"a Pulse moves a price a little (at most {max(steps):.1%})")
    reckon = [prices.factor("supplier", i, t + 81) / prices.factor("supplier", i, t) for i in items for t in span[::81]]
    check(max(reckon) > 1.3 or min(reckon) < 0.75, "a Reckon can move it a lot")
    half = [prices.factor("supplier", i, t + 486) / prices.factor("supplier", i, t) for i in items for t in span[::81]]
    check(max(half) > 2.0, "half a Judgment can take it from low to high")
    check(prices.factor("supplier", "rope", e.day + 40) == prices.factor("supplier", "rope", e.day + 40),
          "a price on a given Pulse is always the same")
    check(prices.factor("supplier", "rope", e.day + 40) != prices.factor("quartermaster", "rope", e.day + 40),
          "each shop's prices move on their own")

    print("Shops follow them")
    shop = e.shops["supplier"]
    line = next(l for l in e.stock("supplier").shown() if l.item_id == "ration")
    e.day = 1000
    a = (shops.charge(p, "supplier", line), shop.buy_price(e.catalogue["ration"]))
    e.day = 1000 + 486 * 2
    b = (shops.charge(p, "supplier", line), shop.buy_price(e.catalogue["ration"]))
    check(a != b, f"what the supplier charges and pays for a ration moves ({a} -> {b})")
    check(prices.arrow("supplier", "ration") in ("↑", "↓", ""), "the shop screen's arrow says which way")

    print("Goods from afar")
    spice, fish = e.catalogue["desert_spice"], e.catalogue["smoked_fish"]
    f_s, f_f = prices.factor("supplier", "desert_spice"), prices.factor("supplier", "smoked_fish")
    check(shop.buy_price(spice) == max(1, int(spice.value * f_s * prices.AWAY_RATE)),
          "the supplier pays well for the caravans' spice (90% of value, as it stands)")
    check(shop.buy_price(fish) == max(1, int(fish.value * f_f * shop.sell_rate)),
          "but only its usual rate for the city's own smoked fish")
    from game import caravans
    c = caravans.state(e)["list"][0]
    caravans.make_shop(e, c)
    cshop = e.shops[f"caravan:{c['id']}"]
    check(prices.away(cshop.id, fish) and not prices.away(cshop.id, spice),
          "a caravan pays well for the city's goods, not its own")

    print("A patient Trader can profit")
    found = None
    for t in range(1000, 1000 + 486 * 8, 9):
        buy_at = prices.factor("supplier", "smoked_fish", t)
        for wait in range(81, 486 * 2, 81):
            if prices.factor(cshop.id, "smoked_fish", t + wait) * prices.AWAY_RATE > buy_at * 1.05:
                found = (t, t + wait)
                break
        if found:
            break
    check(found is not None, "smoked fish bought from the supplier can sell to a caravan for more, in time")
    t0, t1 = found
    e.day = t0
    p.shards = 10000
    fline = next(l for l in e.stock("supplier").shown() if l.item_id == "smoked_fish")
    fline.count = max(fline.count, 1)
    price = shops.charge(p, "supplier", fline)
    shops.buy(p, fish, price, 1)
    e.day = t1
    held = next(i for i in p.inventory.items if i.type is fish)
    p.ledger.clear()
    p.living = "hunting"
    earned = p.earned
    sale = shops.offer(p, cshop, held)
    shops.sell(p, cshop, p.inventory.items.index(held))
    check(sale > price and p.earned - earned == sale - price,
          f"bought for {price}, sold for {sale}: {sale - price} profit, counted as trading")
    check(livings.shares_of(p).get("trading") == sale - price, "toward the Trader")

    print("Saving")
    from game import saves
    seed = e.price_seed
    data = saves.capture(e)
    check(data["world"]["price_seed"] == seed, "the world's price seed is saved")
    e.price_seed = 0
    saves.restore(e, data)
    check(e.price_seed == seed, "and comes back on loading")
    print("test_prices: all passed")


if __name__ == "__main__":
    main()
