"""Fishing stage 7 (v0.104.0): what an angler earns, per turn and per Pulse. One screen of output.

A plain angler: it stands at one water with a rig, casts the bait that draws most bites there, strikes on a
bite, fights by a simple rule (give when tension is high, hold on runs and dives, steer against a turn, else
reel), keeps everything it lands and sells it to the fishmonger (70%). It doesn't move on when a water
thins out, so the later turns show a water being fished down.

On the Brisering every turn counts toward its Pulse clock (50 steps or turns a Pulse), so turns are also
Pulses there; in the city fishing takes no Pulses at all. Run from the project root:
    python tools/balance/fishing_sim.py [--turns 3000]
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "balance"))

from game import fishing as F          # noqa: E402
from game.items import Item            # noqa: E402

SELL = 0.7
RIGS = {
    "starter (cane, bare)": ({"rod": "cane_rod"}, 1),
    "middle (ash, brass, gut, medium, sinker)": ({"rod": "ash_rod", "reel": "brass_reel", "line": "gut_line",
                                                  "hook": "medium_hook", "float": "lead_sinker"}, 3),
    "late (lacquered, geared, silk, large, sinker)": ({"rod": "lacquered_rod", "reel": "geared_reel",
                                                       "line": "silk_line", "hook": "large_hook",
                                                       "float": "lead_sinker"}, 5),
}
BAITS = ("worms", "grubs", "dough_balls", "spinner")


def policy(s, see: bool) -> str:
    pw = F.power(s)
    mv = s.coming if see else s.move
    if s.tension > 0.62 * pw:
        return "give"
    if mv == "run":
        return "give" if s.tension > 0.3 * pw else "hold"
    if mv in ("thrash", "dive"):
        return "hold"
    if mv == "left":
        return "right"
    if mv == "right":
        return "left"
    if s.tension > 0.5 * pw:
        return "hold"
    return "reel"


def stand_by(e, gm, where, kind, pick=0):
    """A walkable cell beside a water of this kind (the pick-th such water), with casts to make."""
    w = F.waters(gm, where)
    seen = []
    for c, b in sorted(w.body.items()):
        if w.kinds[b] != kind or b in seen:
            continue
        seen.append(b)
        if len(seen) - 1 < pick:
            continue
        cells = [x for x, bb in w.body.items() if bb == b]
        for (x, y) in cells:
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                sx, sy = x + dx, y + dy
                if gm.in_bounds(sx, sy) and gm.is_walkable(sx, sy) and (sx, sy) not in w.body:
                    e.player.x, e.player.y = sx, sy
                    if F.spots(e):
                        return w.keys[b]
    return None


def best_bait(e, spot):
    w = F.waters(e.game_map, F.place(e))
    b = w.body[spot]
    k = F.kit(e.player)
    band = F.bait_band(k, F.BANDS[w.band[spot]])
    light = F.light_at(e, *spot, F.place(e))
    ctx = {"side": w.sides[b], "key": w.keys[b], "pulse": e.date.pulse, "holiday": False}
    score = {}
    for bt in BAITS:
        key = e.catalogue[bt].properties.get("bait", "")
        score[bt] = sum(c for _, c in F.candidates(w.kinds[b], band, light, key, k, ctx))
    return max(score, key=score.get)


def rig_up(e, rig, rank):
    p = e.player
    for slot in F.TACKLE_SLOTS:
        p.equipped.pop(slot, None)
    for slot, tid in rig.items():
        p.equipped[slot] = Item(e.catalogue[tid])
    p.skill("angling").rank = rank


def run(e, turns, rank, rng):
    p = e.player
    for bt in BAITS:
        p.inventory.add(Item(e.catalogue[bt], count=99))
    spot = F.spots(e)[0]
    bait = best_bait(e, spot)
    e.angling["stock"] = {}
    out = {"turns": 0, "shards": 0.0, "fish": 0, "hooked": 0, "lost": 0, "first": None}
    see = rank >= 3
    while out["turns"] < turns:
        if e.fishing is None:
            if F.bait_named(p, bait) is None:
                p.inventory.add(Item(e.catalogue[bait], count=99))
            ok, why = F.cast(e, *spot, bait)
            if not ok:
                break
        s = e.fishing
        cmd = ("strike" if s.phase == "bite" else policy(s, see) if s.phase == "fight"
               else "keep" if s.phase == "landed" else "wait")
        was = s.phase
        F.step(e, cmd)
        out["turns"] += 1
        if was == "bite" and s.phase == "fight":
            out["hooked"] += 1
        if was == "fight" and e.fishing is None:
            out["lost"] += 1
        if was == "landed":
            out["fish"] += 1
            out["shards"] += F.value(s.caught) * SELL
            if s.caught in p.inventory.items:
                p.inventory.items.remove(s.caught)
        if out["turns"] == turns // 4:
            out["first"] = out["shards"] / out["turns"]           # while the water is still fresh
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--turns", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    import sim
    e = sim.make_engine(a.seed)
    sim.clear_screens(e)
    places = [("city river", e.city, "city", "city_river", 0), ("Brisering river", e.brisering, "brisering", "river", 0),
              ("a lake", e.brisering, "brisering", "lake", 3), ("a pond", e.brisering, "brisering", "pond", 5)]
    print(f"{a.turns} turns at one water. shards/turn (first quarter -> all), and per Pulse on the Brisering (x50)")
    print(f"{'rig':46} {'water':16} {'fish':>5} {'landed':>7} {'early/t':>8} {'all/t':>6} {'/Pulse':>7}")
    for rname, (rig, rank) in RIGS.items():
        for wname, gm, where, kind, pick in places:
            e.game_map = gm
            rig_up(e, rig, rank)
            if stand_by(e, gm, where, kind, pick) is None:
                print(f"{rname:46} {wname:16}  (no spot)")
                continue
            r = run(e, a.turns, rank, random.Random(a.seed))
            per_t = r["shards"] / max(1, r["turns"])
            landed = r["fish"] / max(1, r["hooked"])
            per_pulse = "-" if where == "city" else f"{per_t * 50:7.1f}"
            print(f"{rname:46} {wname:16} {r['fish']:5} {landed:7.0%} {r['first'] or 0:8.2f} {per_t:6.2f} {per_pulse:>7}")
